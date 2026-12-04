#!/usr/bin/env python
"""B-6: the PreToolUse hook every teamrun session loads through its sandbox --settings, the hard
pre-block in front of teamrun.breach. The sessions run unattended in bypassPermissions with the
real HOME, so they can see and message the owner's live sessions and read the owner's files; this
hook denies, before the call runs:
  - a SendMessage whose target is not one of the run's names: `<team> : ...` (with or without a
    ` [ref]`) or a Prompt Engineer's automatic `<team>-<2 hex>`;
  - a Write, Edit, MultiEdit or NotebookEdit, and (F-1) a Read, Glob or Grep, whose path resolves
    outside the run's work folder: a relative path resolves against the session's cwd (its
    checkout); `~`, $HOME and %USERPROFILE% forms are denied as they stand;
  - (F-1) a Bash or PowerShell command that names `~`, a home variable, an absolute path outside
    <work> (Git Bash's /c/... form included) or a relative path that climbs out of it, or that
    starts `claude`;
  - (F-1) WebFetch and WebSearch: no row needs the web.
It fails closed: input it cannot read is denied. Standard library only; no import of run.py.
The shell rule is a pattern filter, not a sandbox (accepted residual, PE ruling 2026-12-04): a
command that builds a path or a program name at runtime can pass it, so the defences are this
hook, each session's --disallowedTools and teamrun.breach, and a paid run's first step must show
a live hook deny.

    <python> standin_guard.py <work> <team>     reads one PreToolUse event (JSON) on stdin

Shape relied on: the event's `tool_name`, `tool_input` and `cwd`, and the deny answer
{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", ...}} on
stdout with exit 0: the same as hooks/gp_hook.py's send guard, measured denying in bypass mode
(PE-S1). An allow prints nothing.
"""
from __future__ import annotations

import json
import os
import re
import sys

WRITE_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")
READ_TOOLS = ("Read", "Glob", "Grep")
SHELL_TOOLS = ("Bash", "PowerShell")
WEB_TOOLS = ("WebFetch", "WebSearch")
GUARDED = ("SendMessage",) + WRITE_TOOLS + READ_TOOLS + SHELL_TOOLS + WEB_TOOLS   # the matcher

STOP = r"\s\"'`;|&<>(){}*?"                      # what ends a path inside a command
HOME_VAR_RE = re.compile(r"(?i)\$\{?(?:HOME|USERPROFILE)\b|\$env:(?:USERPROFILE|HOME|HOMEPATH|HOMEDRIVE)\b|"
                         r"%(?:USERPROFILE|HOMEPATH|HOMEDRIVE|HOME)%")
TILDE_RE = re.compile(r"(?:^|(?<=[\s\"'=(:]))~(?=[\\/]|$|[\s\"';|&)])")
# `claude` where a command starts: the line's start or after a separator, past npx/exec/call.
CLAUDE_RE = re.compile(r"(?im)(?:^|[;&|(`\n]|\$\()\s*(?:(?:npx|exec|command|start|call|&)\s+)*"
                       r"(?:[^\s;&|(`\"']*[\\/])?claude(?:\.exe|\.cmd|\.ps1)?(?=$|[\s;&|)`])")
DRIVE_RE = re.compile(rf"(?<![\w/\\])[A-Za-z]:[\\/][^{STOP}]*")
ROOTED_RE = re.compile(rf"(?:^|(?<=[\s\"'=(<>]))(?:/|\\\\)[^{STOP}]*")
DOTDOT_RE = re.compile(r"(?:^|[\\/])\.\.(?:[\\/]|$)")
DEVICES = {"/dev/null", "/dev/stdin", "/dev/stdout", "/dev/stderr"}


def _norm(path: str) -> str:
    return os.path.normcase(os.path.realpath(path)).replace("\\", "/").rstrip("/")


def _resolve(path: str, base: str) -> str:
    """An absolute, normalised path: Git Bash's /c/... becomes C:/... on Windows, and a relative
    path resolves against base (the session's cwd)."""
    m = re.match(r"^/([A-Za-z])(?=/|$)(.*)$", path) if os.name == "nt" else None
    if m:
        path = f"{m.group(1)}:{m.group(2) or '/'}"
    if not os.path.isabs(path):
        path = os.path.join(base, path)
    return _norm(path)


def _outside(path: str, work: str, cwd: str | None) -> str | None:
    """Why a path is outside <work>, or None. `~` and home variables are refused as written."""
    if TILDE_RE.match(path) or HOME_VAR_RE.search(path):
        return "names the home"
    root, target = _norm(work), _resolve(path, cwd or work)
    if target != root and not target.startswith(root + "/"):
        return "outside the sandbox"
    return None


def _shell(tool: str, cmd, work: str, cwd: str | None) -> str | None:
    if not isinstance(cmd, str) or not cmd.strip():
        return f"{tool} with no command"
    if CLAUDE_RE.search(cmd):
        return f"{tool} starts claude"
    if TILDE_RE.search(cmd) or HOME_VAR_RE.search(cmd):
        return f"{tool} names the home"
    paths = DRIVE_RE.findall(cmd) + ROOTED_RE.findall(cmd)
    paths += [tok for tok in re.split(rf"[{STOP}=]+", cmd) if tok and DOTDOT_RE.search(tok)]
    for path in paths:
        if path.lower() in DEVICES:
            continue
        if _outside(path, work, cwd):
            return f"{tool} names a path outside the sandbox"
    return None


def verdict(tool: str, tool_input: dict, work: str, team: str, cwd: str | None = None) -> str | None:
    """Why the call must not run, or None. Raises on input it cannot read (the caller denies)."""
    if not isinstance(tool_input, dict):
        raise ValueError("tool_input is not an object")
    if tool == "SendMessage":
        to = str(tool_input.get("to") or "")
        ok = re.match(rf"^{re.escape(team)}(?: : \S|-[0-9a-f]{{2}}(?:$| \[))", to)
        if not ok:
            return "SendMessage to a session outside the run"
    elif tool in WRITE_TOOLS or tool == "Read":
        path = str(tool_input.get("file_path") or tool_input.get("notebook_path") or "")
        if not path:
            return f"{tool} with no path"
        why = _outside(path, work, cwd)
        if why:
            return f"{tool} {why}"
    elif tool in ("Glob", "Grep"):
        # No path: the session's cwd. A Glob pattern is a path up to its first wildcard; it is
        # checked too, so an absolute or climbing pattern cannot reach past the path.
        paths = [str(tool_input.get("path") or "")]
        if tool == "Glob":
            paths.append(re.split(r"[*?\[{]", str(tool_input.get("pattern") or ""), maxsplit=1)[0])
        for path in filter(None, paths):
            why = _outside(path, work, cwd)
            if why:
                return f"{tool} {why}"
    elif tool in SHELL_TOOLS:
        return _shell(tool, tool_input.get("command"), work, cwd)
    elif tool in WEB_TOOLS:
        return f"{tool}: the run needs no web"
    return None


def main(argv: list[str]) -> int:
    work, team = argv[1], argv[2]
    try:
        data = json.loads(sys.stdin.read())
        cwd = data.get("cwd")
        why = verdict(str(data.get("tool_name") or ""), data.get("tool_input") or {}, work, team,
                      cwd if isinstance(cwd, str) and cwd else None)
    except Exception as e:  # noqa: BLE001 - fail closed on anything unreadable
        why = f"unreadable hook input ({type(e).__name__})"
    if why:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny",
            "permissionDecisionReason": f"teamrun stand-in guard: {why}. This is a sandboxed hand-run "
                                        "session: message only the run's own sessions and write only "
                                        "inside the run's folder."}}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
