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
    <work> (Git Bash's /c/... form included) or a relative path that climbs out of it;
  - (F-9 a) a cd, pushd, chdir or Set-Location/sl hop that leaves <work>: the hops are followed
    from the hook's cwd, so a later relative path is judged from where they left it; a bare `cd`,
    `cd -` and popd (folders the hook cannot see) are denied;
  - (F-9 b) `claude` as any word of a command (env, xargs, nohup, timeout, start, & included),
    with quotes and escapes taken out first. The word alone (`echo claude`) is over-blocked on
    purpose: a missed claude start is a live, paid session outside the run, while a refused word
    costs the stand-in one retry;
  - (F-9 c) inline code an interpreter would run (python/py -c, node -e/-p/--eval/--print, perl
    -e, ruby -e, deno eval, powershell/pwsh -EncodedCommand): no stand-in's command needs it;
  - (F-1) WebFetch and WebSearch: no row needs the web.
It fails closed: input it cannot read is denied. Standard library only; no import of run.py.
The shell rule is a pattern filter, not a sandbox (accepted residual, PE ruling 2026-12-04): a
command that builds a path or a program name at runtime can pass it (base64, printf escapes, a
variable, a script string handed to sh -c or eval), so the defences are this hook, each session's
--disallowedTools and teamrun.breach, and a paid run's first step must show a live hook deny.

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


def _commands(cmd: str, tool: str) -> list[tuple[str, list[str], list[str]]]:
    """A command line split into simple commands at unquoted ; & | ( ) and newlines (and Bash's
    backtick): (raw text, words with their quotes removed, the same words with escapes resolved
    too: Bash's backslash, PowerShell's backtick)."""
    esc = "`" if tool == "PowerShell" else "\\"
    seps = ";&|\n()" + ("" if tool == "PowerShell" else "`")
    cmds: list[tuple[str, list[str], list[str]]] = []
    raw: list[str] = []
    kept: list[str] = []
    plain: list[str] = []
    word: list[str] | None = None        # [kept, plain] of the word being read
    quote = None

    def end_word():
        nonlocal word
        if word is not None:
            kept.append(word[0])
            plain.append(word[1])
        word = None

    def end_command():
        nonlocal raw, kept, plain
        end_word()
        if kept or "".join(raw).strip():
            cmds.append(("".join(raw), kept, plain))
        raw, kept, plain = [], [], []

    i = 0
    while i < len(cmd):
        c = cmd[i]
        if quote is None and c in seps:
            end_command()
            i += 1
            continue
        raw.append(c)
        if quote is None and c.isspace():
            end_word()
            i += 1
            continue
        if word is None:
            word = ["", ""]
        if c == esc and quote != "'" and i + 1 < len(cmd):
            raw.append(cmd[i + 1])
            word[0] += c + cmd[i + 1]
            word[1] += cmd[i + 1]
            i += 2
            continue
        if c in "'\"" and quote in (None, c):
            quote = None if quote else c
        else:
            word[0] += c
            word[1] += c
        i += 1
    end_command()
    return cmds


def _base(word: str) -> str:
    return re.split(r"[\\/]", word)[-1].lower()


# F-9 (b): `claude` as ANY word of a command, any folder, .exe/.cmd/.ps1, after quotes and escapes
# are taken out. A word that is only the name (an `echo claude`) is refused too: a missed claude
# start is a live, paid session outside the run, a refused word costs the stand-in one retry.
CLAUDE_WORD_RE = re.compile(r"^claude(?:\.exe|\.cmd|\.ps1)?$")


def _starts_claude(cmds) -> bool:
    return any(CLAUDE_WORD_RE.match(_base(w)) for _raw, kept, plain in cmds for w in kept + plain)


# F-9 (c): an interpreter given code inline, a language the pattern filter does not read. No
# stand-in's documented command needs one (teamrun.TOOLS_WHY: archive.py, team.py, doctor.py,
# git, npm test, the lane gates run scripts from files).
INLINE = (
    (re.compile(r"^(?:python(?:\d+(?:\.\d+)*)?|py)$"), re.compile(r"^-[A-Za-z]*c$")),
    (re.compile(r"^node$"), re.compile(r"^(?:-[A-Za-z]*[ep]|--eval|--print)(?:=.*)?$")),
    (re.compile(r"^perl$"), re.compile(r"^-[A-Za-z]*[eE]$")),
    (re.compile(r"^ruby$"), re.compile(r"^-[A-Za-z]*e$")),
    (re.compile(r"^deno$"), re.compile(r"^eval$")),
    (re.compile(r"^(?:powershell|pwsh)$"), re.compile(r"(?i)^-(?:ec|e|en|enc\w*)$")),
)


def _inline_code(cmds) -> bool:
    for _raw, _kept, plain in cmds:
        for i, w in enumerate(plain):
            prog = re.sub(r"\.exe$", "", _base(w))
            for name_re, flag_re in INLINE:
                if name_re.match(prog) and any(flag_re.match(f) for f in plain[i + 1:]):
                    return True
    return False


# F-9 (a): a cd moves the cwd; every hop is resolved from where the last one left it.
CD_WORDS = {"cd", "chdir", "pushd", "popd", "set-location", "sl", "push-location", "pop-location"}


def _cd(words: list[str], here: str, work: str) -> tuple[str | None, str]:
    """(why the cd leaves <work>, or None; the cwd after it)."""
    if words[0].lower() in ("popd", "pop-location"):
        return "pops to a folder it cannot see", here
    args = [w for w in words[1:] if w == "-" or not w.startswith("-")]
    if not args:
        return "cd with no folder goes home", here
    if args[0] == "-":
        return "cd - goes back to a folder it cannot see", here
    why = _outside(args[0], work, here)
    return (f"cd {why}", here) if why else (None, _resolve(args[0], here))


def _shell(tool: str, cmd, work: str, cwd: str | None) -> str | None:
    if not isinstance(cmd, str) or not cmd.strip():
        return f"{tool} with no command"
    if TILDE_RE.search(cmd) or HOME_VAR_RE.search(cmd):
        return f"{tool} names the home"
    cmds = _commands(cmd, tool)
    if _starts_claude(cmds):                                    # F-9 (b)
        return f"{tool} starts claude"
    if _inline_code(cmds):                                      # F-9 (c)
        return f"{tool} runs inline code"
    here = cwd or work
    for raw, kept, _plain in cmds:
        if kept and kept[0].lower() in CD_WORDS:                # F-9 (a)
            why, here = _cd(kept, here, work)                   # F-9 (a)
            if why:                                             # F-9 (a)
                return f"{tool}: {why}"                         # F-9 (a)
            continue                                            # F-9 (a)
        paths = DRIVE_RE.findall(raw) + ROOTED_RE.findall(raw)
        paths += [tok for tok in re.split(rf"[{STOP}=]+", raw) if tok and DOTDOT_RE.search(tok)]
        for path in paths:
            if path.lower() in DEVICES:
                continue
            if _outside(path, work, here):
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
