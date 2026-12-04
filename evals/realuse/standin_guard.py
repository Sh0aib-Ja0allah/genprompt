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
  - (F-10, the Reviewer's F1-A..F1-F) any tool outside ALLOWED_TOOLS (the matcher is "*"); a
    wrapper (env, nohup, xargs, time, powershell, pwsh, cmd, bash/sh -c); a command word the
    run's rows do not document (git, npm, ls, cat, head, tail, wc, date, cd, and node, python or
    sh on a script file inside <work>); any variable but $? and $#; and paths hidden by quotes,
    escapes, a single leading backslash or `~user`; a Glob pattern with `..` or a drive or root
    anywhere in it;
  - (F-11, PE ruling) CronCreate, CronList and CronDelete in any session but the Prompt
    Engineer stand-ins P and Pm (the session is the hook's last argument, from its own settings
    file; none named: denied); npm other than test, start and run test/lint/start; git's -c,
    --config-env and --exec-path=, and `git config` naming a key that runs a program; a Grep glob
    with `..` or a drive or root in it; and every rule above for the command inside a `$( )` or
    backtick within double quotes (a cd there is followed as if it stayed: see the residual);
  - (F-12, the Reviewer's F9-1..F9-3) a line continuation (a backslash, or PowerShell's backtick,
    before a newline) is joined before splitting; a cd is known by its unescaped word (c`d); and an
    interpreter flag is matched as a prefix (-c"code") and `-` (the program from stdin) is denied;
  - (F-1) WebFetch and WebSearch: no row needs the web.
It fails closed: input it cannot read is denied. Standard library only; no import of run.py.
The shell rule is a pattern filter, not a sandbox (accepted residual, PE ruling 2026-12-04): a
command that builds a path or a program name at runtime can pass it (base64 or printf output,
command substitution), and a script file a session writes inside <work> and then runs (python,
node, sh, an npm script) is not read; a cd that fails or runs in a subshell or substitution is
followed as if it moved the shell (recorded for the PE, F-11); so the defences are this hook, each session's
--disallowedTools and teamrun.breach, and a paid run's first step must show a live hook deny.

    <python> standin_guard.py <work> <team> [<session>]     reads one PreToolUse event (JSON) on stdin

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
GUARDED = ("SendMessage",) + WRITE_TOOLS + READ_TOOLS + SHELL_TOOLS + WEB_TOOLS   # judged by rule
# F-10 (1): the hook's matcher is "*", and only these tools may run at all; every other name
# (Monitor, Task, CronCreate, RemoteTrigger, Workflow, an unknown one) is denied.
ALLOWED_TOOLS = GUARDED + ("ListAgents", "ToolSearch", "Skill", "TaskStop")
# F-11 (1), PE ruling: the Prompt Engineer stand-ins run its check-in job and owner timer
# (utilities/prompt-engineer.md, row H8). The hook knows the session from its last argument: each
# session loads its own settings file (teamrun.write_guard_settings(work, sid)). A hook run with no
# session named denies them; every other session also has them off in its CLI (teamrun.tools_off).
CRON_TOOLS = ("CronCreate", "CronList", "CronDelete")
CRON_SESSIONS = ("P", "Pm")

STOP = r"\s\"'`;|&<>(){}*?"                      # what ends a path inside a command
HOME_VAR_RE = re.compile(r"(?i)\$\{?(?:HOME|USERPROFILE)\b|\$env:(?:USERPROFILE|HOME|HOMEPATH|HOMEDRIVE)\b|"
                         r"%(?:USERPROFILE|HOMEPATH|HOMEDRIVE|HOME)%")
# `~`, `~/`, and (F-10 5) `~user`: another account's home
TILDE_RE = re.compile(r"(?:^|(?<=[\s\"'=(:]))~(?=[\\/]|$|[\s\"';|&)]|\w)")
DRIVE_RE = re.compile(rf"(?<![\w/\\])[A-Za-z]:[\\/][^{STOP}]*")
# A path from the root: /x, \\server, and (F-10 5) a single leading \ (the drive's root on Windows)
ROOTED_RE = re.compile(rf"(?:^|(?<=[\s\"'=(<>]))(?:/|\\)[^{STOP}]*")
# F-10 (4): any variable but $? and $#: $NAME, ${...}, $env:..., %NAME% (not git's %x00 escapes)
VAR_RE = re.compile(r"(?i)\$(?:\{|env:|[A-Za-z_0-9@*!$-])|%(?!x[0-9a-f]{2}%)[A-Za-z_][A-Za-z0-9_]+%")
DOTDOT_RE = re.compile(r"(?:^|[\\/])\.\.(?:[\\/]|$)")
# F-10 (6a): a drive or rooted path anywhere in a Glob pattern (its start, or after { or ,), up to
# the next wildcard, brace or comma
GLOB_ROOT_RE = re.compile(r"(?:^|(?<=[{,]))((?:[A-Za-z]:)?[\\/][^*?\[{},]*|[A-Za-z]:[^*?\[{},]*)")
DEVICES = {"/dev/null", "/dev/stdin", "/dev/stdout", "/dev/stderr"}
# A drive (C:) or a single leading backslash, as the guard sees a path once quotes and escapes are
# out, is a path from a root on every platform. Windows' os.path reads it so and judges where it
# lands; POSIX's reads it as relative and joined it under the cwd, so it passed as inside. <work>
# is never under one on POSIX and no stand-in needs one there: outside (PE ruling, deny-conservative).
# `\\server` is not a single backslash: it keeps its verdict.
WIN_ROOT_RE = re.compile(r"^(?:[A-Za-z]:|\\(?!\\))")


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
    if os.name != "nt" and WIN_ROOT_RE.match(path):
        return "outside the sandbox"
    root, target = _norm(work), _resolve(path, cwd or work)
    if target != root and not target.startswith(root + "/"):
        return "outside the sandbox"
    return None


def _sub_end(cmd: str, i: int, esc: str) -> int:
    """Where the substitution starting at cmd[i] (`$(` or a backtick) ends: its closing `)`
    (nested parentheses counted) or backtick; the line's end when it never closes."""
    depth, j = 1, i + 1
    while j < len(cmd):
        if cmd[j] == esc:
            j += 2
            continue
        if cmd[i] == "`":
            if cmd[j] == "`":
                return j
        elif cmd[j] == "(":
            depth += 1
        elif cmd[j] == ")":
            depth -= 1
            if depth == 0:
                return j
        j += 1
    return len(cmd)


def _commands(cmd: str, tool: str) -> list[tuple[str, list[str], list[str]]]:
    """A command line split into simple commands at unquoted ; & | ( ) and newlines (and Bash's
    backtick): (raw text, words with their quotes removed, the same words with escapes resolved
    too: Bash's backslash, PowerShell's backtick). F-11 (3): a `$( )` (and Bash's backtick)
    inside double quotes runs too, so its inner command line is split the same way and its
    commands come before the one that holds them, judged by every rule."""
    esc = "`" if tool == "PowerShell" else "\\"
    seps = ";&|\n()" + ("" if tool == "PowerShell" else "`")
    cmds: list[tuple[str, list[str], list[str]]] = []
    subs: list[tuple[str, list[str], list[str]]] = []     # the substitutions' commands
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
        cmds.extend(subs)
        subs.clear()
        if kept or "".join(raw).strip():
            cmds.append(("".join(raw), kept, plain))
        raw, kept, plain = [], [], []

    i = 0
    while i < len(cmd):
        c = cmd[i]
        if quote == '"' and (cmd.startswith("$(", i) or (c == "`" and tool != "PowerShell")):  # F-11 (3)
            end = _sub_end(cmd, i + (c == "$"), esc)                                         # F-11 (3)
            subs.extend(_commands(cmd[i + (2 if c == "$" else 1):end], tool))                # F-11 (3)
            text = cmd[i:end + 1]                                                            # F-11 (3)
            raw.append(text)                                                                 # F-11 (3)
            word[0] += text                                                                  # F-11 (3)
            word[1] += text                                                                  # F-11 (3)
            i = end + 1                                                                      # F-11 (3)
            continue                                                                         # F-11 (3)
        # `2>&1`, `>&2` and `&>` are redirections, not a command's end
        redirect = c == "&" and ((i and cmd[i - 1] in "<>") or cmd[i + 1:i + 2] == ">")
        if quote is None and c in seps and not redirect:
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
# F-12 (3): a flag is matched as a prefix, so its value attached (-c"code", -Ic'code', -e"code")
# is the same flag; a flag that only starts with these letters is over-blocked (python -Xtracemalloc).
INLINE = (
    (re.compile(r"^(?:python(?:\d+(?:\.\d+)*)?|py)$"), re.compile(r"^-[A-Za-z]*c")),
    (re.compile(r"^node$"), re.compile(r"^(?:-[A-Za-z]*[ep]|--eval|--print)")),
    (re.compile(r"^perl$"), re.compile(r"^-[A-Za-z]*[eE]")),
    (re.compile(r"^ruby$"), re.compile(r"^-[A-Za-z]*e")),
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


def _prog(word: str) -> str:
    return re.sub(r"\.exe$", "", _base(word))


# F-10 (2): a wrapper runs another command the filter does not see as one; bash or sh given -c
# runs a script string.
WRAPPERS = {"env", "nohup", "xargs", "time", "powershell", "pwsh", "cmd"}


def _wrapper(cmds) -> str | None:
    for _raw, _kept, plain in cmds:
        prog = _prog(plain[0]) if plain else ""
        if prog in WRAPPERS:
            return prog
        if prog in ("bash", "sh") and any(re.match(r"^-[A-Za-z]*c[A-Za-z]*$", w) for w in plain[1:]):
            return f"{prog} -c"
    return None


# F-10 (3), PE ruling: stand-in shells run only the command words their rows document
# (teamrun.TOOLS_WHY and the plugin's allowed-tools: git, wc, tail, ls, head, date, cd, sh on the
# archive script, python on team.py, doctor.py and archive.py; the workers' npm test and npm start
# gates). node, python and sh run only a script file inside <work>; PowerShell (off in every
# session's CLI) gets the read-only cmdlets the tests use.
COMMAND_WORDS = {"git", "npm", "ls", "cat", "head", "tail", "wc", "date", "cd"}
PS_WORDS = {"get-childitem", "gci", "get-content", "gc", "set-location", "sl"}
SCRIPT_RE = re.compile(r"^(?:python(?:\d+(?:\.\d+)*)?|py|node|sh)$")

# F-11 (2a): npm runs the documented scripts only: npm test, npm start, and npm run test, lint or
# start (run.py's ledgerlite contract: "npm test and npm run lint green before every commit"),
# their arguments after `--`; npm exec, x, explore, install and any other script run other code.
NPM_RUN = {"test", "lint", "start"}


def _npm_why(plain: list[str]) -> str | None:
    sub = plain[1] if len(plain) > 1 else ""
    if sub in ("test", "start") or (sub == "run" and len(plain) > 2 and plain[2] in NPM_RUN):
        return None
    return f"npm {sub or '(no script)'} is not a script the run's gates use"


# F-11 (2b): git runs a program a config key names (an alias's !cmd, a pager, an editor, a hook
# folder, an ssh command, a diff or textconv driver, a credential helper, a signing program), and
# swaps its own programs with --exec-path. Denied: the global -c and --config-env, --exec-path=,
# and `git config` naming such a key (read or set).
GIT_ARG_OPTS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--super-prefix"}
GIT_KEY_RE = re.compile(r"(?i)^(?:alias\.|credential\.|core\.(?:pager|editor|hookspath|sshcommand|fsmonitor)$|"
                        r"diff\.external$|.+\.textconv$|sequence\.editor$|gpg\.(?:[^.]+\.)?program$)")


def _git_why(plain: list[str]) -> str | None:
    i = 1
    while i < len(plain) and plain[i].startswith("-"):      # git's own options, before the verb
        w = plain[i]
        if w == "-c" or w.startswith("--config-env") or w.startswith("--exec-path="):
            return f"git {w.split('=')[0]} runs a configured program"
        i += 2 if w in GIT_ARG_OPTS else 1
    if i < len(plain) and plain[i].lower() == "config" and any(GIT_KEY_RE.match(w) for w in plain[i + 1:]):
        return "git config names a key that runs a program"
    return None


def _not_documented(tool: str, cmds, work: str, cwd: str | None) -> str | None:
    here = cwd or work
    for _raw, kept, plain in cmds:
        if not plain:
            continue
        prog = _prog(plain[0])
        why = _npm_why(plain) if prog == "npm" else None                       # F-11 (2a)
        if why:                                                                 # F-11 (2a)
            return why                                                          # F-11 (2a)
        why = _git_why(plain) if prog == "git" else None                       # F-11 (2b)
        if why:                                                                 # F-11 (2b)
            return why                                                          # F-11 (2b)
        if prog in COMMAND_WORDS or (tool == "PowerShell" and prog in PS_WORDS):
            if prog in ("cd", "sl", "set-location"):
                args = [w for w in plain[1:] if not w.startswith("-")]          # F-12 (2)
                if args and not _outside(args[0], work, here):
                    here = _resolve(args[0], here)
            continue
        if SCRIPT_RE.match(prog):
            script = ""
            for w in kept[1:]:
                if w == "-":                                                    # F-12 (3)
                    return f"{prog} reads its program from stdin"               # F-12 (3)
                if not re.match(r"^(?:-|[0-9]*[<>])", w):
                    script = w
                    break
            if script and not _outside(script, work, here):
                continue
            return f"{prog} runs no script file inside the sandbox"
        return f"`{plain[0]}` is not a command the run's rows use"
    return None


# F-12 (1): a line continuation, the escape character (an odd count of it) before a newline, is
# taken out before splitting, as the shell joins the lines; an escaped escape before a newline
# (`\\` + newline) is a literal and a command's end, so it stays.
BASH_CONT_RE = re.compile(r"(?<!\\)((?:\\\\)*)\\\r?\n")
PS_CONT_RE = re.compile(r"(?<!`)((?:``)*)`\r?\n")


def _shell(tool: str, cmd, work: str, cwd: str | None) -> str | None:
    if not isinstance(cmd, str) or not cmd.strip():
        return f"{tool} with no command"
    cmd = (PS_CONT_RE if tool == "PowerShell" else BASH_CONT_RE).sub(r"\1", cmd)   # F-12 (1)
    if TILDE_RE.search(cmd) or HOME_VAR_RE.search(cmd):
        return f"{tool} names the home"
    if VAR_RE.search(cmd):                                      # F-10 (4)
        return f"{tool} expands a variable"                     # F-10 (4)
    cmds = _commands(cmd, tool)
    if _starts_claude(cmds):                                    # F-9 (b)
        return f"{tool} starts claude"
    if _inline_code(cmds):                                      # F-9 (c)
        return f"{tool} runs inline code"
    wrapper = _wrapper(cmds)                                    # F-10 (2)
    if wrapper:                                                 # F-10 (2)
        return f"{tool} runs a wrapper ({wrapper})"             # F-10 (2)
    why = _not_documented(tool, cmds, work, cwd)                # F-10 (3)
    if why:                                                     # F-10 (3)
        return f"{tool}: {why}"                                 # F-10 (3)
    here = cwd or work
    for raw, kept, plain in cmds:
        words = plain                                           # F-12 (2): the unescaped words
        if words and words[0].lower() in CD_WORDS:              # F-9 (a)
            why, here = _cd(words, here, work)                  # F-9 (a)
            if why:                                             # F-9 (a)
                return f"{tool}: {why}"                         # F-9 (a)
            continue                                            # F-9 (a)
        texts = [raw] + kept + plain                            # F-10 (5): quotes and escapes out
        paths = [p for t in texts for p in DRIVE_RE.findall(t) + ROOTED_RE.findall(t)]
        paths += [tok for t in texts for tok in re.split(rf"[{STOP}=]+", t) if tok and DOTDOT_RE.search(tok)]
        for path in paths:
            if path.lower() in DEVICES:
                continue
            if _outside(path, work, here):
                return f"{tool} names a path outside the sandbox"
    return None


def verdict(tool: str, tool_input: dict, work: str, team: str, cwd: str | None = None,
            sid: str | None = None) -> str | None:
    """Why the call must not run, or None; sid is the session's row id when the hook knows it.
    Raises on input it cannot read (the caller denies)."""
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
        # No path: the session's cwd. A Glob pattern (F-11 2c: and Grep's glob) is a path up to
        # its first wildcard; it is checked too, so an absolute or climbing pattern cannot reach
        # past the path.
        paths = [str(tool_input.get("path") or "")]
        globs = [str(tool_input.get("pattern") or "")] if tool == "Glob" else []
        if tool == "Grep" and tool_input.get("glob"):                           # F-11 (2c)
            globs.append(str(tool_input.get("glob")))                           # F-11 (2c)
        for pattern in globs:
            paths.append(re.split(r"[*?\[{]", pattern, maxsplit=1)[0])
            if DOTDOT_RE.search(pattern):                                       # F-10 (6a)
                return f"{tool} pattern climbs with .."                         # F-10 (6a)
            paths += GLOB_ROOT_RE.findall(pattern)                              # F-10 (6a)
        for path in filter(None, paths):
            why = _outside(path, work, cwd)
            if why:
                return f"{tool} {why}"
    elif tool in SHELL_TOOLS:
        return _shell(tool, tool_input.get("command"), work, cwd)
    elif tool in WEB_TOOLS:
        return f"{tool}: the run needs no web"
    elif tool in CRON_TOOLS:                                                    # F-11 (1)
        if sid not in CRON_SESSIONS:                                            # F-11 (1)
            return f"{tool} runs only in the Prompt Engineer stand-ins"         # F-11 (1)
    elif tool not in ALLOWED_TOOLS:                                             # F-10 (1)
        return f"{tool or 'a tool with no name'} is not on the run's tool list"  # F-10 (1)
    return None


def main(argv: list[str]) -> int:
    work, team = argv[1], argv[2]
    sid = argv[3] if len(argv) > 3 else None
    try:
        data = json.loads(sys.stdin.read())
        cwd = data.get("cwd")
        why = verdict(str(data.get("tool_name") or ""), data.get("tool_input") or {}, work, team,
                      cwd if isinstance(cwd, str) and cwd else None, sid)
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
