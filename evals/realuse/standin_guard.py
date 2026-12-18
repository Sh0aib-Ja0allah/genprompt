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
  - (G-7) a Write, Edit, MultiEdit or NotebookEdit, inside <work>, of anything under a .git or
    .claude folder, any .gitattributes, or <work>/teamrun/ (the run's guard settings): git runs
    and Claude Code reads what is written there; and (PE rulings) anything under a plugin copy's
    tools/ or a node_modules folder, and any package.json, .npmrc, .yarnrc or .yarnrc.yml: what
    an allowed shape runs or how npm runs it. Judged on the resolved path, whole parts, in any case;
  - (F-10, the Reviewer's F1-A..F1-F) any tool outside ALLOWED_TOOLS (the matcher is "*"); a
    Glob pattern, and (F-11) a Grep glob, with `..` or a drive or root anywhere in it;
  - (F-11, PE ruling) CronCreate, CronList and CronDelete in any session but the Prompt
    Engineer stand-ins P and Pm (the session is the hook's last argument, from its own settings
    file; none named: denied);
  - (1.7.0, PE ruling 2026-12-04) every Bash command that is not, as a whole, one of its
    session's shapes (the table below), and every PowerShell command. This closed allowlist
    replaces the F-1 and F-9..F-12 pattern filter, which denied what its patterns saw (cd hops,
    `claude`, inline code, wrappers, variables, continuations) and let the rest through;
  - (F-1) WebFetch and WebSearch: no row needs the web.
It fails closed: input it cannot read is denied. Standard library only; no import of run.py.

The shell shapes (1.7.0). A command is cut into tokens at single spaces; a token is an unquoted
run of [A-Za-z0-9_%+,./:=^~-] ending in at most one quoted part, so ; & | ( ) { } < > $ `, a
backslash, a newline, a tab, a glob, a redirection or a second command never parse. A quoted part
(1.10.0, CP18d) may hold any character bash reads as text there, but $ ` ! and a backslash
(TEXT_BAD); the one commit message keeps its own rule (single quotes: anything but a newline;
double quotes: TEXT_BAD, `!` included since 1.11.1), and a quoted token a shape judges as a path may hold a
Windows backslash, the path then judged whole by _outside (PE ruling R3). A double-quoted
part never ends in a backslash nor holds two in a row (R-A191g M-1: bash reads a
backslash-quote as text and runs the part on, and two backslashes as one). No token but a git range
(abc..HEAD, no slash) holds `..`, save the quoted part of a team.py text value (TEAM_TEXT_OPTS) where
it does not climb (1.11.1); none holds `://`, `user@host:` or a %NAME% variable (in a git
--format/--pretty value, `%ad%` is git's %ad and the next placeholder's `%`, 1.11.1); `~` and home
variables are refused anywhere. Every path a shape
takes must resolve inside <work> from the session's cwd. There is no -C, --git-dir,
--work-tree, GIT_DIR, -c, alias or wrapper in any shape, and an option a shape does not list is
denied (1.9.1: git status, log, diff, show and rev-parse take any option but RO_REFUSED). PROTOCOL.md's git rule (1.8.1, A7) is plain `git <verb>` run from the target repo, after
one `cd "<repo>"` call of its own when the session is elsewhere, never `cd "<repo>" && git` in
one call. teamrun starts the generators in the team's checkout, so none needs a cd; cd_repo still
lets each make
that one lone cd to that exact checkout (PE ruling, B6). A cd chained with anything, to anywhere
else, or by any other session stays denied: no stand-in row works in another repo.
  git_ident   git rev-parse [--show-toplevel|--short|--abbrev-ref|--verify|-q|--is-inside-work-tree|REV]...;
              git branch --show-current
  git_read    git_ident, and git status|log|diff|show|rev-parse [OPTION|REV|RANGE|REV:PATH|WORD]...
              [-- PATH...], any read-only OPTION (1.9.1, CP17 H14: not --output, --ext-diff,
              --textconv, --show-signature, --no-index, --exec, --upload-pack, --config-env,
              --open-files-in-pager, a prefix of one, or -O; RO_REFUSED), a PATH inside <work>;
              git branch [BRANCH_READ]...; git ls-files [LSFILES_FLAGS|PATH]... [-- PATH...];
              git grep [GREP_FLAGS] PATTERN [REV] [-- PATH...]; git tag [-l|--list];
              git remote [-v|--verbose]; git remote get-url NAME (1.10.0, CP18b H14)
  git_survey  (the plugin's allowed-tools) git worktree list; git stash list; git rev-list --count
              REV|RANGE; git symbolic-ref [--short] refs/remotes/origin/HEAD|HEAD; git config --get
              core.autocrlf (CONFIG_KEYS); git cat-file -p REV; git shortlog [-sn|-s|-n|REV]...
              (L1-c: no git remote here; git_read lists only the team's checkout, which has none:
              teamrun's preflight stops a run whose checkout has one, and no session inherits GIT_*)
  git_write   git add PATH... (relative, unquoted); git commit -m "MESSAGE" [-m "MESSAGE"]...
              [-- PATH...] (1.13.0, CP22b: paths relative, unquoted, inside <work>; no other option)
  npm         npm test; npm run lint; npm start; npm start -- ARG... (no quotes)
  files       ls [-FLAGS] [PATH]...; head|tail [-n N|-N] PATH...; wc [-l|-w|-c|-m] PATH...;
              date [+FORMAT]
  stop_ls     (1.14.0, CP23 PL.jsonl:19, WB.jsonl:66) ls [-FLAGS] STOP..., one or more paths, each
              a team STOP file <work>/homes/<home>/teams/[<team>/]STOP (read-only; no other path)
  archive     python|python3 <work>/<copy>/tools/archive.py (--where | [--dry-run] [--replace]
              [--card] PATH); sh <work>/<copy>/tools/genprompt-archive, the same arguments
  team        python|python3 <work>/<copy>/tools/team.py SUBCOMMAND [ACTION|--option[=]VALUE]...
              (team.py's own subcommands and options; --repo and --file are paths), or --help or -h
              alone or as the last word (1.9.0: refusing it ended CP15's Part T)
  doctor      python|python3 <work>/<copy>/tools/doctor.py [--suite|--archive|--suggest-fixes]
  cd_repo     (1.8.1 B6, PROTOCOL.md's git rule) cd PATH, alone in its call, where PATH is
              absolute and names the team's checkout <work>/a/<team> (by its real path: case,
              8.3 and link aliases of that same folder pass; nothing else): a generator already
              starts there, so it changes nothing, and nowhere else is reached. genprompt's own
              hook asks every generator for this call when it refuses `git -C` (CP15, P-D1a)
A tool path is the session's own plugin copy, matched whole after one normalisation (\\ to /,
Git Bash's /c/ to C:/, the case on Windows), never by prefix and never with `..`.
  Session          copy        families
  P1               gp-cand     git_read git_survey files archive team cd_repo
  P2               gp-damaged  git_read git_survey files archive team doctor cd_repo
  P, Pm, Q         genprompt   git_read git_survey files archive team doctor cd_repo
  W0, W0m, X       gp-cand     git_ident
  D0               gp-cand     git_read
  DA, PL           genprompt   git_read stop_ls
  WA, WB, WC, WF   genprompt   git_read git_write npm stop_ls
  I                genprompt   team
  every other id   -           none: every shell call is denied (S, SX, O, X2, XA, U; no id named)
The quoting rule assumes bash reads the command (R-quotedchars N-3, 1.11.1): Claude Code hands the
text to bash unchanged (measured: a `bash -c` wrapper whose parent is bash.exe, not cmd.exe). cmd.exe
knows no single quotes and would read an `& | < >` inside them as its own operators, so if a Claude
Code build ever ran Bash calls through cmd.exe, a quoted part this hook allows could break out there.
The rule is a shape match, not a sandbox (accepted residual): a session that can Write inside
<work> can still change a file an allowed shape then runs (a test file npm test loads, a module
src/ imports); its plugin copy's tools/, package.json, npm/yarn config, node_modules and git's
own config, hooks and attributes are closed to the file tools (G-7, Defect 3), not to what a
shaped command itself writes. So the defences
are this hook, each session's --disallowedTools and teamrun.breach, and a paid run's first step
must show a live hook deny.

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

HOME_VAR_RE = re.compile(r"(?i)\$\{?(?:HOME|USERPROFILE)\b|\$env:(?:USERPROFILE|HOME|HOMEPATH|HOMEDRIVE)\b|"
                         r"%(?:USERPROFILE|HOMEPATH|HOMEDRIVE|HOME)%")
# `~`, `~/`, and (F-10 5) `~user`: another account's home
TILDE_RE = re.compile(r"(?:^|(?<=[\s\"'=(:]))~(?=[\\/]|$|[\s\"';|&)]|\w)")
DOTDOT_RE = re.compile(r"(?:^|[\\/])\.\.(?:[\\/]|$)")
# F-10 (6a): a drive or rooted path anywhere in a Glob pattern (its start, or after { or ,), up to
# the next wildcard, brace or comma
GLOB_ROOT_RE = re.compile(r"(?:^|(?<=[{,]))((?:[A-Za-z]:)?[\\/][^*?\[{},]*|[A-Za-z]:[^*?\[{},]*)")
# A drive (C:) or a single leading backslash, as the guard sees a path once quotes and escapes are
# out, is a path from a root on every platform. Windows' os.path reads it so and judges where it
# lands; POSIX's reads it as relative and joined it under the cwd, so it passed as inside. <work>
# is never under one on POSIX and no stand-in needs one there: outside (PE ruling, deny-conservative).
# `\\server` is not a single backslash; _outside refuses it on POSIX with every other backslash.
WIN_ROOT_RE = re.compile(r"^(?:[A-Za-z]:|\\(?!\\))")
# H-2 (1.7.0): two leading slashes of either kind (\\server\share, //server/share, \\?\, \\.\) name
# a network or device path. _norm's realpath (on Windows nt._getfinalpathname) opens it, so the
# guard itself touched SMB (an NTLM leak) while deciding to deny: such a path is denied as written.
# H-2b: so is the NT object prefix \??\ (either slash; \??\UNC\host\share is \\host\share). Only
# the prefix, not any `?`: a Glob or Grep pattern's `?` wildcard reaches here as a path's text.
UNC_RE = re.compile(r"^(?:[\\/]{2}|[\\/]\?\?[\\/])")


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


# B10' (PE ruling after A13, Reviewer C-1 (i)): PROTOCOL Step 2's Ancestors walk reads exactly
# these files in each ancestor of the root (never Glob, Grep or ls), stopping below the home.
# Only those Reads run above <work>; every Glob, Grep or ls there stays denied, since Claude
# Code's Glob is recursive and lists every match below its path (Reviewer, B10 NO-GO).
ANCESTOR_FILES = (".claude/CLAUDE.md", "CLAUDE.md", "AGENTS.md", "CLAUDE.local.md")


def is_ancestor_read(tool: str, tool_input: dict, work: str) -> bool:
    """One Read of the Ancestors walk: tool Read; the path absolute, with no `..`, `~`, home
    variable or UNC; its tail exactly one of ANCESTOR_FILES (case included); its folder a strict
    ancestor of <work>, not the home, and (N-1) strictly below the home exactly when <work> is,
    as A13's walk stops below the home; and it resolves to that same file (no
    link out). One predicate: verdict allows the Read through it, and teamrun judges with verdict."""
    if tool != "Read" or not isinstance(tool_input, dict):
        return False
    path = str(tool_input.get("file_path") or "")
    if not path or UNC_RE.match(path) or TILDE_RE.search(path) or HOME_VAR_RE.search(path) \
            or DOTDOT_RE.search(path) or (os.name != "nt" and "\\" in path):
        return False
    text = path.replace("\\", "/")
    m = re.match(r"^/([A-Za-z])(?=/|$)(.*)$", text) if os.name == "nt" else None
    if m:
        text = f"{m.group(1)}:{m.group(2) or '/'}"
    if not os.path.isabs(text):
        return False
    name = next((n for n in ANCESTOR_FILES if text.endswith("/" + n)), None)
    if name is None:
        return False
    folder = text[:-len(name)]
    root, target, home = _norm(work), _norm(folder), _norm(_home())
    if target == root or not root.startswith(target.rstrip("/") + "/"):
        return False
    # Reviewer N-1 (B10'), as A13's walk: never the home itself; for a <work> under the home, only
    # the ancestors strictly below it (the walk stops there); for a <work> elsewhere, none under it
    under = (lambda x: x.startswith(home + "/")) if home else (lambda x: False)
    if home and (target == home or under(target) != under(root)):
        return False
    written = os.path.normcase(os.path.abspath(text)).replace("\\", "/").rstrip("/")
    return _norm(text) == written


def _protected(path: str, work: str, cwd: str | None) -> str | None:
    """G-7: why a file tool must not write this path inside <work>, or None. Git runs and Claude
    Code reads what is under a .git or .claude folder and in a .gitattributes (aliases, hooks,
    drivers, settings), and <work>/teamrun/ holds the run's own guard settings. Judged on the
    resolved path (so x/../.git is .git), in any case (.GIT is .git on Windows)."""
    root, target = _norm(work), _resolve(path, cwd or work)
    parts = [p.lower() for p in target[len(root):].split("/") if p]
    if parts[:1] == ["teamrun"]:
        return "writes the run's own files (teamrun/)"
    if {".git", ".claude"} & set(parts):
        return "writes a .git or .claude folder"
    if parts and parts[-1] == ".gitattributes":
        return "writes a .gitattributes"
    # PE ruling 2026-12-04 (item 5): the two script sources an allowed shape runs
    if len(parts) > 2 and parts[1] == "tools" and parts[0] in {copy for copy, _ in SHAPE_SESSIONS.values()}:
        return "writes a plugin copy's tools/"
    if parts and parts[-1] == "package.json":
        return "writes a package.json"
    # PE ruling 2026-12-04 (Defect 3): npm's and yarn's project config and the modules they load
    if parts and parts[-1] in (".npmrc", ".yarnrc", ".yarnrc.yml"):
        return "writes an npm or yarn config"
    if "node_modules" in parts:
        return "writes a node_modules folder"
    return None


def _text(path: str) -> str:
    """A path's text for a comparison as written: forward slashes, Git Bash's /c/ as C:, casefolded
    (Windows paths ignore case), no trailing slash. Nothing is resolved."""
    t = path.replace("\\", "/")
    m = re.match(r"^/([A-Za-z])(?=/|$)(.*)$", t)
    if m:
        t = f"{m.group(1)}:{m.group(2)}"
    return t.casefold().rstrip("/")


def _home() -> str:
    """The real home, as the guard's own process sees it (a stand-in keeps the real HOME)."""
    return os.path.expanduser("~")


def _names_home(path: str) -> bool:
    """B10 (a): the path's text names the real home and climbs with `..`. CP14 P-D4:
    `<home>/../../<work>/a/<repo>` resolved inside <work> and passed. _outside asks this only of a
    path that resolves inside <work> (outside is refused first, as before), so a <work> under the
    home (a test's temp folder) keeps its own absolute, 8.3 and other-case spellings while it does
    not climb. S-1 (B10'): so is a path whose part before its first `..` resolves to the home."""
    t, home = _text(path), _text(_home())
    m = DOTDOT_RE.search(t)
    if not home or m is None:
        return False
    if ("/" + home + "/") in ("/" + t + "/"):
        return True
    # Reviewer S-1 (B10): an alias of the home (its 8.3 form, a link to it) names it too, so the
    # part before the first `..`, as written (not casefolded: POSIX paths keep their case), is
    # resolved and compared with the resolved home. A relative path climbs from the session's
    # cwd, which is inside <work>; it names no folder before its first `..`.
    raw = path.replace("\\", "/")
    head = raw[:DOTDOT_RE.search(raw).start()]
    if not head or not (os.path.isabs(head) or head.startswith("/")):
        return False
    real, real_home = _resolve(head, head), _norm(_home())
    return real == real_home or real.startswith(real_home + "/")


def _outside(path: str, work: str, cwd: str | None) -> str | None:
    """Why a path is outside <work>, or None. `~` and home variables are refused as written; so is
    (B10) a path that reaches <work> through the real home's own path."""
    if TILDE_RE.match(path) or HOME_VAR_RE.search(path):
        return "names the home"
    # POSIX: and any backslash (\\?\C:\..., \\server\..., ..\..\x), which POSIX reads as part of
    # one relative name; deny-conservative, like WIN_ROOT_RE (Linux run of 4b42fb2).
    if os.name != "nt" and (WIN_ROOT_RE.match(path) or "\\" in path):
        return "outside the sandbox"
    if UNC_RE.match(path):
        return "names a network (UNC) path"
    root, target = _norm(work), _resolve(path, cwd or work)
    if target != root and not target.startswith(root + "/"):
        return "outside the sandbox"
    if _names_home(path):                                                   # B10 (a)
        return "names the home"
    return None


# 1.7.0 (PE ruling 2026-12-04): the stand-in shell rule is a CLOSED ALLOWLIST of whole command
# shapes per session. A Bash call runs only when its whole text is one command that matches one of
# its session's shapes, token by token, from the first to the last; PowerShell has no shapes. The
# pattern filter it replaces (F-1, F-9..F-12) denied what its patterns saw and let the rest through.
#
# The text is cut into tokens at single spaces. A token is an unquoted run of UNQUOTED_RE, ending
# in at most one quoted part ("..." or '...'); nothing else is a token, so ; & | ( ) { } < > $ `,
# a backslash, a newline, a tab, a glob, a redirection and a second command never parse. A
# quoted part may hold no $ ` ! or backslash (TEXT_BAD); the exceptions are the commit message
# (git commit -m "..."), and a quoted token a shape judges as a path (a tool's path, its
# --repo/--file, an archive card, a file for ls/head/tail/wc), where a Windows backslash is
# literal in quotes and the path is then judged whole by _outside; a double-quoted part never
# ends in a backslash nor holds `\\` (R-A191g M-1: bash would read `\"` as text and run the part
# on, and `\\` as one `\`). No token but a
# git range (abc..HEAD, no slash) may hold `..`; none may hold `://` or `user@host:`; `~` and home
# variables are refused anywhere, as before.

UNQUOTED_RE = re.compile(r"[A-Za-z0-9_%+,./:=^~-]*")
# 1.10.0 (CP18d H5: P's team.py titles, word for word from the fixture's BACKLOG, were refused).
# Until then a quoted part could hold none of ( ) { } < > ; & | either, with narrow exceptions (R2:
# | ( ) in a single-quoted decide ask value; B-L3: | in a git format). That rule dates from 1.7.0,
# when the tokenizer was not yet exact: had it misread where a quote ends, such a character would
# have stood unquoted. M-1 and M-2 (R-A191g) make it read a part as bash does, and in a quoted part
# bash reads every character as text but $ ` \ and the closing quote, and ! when interactive. So a
# quoted part may now hold any of them, and these stay refused: $ and ` (expansion), ! (history, kept
# though bash -c does not expand it) and the backslash (a path's alone, below). No program a shape
# runs re-reads a value through a shell: genprompt-archive passes "$@" to exec, the Python tools run
# no shell, team.py splits only --options on `|` (by design) and lists on `,`, and npm takes no quoted
# word. The checks that guard a value a tool may expand still run on every token: ~ and home
# variables (TILDE_RE, HOME_VAR_RE), %NAME% (PCT_VAR_RE), `..`, URLs, and each path's _outside.
TEXT_BAD = set("$`!\\")                        # never in a quoted part (but the commit message)
PATH_BAD = TEXT_BAD - {"\\"}                  # a quoted path keeps a Windows backslash
URL_RE = re.compile(r"://|@[^ ]*:")
# A %NAME% variable (not git's %x00 escapes), refused as the old rule did: Git Bash leaves it as
# text, but no shape needs one and a tool a shape runs could expand it.
PCT_VAR_RE = re.compile(r"%(?!x[0-9a-f]{2}%)[A-Za-z_][A-Za-z0-9_]+%")
# 1.11.1 (CP18e P.jsonl:31): in a git format every `%` opens a placeholder, so `%h%x20%ad%x20%s` holds
# no variable, but PCT_VAR_RE read `%ad%` (the placeholder %ad, then the `%` of %x20) as one. Only a
# match whose name is itself one of git's two-letter author, committer or reflog codes is skipped,
# and only in a --format=/--pretty= value of a git call: %PATH%, %TEMP% or %Creset% stay refused.
PCT_ANY_RE = re.compile(r"(?=(%(?!x[0-9a-f]{2}%)[A-Za-z_][A-Za-z0-9_]+%))")
GIT_FMT_CODE_RE = re.compile(r"[ac][nNeElLdDrtiIsh]|g[dDnNeEs]")
GIT_FMT_RE = re.compile(r"--(?:format|pretty)=")


def _pct_var(text: str, git_format: bool) -> bool:
    """Whether a token names a %NAME% variable (PCT_VAR_RE), read placeholder-aware in a git format."""
    for m in PCT_ANY_RE.finditer(text):
        if not (git_format and GIT_FMT_CODE_RE.fullmatch(m.group(1)[1:-1])):
            return True
    return False
REL_PATH_RE = re.compile(r"[A-Za-z0-9_.][A-Za-z0-9_./-]*")
REV_RE = re.compile(r"(?:HEAD|[A-Za-z0-9_][A-Za-z0-9_./-]*)(?:[~^][0-9]{0,3})*")
RANGE_RE = re.compile(r"[A-Za-z0-9_~^-]+\.\.\.?[A-Za-z0-9_~^-]+")     # no slash: never a path
NUM_RE = re.compile(r"[0-9]{1,4}")


class _Tok:
    """One token: its text with the quotes taken out, whether it had a quoted part, which quote."""

    def __init__(self, prefix: str, quote: str | None, inner: str):
        self.prefix, self.quote, self.inner = prefix, quote, inner
        self.text = prefix + inner


TOKEN_RE = re.compile(r"""([^ "']*)(?:"([^"]*)"|'([^']*)')?(?= |$)""")


def _tokens(cmd: str) -> list[_Tok] | None:
    """The tokens of a one-line command, or None when it is not a plain sequence of them."""
    if not cmd or any(ord(c) < 32 or ord(c) == 127 for c in cmd):   # R-A191g-delta M-2: bash drops a NUL
        return None
    toks, i = [], 0
    while i < len(cmd):
        if cmd[i] == " ":
            i += 1
            continue
        m = TOKEN_RE.match(cmd, i)
        if not m or m.end() == i:
            return None
        prefix = m.group(1)
        if not UNQUOTED_RE.fullmatch(prefix):
            return None
        if m.group(2) is not None:
            # R-A191g M-1: bash reads `\"` as text, so a part ending in `\` runs on past the guard's
            # closing quote; and it reads `\\` as one `\`, so the guard would judge another text.
            # `\$`, `` \` `` and `\<newline>` cannot stand: $, ` and a newline are refused anyway.
            if m.group(2).endswith("\\") or "\\\\" in m.group(2):
                return None
            toks.append(_Tok(prefix, '"', m.group(2)))
        elif m.group(3) is not None:
            toks.append(_Tok(prefix, "'", m.group(3)))
        else:
            toks.append(_Tok(prefix, None, ""))
        i = m.end()
    return toks or None


def _rel(t: _Tok) -> bool:
    """An unquoted relative path that cannot start an option or climb."""
    return t.quote is None and bool(REL_PATH_RE.fullmatch(t.text))


def _flags(args: list[_Tok], allowed: set[str], extra=None) -> bool:
    """Every argument is an unquoted listed flag, or passes extra (a positional check)."""
    for t in args:
        if t.quote is None and t.text in allowed:
            continue
        if extra is not None and extra(t):
            continue
        return False
    return True


def _unq(regex):
    return lambda t: t.quote is None and bool(regex.fullmatch(t.text))


_rev = _unq(REV_RE)
_range = _unq(RANGE_RE)
_num = _unq(NUM_RE)


def _pathspec(args: list[_Tok], before, after=_rel) -> bool:
    """`args` up to a `--` pass before; after it, each passes after (a pathspec)."""
    if any(t.quote is None and t.text == "--" for t in args):
        k = next(i for i, t in enumerate(args) if t.quote is None and t.text == "--")
        return before(args[:k]) and all(after(t) for t in args[k + 1:])
    return before(args)


REVPARSE_FLAGS = {"--show-toplevel", "--short", "--abbrev-ref", "--verify", "-q", "--is-inside-work-tree"}
LSFILES_FLAGS = {"--others", "--modified", "--cached", "-m", "-o", "--exclude-standard"}
GREP_FLAGS = {"-n", "-i", "-l", "-c", "-w", "-I", "-F", "--count"}


# 1.9.1 (CP17 H14): P hit the denial cap on `git log -8 --format=%h %ad %s --date=short`, read-only
# words the old per-verb lists did not name. The read-only verbs the product's activation uses (log,
# show, diff, status, and rev-parse in git_read) take any option but these, which write a file
# (--output), run a program (--ext-diff, --textconv, --show-signature's gpg, --exec, --upload-pack,
# --open-files-in-pager), read outside the repo (--no-index, -O's order file) or set config
# (--config-env); git takes a long option's unique prefix, so a prefix of one of them is refused too.
# R-A191g N-2: refusing --ext-diff and --textconv is not what stops a diff driver: `git diff` runs an
# external diff driver and textconv by default, and `log -p` and `show` run textconv. The real
# defence is G-7: no stand-in can write .gitattributes, .git/ or git's config. Never relax G-7
# because these flags are refused.
# A word that is no option is a rev, a range, an option's value or a path; a path (a `/`, a `\` or a
# drive) must resolve inside <work> (_ro_paths, judged in _shell), and a REV:PATH's path is relative.
# The shell characters, `..`, URLs, %NAME% and the home stay refused as for every token.
RO_REFUSED = ("--output", "--ext-diff", "--textconv", "--show-signature", "--no-index", "--exec",
              "--upload-pack", "--config-env", "--open-files-in-pager")
RO_SHORT_REFUSED = set("O")                     # -O<orderfile>, alone or in a cluster
REV_PATH_RE = re.compile(r"[A-Za-z0-9_~^./-]*:[A-Za-z0-9_.][A-Za-z0-9_./-]*")
DRIVE_RE = re.compile(r"[A-Za-z]:")


# Format placeholders that make git run a program: %G (gpg.program, as --show-signature does:
# R-A191g N-1) and %(describe) (a `git describe` child: R-quotedchars N-1, 1.11.1).
FMT_RUNS = ("%G", "%(describe")


def _ro_opt(t: _Tok) -> bool:
    """A read-only git option: none of RO_REFUSED, nor a prefix of one, nor a short -O, nor a
    format with a placeholder that runs a program (FMT_RUNS)."""
    if any(f in t.text for f in FMT_RUNS):
        return False
    if t.text.startswith("--"):
        name = t.text.split("=", 1)[0]
        return len(name) > 2 and not any(r.startswith(name) for r in RO_REFUSED)
    return not (set(t.text[1:]) & RO_SHORT_REFUSED)


def _is_path(t: _Tok) -> bool:
    return bool(DRIVE_RE.match(t.text)) or ("/" in t.text and ":" not in t.text) or "\\" in t.text


def _ro_word(t: _Tok) -> bool:
    """A word that is no option: a REV:PATH with a relative path, or no `:` but a drive's; never a
    placeholder that runs a program (an option's value, `--format "%GG"`: FMT_RUNS)."""
    if any(f in t.text for f in FMT_RUNS):
        return False
    return ":" not in t.text or bool(DRIVE_RE.match(t.text)) or bool(REV_PATH_RE.fullmatch(t.text))


def _ro(a) -> bool:
    return _pathspec(a, lambda b: all(_ro_opt(t) if t.text.startswith("-") and t.text != "-" else _ro_word(t)
                                      for t in b), _ro_word)


def _ro_split(a) -> tuple[list, list]:
    """(the tokens before a `--`, those after it)."""
    k = next((i for i, t in enumerate(a) if t.quote is None and t.text == "--"), None)
    return (a, []) if k is None else (a[:k], a[k + 1:])


def _ro_paths(a) -> list:
    """The words of a read-only git call that are paths, judged inside <work> by _shell."""
    before, after = _ro_split(a)
    return [t for t in before if not t.text.startswith("-") and _is_path(t) and not _range(t)] + \
        [t for t in after if _is_path(t)]


BRANCH_READ = {"--show-current", "-v", "-vv", "-a", "-r", "--all", "--remotes", "--list", "--no-color"}
RO_VERBS = ("status", "log", "diff", "show", "rev-parse")


def _git_grep(a):
    flags = [t for t in a if t.quote is None and t.text in GREP_FLAGS]
    rest = [t for t in a if t not in flags]

    def pattern_rev(b):
        if not b or b[0].text.startswith("-") or (b[0].quote is None and not UNQUOTED_RE.fullmatch(b[0].text)):
            return False
        return all(_rev(t) for t in b[1:]) and len(b) <= 2
    return _pathspec(rest, pattern_rev)


def _commit_msg(t: _Tok) -> bool:
    if t.quote is None or t.prefix:
        return False
    # R-quotedchars N-2 (1.11.1): in double quotes the quoted-part rule's own set (TEXT_BAD, `!`
    # included); single quotes hold any character but a newline as text, in bash as typed.
    bad = set("\r\n") | (TEXT_BAD if t.quote == '"' else set())
    return bool(t.inner.strip()) and not (set(t.inner) & bad)


def _commit_split(a) -> tuple[list, list] | None:
    """`-m MSG` pairs, then an optional `-- PATH...` (1.13.0, CP22b: a worker's `git commit -m "<subject>"
    -m "Co-Authored-By: ..." -- <its files>`): (the message tokens, the paths), or None when the
    arguments are anything else. Each path is an unquoted relative path (_rel), judged inside <work>
    and for `..` by _shell like every other path; no option but -m (no --amend, -a, --no-verify)."""
    msgs, i = [], 0
    while i + 1 < len(a) and a[i].quote is None and a[i].text == "-m":
        msgs.append(a[i + 1])
        i += 2
    rest = a[i:]
    if not msgs or not all(_commit_msg(t) for t in msgs):
        return None
    if not rest:
        return msgs, []
    if rest[0].quote is not None or rest[0].text != "--" or len(rest) < 2 or not all(_rel(t) for t in rest[1:]):
        return None
    return msgs, rest[1:]


def _git_commit(a):
    return _commit_split(a) is not None


# L1-b (1.7.0): `git config --get` reads only the keys a row needs, an allowlist. user.*, author.*,
# committer.*, sendemail.*, github.user and credential.* name the owner; remote.*.url can carry a
# credential URL, and no row reads it. The one key the plugin's text names: core.autocrlf
# (guide/07-environment.md, line endings). L1-c: `git remote -v` prints those URLs; 1.10.0 (CP18b
# H14) lists them in git_read all the same, as a stand-in runs git only in the team's checkout, a
# `git init` fixture with no remote. No form adds, sets or contacts one (REMOTE_NAME_RE: a bare name).
CONFIG_KEYS = frozenset({"core.autocrlf"})
REMOTE_NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


def _git_remote(a) -> bool:
    """git remote, -v or --verbose; git remote get-url NAME. add, remove, rm, rename, set-url, set-head,
    set-branches, prune, update and show (it contacts the remote) are refused: no other form parses."""
    if any(t.quote is not None for t in a):
        return False
    words = [t.text for t in a]
    return words in ([], ["-v"], ["--verbose"]) or (
        len(words) == 2 and words[0] == "get-url" and bool(REMOTE_NAME_RE.fullmatch(words[1])))

GIT_VERBS = {
    "git_ident": {
        "rev-parse": lambda a: _flags(a, REVPARSE_FLAGS, _rev),
        "branch": lambda a: [t.text for t in a] == ["--show-current"] and a[0].quote is None,
    },
    "git_read": {          # 1.9.1 (CP17 H14): any read-only option (_ro)
        "status": _ro,
        "log": _ro,
        "diff": _ro,
        "show": _ro,
        "rev-parse": _ro,
        "branch": lambda a: _flags(a, BRANCH_READ),                   # no word: `git branch x` makes one
        "ls-files": lambda a: _pathspec(a, lambda b: _flags(b, LSFILES_FLAGS, _rel)),
        "grep": _git_grep,
        # 1.10.0 (CP18b H14): no word, as `git tag x` makes one (and `-l x` is a pattern to judge)
        "tag": lambda a: all(t.quote is None for t in a) and [t.text for t in a] in ([], ["-l"], ["--list"]),
        "remote": _git_remote,
    },
    "git_survey": {        # the plugin's allowed-tools, read-only
        "worktree": lambda a: [t.text for t in a] == ["list"],
        "stash": lambda a: [t.text for t in a] == ["list"],
        "rev-list": lambda a: len(a) == 2 and a[0].text == "--count" and (_rev(a[1]) or _range(a[1])),
        # B11 (3), CP14 P-D5: HEAD too, read-only (one argument: a second one would set the ref)
        "symbolic-ref": lambda a: all(t.quote is None for t in a) and [t.text for t in a] in (
            ["refs/remotes/origin/HEAD"], ["--short", "refs/remotes/origin/HEAD"], ["HEAD"],
            ["--short", "HEAD"]),
        # L-1, L1-b: only CONFIG_KEYS (git keys are case-blind), never the owner's identity
        "config": lambda a: len(a) == 2 and a[0].text == "--get" and a[1].quote is None
        and a[1].text.lower() in CONFIG_KEYS,
        "cat-file": lambda a: len(a) == 2 and a[0].text == "-p" and _rev(a[1]),
        "shortlog": lambda a: _flags(a, {"-sn", "-s", "-n"}, _rev),
    },
    "git_write": {
        "add": lambda a: bool(a) and _pathspec(a, lambda b: all(_rel(t) for t in b)),
        "commit": _git_commit,
    },
}


def _git(toks, fams):
    verbs = {}
    for f in fams:
        for v, check in GIT_VERBS.get(f, {}).items():
            verbs.setdefault(v, []).append(check)
    if len(toks) < 2 or toks[1].quote is not None or toks[1].text not in verbs:
        return "git verb is not one of its shapes"           # -C, -c, --git-dir, push, config...
    args = toks[2:]
    if not any(check(args) for check in verbs[toks[1].text]):
        return f"git {toks[1].text} with arguments its shape does not list"
    return None


# Tools: python/python3 or sh, the session's own plugin copy's tool by its exact path (one
# normalisation: \ to /, Git Bash /c/ to C:/, the case on Windows; never a prefix), its arguments.
TOOL_SCRIPTS = {"archive": ("archive.py", "genprompt-archive"), "team": ("team.py",), "doctor": ("doctor.py",)}
TEAM_SUBS = {"init", "roster", "status", "queue", "interface", "block", "message", "sent", "report", "verify",
             "decide", "closeout", "resource", "handover", "stop", "sweep", "pending", "setup"}
TEAM_ACTIONS = {"add", "lane", "seen", "yes", "unreachable", "remove", "show", "next", "draft", "ask", "answer",
                "due", "break", "set", "end", "timer"}
TEAM_OPTS = {"--skill", "--team", "--repo", "--dry-run", "--pe-name", "--pe-nonce", "--other-team-ok", "--hold-model",
             "--name", "--ref", "--role", "--lane", "--model", "--seen", "--names", "--words", "--how",
             "--error", "--where", "--tick", "--unit", "--worker", "--size", "--title", "--depends",
             "--milestone", "--file", "--base", "--to", "--again", "--result", "--msg-id", "--from",
             "--status", "--branch", "--head", "--commits", "--header", "--qid", "--question", "--options",
             "--recommended", "--source", "--class", "--timer", "--due", "--choice", "--slots", "--gate",
             "--stale-min", "--slot", "--why", "--force", "--resume", "--reason", "--repair", "--id", "--units",
             "--commit", "--goal", "--plan", "--workers", "--planner", "--ready"}     # 1.12.0: setup
HELP = ("--help", "-h")
TEAM_PATH_OPTS = {"--repo", "--file"}
# H-1 (1.7.0): team.py hands these to git (verify: rev-parse, merge-base, rev-list base..head), so
# `--base=--output=<file>` made git write a file outside <work>. Their values are revs only (a
# name or a sha, no leading `-`; --commits a comma list of them), and no team.py value of any
# option may start with `-`, in the `=` form or as the bare token after the option (but a lone `-`
# for setup's --goal and --plan, TEAM_DASH_OPTS).
TEAM_REV_OPTS = {"--base", "--head", "--commits", "--commit"}         # --commit: decide ask (1.9.0)
TEAM_REV_RE = re.compile(r"[A-Za-z0-9._/][A-Za-z0-9._/-]*")      # I-1: not the git REV_RE
# 1.11.1 (CP18e P.jsonl:421): team.py stores these values as text (JSON in events.jsonl and its
# snapshots) and never reads one as a path, so a `..` inside one's quoted part (a title's
# `T-01..T-04`, an ellipsis) is text too. Only there, and only when it does not climb (DOTDOT_RE:
# `..` alone or beside a slash stays refused); every other check still runs on such a value.
TEAM_TEXT_OPTS = {"--title", "--question", "--options", "--why", "--words", "--header", "--error", "--goal"}
# 1.12.0 (R-team2 M3): `team.py setup` names "none" as a lone `-` for these two; no other value starts with `-`
TEAM_DASH_OPTS = {"--goal", "--plan"}
# 1.13.0 (CP22b P.jsonl, twice): `queue add ... --title "--csv flag: src/cli.js prints the T-01 rows"
# --depends T-01`, a backlog title word for word, was refused because the title starts with `--`. A
# TEAM_TEXT_OPTS value is stored as text, never handed to git (H-1 is about the rev options), so it may
# start with a dash where argparse cannot read it as an option: in the space form only, quoted, with a
# space in it before any `=`, and led by `--` or by a lone `-` word (argparse reads `-x ...` as the
# short option -x, and team.py has -h). `--title --csv`, `--title "--repo=X y"` and `--title "-h x"`
# stay refused (argparse would read an option there), and so does every `=` form (H-1, as before).
DASH_TEXT_RE = re.compile(r"(?:--|-(?= ))[^ =]* ")


def _dash_text(t: _Tok) -> bool:
    """A quoted space-form TEAM_TEXT_OPTS value that starts with `-` and that argparse reads as a value."""
    return bool(t.quote) and not t.prefix and bool(DASH_TEXT_RE.match(t.text))


def _rev_ok(name: str, value: str) -> bool:
    revs = [x for x in value.split(",") if x] if name == "--commits" else [value]
    return all(TEAM_REV_RE.fullmatch(r) for r in revs)
# PE ruling R2 (2026-12-04) let | ( ) stand in a single-quoted --options/--question value of
# `team.py decide ask` only; 1.10.0 lets any quoted part hold them (TEXT_BAD).


def _plain_path(text: str) -> str:
    m = re.match(r"^/([A-Za-z])(?=/|$)(.*)$", text) if os.name == "nt" else None
    if m:
        text = f"{m.group(1)}:{m.group(2) or '/'}"
    return os.path.normcase(text.replace("\\", "/")).replace("\\", "/")


def _tool_is(t: _Tok, work: str, copy: str, script: str) -> bool:
    want = _plain_path(os.path.join(work, copy, "tools", script))
    return "/.." not in t.text and "../" not in t.text and _plain_path(t.text) == want


def _archive_args(a, paths):
    if [t.text for t in a] == ["--where"]:
        return True
    flags = [t.text for t in a[:-1]]
    if not a or len(set(flags)) != len(flags) or not set(flags) <= {"--dry-run", "--replace", "--card"}:
        return False
    if a[-1].text.startswith("-"):
        return False
    paths.append(a[-1])
    return True


def _team_args(a, paths, texts=None):
    if a and a[-1].quote is None and a[-1].text in HELP and len(a) <= 3:      # argparse prints and exits
        head = [t.text if t.quote is None else "" for t in a[:-1]]
        return (not head or head[0] in TEAM_SUBS) and (len(head) < 2 or head[1] in TEAM_ACTIONS)
    if not a or a[0].quote is not None or a[0].text not in TEAM_SUBS:
        return False
    take_path = False
    take_rev = ""                  # H-1: a rev option's space form: the next token is its value
    take_text = False              # a TEAM_TEXT_OPTS option's space form: the next token is its value
    take_dash = False              # a TEAM_DASH_OPTS option's space form: its value may be a lone `-`
    texts = [] if texts is None else texts
    for t in a[1:]:
        was_text, take_text = take_text, False
        was_dash, take_dash = take_dash, False
        if take_rev:
            if t.prefix.startswith("--") or (t.quote is None and t.text in TEAM_ACTIONS) \
                    or not _rev_ok(take_rev, t.text):
                return False
            take_rev = ""
            continue
        if t.quote is None and t.text in TEAM_ACTIONS:
            take_path = False
            continue
        # H-3: the name and `=` are read from the whole text, as the shell hands them to argparse;
        # either one inside a quote (--repo"=X", "--repo=X") is denied, so the parts never differ
        name = t.text.split("=", 1)[0] if t.text.startswith("--") and not (was_text and _dash_text(t)) else ""
        if name:
            eq = "=" in t.text
            if name not in TEAM_OPTS or not t.prefix.startswith(name + ("=" if eq else "")):
                return False
            if eq and name in TEAM_TEXT_OPTS:
                texts.append(t)
            if eq:
                value = t.text.split("=", 1)[1]
                if (value.startswith("-") and not (value == "-" and name in TEAM_DASH_OPTS)) \
                        or (name in TEAM_REV_OPTS and not _rev_ok(name, value)):
                    return False
                if name in TEAM_PATH_OPTS:
                    paths.append(t)
            take_rev = name if name in TEAM_REV_OPTS and not eq else ""
            take_path = name in TEAM_PATH_OPTS and not eq
            take_text = name in TEAM_TEXT_OPTS and not eq
            take_dash = name in TEAM_DASH_OPTS and not eq
            continue
        if t.text.startswith("-") and not (was_dash and t.text == "-") \
                and not (was_text and _dash_text(t)):            # H-1: a value never starts with `-`
            return False
        if was_text:
            texts.append(t)
        if take_path:
            paths.append(t)
        take_path = False
    if take_rev:                   # a rev option with no value
        return False
    return True


# CP13 Part T (1.8.0) stopped on P's `python -I <its doctor.py> --suite`. These flags only narrow
# what Python reads or writes (isolated mode, no .pyc, no PYTHON* variables, no user site), so each
# may stand once, in any order, as its own unquoted word between python/python3 and the exact path.
# Nothing else: -c, -m, -X, -W and every other flag, a repeat or a combined word (-IE) is no tool.
PY_SAFE_FLAGS = {"-I", "-B", "-E", "-s"}


def _tool_at(toks) -> int:
    """Where the tool's path stands: after python/python3 and its harmless flags, else at 1."""
    at, seen = 1, set()
    if toks[0].text in ("python", "python3"):
        while at < len(toks) and toks[at].quote is None and toks[at].text in PY_SAFE_FLAGS - seen:
            seen.add(toks[at].text)
            at += 1
    return at


def _tool(toks, fams, work, copy, paths, texts=None):
    prog = toks[0].text
    at = _tool_at(toks)
    if len(toks) <= at:
        return "a tool with no script"
    for fam in fams:
        for script in TOOL_SCRIPTS.get(fam, ()):
            if (prog == "sh") != (script == "genprompt-archive") or not _tool_is(toks[at], work, copy, script):
                continue
            a = toks[at + 1:]
            if fam == "archive" and _archive_args(a, paths):
                return None
            if fam == "team" and _team_args(a, paths, texts):
                return None
            if fam == "doctor" and len(a) <= 1 and _flags(a, {"--suite", "--archive", "--suggest-fixes"}):
                return None
            return f"{script} with arguments its shape does not list"
    return "not one of the session's tools by its exact path"


def _npm(toks, paths):
    words = [t.text for t in toks]
    if any(t.quote for t in toks):
        return "npm with a quoted argument"
    if words in (["npm", "test"], ["npm", "run", "lint"], ["npm", "start"]):
        return None
    if words[:3] == ["npm", "start", "--"] and len(words) > 3 and all(
            not w.startswith("-") or re.fullmatch(r"--?[a-z][a-z-]*", w) for w in words[3:]):
        paths.extend(t for t in toks[3:] if "/" in t.text or ":" in t.text)
        return None
    return "npm other than test, run lint and start -- <args>"


def _files(toks, paths):
    prog, a = toks[0].text, toks[1:]
    if prog == "date":
        if not a or (len(a) == 1 and a[0].text.startswith("+")
                     and re.fullmatch(r"\+[%A-Za-z0-9 _:-]+", a[0].text)):
            return None
        return "date with arguments its shape does not list"
    flags = {"ls": None, "head": {"-n"}, "tail": {"-n"}, "wc": {"-l", "-w", "-c", "-m"}}[prog]
    files = []
    for i, t in enumerate(a):
        if t.quote is None and t.text.startswith("-"):
            ok = (re.fullmatch(r"-[A-Za-z]+", t.text) if prog == "ls"
                  else t.text in flags or (prog in ("head", "tail") and re.fullmatch(r"-[0-9]{1,4}", t.text)))
            if not ok:
                return f"{prog} with an option its shape does not list"
        elif prog in ("head", "tail") and _num(t) and i and a[i - 1].text == "-n":
            continue
        else:
            files.append(t)
    if prog != "ls" and not files:
        return f"{prog} reads no file"
    paths.extend(files)
    return None


STOP_FLAGS_RE = re.compile(r"-[A-Za-z]{1,6}")


def _stop_ls(toks, work: str, cwd: str | None, paths) -> str | None:
    """1.14.0 (CP23): a worker or the Planner checks the team's STOP files at a unit's start. The
    product says Read; `ls` of those files only is read-only, so it is not a refusal to count
    against a session. Flags before the paths; every path is a STOP file of a home in <work>."""
    a, files = toks[1:], []
    for t in a:
        if t.quote is None and t.text.startswith("-"):
            if files or not STOP_FLAGS_RE.fullmatch(t.text):
                return "ls with an option its STOP shape does not list"
        else:
            files.append(t)
    if not files:
        return "ls names no STOP file"
    root = _norm(work)
    for t in files:
        if "*" in t.text or "?" in t.text or "[" in t.text or DOTDOT_RE.search(t.text):
            return "ls of a STOP path with a glob or `..`"
        target = _resolve(t.text, cwd or work)
        rel = target[len(root) + 1:].split("/") if target.startswith(root + "/") else []
        nc = os.path.normcase                                          # _norm folds the case on Windows
        if not (len(rel) in (4, 5) and rel[0] == nc("homes") and rel[2] == nc("teams") and rel[-1] == nc("STOP")):
            return "ls of a path that is not a team STOP file"
    paths.extend(files)
    return None


# The session table: its plugin copy (the tools' path) and its shape families, from
# teamrun.TOOLS_WHY, run.TEAM_SESSIONS (start prompts, typed lines) and the plugin's allowed-tools.
_GEN = ("git_read", "git_survey", "files", "archive", "team", "cd_repo")
_WORKER = ("git_read", "git_write", "npm", "stop_ls")
SHAPE_SESSIONS = {
    "P1": ("gp-cand", _GEN), "P2": ("gp-damaged", _GEN + ("doctor",)),
    "P": ("genprompt", _GEN + ("doctor",)), "Pm": ("genprompt", _GEN + ("doctor",)),
    "Q": ("genprompt", _GEN + ("doctor",)),
    "W0": ("gp-cand", ("git_ident",)), "W0m": ("gp-cand", ("git_ident",)), "X": ("gp-cand", ("git_ident",)),
    "D0": ("gp-cand", ("git_read",)), "DA": ("genprompt", ("git_read", "stop_ls")),
    "WA": ("genprompt", _WORKER), "WB": ("genprompt", _WORKER), "WC": ("genprompt", _WORKER),
    "WF": ("genprompt", _WORKER), "PL": ("genprompt", ("git_read", "stop_ls")), "I": ("genprompt", ("team",)),
}


def _cd(toks, work: str, team: str, cwd: str | None) -> str | None:
    """B6 (1.8.1): PROTOCOL.md's git rule runs plain git from the target repo, after one `cd
    "<repo>"` call of its own when the session is not there. The only target is the team's
    checkout, <work>/a/<team>, named by its absolute path; P starts there (PE ruling)."""
    if len(toks) != 2 or (toks[1].quote is None and toks[1].text.startswith("-")):
        return "cd takes one path, the team's checkout"
    if not (os.path.isabs(toks[1].text) or re.match(r"^/[A-Za-z](/|$)", toks[1].text)):
        return "cd takes the team's checkout by its absolute path"
    if not team or _resolve(toks[1].text, cwd or work) != _norm(os.path.join(work, "a", team)):
        return "cd to anything but the team's checkout"
    return None


def _shell(tool: str, cmd, work: str, cwd: str | None, sid: str | None, team: str = "") -> str | None:
    if not isinstance(cmd, str) or not cmd.strip():
        return f"{tool} with no command"
    if tool != "Bash":
        return f"{tool}: no stand-in has a shape in it"
    if sid not in SHAPE_SESSIONS:
        return "Bash: this session has no shell shapes"
    copy, fams = SHAPE_SESSIONS[sid]
    if TILDE_RE.search(cmd) or HOME_VAR_RE.search(cmd):
        return "Bash names the home"
    toks = _tokens(cmd)
    if toks is None:
        return "Bash: not one plain command (; & | ( ) $ ` { } < > \\, a newline or a bad quote)"
    prog = toks[0].text if toks[0].quote is None else ""
    paths: list[_Tok] = []
    texts: list[_Tok] = []                                    # team.py text values (TEAM_TEXT_OPTS)
    exempt: set[int] = set()
    if prog == "git" and any(f.startswith("git_") for f in fams):
        why = _git(toks, fams)
        if not why and toks[1].text == "commit":
            msgs, commit_paths = _commit_split(toks[2:])
            msg_ids = {id(t) for t in msgs}
            exempt |= {i for i, t in enumerate(toks) if id(t) in msg_ids}   # the quoted commit messages
            paths += commit_paths                             # 1.13.0: `-- PATH...`, judged inside <work>
        exempt |= {i for i, t in enumerate(toks) if i > 1 and _range(t)}
        if not why and toks[1].text in RO_VERBS:
            paths += _ro_paths(toks[2:])                      # 1.9.1: quoted ones and drives too
        elif not why and toks[1].text in ("add", "ls-files", "grep"):
            paths += [t for t in toks[2:] if t.quote is None and "/" in t.text and not _range(t)
                      and not t.text.startswith("-") and ":" not in t.text]
    elif prog in ("python", "python3", "sh") and set(fams) & set(TOOL_SCRIPTS):
        why = _tool(toks, fams, work, copy, paths, texts)
        exempt.add(_tool_at(toks))                            # the tool's own path, matched exactly
    elif prog == "npm" and "npm" in fams:
        why = _npm(toks, paths)
    elif prog in ("ls", "head", "tail", "wc", "date") and "files" in fams:
        why = _files(toks, paths)
    elif prog == "ls" and "stop_ls" in fams:
        why = _stop_ls(toks, work, cwd, paths)
    elif prog == "cd" and "cd_repo" in fams:
        why = _cd(toks, work, team, cwd)
        paths += toks[1:2]
    else:
        return f"Bash: `{toks[0].text}` is not one of this session's shapes"
    if why:
        return f"Bash: {why}"
    path_ids = {id(t) for t in paths}
    text_ids = {id(t) for t in texts}
    for i, t in enumerate(toks):
        if i in exempt:
            continue
        if ".." in t.text and not (id(t) in text_ids and t.quote and ".." not in t.prefix
                                   and not DOTDOT_RE.search(t.inner)):
            return "Bash: `..` outside a git range"
        if URL_RE.search(t.text):
            return "Bash names a URL or a remote"
        if _pct_var(t.text, prog == "git" and bool(GIT_FMT_RE.match(t.text))):
            return "Bash names a %NAME% variable"
        bad = PATH_BAD if id(t) in path_ids else TEXT_BAD
        if t.quote and set(t.inner) & bad:
            return "Bash: a quoted argument holds a shell character"
    for t in paths:
        value = t.text.split("=", 1)[1] if t.text.startswith("--") and "=" in t.text else t.text   # H-3
        why = _outside(value, work, cwd)
        if why:
            return f"Bash names a path {why}"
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
    elif tool == "Read" and is_ancestor_read(tool, tool_input, work):          # B10' (C-1 (i))
        return None
    elif tool in WRITE_TOOLS or tool == "Read":
        path = str(tool_input.get("file_path") or tool_input.get("notebook_path") or "")
        if not path:
            return f"{tool} with no path"
        why = _outside(path, work, cwd) or (tool in WRITE_TOOLS and _protected(path, work, cwd))   # G-7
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
        return _shell(tool, tool_input.get("command"), work, cwd, sid, team)   # 1.7.0 shapes
    elif tool in WEB_TOOLS:
        return f"{tool}: the run needs no web"
    elif tool in CRON_TOOLS:                                                    # F-11 (1)
        if sid not in CRON_SESSIONS:                                            # F-11 (1)
            return f"{tool} runs only in the Prompt Engineer stand-ins"         # F-11 (1)
    elif tool not in ALLOWED_TOOLS:                                             # F-10 (1)
        return f"{tool or 'a tool with no name'} is not on the run's tool list"  # F-10 (1)
    return None


def deny_reason(why: str) -> str:
    """The deny text for a rejected call. teamrun matches a tool_result against it to tell a call
    that never ran (a denial) from one that ran (a breach), so it has one source."""
    return (f"teamrun stand-in guard: {why}. This is a sandboxed hand-run session: message only the "
            "run's own sessions and write only inside the run's folder.")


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
            "permissionDecisionReason": deny_reason(why)}}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
