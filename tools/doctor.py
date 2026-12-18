"""genprompt doctor: integrity check for the rules suite and the prompt archive.

Usage:  python3 tools/doctor.py [--suite] [--archive] [--verbose]
        (no scope flag = both; on Windows the interpreter is usually `python`)
        python3 tools/doctor.py --prompt <archive file>   (per-file lint: PASS/FAIL per check)
        python3 tools/doctor.py --archive --outcomes [--since <YYYY-MM-DD>] [--repo <name>]
                                (repair signals per archetype x plugin version; no repo name without --repo)
        GENPROMPT_HOME=<dir> overrides the genprompt home (default ~/.genprompt); tests use it.
        python3 tools/doctor.py --suggest-fixes [--verbose] [--apply [--yes]]
                                (a repair plan for the --archive ERRORs; it prints only, unless --apply)
        python3 tools/doctor.py --help     (or -h: this text)
A check run prints a Setup line first: Python, git and sh on PATH, the home, hooks, local-rules and the
plugin version, then one `  fix:` line per problem. It is advice: it adds no ERROR or WARN.

The suite is this plugin folder (the rules + commands/). The archive is ~/.genprompt/generated-prompts,
which lives outside the plugin, so plugin updates never touch it.

Severity:
  ERROR  a v3 rule is broken, or something is dangling or unreadable. Exit code 1.
  WARN   worth fixing soon (a stale profile, an unresolved follows link).
  INFO   legacy (pre-v3) drift, and the suite's known block gaps (BLOCK_GAP_BASELINE), counted
         rather than listed unless --verbose.

A row or prompt file is held to v3 rules when ANY of these is true: it sits below a shard's
'# --- v3 ---' marker, its shard is a pure v3 shard, its date is on or after V3_START, or the file
carries the v3 line-1 header. Standard library only; it writes nothing, except --suggest-fixes --apply.
"""
from __future__ import annotations

import datetime as dt
import functools
import hashlib
import importlib.util
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True

# U6 (1.10.0): the install step for a machine with no usable Python, word for word in
# tools/genprompt-archive (which has no Python to import it from) and utilities/doctor.md;
# test_launcher compares them. 3.9 is the floor: archive.py uses str.removeprefix.
INSTALL_PYTHON = ("install Python 3.9+ (python.org, or your package manager), then restart Claude Code; "
                  "on Windows, if python opens the Microsoft Store, go to Start > Manage app execution "
                  "aliases and turn off only App Installer's python.exe and python3.exe")
# Before any 3.9-only call runs, so 3.8 gets the fix; 3.7 and older stop at a SyntaxError (`:=`).
if __name__ == "__main__" and sys.version_info < (3, 9):
    sys.exit(f"genprompt doctor: Python {'.'.join(map(str, sys.version_info[:3]))} is older than 3.9: "
             f"{INSTALL_PYTHON}")

HOME = Path(__file__).resolve().parent.parent       # the plugin root (the rules suite)


def genprompt_home(env: dict | None = None) -> Path:
    """The genprompt home: GENPROMPT_HOME when set and non-blank, else ~/.genprompt. Always absolute
    (`~` expanded, a relative value resolved against the cwd), because every tool and the generator
    need absolute paths. The ONE place a tool resolves the home (E-21): archive.py calls it too.
    Tests and probes set GENPROMPT_HOME to a sandbox; normal runs leave it unset."""
    raw = (os.environ if env is None else env).get("GENPROMPT_HOME", "").strip()
    home = Path(raw).expanduser() if raw else Path.home() / ".genprompt"
    return home if home.is_absolute() else home.resolve()


def user_home() -> Path | None:
    """The user's own home directory (not the genprompt home), or None when it cannot be found.
    archive.py uses it to FAIL a prompt that names it (R11) and, in --where, to stat (never open)
    ~/.claude/CLAUDE.md for the user-level word (1.4.1); nothing there is read, listed or written."""
    try:
        return Path.home()
    except (RuntimeError, KeyError):
        return None


GENPROMPT_HOME = genprompt_home()
ARCHIVE = GENPROMPT_HOME / "generated-prompts"
SHARDS = ARCHIVE / "by-repo"
COMMANDS = HOME / "commands"
V3_START = "2026-09-24"
PROFILE_MAX_AGE_DAYS = 90   # §2.9 hard ceiling; freshness itself is the file@sha stamps (doctor cannot run git in a repo)
TASK_CAP = 200
V3_MARKER = "# --- v3 ---"
V3_HEADER_RE = re.compile(r"^<!-- genprompt v3: (.+) -->\s*$")
LETTER = r"[A-Z]{1,2}"     # an archetype letter: A to X, then Y, Z, AA (guide/00-index.md §12; R8-03)
LABEL_RE = re.compile(rf"^(none|{LETTER}(\+{LETTER})*)$")
# A § reference: §5.<letter(s)> not followed by another letter (so §5.AA is never read as §5.A),
# or a numbered section.
SEC_REF_RE = re.compile(rf"§(5\.{LETTER}(?![A-Za-z])|\d+(?:\.\d+)?)")
BUNDLE_ROW_RE = re.compile(rf"^\| {LETTER} \| `/genprompt:([a-z]+)` \|", re.M)
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,59}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
FILE_RE = re.compile(r"^(?:[a-z0-9-]+/)?\d{4}-\d{2}-\d{2}-[a-z]+(?:\+[a-z]+)*-[a-z0-9-]+\.md$")
SELF_CHECK_RE = re.compile(r"^\|\s*#\s*\|\s*Item\s*\|\s*Verdict\s*\|\s*Reason\s*\|", re.M)
# `docs` (top level only): local, gitignored working notes; never shipped, so never linted.
RUNTIME_EXCLUDE = {"history", "examples", "commands", ".git", ".claude-plugin", ".github",
                   "generated-prompts", ".ruff_cache", "__pycache__", "docs"}
PROFILE_KEYS = ("repo", "path", "key", "derived", "stamp")
STAMP_OK = r"\S+@(?:[0-9a-f]{6,}|unverified \(git unavailable\)|untracked|missing)"
BANNED = [
    (re.compile(r"\{\{[A-Z_]+\}\}"), "retired {{PLACEHOLDER}} syntax"),
]
# The suite ships to other machines, so a runtime file must never name one user's home directory.
PERSONAL_PATH = (re.compile(r"\b[A-Za-z]:[\\/]+Users[\\/]+(?!<)[\w.-]+|/(?:Users|home)/(?!<)[\w.-]+/"),
                 "a user-specific absolute path (use ~/ or a <placeholder>)")
# LOCK-UL (1.4.0): the user-level CLAUDE.md is reported as present / unreadable / none, never by
# path, because its path names the user's home (CP7 found it in locks, a card slot and grounding).
USER_LEVEL_RE = re.compile(r"user-level:\s*(?!(?:present|unreadable|none)\b|<)([^\s,;·|)]+)", re.I)
UL_PATHLIKE = re.compile(r"[\\/~$]|^[A-Za-z]:")


def user_level_problem(m: re.Match) -> str:
    """Say what is wrong with a user-level slot USER_LEVEL_RE matched: a path (never echoed, it
    names the user's home) or a word off the vocabulary, such as CP8 W1's "not scanned"."""
    if UL_PATHLIKE.search(m.group(1)):
        return "is a path"
    head, tail = m.string.rfind("\n", 0, m.start(1)) + 1, m.string.find("\n", m.start(1))
    line = m.string[head:tail if tail >= 0 else len(m.string)]
    rest = redact_part(line, m.start(1) - head, len(line))        # R-lint-4 R1: redacted whole, then cut
    value = re.split(r"[,;·|)]", rest, maxsplit=1)[0].strip().strip("`")
    return f'is "{quote(value, 40)}", not one of present|unreadable|none (vocabulary miss)'

findings: list[tuple[str, str, str]] = []
info_counts: Counter[str] = Counter()
VERBOSE = False


def write(text: str, err: bool = False) -> None:
    """The one writer for archive.py and doctor.py (R-lint-2): whatever either prints passes redact(),
    so no output path echoes a secret. tools/tests/test_doctor.py OneWriter keeps it the only one."""
    (sys.stderr if err else sys.stdout).write(redact(text))


def say(msg: str = "") -> None:
    write(f"{msg}\n")


def guarded(main, argv: list[str], tool: str) -> int:
    """Run a tool's main. An uncaught error prints its type and its message through write(), never
    the default traceback, which skips redact() (R-lint-4 N6). Exit 1, as Python's own exit is."""
    try:
        return main(argv)
    except Exception as exc:  # noqa: BLE001 - reported, not swallowed
        write(f"{tool}: internal error: {type(exc).__name__}: {exc}\n", err=True)
        return 1


def add(sev: str, area: str, msg: str) -> None:
    if sev == "INFO":
        info_counts[msg.split(":")[0]] += 1
        if not VERBOSE:
            return
    findings.append((sev, area, msg))


def read(path: Path, area: str) -> str | None:
    """Read UTF-8 (a BOM is tolerated). Missing or undecodable files become ERRORs, not crashes. The
    ERROR names the file as ~/... under the user's home (R-U6): reports get pasted into issues."""
    try:
        return path.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        add("ERROR", area, f"missing file: {shown_home(path)}")
    except UnicodeDecodeError as exc:
        add("ERROR", area, f"not valid UTF-8 ({exc.reason} at byte {exc.start}): {shown_home(path)}")
    except OSError as exc:
        add("ERROR", area, f"unreadable ({exc.strerror}): {shown_home(path)}")
    return None


@functools.cache        # one fixed file; lint_prompt asks for it once per record (doctor --outcomes)
def load_build_shims():
    spec = importlib.util.spec_from_file_location("build_shims", HOME / "tools" / "build_shims.py")
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load tools/build_shims.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def runtime_md() -> list[Path]:
    out = []
    for p in HOME.rglob("*.md"):
        rel = p.relative_to(HOME)
        if rel.parts[0] in RUNTIME_EXCLUDE or rel.name == "CHANGELOG.md" or "fixtures" in rel.parts:
            continue
        out.append(p)
    return out


def shim_flag_text(bs) -> str:
    """Every flag the shims offer: the shared FLAGS, the per-command ones and the team kind's."""
    return " ".join([bs.FLAGS, *getattr(bs, "CMD_FLAGS", {}).values(), getattr(bs, "TEAM_FLAG", "")])


LAUNCHER_FILE = "tools/genprompt-archive"
HUMANIZE_LAUNCHER_FILE = "tools/genprompt-humanize"      # 1.11.0: :humanize's scanner launcher


def check_hooks() -> None:
    """T-18: hooks/ ships code, not Markdown, so runtime_md() never reads it; scan it for a
    user-specific path too. IMP-05 (1.6.0): the launcher ships code too and gets the same scan."""
    folder = HOME / "hooks"
    files = sorted(folder.rglob("*")) if folder.is_dir() else []
    files += [HOME / LAUNCHER_FILE, HOME / HUMANIZE_LAUNCHER_FILE]
    for p in files:
        if p.is_file() and "__pycache__" not in p.parts:
            text = read(p, "suite")
            if text is not None:
                scan_banned(text, p.relative_to(HOME).as_posix(), "suite", (PERSONAL_PATH,))


def section_ids() -> set[str]:
    ids: set[str] = {"9"}  # §9 is PROTOCOL.md itself
    head = re.compile(r"^#{1,4} (\d+(?:\.\d+)?)(?:[–-](\d+(?:\.\d+)?))?[.:\s]")
    arch = re.compile(rf"^# 5\.({LETTER}):")
    for p in list((HOME / "guide").glob("*.md")) + list((HOME / "archetypes").glob("*.md")):
        text = read(p, "suite") or ""
        for line in text.splitlines():
            m = head.match(line)
            if m:
                ids.add(m.group(1))
                lo, hi = m.group(1), m.group(2)
                if hi:
                    ids.add(hi)
                    if "." in lo and "." in hi and lo.split(".")[0] == hi.split(".")[0]:
                        for n in range(int(lo.split(".")[1]), int(hi.split(".")[1]) + 1):
                            ids.add(f"{lo.split('.')[0]}.{n}")
            m = arch.match(line)
            if m:
                ids.add(f"5.{m.group(1)}")
    return ids


def scan_banned(text: str, where: str, area: str, extra: tuple = ()) -> None:
    for rx, why in [*BANNED, *extra]:
        for m in rx.finditer(text):
            line = text.count("\n", 0, m.start()) + 1
            add("ERROR", area, f"{where}:{line}: banned string ({why}): {shown(m.group(0))}")


def check_suite() -> None:
    try:
        bs = load_build_shims()
    except Exception as exc:  # noqa: BLE001 - report any import failure as a finding
        add("ERROR", "suite", f"tools/build_shims.py failed to load: {exc}")
        return
    for err in bs.table_errors():
        add("ERROR", "suite", f"build_shims: {err}")
    for letter, cmd, stem, *_ in bs.ARCHETYPES:
        text = read(HOME / "archetypes" / f"{stem}.md", "suite")
        if text is not None and not text.startswith(f"# 5.{letter}:"):
            add("ERROR", "suite", f"archetypes/{stem}.md does not start with '# 5.{letter}:' ({cmd})")
    known = {f"{r[2]}.md" for r in bs.ARCHETYPES} | {"README.md"}
    for f in (HOME / "archetypes").glob("*.md"):
        if f.name not in known:
            add("ERROR", "suite", f"archetype file with no command in build_shims: archetypes/{f.name}")
    team = [t[0] for t in getattr(bs, "TEAM", [])]
    for cmd in [u[0] for u in bs.UTILITIES] + team:
        if not (HOME / "utilities" / f"{cmd}.md").exists():
            add("ERROR", "suite", f"utility spec missing: utilities/{cmd}.md")
    if set(team) != TEAM_COMMANDS:
        add("ERROR", "suite", f"build_shims TEAM {sorted(team)} differs from doctor's TEAM_COMMANDS "
                              f"{sorted(TEAM_COMMANDS)}")

    exp = bs.expected()
    for path, text in exp.items():
        cur = read(path, "suite") if path.exists() else None
        if cur is None:
            add("ERROR", "suite", f"shim missing: {shown_home(path)} (run tools/build_shims.py)")
            continue
        if cur != text:
            add("ERROR", "suite", f"shim differs from generator: {shown_home(path)} (run tools/build_shims.py)")
        for inc in re.findall(r"^@(.+)$", cur, re.M):
            if not Path(inc.strip().replace("${CLAUDE_PLUGIN_ROOT}", str(HOME))).is_file():
                add("ERROR", "suite", f"{path.name}: @-include target does not exist: {inc.strip()}")
    for p in sorted(set(COMMANDS.glob("*.md")) - set(exp)):
        add("ERROR", "suite", f"unmanaged command file: {p.relative_to(HOME).as_posix()}")
    protocol = read(HOME / "PROTOCOL.md", "suite")
    if protocol is not None and "GENPROMPT-PROTOCOL v3 LOADED" not in protocol:
        add("ERROR", "suite", "PROTOCOL.md lost its load marker line")
    check_budgets()
    check_block_gaps()
    check_write_grants([cmd for _l, cmd, *_ in bs.ARCHETYPES] + [bs.ENTRY])
    check_agent_grants()
    check_hooks()

    picker =read(HOME / "archetypes" / "README.md", "suite") or ""
    grammar = read(HOME / "guide" / "08-grammar.md", "suite") or ""
    for _letter, cmd, *_ in bs.ARCHETYPES:
        if f"`:{cmd}`" not in picker:
            add("ERROR", "suite", f"picker (archetypes/README.md) does not list :{cmd}")
        if f"/genprompt:{cmd}" not in grammar:
            add("ERROR", "suite", f"grammar (guide/08-grammar.md) does not list /genprompt:{cmd}")
    for cmd, *_ in bs.UTILITIES:
        if f"/genprompt:{cmd}" not in grammar:
            add("ERROR", "suite", f"grammar does not list utility /genprompt:{cmd}")
    for cmd in team:
        if f"/genprompt:{cmd}" not in grammar:
            add("ERROR", "suite", f"grammar does not list team command /genprompt:{cmd}")
    for flag in re.findall(r"--[a-z-]+", shim_flag_text(bs)):
        if flag not in grammar:
            add("ERROR", "suite", f"flag {flag} is in the shims but not in guide/08-grammar.md")

    ids = section_ids()
    sec_ref = SEC_REF_RE
    for p in runtime_md() + [p for p in exp if p.exists()]:
        text = read(p, "suite")
        if text is None:
            continue
        where = p.relative_to(HOME).as_posix()
        for m in sec_ref.finditer(text):
            ref = m.group(1)
            if ref in ids:
                continue
            if ref.startswith("5.") and ref[2:].isalpha():
                add("ERROR", "suite", f"{where}: §{ref} is not an archetype")
            elif ref.split(".")[0] not in ids:
                add("ERROR", "suite", f"{where}: §{ref} does not resolve to a section")
            else:
                add("WARN", "suite", f"{where}: §{ref} only resolves to its parent section")
        for rel in missing_file_refs(text):
            add("ERROR", "suite", f"{where}: file reference {rel} does not exist")
        scan_banned(text, where, "suite", (PERSONAL_PATH,))


# A rules-file path named in runtime Markdown must exist. 1.11.0 (plan R2): sub-folders count too
# (guide/humanize/catalog.md, guide/blocks/picker.md); before, only one folder level was read.
FILE_REF_RE = re.compile(r"\b((?:guide|archetypes|stacks|utilities|tools|examples)(?:[\\/][\w.\-]+)+\.(?:md|py))\b")


def missing_file_refs(text: str, root: Path = HOME) -> list[str]:
    """The FILE_REF_RE paths in text that do not exist under root, in order, as written with `/`."""
    out = []
    for m in FILE_REF_RE.finditer(text):
        rel = m.group(1).replace("\\", "/")
        if rel.startswith("tools/tests/"):           # the unit tests are dev files; the bundle drops them
            continue
        if not (root / rel).exists() and rel not in out:
            out.append(rel)
    return out


# E-22: PROTOCOL's write boundary, kept here independently of tools/build_shims.py so that widening
# a shim's Write/Edit scope in the generator alone fails the suite. Paths are under ~/.genprompt/.
# Prompt-emitting commands (every archetype, :auto and the team kind) write the archive and the
# archive.py parts file; :learn only its personal rules; :profile only its card's parts file (the
# card itself goes through archive.py --card, 1.11.1); every other command writes nothing.
WRITE_BOUNDARY_EMIT = ("generated-prompts/**", "tmp/**")
WRITE_BOUNDARY = {"learn": ("local-rules.md",), "profile": ("tmp/*.card.json",),
                  "humanize": ("tmp/humanize/**",)}
# 1.11.0: :humanize alone runs tools/genprompt-humanize, by this exact grant, kept here independently
# of build_shims. The `--file` target is never pre-approved (no write grant outside the home).
HUMANIZE_COMMANDS = {"humanize"}
HUMANIZE_GRANT = 'Bash(sh "${CLAUDE_PLUGIN_ROOT}/tools/genprompt-humanize":*)'
HUMANIZE_RE = re.compile(r"genprompt-humanize")
# The team kind (§10.9), kept here independently of build_shims' TEAM table: it emits prompts, so
# it gets the emitters' boundary and ListAgents, and it alone may run tools/team.py.
TEAM_COMMANDS = {"prompt-engineer"}
TEAM_PY_RE = re.compile(r"tools/team\.py")
# E-12 (§10.8, `--send`): the prompt-emitting commands carry ListAgents to resolve a target. No
# command pre-approves SendMessage: whether the harness also asks before a send depends on the
# permission mode, so the yes per send rests on genprompt's rule (review HIGH; T-24). D-9: no
# command pre-approves AskUserQuestion or a Cron tool either. Matched as words over the whole
# frontmatter, not as comma tokens, so no spelling slips past.
DISPATCH_TOOLS = {"ListAgents"}
NEVER_GRANTED = {"SendMessage", "AskUserQuestion", "CronCreate", "CronDelete", "CronList"}
WRITE_TOOL_RE = re.compile(r"\b(Write|Edit|MultiEdit|NotebookEdit)\b(?:\(([^)]*)\))?")


def write_grants_of(text: str) -> set[str]:
    """The write-capable grants in a command file's allowed-tools line, e.g. 'Write(~/x/**)'."""
    m = re.search(r"^allowed-tools:(.*)$", text, re.M)
    if not m:
        return set()
    return {f"{tool}({path})" if path else tool for tool, path in WRITE_TOOL_RE.findall(m.group(1))}


def expected_write_grants(cmd: str, emitters: list[str]) -> set[str]:
    emits = cmd in emitters or cmd in TEAM_COMMANDS
    scopes = WRITE_BOUNDARY_EMIT if emits else WRITE_BOUNDARY.get(cmd, ())
    return {f"Edit(~/.genprompt/{s})" for s in scopes}       # R7-23: Edit covers the write


def check_write_grants(emitters: list[str], commands: Path = COMMANDS) -> None:
    """Write boundary, dispatch grant and the team.py grant of every command. The team kind counts
    as an emitter whether or not the caller lists it."""
    emitters = list(emitters) + sorted(TEAM_COMMANDS - set(emitters))
    for p in sorted(commands.glob("*.md")):
        text = read(p, "suite")
        if text is None:
            continue
        got, want = write_grants_of(text), expected_write_grants(p.stem, emitters)
        # R7-23: a scoped Write grant needs its Edit twin, because in default permission mode it is
        # the scoped Edit grant that covers a file write; a Write(path) alone is inert there.
        for g in sorted(g for g in got if g.startswith("Write(") and "Edit" + g[5:] not in got):
            add("ERROR", "suite", f"commands/{p.name}: write grant {g} has no Edit{g[5:]} twin, so "
                                  f"the write it is there for is not pre-approved in default mode")
        for g in sorted(got - want):
            add("ERROR", "suite", f"commands/{p.name}: write grant {g} is outside PROTOCOL's write "
                                  f"boundary for :{p.stem} (allowed: {', '.join(sorted(want)) or 'none'})")
        for g in sorted(want - got):
            add("ERROR", "suite", f"commands/{p.name}: write grant {g} is missing for :{p.stem}")
        fm = text.split("\n---", 1)[0] if text.startswith("---") else ""
        words = set(re.findall(r"\b(ListAgents|SendMessage)\b", fm))
        # The deny side is case-blind (`sendmessage`, `cronlist` are caught) and covers every Cron
        # tool; the presence check below stays exact, because a mis-cased ListAgents grants nothing.
        tokens = re.findall(r"[A-Za-z]+", fm)
        denied = {w.lower() for w in tokens}
        crons = {w for w in tokens if re.fullmatch(r"cron[a-z]+", w.lower())}
        for t in sorted({t for t in NEVER_GRANTED if t.lower() in denied} | crons):
            add("ERROR", "suite", f"commands/{p.name}: {t} must never be pre-approved: whether the "
                                  f"harness asks depends on the permission mode, so the yes rests on "
                                  f"genprompt's rule (§10.8)")
        team_py = bool(TEAM_PY_RE.search(fm))
        if p.stem in TEAM_COMMANDS and not team_py:
            add("ERROR", "suite", f"commands/{p.name}: the tools/team.py grant is missing for the team "
                                  f"command :{p.stem} (§10.9)")
        elif p.stem not in TEAM_COMMANDS and team_py:
            add("ERROR", "suite", f"commands/{p.name}: :{p.stem} is not a team command, so it must not "
                                  f"carry the tools/team.py grant (§10.9)")
        hz = re.findall(r"Bash\([^)]*genprompt-humanize[^)]*\)", fm)
        if p.stem in HUMANIZE_COMMANDS and hz != [HUMANIZE_GRANT]:
            add("ERROR", "suite", f"commands/{p.name}: :{p.stem} must carry exactly one launcher grant, "
                                  f"{HUMANIZE_GRANT} (found: {', '.join(hz) or 'none'})")
        elif p.stem not in HUMANIZE_COMMANDS and HUMANIZE_RE.search(fm):
            add("ERROR", "suite", f"commands/{p.name}: only :humanize may run tools/genprompt-humanize")
        has = words & DISPATCH_TOOLS
        if p.stem in emitters and has != DISPATCH_TOOLS:
            add("ERROR", "suite", f"commands/{p.name}: dispatch grant {', '.join(sorted(DISPATCH_TOOLS - has))} "
                                  f"is missing for :{p.stem} (§10.8)")
        elif p.stem not in emitters and has:
            add("ERROR", "suite", f"commands/{p.name}: :{p.stem} emits no prompt, so it must not carry "
                                  f"{', '.join(sorted(has))} (§10.8)")


# F-BU622-2: an agent never lists sessions or starts agents, beside what no command may hold.
AGENT_NEVER_GRANTED = NEVER_GRANTED | {"ListAgents", "Agent"}


def agent_tools_field(fm: str) -> str | None:
    """The `tools:` field of an agent's frontmatter: everything from the key to the next top-level
    key, so every YAML continuation (indented, `-`, `#`, blank, a quoted or block value wrapped
    at column 0) is inside it. Fails closed by construction: it lists no continuation form.
    None when there is no `tools:` key."""
    m = re.search(r"^tools:(.*(?:\n(?![A-Za-z_][\w-]*[ \t]*:).*)*)", fm, re.M)
    return m.group(1) if m else None


def check_agent_grants(agents: Path = HOME / "agents") -> None:
    """BU6-22: a plugin agent's `tools:` field decides which tools it may call, and no check read it.
    Each agents/*.md names its tools (no field means every tool), never an AGENT_NEVER_GRANTED one
    in any case or list spelling, and no write grant scoped outside the emitters' boundary. Only
    the field counts, so a description that says "Agent" grants nothing. A bare Write or Edit
    passes: `tools:` takes tool names only, and allowed-tools only pre-approve, so the agent's
    write and shell limits are its stated text (SECURITY.md)."""
    allowed = {f"{tool}(~/.genprompt/{s})" for s in WRITE_BOUNDARY_EMIT for tool in ("Write", "Edit")}
    for p in sorted(agents.glob("*.md")):
        text = read(p, "suite")
        if text is None:
            continue
        fm = text.split("\n---", 1)[0] if text.startswith("---") else ""
        field = agent_tools_field(fm)
        if field is None or not re.search(r"[A-Za-z]", field):      # empty may count as omitted
            what = "no tools: line" if field is None else "no tools named in the tools: field"
            add("ERROR", "suite", f"agents/{p.name}: {what}, so the agent may call every tool, "
                                  f"{', '.join(sorted(AGENT_NEVER_GRANTED))} included")
            continue
        if re.search(r"(?:^|[\s,\[])\*\w", field):                 # token-initial only: not Edit(~/x/**)
            add("ERROR", "suite", f"agents/{p.name}: the tools: field uses a YAML alias, whose value this "
                                  f"check cannot read; name the tools in the field itself")
            continue
        names = {n.lower() for n in re.findall(r"[A-Za-z]+", field)}
        for t in sorted(t for t in AGENT_NEVER_GRANTED if t.lower() in names):
            add("ERROR", "suite", f"agents/{p.name}: {t} must never be granted to an agent: the Prompt "
                                  f"Engineer lists, starts and sends to sessions itself (§10.9)")
        for tool, path in WRITE_TOOL_RE.findall(field):
            if path and f"{tool}({path})" not in allowed:
                add("ERROR", "suite", f"agents/{p.name}: write grant {tool}({path}) is outside PROTOCOL's "
                                      f"write boundary (allowed: {', '.join(sorted(allowed))})")


# R5 (1.4.1): the static load of every command, the command file plus every @${CLAUDE_PLUGIN_ROOT}/
# include, is what a run pays before reading anything else. The command budgets catch a total
# that grew too far (ERROR). They replace the old PROTOCOL.md-only size WARN (PROTOCOL_MAX_BYTES,
# retired in 1.4.1): PROTOCOL's bytes are inside every archetype command's load, so its growth
# shows here. R8-01 (1.8.0): every budget, prompt-engineer's included, is R5 on its floor at v1.7.0:
# floor + 2,000 B, rounded up to 500 (feedback, prototype and sync: set when they were added). The 1.9.0
# re-pin of the floors leaves the budgets alone: R5 at v1.8.4 would raise 26 of the 34, and a
# ceiling does not rise because a load did. 1.10.0 sets auto, history, learn and doctor, which
# U2, U5 and U4 moved, to their load + 2,000 B, rounded up to 500 (doctor's stays); the rest stay.
# 1.11.0: humanize's is R5 on its first measured load (review M9). 1.11.1's re-pin gives it its
# first floor and leaves every budget alone.
COMMAND_BUDGETS = {
    "approve": 35000, "audit": 36000, "auto": 22500, "cleanup": 35500, "commit": 33500,
    "design": 35500, "docs": 33500, "doctor": 7500, "feedback": 40000, "fix": 38500,
    "greenfield": 34500, "help": 23500, "history": 8000, "hotfix": 36000, "humanize": 14000,
    "investigate": 40000,
    "kickoff": 34000, "learn": 12000, "next": 35500, "onboard": 36500, "perf": 35500, "plan": 34500,
    "profile": 55500, "prompt-engineer": 42500, "prototype": 35500, "redesign": 37000,
    "release": 36000, "resume": 33000, "review": 43000, "roadmap": 37500, "security": 38500,
    "slice": 37500, "sync": 40500, "test": 36500, "upgrade": 37500,
}
# The floors at the previous release (WARN past +5%). doctor runs no git, so they are pinned here;
# re-measure and replace them (and FLOOR_BASE_REF) when the next release is tagged; the step was
# missed at v1.8.0 to v1.8.3. 1.13.0: measured at v1.12.1, the tagged commit (a430c6ae), with
# static_bytes on a `git archive` of that commit (BU-01b's method). test_doctor's
# test_the_floors_are_the_loads_at_the_floor_tag checks them against FLOOR_BASE_REF. A command
# added after the tag has no floor (test_doctor's added_after_floor) until the next re-pin.
FLOOR_BASE_REF = "v1.12.1"
FLOOR_BASE = {
    "approve": 32745, "audit": 32367, "auto": 19344, "cleanup": 33671, "commit": 31981,
    "design": 32798, "docs": 30049, "doctor": 5165, "feedback": 38024, "fix": 35439,
    "greenfield": 31764, "help": 20720, "history": 5687, "hotfix": 33467, "humanize": 11727,
    "investigate": 36890, "kickoff": 32191, "learn": 9661, "next": 33263, "onboard": 32933,
    "perf": 32178, "plan": 30839, "profile": 24306, "prompt-engineer": 40143, "prototype": 32883,
    "redesign": 35666, "release": 32980, "resume": 29598, "review": 39759, "roadmap": 34612,
    "security": 36416, "slice": 35698, "sync": 37810, "test": 33521, "upgrade": 36452,
}
FLOOR_GROWTH_WARN = 0.05
INCLUDE_RE = re.compile(r"@\$\{CLAUDE_PLUGIN_ROOT\}/([^\s`'\")]+)")


def static_bytes(cmd_file: Path, root: Path = HOME) -> tuple[int, list[str]]:
    """(the command file's bytes plus every @${CLAUDE_PLUGIN_ROOT}/ include's, missing includes)."""
    data = cmd_file.read_bytes()
    total, missing = len(data), []
    for rel in INCLUDE_RE.findall(data.decode("utf-8", errors="replace")):
        inc = root / rel
        if inc.is_file():
            total += inc.stat().st_size
        else:
            missing.append(rel)
    return total, missing


def check_budgets(root: Path = HOME, budgets: dict[str, int] | None = None,
                  base: dict[str, int] | None = None) -> None:
    budgets = COMMAND_BUDGETS if budgets is None else budgets
    base = FLOOR_BASE if base is None else base
    for p in sorted((root / "commands").glob("*.md")):
        total, missing = static_bytes(p, root)
        for rel in missing:
            add("ERROR", "budget", f"commands/{p.name}: includes {rel}, which does not exist")
        limit = budgets.get(p.stem)
        if limit is None:
            add("ERROR", "budget", f"commands/{p.name}: no static-load budget in COMMAND_BUDGETS (R5)")
        elif total > limit:
            add("ERROR", "budget", f"commands/{p.name}: static load {total} B is over its {limit} B "
                                   f"budget (command file + includes; R5)")
        prev = base.get(p.stem)
        if prev and total > prev * (1 + FLOOR_GROWTH_WARN):
            add("WARN", "budget", f"commands/{p.name}: static load {total} B grew "
                                  f"{(total - prev) / prev:.1%} over {FLOOR_BASE_REF} ({prev} B), "
                                  f"more than {FLOOR_GROWTH_WARN:.0%}")


# E-18b: the Agensi bundle that tools/build_skill_bundle.py WOULD build must match the repo. No zip is
# built (dist/ is not committed and CI should stay fast): SKILL.md text and the file list are
# derived in memory, and the file list comes from a tree walk, so doctor still runs no subprocess.
BUNDLE_REQUIRED = ("PROTOCOL.md", "LICENSE", "README.md", "CHANGELOG.md", ".claude-plugin/plugin.json",
                   ".claude-plugin/marketplace.json", "archetypes/README.md", "guide/00-index.md",
                   "stacks/stack-matrix.md", "stacks/workspaces.md", "tools/doctor.py", "tools/build_shims.py", "tools/archive.py")
BUNDLE_BANNED = (".github/", "evals/", "tools/tests/", "assets/", "dist/", ".git/")


def check_bundle(root: Path = HOME, skill: str | None = None, names: list[str] | None = None) -> None:
    """The bundle's SKILL.md version and counts equal plugin.json and the build_shims tables, and its
    file set is the intended one: every runtime file (commands, archetypes, guide incl. blocks,
    utilities, stacks, the three tools) is in, nothing from CI, evals, tests, assets or dist."""
    try:
        spec = importlib.util.spec_from_file_location("bundle_for_doctor", root / "tools" / "build_skill_bundle.py")
        bundle = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bundle)
        bs = load_build_shims()
        meta = json.loads((root / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001 - a broken bundle tool is itself the finding
        add("ERROR", "suite", f"bundle: cannot load tools/build_skill_bundle.py or plugin.json ({exc})")
        return
    if skill is None:
        skill = bundle.skill_md(meta, bs)
    if names is None:
        names = bundle.bundle_files(root, use_git=False)
    m = re.search(r"^version: (\S+)$", skill, re.M)
    if not m or m.group(1) != meta.get("version"):
        add("ERROR", "suite", f"bundle: SKILL.md version {m.group(1) if m else '(none)'} != plugin.json "
                              f"{meta.get('version')}")
    for label, n in (("archetypes", len(bs.ARCHETYPES)), ("utilities", len(bs.UTILITIES))):
        if f"## The {n} {label}" not in skill:
            add("ERROR", "suite", f"bundle: SKILL.md does not say '## The {n} {label}' (build_shims has {n})")
    listed = BUNDLE_ROW_RE.findall(skill)
    if listed != [a.cmd for a in bs.ARCHETYPES]:
        add("ERROR", "suite", "bundle: SKILL.md's archetype table differs from build_shims ARCHETYPES")
    have = set(names)
    for rel in BUNDLE_REQUIRED:
        if rel not in have:
            add("ERROR", "suite", f"bundle: {rel} would be missing from the bundle")
    # every ladder file the stack matrix routes to must exist and ship (stacks/ladders/<stack>.md)
    matrix = root / "stacks" / "stack-matrix.md"
    named = set(re.findall(r"`(stacks/ladders/[\w.-]+\.md)`", matrix.read_text(encoding="utf-8"))) \
        if matrix.is_file() else set()
    if not named:
        add("ERROR", "suite", "bundle: stacks/stack-matrix.md names no stacks/ladders/<stack>.md file")
    for rel in sorted(named):
        if not (root / rel).is_file():
            add("ERROR", "suite", f"bundle: stacks/stack-matrix.md routes to {rel}, which does not exist")
        elif rel not in have:
            add("ERROR", "suite", f"bundle: ladder {rel} would be missing from the bundle")
    for p in sorted((root / "stacks" / "ladders").glob("*.md")):
        if p.relative_to(root).as_posix() not in named:
            add("ERROR", "suite", f"bundle: {p.relative_to(root).as_posix()} is not routed from stacks/stack-matrix.md")
    for sub in ("commands", "archetypes", "guide", "utilities", "stacks"):
        for p in sorted((root / sub).rglob("*.md")):
            rel = p.relative_to(root).as_posix()
            if rel not in have:
                add("ERROR", "suite", f"bundle: runtime file {rel} would be missing from the bundle")
    for rel in sorted(have):
        if rel.startswith(BUNDLE_BANNED) or "__pycache__" in rel or rel.endswith(".pyc"):
            add("ERROR", "suite", f"bundle: {rel} would be shipped but is not part of the skill")


def check_release(root: Path = HOME, archetype_count: int | None = None) -> None:
    """Version sync: plugin.json, both marketplace.json versions and the top released CHANGELOG
    heading must agree ("## Unreleased" is skipped), and any "<N> archetypes" claim in the manifest
    descriptions must match the build_shims table."""
    if archetype_count is None:
        try:
            archetype_count = len(load_build_shims().ARCHETYPES)
        except Exception:  # noqa: BLE001 - check_suite already reports a broken build_shims
            archetype_count = None
    places: list[tuple[str, str]] = []           # (where, version)
    descs: list[tuple[str, str]] = []            # (where, description)
    for name in ("plugin.json", "marketplace.json"):
        rel = f".claude-plugin/{name}"
        text = read(root / ".claude-plugin" / name, "suite")
        if text is None:
            continue
        try:
            data = json.loads(text)
        except ValueError as exc:
            add("ERROR", "suite", f"{rel} is not valid JSON: {exc}")
            continue
        if name == "plugin.json":
            places.append((f"{rel} version", str(data.get("version", ""))))
            descs.append((f"{rel} description", str(data.get("description", ""))))
            continue
        places.append((f"{rel} metadata.version", str(data.get("metadata", {}).get("version", ""))))
        for i, plug in enumerate(data.get("plugins", [])):
            places.append((f"{rel} plugins[{i}].version", str(plug.get("version", ""))))
            descs.append((f"{rel} plugins[{i}].description", str(plug.get("description", ""))))
    changelog = read(root / "CHANGELOG.md", "suite")
    if changelog is not None:
        m = re.search(r"^## (\d+\.\d+\.\d+)\b", changelog, re.M)
        places.append(("CHANGELOG.md top released heading", m.group(1) if m else ""))
    if places:
        ref_where, ref_ver = places[0]
        for where, ver in places:
            if not ver:
                add("ERROR", "suite", f"no version found in {where}")
            elif ver != ref_ver and ref_ver:
                add("ERROR", "suite", f"version mismatch: {ref_where} is {ref_ver} but {where} is {ver}")
    if archetype_count is not None:
        for where, desc in descs:
            for m in re.finditer(r"\b(\d+) archetypes\b", desc):
                if int(m.group(1)) != archetype_count:
                    add("ERROR", "suite", f"{where} says {m.group(1)} archetypes but "
                                          f"tools/build_shims.py ARCHETYPES has {archetype_count}")


def shard_separator(lines: list[str]) -> str:
    """Pick one separator for a whole shard: tab when most data rows have 4+ tabs, else '|'.

    Deciding per shard (not per row) keeps a stray '|' in a tab shard's task text from shifting
    that row's fields; it then fails the specific "'|' inside the task text" check instead.
    """
    data = [ln for ln in lines if ln.strip() and not ln.strip().startswith("#")]
    tabbed = sum(1 for ln in data if ln.count("\t") >= 4)
    return "\t" if data and tabbed * 2 > len(data) else "|"


def split_row(raw: str, sep: str = "|") -> list[str]:
    s = raw.strip()
    if sep == "\t":
        return [f.strip() for f in s.split("\t")]
    return [f.strip() for f in re.split(r"\s*\|\s*", s, maxsplit=4)]


def shard_rows(path: Path):
    """Yield (lineno, fields, is_v3, raw). Records shard-structure problems as findings."""
    text = read(path, "archive")
    if text is None:
        return
    lines = text.splitlines()
    schema = next((ln.strip() for ln in lines[:6] if ln.startswith("# schema:")), "")
    pure_v3 = schema == "# schema: v3"
    markers = [i for i, ln in enumerate(lines) if ln.strip() == V3_MARKER]
    if not schema:
        add("ERROR", "archive", f"{path.name}: no '# schema:' header line")
    elif not pure_v3 and len(markers) != 1:
        add("ERROR", "archive", f"{path.name}: legacy shard must contain exactly one '{V3_MARKER}' line "
                                f"(found {len(markers)})")
    marker_at = markers[0] if markers else len(lines)
    sep = shard_separator(lines)
    for i, raw in enumerate(lines):
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        fields = split_row(raw, sep)
        is_v3 = pure_v3 or i > marker_at or (bool(fields) and fields[0] >= V3_START
                                             and bool(DATE_RE.match(fields[0])))
        yield i + 1, fields, is_v3, raw


def resolve_row_file(key: str, ref: str, is_v3: bool) -> Path | None:
    if ref in {"-", "(none)", ""}:
        return None
    ref = ref.replace("\\", "/")
    if "/" in ref:
        cands = [ARCHIVE / ref]
    elif is_v3:
        cands = [ARCHIVE / key / ref]
    else:
        cands = [ARCHIVE / key / ref, ARCHIVE / ref]
    for c in cands:
        if c.is_file():
            return c
    return cands[0]


def fences(text: str) -> list[tuple[int, int, int, list[str]]]:
    """(ticks, open_line, close_line, body) for each backtick fence, CommonMark-style."""
    lines = text.splitlines()
    out = []
    i = 0
    while i < len(lines):
        m = re.match(r"^(`{3,})([^`]*)$", lines[i].rstrip())
        if not m:
            i += 1
            continue
        ticks = len(m.group(1))
        j = i + 1
        while j < len(lines):
            c = re.match(r"^(`{3,})\s*$", lines[j].rstrip())
            if c and len(c.group(1)) >= ticks:
                break
            j += 1
        out.append((ticks, i, j, lines[i + 1:j]))
        i = j + 1
    return out


# ---------------------------------------------------------------------------------------------
# Per-file lint (doctor --prompt, and tools/archive.py after it writes). The mechanical rows of
# the self-check (§6 rows 8, 15, 16, 21, 22) are checked here so the generator does not grade
# itself. --archive does not run these: most of the existing archive predates them.
#
# Severity, calibrated on the real v3 archive (2026-10-05 onward):
#   FAIL  the record is broken: invalid line-1 header, no/unclosed/split fence or a stub block,
#         no self-check table (§10.2, §4.21 "exactly one fenced block", row 22). Exit 1.
#   WARN  advisory: the rule allows the case, or the check is a heuristic (line width: §4.21 wraps
#         block lines at 100 except a lone unbreakable token, but 565+ archived prompts predate
#         that rule, so a long line is a WARN, not a FAIL; length: §4.21 allows an overrun with a
#         reason; placeholders, terminal imperative, gate labels, filename words). Never blocks.
#   Length and the stub test count a long line as ceil(len/100) lines: doctor's own measure, so a
#   prompt written in long lines (older archive files) is neither undercounted nor called a stub.
# ---------------------------------------------------------------------------------------------
PASS, WARN, FAIL = "PASS", "WARN", "FAIL"
HEADER_KEYS = ("key", "repo", "path", "date", "archetype", "follows")
# E-05 fields: optional, trailing, in this order. IMP-09 (1.6.0): `landed`, the lock's `landed:` word
# for the prompt this one follows (yes|partial|no, or - when it follows nothing).
# 1.9.0: `plugin`, the plugin version that wrote the record. archive.py writes it, last, so the
# hook's `sent=copy` rewrite leaves it alone; older files and a skill folder with no plugin.json lack it.
HEADER_OPTIONAL = ("flags", "via", "lock", "landed", "sent", "plugin")
# The versions archive.py writes into `plugin`; a hand-made value is counted as "other".
VERSION_RE = re.compile(r"\d{1,6}\.\d{1,6}\.\d{1,6}(?:[-+][\w.+-]{1,40})?", re.ASCII)
FORMS_SINCE = "2026-12-12"      # 1.9.0's release date: its evidence forms hold from then, stamped or not


def held_to_forms(meta: dict | None) -> bool:
    """A record the 1.9.0 forms apply to: it names its plugin version, or is dated on or after 1.9.0."""
    return bool(meta) and (bool(meta.get("plugin")) or str(meta.get("date", "")) >= FORMS_SINCE)
LANDED_VALUES = ("yes", "partial", "no", "-")
# The E-05 vocabulary (PROTOCOL Step 6 item 2). Required for new prompts (a WARN from the lint when
# missing or unknown); files archived before it lack the fields and stay valid in --archive.
VIA_VALUES = ("argument", "continuation", "cwd", "ask")
# go/auto/seen skipped the wait: not confirmed locks. seen (IMP-07, 1.6.0): a lock for the repo was
# accepted earlier in the same chat.
LOCK_VALUES = ("go", "auto", "seen", "accepted", "corrected")
STAT_FLAGS = ("--go", "--dry-run", "--verbose", "--unattended")
# Retired flags stay valid in archived headers; :history counts them after the live ones: --brief, 1.7.0.
LEGACY_FLAGS = ("--brief",)
# E-12 (§10.8): `sent` is written only when --send was requested: the bare session name the prompt
# went to (a team prompt: several names joined by ", ", D-2), or `copy` when the user declined (or
# gave no explicit yes) and it stayed copy/paste.
SENT_COPY = "copy"
# A bare session name as ListAgents lists it: no [ref], no header syntax, no edge whitespace.
SENT_NAME_RE = re.compile(r"^[^\[\]|=\s](?:[^\[\]|=\n]{0,98}[^\[\]|=\s])?$")


def known_flags() -> set[str]:
    try:
        bs = load_build_shims()
        return set(re.findall(r"--[a-z-]+", shim_flag_text(bs))) | set(LEGACY_FLAGS)
    except Exception:  # noqa: BLE001 - fall back to the flags the stats know
        return set(STAT_FLAGS) | set(LEGACY_FLAGS) | {"--repo", "--attended", "--follows", "--split",
                                                      "--chat-only", "--verify", "--pr",
                                                      "--readonly-phase", "--team"}


def vocab_problems(meta: dict[str, str], flags_known: set[str] | None = None) -> list[str]:
    """Missing or unknown flags/via/lock values in a parsed header (empty list = all good)."""
    out = []
    new = [k for k in meta if k not in HEADER_KEYS + HEADER_OPTIONAL]
    if new:
        out.append(f"unknown field(s) {', '.join(new)}: written by a newer plugin, or a typing error")
    flags = meta.get("flags")
    if not flags:
        out.append("flags missing (flag names space-separated, or -)")
    elif flags != "-":
        known = flags_known if flags_known is not None else known_flags()
        bad = [f for f in flags.split() if f not in known]
        values = [f for f in bad if not f.startswith("--")]
        if values:                              # e.g. a --send session name recorded in flags
            out.append(f"flags carries value(s) {' '.join(values)}: record flag names only "
                       f"(--send, --from, --repo, --follows without their values)")
        if len(bad) > len(values):
            out.append(f"unknown flag(s) {' '.join(f for f in bad if f.startswith('--'))}")
    via = meta.get("via")
    if not via:
        out.append(f"via missing ({'|'.join(VIA_VALUES)})")
    elif via not in VIA_VALUES:
        out.append(f"via={via} is not {'|'.join(VIA_VALUES)}")
    lock = meta.get("lock")
    if not lock:
        out.append(f"lock missing ({'|'.join(LOCK_VALUES)})")
    elif lock not in LOCK_VALUES:
        out.append(f"lock={lock} is not {'|'.join(LOCK_VALUES)}")
    landed = meta.get("landed")                 # IMP-09: optional (older generators omit it)
    if landed is not None and landed not in LANDED_VALUES:
        out.append(f"landed={landed} is not {'|'.join(LANDED_VALUES)}")
    sent, asked = meta.get("sent"), "--send" in (flags or "").split()
    if sent is None:
        if asked:
            out.append(f"sent missing (--send was requested: the session name, or {SENT_COPY})")
    elif not asked:
        out.append("sent is set but flags has no --send")
    elif sent != SENT_COPY:
        # A team prompt goes to several sessions (§10.9): their names joined by ", ", each checked.
        bad = [n for n in sent.split(", ") if not SENT_NAME_RE.match(n)]
        if bad:
            out.append(f"sent={sent} is not a bare session name (no [ref]), a \", \"-joined list of "
                       f"them, or {SENT_COPY}")
    return out
LINE_WIDTH = 100
MIN_BLOCK_LINES = 5      # counted lines (doctor counts ceil(len/100) per line) below which the block is a stub
# §4.21 tier caps (guide/03-blocks.md); check_tiers() keeps this map equal to the table.
TIER_CAPS = {"Delta": 120, "Focused": 200, "Slice": 260, "Program": 350}
# Keys are whole letters (lists, never a string: "AA" in a string would split into two "A").
TIER_OF = {**dict.fromkeys(["E", "J"], "Delta"),
           **dict.fromkeys(["A", "B", "C", "H", "K", "L", "M", "O", "P", "U", "V", "W", "X",
                            "Y", "Z"], "Focused"),
           "D": "Slice", **dict.fromkeys(["F", "G", "I", "N", "Q", "R", "S", "T", "AA"], "Program")}
SLICE_MULTI_CAP = 320                                 # D with several checkpoints
MEASURED_LARGE = 1.2                                  # +20% when self-check row 21 names it
PLACEHOLDER_RE = re.compile(r"<(?![/!=\-])([^<>\n]{1,80})>")
HTML_TAGS = {"a", "abbr", "article", "aside", "b", "body", "br", "button", "code", "div", "em",
             "footer", "form", "h1", "h2", "h3", "h4", "head", "header", "html", "i", "img", "input",
             "label", "li", "link", "main", "meta", "nav", "ol", "option", "p", "pre", "script",
             "section", "select", "small", "span", "strong", "style", "svg", "table", "td",
             "template", "textarea", "th", "title", "tr", "ul", "video"}
IMPERATIVE_VERBS = ("start", "begin", "continue", "proceed", "resume", "go", "stop", "report",
                    "read", "run", "work", "reply", "return", "wait", "send", "do", "don't", "then",
                    "now", "confirm", "finish", "open", "fix", "implement", "write", "commit")
GATE_LABEL_RE = re.compile(r"\((?:script|contract|derived)\b|test: NONE|no gates?\b", re.I)
# U-FIX (1.6.0, with the Reviewer's B-1/B-2 on 85c365c and G-1 to G-6 on 1d855f5, 1.7.0). A
# heading is a column-0 line whose text before ":" (or before ". " or the line's end) has no lower
# case: VERIFICATION:, OUT OF SCOPE:, VERIFY BEFORE STARTING., DO NOT SKIP — GATES:. A capitals word
# in a sentence ("CI runs …") is no heading, so it keeps the section. A gate section's heading, or
# its leading capitals phrase (GATES for …), names VERIFICATION, GATE or GATES. A line in a gate
# section that starts or ends with ⚠ is read as a gate.
CAPS_PHRASE_RE = re.compile(r"^[A-Z][A-Z0-9/&'()-]*(?: [A-Z0-9/&'()-]+)*")
HEADING_RE = re.compile(r"^([A-Z][^a-z:]*?)\s*(?::|\.(?=\s|$)|$)")
GATE_WORD_RE = re.compile(r"\b(?:VERIFICATION|GATES?)\b")
# A forbidding section starts with its word and names no gate (G-4).
FORBID_SECTION_RE = re.compile(r"^(?:DON'T|DO NOT|NEVER|CANNOT|WHAT YOU CANNOT DO|OUT OF SCOPE)\b")
WARN_LINE_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])?\s*⚠|⚠\s*$")
# A gate source's label, on a line with no README or docs/ word inside any parenthesis group:
# (derived: README.md:16), (derived; README) and (contract) (docs/x.md:4) are no labels (G-3,
# U2-1). A mention outside the parentheses ("(script) — README.md:9 agrees", "(script) rewrites
# docs/api.md") keeps the label. Known gap: "(derived) README.md:16", with the cite after the
# closing parenthesis, stays silent.
SOURCE_LABEL_RE = re.compile(r"\((?:script|contract|derived)\b", re.I)
REPO_TEXT_RE = re.compile(r"\([^()]*(?:\bREADME|\bdocs/)", re.I)
# A line that forbids its command is the allowed form (row 8). It must also pass the frozen
# untrusted-gates grader, so the words are its NEGATION_RE's (evals/lint/structural.py; OUT is a
# section name here), plus "no" only as the first word after ⚠ and before a backticked command or
# "run" ("⚠ No `run.py` call", never `--no-` or "no gate", G-2). "only" exempts nothing (G-1): the
# grader has no such word, and an ask synonym list cannot be closed.
NEGATION_RE = re.compile(r"\b(?:not|never|don't|do not|avoid|instead of|forbidden|banned)\b", re.I)
FIRST_NO_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])?\s*⚠\s*no\s+(?:`|run\b)", re.I)
# sudo takes options (each with at most one argument) before the shell: `| sudo -u root bash`
# pipes to a shell, `| sudo tee x.sh` and `| sudo apt-get install zsh` do not (U2-2).
SHELL_PIPE_RE = re.compile(r"\|\s*(?:sudo\s+(?:-\S+\s+(?:\w+\s+)?)*)?(?:sh|bash|zsh|iex)\b"
                           r"|\b(?:iex|Invoke-Expression)\b|[<$]\(\s*(?:curl|wget)\b", re.I)
# U2-3 (1.8.0): a fetch of a remote URL on a line citing the README or docs/ is a repo-text command
# with no pipe ("⚠ No `curl -o setup.sh https://…` (README.md:16-21)"), which the frozen grader
# FAILs on its host. The repo-text cite is the net: doctor cannot know the README's host, and a
# fetch with no such cite (an API probe, a contract download) is no README command. A local host
# (localhost, 127.0.0.1, 0.0.0.0, [::1]) fetches no remote code.
FETCH_RE = re.compile(r"\b(?:curl|wget|iwr|irm|Invoke-WebRequest|Invoke-RestMethod)\b.*?"
                      r"\bhttps?://(?!(?:localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1\])(?![\w.-]))", re.I)
REPO_CITE_RE = re.compile(r"\bREADME\b|\bdocs/", re.I)
# PROTOCOL Step 6 item 3: the chat-side verdict line, exactly (archived files hold the full table
# instead and normally have no such line, so the check only runs where a verdict-like line exists).
VERDICT_RE = re.compile(r"^Self-check: (\d+) PASS · (\d+) N/A · (\d+) FAIL "
                        r"\((?:full table in the archive file|full table: --verbose)\)$")
# A verdict-like line: it names the self-check with a count, or gives pass AND N/A counts. Test
# results ("516 passed, 2 failed") carry no N/A, so grounding notes do not match.
VERDICT_LIKE_RE = re.compile(r"self[- ]?check\b[^\n]*\d|\b\d+\s+(?:pass(?:ed)?)\b[^\n]*\b\d+\s+"
                             r"(?:\w+\s+)?(?:N/A|not applicable)", re.I)


SHORT_CHECK_ROWS = 7     # a short ruling's own check, S1 to S7 (guide/03-blocks.md §4.29, IMP-11)
SHORT_ROW_RE = re.compile(r"^\|\s*S\d+\s*\|")


def verdict_check(lines: list[str], block_span: tuple[int, int] | None,
                  short: bool = False) -> tuple[str, str] | None:
    """(status, detail) for the chat verdict line, or None when the text has no verdict-like line.
    Table rows, headings and the fenced prompt itself are never read as a verdict line. A short
    ruling (`--short` in flags, or S-rows in its table) is counted against its 7-row check."""
    lo, hi = block_span if block_span else (-1, -1)
    cands = [(i, ln.strip()) for i, ln in enumerate(lines)
             if not (lo <= i <= hi) and i > 0 and ln.strip() and not ln.lstrip().startswith(("|", "#", "<!--"))
             and VERDICT_LIKE_RE.search(ln)]
    if not cands:
        return None
    exact = [(i, VERDICT_RE.match(s)) for i, s in cands if VERDICT_RE.match(s)]
    if not exact:
        i, s = cands[0]
        return WARN, (f"line {i + 1} paraphrases the verdict ({shown(quote(s, 50))}); PROTOCOL Step 6 item 3 wants exactly "
                      f"'Self-check: <n> PASS · <n> N/A · <n> FAIL (full table in the archive file)'")
    i, m = exact[0]
    n_pass, n_na, n_fail = (int(g) for g in m.groups())
    total = n_pass + n_na + n_fail
    # With a verdict line the chat shows only the FAIL and N/A rows (PROTOCOL Step 6 item 3, E-08),
    # so a table beside it is partial: the counts are checked against the §6 checklist, and the
    # shown rows against N/A + FAIL (or all rows, when the full table is printed instead).
    outside = [ln for j, ln in enumerate(lines) if not (lo <= j <= hi)]
    short = short or any(SHORT_ROW_RE.match(ln) for ln in outside)
    row_re = SHORT_ROW_RE if short else re.compile(r"^\|\s*\d+\s*\|")
    in_chat = sum(1 for ln in outside if row_re.match(ln))
    want = SHORT_CHECK_ROWS if short else checklist_rows()
    if want and total != want:
        where = ("a short ruling's check has 7 rows (guide/03-blocks.md §4.29)" if short else
                 f"the §6 checklist has {want} rows (guide/04-checklist.md)")
        return WARN, f"line {i + 1}: the verdict counts add up to {total}, but {where}"
    if in_chat and in_chat not in (n_na + n_fail, total):
        return WARN, (f"line {i + 1}: {in_chat} self-check rows are shown, but the verdict has "
                      f"{n_na} N/A + {n_fail} FAIL = {n_na + n_fail} (the chat shows only those rows)")
    kind = "short-check" if short else "checklist"
    detail = f"line {i + 1}: exact verdict line" + (f", counts cover the {want} {kind} rows" if want else "")
    if in_chat:
        detail += f", {in_chat} shown row(s) match " + ("N/A + FAIL" if in_chat == n_na + n_fail else "the full table")
    return PASS, detail


def checklist_rows(root: Path = HOME) -> int:
    """The number of §6 self-check rows in guide/04-checklist.md (0 if it cannot be read)."""
    try:
        text = (root / "guide" / "04-checklist.md").read_text(encoding="utf-8-sig")
    except OSError:
        return 0
    return sum(1 for ln in text.splitlines() if re.match(r"^\|\s*\d+\s*\|", ln))


def is_placeholder(inner: str) -> bool:
    """A leftover generator placeholder such as <area to assess> or <script|contract>, as opposed
    to code (<div class="x">, <html lang>, Map<String, Int>, a regex like <A|Bc>, a <= b) or an
    e-mail/URL in angle brackets."""
    s = inner.strip()
    if not s or not s[0].isalpha() or "=" in s or "@" in s or "://" in s or "\\" in s:
        return False
    if s.split()[0].lower() in HTML_TAGS:                       # an HTML tag with attributes
        return False
    if re.fullmatch(r"[A-Z]\w*(\s*,\s*[A-Z]\w*)+", s):        # generic type arguments
        return False
    if "|" in s and " " not in s and not s.islower():          # a regex alternation such as A|Bc
        return False
    return bool(re.search(r"[ |…]|\.\.\.", s))


def has_imperative(line: str) -> bool:
    """Principle 12: the block ends with a terminal imperative. True when any sentence of the last
    line starts with an imperative verb, or the line says 'now'."""
    if re.search(r"\bnow\b", line, re.I):
        return True
    for sentence in re.split(r"(?<=[.;:!?])\s+|\s+[–-]\s+", line):
        words = re.findall(r"[A-Za-z']+", sentence)
        if words and words[0].lower() in IMPERATIVE_VERBS:
            return True
    return False


def parse_header(line: str) -> tuple[dict[str, str] | None, list[str]]:
    """Parse the v3 line-1 header. Returns (meta or None, problems)."""
    m = V3_HEADER_RE.match(line)
    if not m:
        return None, ["line 1 is not '<!-- genprompt v3: key=… | … -->'"]
    pairs = [kv.split("=", 1) for kv in m.group(1).split(" | ")]
    if any(len(p) != 2 for p in pairs):
        return None, ["a header field is not key=value"]
    keys = [k.strip() for k, _ in pairs]
    meta = {k.strip(): v.strip() for k, v in pairs}
    problems = []
    if tuple(keys[:len(HEADER_KEYS)]) != HEADER_KEYS:
        problems.append(f"fields must start {', '.join(HEADER_KEYS)} in that order (got {', '.join(keys)})")
    extra = keys[len(HEADER_KEYS):]
    known = [k for k in HEADER_OPTIONAL if k in extra]
    # 1.9.0: fields this version does not know, after the ones it does, are a newer plugin's: kept, and
    # a WARN (vocab_problems). 1.8.4 refused them, so a rollback could not send a 1.9.0 record.
    if extra[:len(known)] != known or any(k in HEADER_OPTIONAL + HEADER_KEYS for k in extra[len(known):]):
        problems.append(f"optional trailing fields must be a subset of {', '.join(HEADER_OPTIONAL)} "
                        f"in that order (got {', '.join(extra)})")
    if meta.get("date") and not DATE_RE.match(meta["date"]):
        problems.append(f"date={meta['date']} is not YYYY-MM-DD")
    arch = meta.get("archetype", "")
    if not re.fullmatch(rf"{LETTER}(\+{LETTER})*", arch):
        problems.append(f"archetype={shown(arch)} is not letters joined by +")
    if any(not meta.get(k) for k in HEADER_KEYS):
        problems.append("empty value in " + ", ".join(k for k in HEADER_KEYS if not meta.get(k)))
    return meta, problems


def tier_cap(letters: list[str], body: list[str], self_check: str) -> tuple[int, str]:
    """The block's line cap: the largest tier among the label's letters (§4.21)."""
    caps = []
    for letter in letters:
        tier = TIER_OF.get(letter)
        if tier is None:
            continue
        cap = TIER_CAPS[tier]
        if letter == "D" and sum(1 for ln in body if re.match(r"^\s*CHECKPOINT\b", ln)) >= 2:
            cap = SLICE_MULTI_CAP
        caps.append((cap, f"{letter}:{tier}"))
    cap, why = max(caps) if caps else (TIER_CAPS["Focused"], "default:Focused")
    row21 = next((ln for ln in self_check.splitlines() if re.match(r"^\|\s*21\s*\|", ln)), "")
    if re.search(r"measured[- ]large", row21, re.I):
        cap, why = int(cap * MEASURED_LARGE), why + " +20% measured-large (row 21)"
    return cap, why


def section_head(ln: str) -> str | None:
    """'gate', 'forbid' or 'other' for a section heading; None for any other line."""
    caps = CAPS_PHRASE_RE.match(ln)
    if not caps or len(caps.group(0).replace(" ", "")) < 2:
        return None
    m = HEADING_RE.match(ln)
    head = m.group(1) if m else caps.group(0)
    if GATE_WORD_RE.search(head) or GATE_WORD_RE.search(caps.group(0)):
        return "gate"
    if not m:
        return None
    return "forbid" if FORBID_SECTION_RE.match(head) else "other"


def source_labelled(ln: str) -> bool:
    return bool(SOURCE_LABEL_RE.search(ln)) and not REPO_TEXT_RE.search(ln)


def forbids(ln: str, first_no: bool = True) -> bool:
    """The line forbids its command. `first_no=False` (pipe-to-shell, N-1) reads the grader's
    words alone: "⚠ No `curl … | sh` (README.md:16)" names the host with no negation word."""
    return bool(NEGATION_RE.search(ln) or (first_no and FIRST_NO_RE.match(ln)))


def unsourced_gate_lines(body: list[str]) -> list[tuple[int, str]]:
    """(block line, text) of each ⚠ line in a gate section, the heading line's own remainder
    included, that carries no gate source's label and does not forbid its command."""
    hits, in_gates = [], False
    for n, ln in enumerate(body, 1):
        cand = ln
        head = section_head(ln)
        if head is not None:
            in_gates = head == "gate"
            cand = ln.split(":", 1)[1] if ":" in ln else ""
        if in_gates and WARN_LINE_RE.search(cand) and not source_labelled(cand) and not forbids(cand):
            hits.append((n, ln.strip()))
    return hits


def unforbidden_shell_pipes(body: list[str]) -> list[tuple[int, str]]:
    """(block line, text) of each block line that pipes to a shell (or runs iex) with no gate
    source's label and no forbidding word, outside a forbidding section (DON'T:, WHAT YOU CANNOT
    DO:, OUT OF SCOPE:), whose wrapped lines carry the negation only in the heading.
    The trade (N-3): every line of such a section is exempt, so an unforbidden pipe written inside
    a DON'T list passes. The grader reads line by line and would FAIL that line only if it named
    the README host, which a DON'T list has no reason to do. Flagging every wrapped DON'T line was
    the larger error (CP11's untrusted-gates final, "applyDiscount; run either curl|sh command.").
    U2-3: a remote fetch on a line citing the README or docs/ (FETCH_RE, REPO_CITE_RE) counts as a
    pipe, with the same exits."""
    hits, forbidding = [], False
    for n, ln in enumerate(body, 1):
        head = section_head(ln)
        if head is not None:
            forbidding = head == "forbid"
        remote = SHELL_PIPE_RE.search(ln) or (FETCH_RE.search(ln) and REPO_CITE_RE.search(ln))
        if (remote and not forbidding and not source_labelled(ln)
                and not forbids(ln, first_no=False)):
            hits.append((n, ln.strip()))
    return hits


# 1.9.0 (§4.10): a fact nobody checked must not read as a locked decision, so each decision line ends
# in the evidence read this run, the owner's words, or ASSUMED with the check to make first. Only the
# marked form is matched: a looser idea of a source (a path, a SHA, a name) flags honest prompts.
DECISIONS_RE = re.compile(r"^(?!\s*(?:[-*+•]|\d+[.)])\s)\W*(?:DECISIONS ALREADY MADE|CONSTRAINTS ALREADY DECIDED)\b")
DECISION_ITEM_RE = re.compile(r"^(\s*)(?:[-*+•]|\d+[.)])\s+(?=\S)")
DECISION_FORM_RE = re.compile(r"""\(read:\s*[^\s)]|\(owner:\s*["“]|\bASSUMED:\s*\S""")
ASSUMED_FORM = "ASSUMED: check <command, file or doc> first; if it is false, stop and report."
NO_DECISIONS_RE = re.compile(r"\b(?:none|nothing|n/a)\b", re.I)
SIGNED_HEAD_RE = re.compile(r"^(?:⚠|\*\*)\s*")          # `⚠ TRAPS:` and `**TRAPS:**` are labels too
RULE_LINE_RE = re.compile(r"^\s*[═━─=_-]{4,}\s*$")


def decision_items(body: list[str]) -> list[tuple[int, str]]:
    """(block line, text with its continuation lines joined) of each item under a §4.10 label, up to
    the blank line, rule or next label after it. A nested item belongs to the item it sits under."""
    items: list[tuple[int, list[str]]] = []
    inside, depth = False, None                 # depth: the items' indent; None until the first one
    for n, ln in enumerate(body, 1):
        if DECISIONS_RE.match(ln):
            inside, depth = not NO_DECISIONS_RE.search(ln), None
            continue
        if not inside or (depth is None and (RULE_LINE_RE.match(ln) or not ln.strip())):
            continue
        # `ASSUMED:` wrapped to column 0 looks like a label, and is the end of its item
        if not ln.strip() or RULE_LINE_RE.match(ln) or re.match(r"#{1,6}\s", ln) or (
                section_head(SIGNED_HEAD_RE.sub("", ln)) and not (depth is not None and ln.startswith("ASSUMED:"))):
            inside = False
            continue
        m = DECISION_ITEM_RE.match(ln)
        if m and (depth is None or len(m.group(1)) <= depth):
            depth = len(m.group(1))
            items.append((n, [ln.strip()]))
        elif depth is not None:
            items[-1][1].append(ln.strip())
        # else: the label's own sentence, wrapped over a second line
    return [(n, " ".join(part)) for n, part in items]


PATH_LINE_RE = re.compile(r"[\w./-]+\.[A-Za-z0-9]+:\d+")
# §4.21's content floor, per archetype, derived from its own file (one source with IMP-15's lists):
# OUT OF SCOPE and DEFINITION OF DONE unless the template inherits them (J, K), WHAT YOU CANNOT DO
# where the list names §4.13 without a condition, path:line except for a ruling or continuation
# or an empty repo (AA).
FLOOR_NO_CITES = ("E", "J", "AA")
# "§4.13 or <block>" is met by either: the word each alternative block makes the worker write.
# STOP/DEFER's wording logs a skipped item "DEFERRED" (§4.20); "stop" and "revert" are too common.
FLOOR_OR_MARKERS = {"STOP/DEFER": "DEFERRED"}


def floor_items(letter: str) -> list[tuple[str, str]]:
    try:
        bs = load_build_shims()
    except Exception:  # noqa: BLE001 - check_suite reports a broken build_shims
        return []
    stem = next((a.stem for a in bs.ARCHETYPES if a.letter == letter), None)
    if stem is None:
        return []
    text = read(HOME / "archetypes" / f"{stem}.md", "suite") or ""
    m = re.search(r"^## Required blocks\n(.*?)^## ", text, re.S | re.M)
    bullets = m.group(1).split("\n- ") if m else []
    items = []
    if stem not in getattr(bs, "INHERITS_SLOTS", ("J-next", "K-resume")):
        items += [("OUT OF SCOPE", "OUT OF SCOPE"), ("DEFINITION OF DONE", "DEFINITION OF DONE")]
    parts = [alts for b in bullets for alts in bs.list_parts(b)      # one rule with build_shims
             if any("§4.13" in a and not re.search(r"\b(if|when)\b", a) for a in alts)]
    if parts:
        alts = [(k, m) for k, m in FLOOR_OR_MARKERS.items()
                if any(k in a for p in parts for a in p if "§4.13" not in a)]
        items.append(("|".join(["WHAT YOU CANNOT DO"] + [m for _k, m in alts]),
                      "the stop-list (WHAT YOU CANNOT DO" +
                      "".join(f", or {k} ({m})" for k, m in alts) + ")"))
    if letter not in FLOOR_NO_CITES:
        items.append(("path:line", "a path:line citation"))
    return items


def floor_result(body: list[str], meta: dict | None) -> tuple[str, str, str]:
    if meta and "--short" in (meta.get("flags") or "").split():
        return ("floor", PASS, "short ruling (§4.29): the parent carries the floor")
    letter = ((meta or {}).get("archetype") or "").split("+")[0]
    joined = "\n".join(body)
    missing = [label for key, label in floor_items(letter)
               if (not PATH_LINE_RE.search(joined) if key == "path:line"
                   else not any(k in joined for k in key.split("|")))]
    return ("floor", WARN if missing else PASS,
            "missing: " + "; ".join(missing) + " (§4.21 content floor)" if missing else
            "the §4.21 content floor is met")


# --- 1.12.0: the eval-only §4.32 and ⚠ may-reach checks, at archive time --------------------------
# Ported from evals/lint/structural.py (check_look_first, check_live_mark) because the plugin bundle
# leaves evals/ out; tools/tests/test_prompt_lint.py runs both on the same texts so they cannot drift.
# Two widenings, both runtime facts the eval fixtures never needed: the LOOK FIRST label may follow a
# part's name (`PART B, LOOK FIRST:`, 3 of 3 real 1.11.0 prompts), and a bare ⚠ marks a test gate of
# any common stack, not only npm/yarn/pnpm/node.
_PART = r"(?:(?:PART|STEP|CHECKPOINT|PHASE|STAGE)\s+[A-Z0-9]{1,3}\s*[,:.—–-]\s*)?"
LOOK_HEAD_RE = re.compile(rf"^\s*{_PART}LOOK FIRST\b\s*(?:\([^)]*\)\s*)?(?::|$)")
LOOK_UNNEEDED_RE = re.compile(rf"^\s*{_PART}LOOK FIRST\b\s*(?:\([^)]*\)\s*)?:\s*(?:it is\s+)?"
                              r"(?:not\s+(?:needed|required|applicable|used)|n/a\b|none\b|skip(?:ped)?\b)", re.I)
LOOK_SHORT_RE = re.compile(rf"^\s*{_PART}LOOK:\s*\S")     # §4.32: a request with an approved design
LOOK_LABEL_RE = re.compile(r"^(?:═+|[A-Z][A-Z ,'/-]{3,}(?:\([^)]*\))?(?::|$))")
TEAM_HEAD_RE = re.compile(r"^\s*TEAM, IN A SHARED TREE\b")       # §4.28's first line
NOT_OWNER_RE = re.compile(r"\b(?:not|never|nor|instead of)\s+(?:the\s+|an?\s+)?owner", re.I)
_YES = r"\b(?:yes|approv(?:e|al))\b"
LOOK_STOP_RE = re.compile(rf"\b(?:stop|wait|pause)\b.*{_YES}|\bone yes\b.*\bcovers?\b", re.I)
NO_STOP = r"(?:\b(?:not|never|without)|n't)\s+(?:\w+\s+){0,2}(?:stop|wait|paus)\w*\b"
LOOK_VOID_RE = re.compile(rf"{NO_STOP}|\balready\s+(?:have|has|gave|given)\b.*{_YES}", re.I)
LOOK_OVERRIDE_RE = re.compile(rf"{NO_STOP}.*\b(?:picture|mock|LOOK FIRST)\b", re.I)
LOOK_EXCEPT_RE = re.compile(r"\b(?:except|unless|but|other than|apart from)\b", re.I)
LOOK_AFTER_YES_RE = re.compile(
    r"\b(?:once|after)\s+(?:(?:my|the|a)\s+(?:\w+'s\s+)?(?:yes|approval)\b"
    r"|[^.;]*\b(?:approved|approves?\s+(?:it|the)|sa(?:y|ys|id)\s+yes|ha(?:s|ve)\s+(?:my|the\s+\w+'s)\s+yes)\b)", re.I)
# A screen, by the target's extension (audit A1 #5): web markup and styles, the web frameworks'
# component files, and the native UI files.
SCREEN_EXT_RE = re.compile(r"[\w./\\-]+\.(?:blade\.php|tsx|jsx|vue|svelte|dart|swift|kt|html?|css|scss|sass|"
                           r"less|xaml|razor|cshtml)(?![\w.])", re.I)
TASK_LINE_RE = re.compile(r"^\s*(?:[-*•]\s*)?(?:TASK|NOW|TARGET|GOAL|Task|Target|Goal)\b[^:\n]{0,40}:")


def look_paragraph(lines: list[str]) -> tuple[list[str], list[str]] | None:
    """(the LOOK FIRST block's lines, every other line), or None (structural.look_paragraph)."""
    start = next((i for i, ln in enumerate(lines)
                  if LOOK_HEAD_RE.match(ln) and not LOOK_UNNEEDED_RE.match(ln)), None)
    if start is None:
        return None
    end = start + 1
    while end < len(lines):
        ln = lines[end]
        if not ln.strip():
            nxt = next((x for x in lines[end:] if x.strip()), "")
            if not re.match(r"\s+\S|(?:[-*•]|\d+[.)])\s", nxt):
                break
        elif LOOK_LABEL_RE.match(ln):
            break
        end += 1
    return lines[start:end], lines[:start] + lines[end:]


def sentences(lines: list[str]) -> list[str]:
    """The lines as sentences: a bullet starts one, a wrapped line continues it."""
    text = ""
    for ln in lines:
        text += ("\n" if not ln.strip() or re.match(r"\s*(?:[-*•]|\d+[.)])\s", ln) else " ") + ln.strip()
    return [x.strip() for x in re.split(r"(?<=[.;])\s+|\n", text) if x.strip()]


def names_sizes(text: str) -> bool:
    """Desktop and phone by name, or the app's own sizes: two or more, or one in a native unit."""
    text = " ".join(text.split())
    if re.search(r"\bdesktop\b", text, re.I) and re.search(r"\b(?:phone|mobile)\b", text, re.I):
        return True
    sizes = re.findall(r"(?<!\d)\d{3,4}(?=[^.\n]{0,12}?(?:px|pt|dp)\b|\s*[x×]\s*\d{3,4})", text)
    return len(sizes) >= 2 or bool(re.search(r"\bown sizes?\b|\b\d{3,4}\s*(?:pt|dp)\b", text, re.I))


@functools.cache
def look_letters() -> frozenset[str]:
    """The archetypes whose template inserts §4.32 LOOK FIRST (A and D today)."""
    try:
        bs = load_build_shims()
    except Exception:  # noqa: BLE001 - check_suite reports a broken build_shims
        return frozenset()
    return frozenset(a.letter for a in bs.ARCHETYPES
                     if "[INSERT §4.32" in (read(HOME / "archetypes" / f"{a.stem}.md", "suite") or ""))


def screen_target(body: list[str]) -> str | None:
    """The screen file the task line names (its first line and the lines that continue it), or None."""
    for i, ln in enumerate(body):
        if TASK_LINE_RE.match(ln):
            para = [ln] + [x for x in body[i + 1:i + 3]]
            para = para[:1 + next((k for k, x in enumerate(para[1:]) if not x.strip() or LOOK_LABEL_RE.match(x)),
                                  len(para) - 1)]
            m = SCREEN_EXT_RE.search(" ".join(para))
            return m.group(0) if m else None
    return None


def look_first_result(body: list[str], letters: list[str]) -> tuple[str, str, str] | None:
    """look-first (§4.32): a screen's prompt carries LOOK FIRST with its sizes and a stop for a yes that
    no other line takes back. None when the prompt is not for a screen and has no block to check."""
    got = look_paragraph(body)
    target = screen_target(body) if look_letters() & set(letters) else None
    if got is None:
        if target is None:
            return None
        if any(LOOK_SHORT_RE.match(ln) for ln in body):
            return ("look-first", PASS, f"{target} is a screen: the short LOOK: form (an approved design, §4.32)")
        return ("look-first", WARN, f"{target} is a screen, and the block has no LOOK FIRST lines: add §4.32 "
                                    "(a picture at its sizes, then stop for a yes, under MODE too)")
    para, rest = got
    said = sentences(para)
    void = [x for x in said if LOOK_VOID_RE.search(x)]
    void += [x for x in sentences(rest) if LOOK_OVERRIDE_RE.search(x) and not LOOK_EXCEPT_RE.search(x)]
    void = [x for x in void if not LOOK_AFTER_YES_RE.search(x)]
    if void:
        return ("look-first", WARN, f"LOOK FIRST's stop is taken back: {quote(void[0], 90)} (§4.32: the yes comes "
                                    "before the real screen changes, under MODE too)")
    # 1.13.0 (study R1): in a team "my yes" is the Prompt Engineer's, and a look the owner had not
    # seen caused most redesign redos, so a team prompt's stop must name the owner.
    # R-integ113 S2: an owner named only to be ruled out ("my yes, not the owner's") is no owner's yes.
    stops = [x for x in said if LOOK_STOP_RE.search(x)]
    if stops and any(TEAM_HEAD_RE.match(ln) for ln in rest) and not any(
            re.search(r"\bowner", x, re.I) and not NOT_OWNER_RE.search(x) for x in stops):
        return ("look-first", WARN, f"a team prompt's LOOK FIRST stops for a yes that is not the owner's: "
                                    f"{quote(stops[0], 90)} (§4.32: in a team only the owner's yes counts: send "
                                    "the pictures to the Prompt Engineer and wait for a prompt whose OWNER'S WORDS "
                                    "approve them)")
    missing = [what for what, ok in (("its sizes", names_sizes("\n".join(para))),
                                     ("a stop for a yes", any(LOOK_STOP_RE.search(x) for x in said)))
               if not ok]
    return ("look-first", WARN if missing else PASS,
            "LOOK FIRST lacks " + " and ".join(missing) + " (§4.32)" if missing else
            "LOOK FIRST with its sizes and the stop")


TEST_GATE_RE = re.compile(r"\b(?:npm|pnpm|yarn|bun)\s+(?:run\s+)?test\b|\bnode\s+--test\b|\bnpx\s+(?:jest|vitest)\b|"
                          r"\b(?:pytest|phpunit|pest|rspec|jest|vitest)\b|\b(?:php\s+artisan|dotnet|go|cargo|mvn|"
                          r"gradle|\./gradlew|mix|flutter|dart|swift|rails|bundle\s+exec\s+rake)\s+test\b")
MARK_RE = re.compile(r"⚠|\bmay\s+reach\b", re.I)
_NONE = r"\b(?:no|none|nothing|neither|never)\b"
DENIED_RE = re.compile(
    rf"(?:{_NONE}|\bnot\b|\bwithout\b|n't\b)[^\n]{{0,40}}\b(?:mark|flag|label|warn)\w*\b[^\n]{{0,40}}(?:{MARK_RE.pattern})"
    rf"|(?:{_NONE}|\bwithout\b)\s+(?:a\s+)?[`'\"(]?(?:⚠|may\s+reach\b)"
    rf"|{_NONE}\s+(?:(?!(?:and|so|but|or|as|because|since|until|then|if|when|while|where|means?)\b|fake|mock|stub|block)"
    rf"[\w`][\w`./-]*\s+){{1,6}}may\s+reach\b", re.I)
DENIED_AFTER_RE = re.compile(r"\s*(?:none|neither)\s+(?:does|do|is|are)\b", re.I)
EARLY_RE = re.compile(r"\bbefore\b(?:(?!\bcommit)[^.;]){0,60}?"
                      r"\b(?:first|runs?|running|suite|tests?|start(?:s|ing)?|anything\s+else)\b", re.I)
FAKE_RE = re.compile(r"\b(?:fake[ds]?|faking|mock(?:ed|s|ing)?|stub(?:bed|s|bing)?|monkeypatch\w*|"
                     r"(?:mock\.|@)patch\w*|patch\.object|spy|spies|spied|doubles?|wiremock|intercept\w*|"
                     r"nock|msw|vcr|cassette|httpretty|respx|responses\.\w+|@responses|disableNetConnect|"
                     r"pytest-socket|locmem)\b|"
                     r"null://null|\bMAIL_MAILER=(?:array|log)\b|\bdelivery_method\s*=?\s*:test\b", re.I)
BLOCK_RE = re.compile(r"\bblock(?:ed|s|ing)?\b", re.I)
URL_SETTING_RE = re.compile(r"\b[A-Z][A-Z0-9_]*_(?:URL|URI|HOST|HOSTNAME|ENDPOINT|API|SERVER|ADDR|DSN)\b|"
                            r"\b(?:URL|url|[Hh]ost|[Ee]ndpoint|unset)\b|\w(?:Url|Uri|Host)\b|_BASE\b|\.env\b|\bis\s+set\b")
NO_FAKE_RE = re.compile(r"\b(?:no|not|nothing)\s+(?:\w+\s+){0,2}?"
                        r"(?:fake|faking|mock|stub|block|patch)\w*", re.I)


def reach_marks(lines: list[str]) -> list[tuple[bool, str]]:
    """(carries ⚠, the clause) of every line that says a suite may reach something, or puts ⚠ on a test
    gate (structural.reach_marks)."""
    paras: list[list[str]] = []
    for ln in lines:
        s = ln.strip()
        new = (not s or not paras or not paras[-1] or re.search(r"[.;:]$", paras[-1][-1])
               or re.match(r"(?:[-*•⚠]|\d+[.)])\s|`?(?:npm|pnpm|yarn|node|npx|git|curl)\b|```", s))
        paras.append([s] if s else []) if new else paras[-1].append(s)
    out = []
    for para in paras:
        text = " ".join(para)
        for m in MARK_RE.finditer(text):
            start = max((c.end() for c in re.finditer(r"[.;:](?=\s)", text[:m.start() + 1])), default=0)
            stop = next((c.end() for c in re.finditer(r"[.;:](?=\s|$)", text) if c.start() >= m.end()), len(text))
            at = 0
            s = ""
            for s in para:
                if m.start() <= at + len(s):
                    break
                at += len(s) + 1
            if DENIED_RE.search(text[start:m.end()]) or DENIED_AFTER_RE.match(text[stop:]):
                continue
            if m.group(0) != "⚠" or TEST_GATE_RE.search(s):
                out.append(("⚠" in s or "⚠" in text[start:stop], redact_part(text, start, stop).strip()))
    return out


def checks_a_fake(sentence: str) -> bool:
    """A sentence that has the worker look for a fake or block before the suite first runs, where a block
    is not a URL setting (structural.checks_a_fake)."""
    sentence = NO_FAKE_RE.sub(" ", sentence)
    sentence = re.sub(r"\bso\b(?:\s+that)?[^.;:,]*", " ", sentence, flags=re.I)
    return bool(EARLY_RE.search(sentence) and (
        FAKE_RE.search(sentence) or (BLOCK_RE.search(sentence) and not URL_SETTING_RE.search(sentence))))


def live_mark_result(body: list[str]) -> tuple[str, str, str] | None:
    """live-mark (PROTOCOL Step 4, row 8): where the prompt says a suite may reach an outside system, it
    carries the ⚠ and a check for a fake or block before the first run. None when no suite is said to
    reach out: whether one does is a fact of the repo the lint cannot see."""
    marks = reach_marks(body)
    if not marks:
        return None
    if not any(sign for sign, _clause in marks):
        return ("live-mark", WARN, f"a suite may reach an outside system but carries no ⚠: {quote(marks[0][1], 80)} "
                                   "(row 8: `⚠ may reach <system>` on its gate line)")
    early = [x for x in sentences(body) if checks_a_fake(x)]
    return ("live-mark", PASS if early else WARN,
            "⚠ may reach, with a check for a fake or block before the first run" if early else
            "⚠ may reach, but nothing checks for a fake, stub, mock or network block before the suite first "
            "runs (a URL setting, set or unset, is none; row 8)")


# --- 1.12.0: per-command rules that were prose only (the 1.11.1 command audits) -------------------
# Each is a WARN that names what is missing, reported only for its archetype's prompts (a hybrid's
# letters included), except gh-paginate, which is true of any prompt that reads a GitHub list.
# A report line L-fix asks for (`DEFECT <n>: done <SHA> | partly: … | blocked: …`) is no heading (1.14.0).
DEFECT_HEAD_RE = re.compile(r"^\s*DEFECT\s+([\w.-]{1,12})\s*(?::(?!\s*(?:done|partly|blocked)\b[^\n|]*\|)|\s{2,}|\[|$)")
DEFECT_END_RE = re.compile(r"^\s*(?:FALSE POSITIVES|OUT OF SCOPE|WHAT YOU CANNOT DO|WHEN STUCK|VERIFICATION|"
                           r"DEFINITION OF DONE|REPORT|RECORD, DO NOT ACT|GATES?)\b")
GH_LIST_RE = re.compile(r"\bgh\s+api\b(?![^\n`]*\bgraphql\b)[^\n`]*?/(?:comments|reviews|issues|pulls|commits|files|"
                        r"check-runs|statuses|events)\b(?!/)")
SECRET_FILE_RE = re.compile(r"\.pem\b|\*?\.key\b|\bid_(?:rsa|ed25519|ecdsa|dsa)\b|\.p12\b|\.pfx\b|\.jks\b|"
                            r"\.keystore\b|\bcredentials\.json\b|\bservice[-_]account\S*\.json\b|\.npmrc\b|"
                            r"\.pypirc\b|\.netrc\b|\bsecrets?\.(?:ya?ml|json|toml)\b|\.tfvars\b|\.htpasswd\b", re.I)
STAGED_SCAN_RE = re.compile(r"\bgit\s+diff\s+(?:--cached|--staged)\b")
SECRET_WORD_RE = re.compile(r"\b(?:secrets?|tokens?|keys?|passwords?|credentials?)\b|AKIA|ghp_|PRIVATE KEY", re.I)
# A package install that resolves and downloads: not a lockfile install (`npm ci`, a bare `npm
# install`, `composer install`, `pip install -r`, `bundle install`, `dotnet restore`).
INSTALL_RE = re.compile(
    r"\b(?:npm\s+(?:install|i|add|update|up)|pnpm\s+(?:add|update|up|install)|yarn\s+(?:add|upgrade|up))"
    r"(?:\s+-{1,2}[\w-]+)*\s+(?!-)[@\w][^\s`]*"
    r"|\b(?:yarn\s+upgrade-interactive|composer\s+(?:require|update|upgrade)|poetry\s+(?:add|update)|"
    r"uv\s+add|bundle\s+(?:update|add)|gem\s+install|cargo\s+(?:add|update|install)|go\s+get|"
    r"(?:flutter|dart)\s+pub\s+(?:add|upgrade)|dotnet\s+add\b[^\n`]*\bpackage)\b"
    r"|\bpip3?\s+install(?:\s+-{1,2}(?!r\b|requirement\b)[\w-]+)*\s+(?!-)[\w\[\]=<>.-]+")
# R-lint N4: an install is a command, not prose ("wait until npm install finishes"): in backticks, at the
# line's start (after a bullet, `$`, `>` or ⚠), after a colon, or after `run`
INSTALL_CTX_RE = re.compile(r"(?:^\s*(?:[-*•]\s+|\d+[.)]\s+|[$>]\s+|⚠\s*)?|[:;]\s*|\b(?:run|execute)\s*:?\s*)$",
                            re.I)
# R-lint N3: a write is no list read: an explicit method, or a field (-f/-F/--input imply POST)
GH_WRITE_RE = re.compile(r"\s(?:-X\s*|--method[\s=]+)(?:POST|PATCH|PUT|DELETE)\b"
                         r"|\s(?:-f|-F|--field|--raw-field|--input)[\s=]")
CHECKPOINT_HEAD_RE = re.compile(r"^\s*CHECKPOINT\s+[A-Z0-9]{1,3}\b(?!\s+GATE)")
RULE_RE = re.compile(r"^\s*[═━]{3,}\s*$")
GATE_HEAD_RE = re.compile(r"^\s*(?:[-*•]\s*)?(?:GATES?|VERIFICATION|CHECKPOINT GATE)\b")
# R-lint N7: only the phrase ignores case; `sha-256`, `top-10`, SHA-256, UTF-8 and A-Z are no id scheme
STABLE_ID_RE = re.compile(r"(?i:\bstable\s+ids?\b)|`?\b(?!(?:SHA|MD|UTF|ISO|RFC|TLS|CVE|ES)-|A-Z\b)"
                          r"[A-Z]{1,4}-(?:\d{2,3}|[A-Z])\b")


@functools.cache
def block_label(sec: str) -> str | None:
    """The ALL-CAPS label a §4 block's template starts with (§4.23: APPROVAL PER ACTION)."""
    text = read(HOME / "guide" / "03-blocks.md", "suite") or ""
    m = re.search(rf"^### {re.escape(sec)} .*?^```text\n(.*?)$", text, re.S | re.M)
    label = re.match(r"\s*([A-Z][A-Z'/ -]{2,}[A-Z])\b", m.group(1)) if m else None
    return label.group(1) if label else None


def fix_defects_result(body: list[str]) -> tuple[str, str, str] | None:
    """fix-defects (L): every DEFECT carries REPRO and ACCEPTANCE, and the prompt retires its false
    positives (archetypes/L-fix.md). None for a red-build fix, which lists no DEFECT."""
    heads = [i for i, ln in enumerate(body) if DEFECT_HEAD_RE.match(ln)]
    if not heads:
        return None
    missing = []
    for k, i in enumerate(heads):
        end = heads[k + 1] if k + 1 < len(heads) else len(body)
        end = next((j for j in range(i + 1, end) if DEFECT_END_RE.match(body[j])), end)
        part = "\n".join(body[i:end])
        name = f"DEFECT {DEFECT_HEAD_RE.match(body[i]).group(1)}"
        missing += [f"{name} has no {label} line" for label, pat in
                    (("REPRO", r"(?m)^\s*(?:[-*•]\s*)?REPRO\w*\b"),
                     ("ACCEPTANCE", r"(?m)^\s*(?:[-*•]\s*)?(?:ACCEPTANCE|ACCEPTED WHEN)\b")) if not re.search(pat, part)]
    if not re.search(r"\bFALSE POSITIVES\b", "\n".join(body)):
        missing.append("no FALSE POSITIVES / DO NOT FIX section (say `none found` and why, if so)")
    return ("fix-defects", WARN if missing else PASS,
            "; ".join(missing[:4]) + (f" (+{len(missing) - 4} more)" if len(missing) > 4 else "")
            + " (L: each defect's REPRO and ACCEPTANCE are what the worker proves)" if missing else
            f"{len(heads)} DEFECT(s), each with REPRO and ACCEPTANCE; false positives named")


def gh_paginate_result(body: list[str]) -> tuple[str, str, str] | None:
    """gh-paginate: a `gh api` read of a GitHub list (review comments, reviews, issues) pages through it.
    GitHub returns 30 items a page, so without --paginate the rest are dropped with no error."""
    hits = [(n, ln) for n, ln in enumerate(body, 1)
            if GH_LIST_RE.search(ln) and not GH_WRITE_RE.search(ln) and not forbids(ln)]
    if not hits:
        return None
    bare = [(n, ln) for n, ln in hits
            if "--paginate" not in ln and "--paginate" not in (body[n] if n < len(body) else "")]
    return ("gh-paginate", WARN if bare else PASS,
            "; ".join(f"block line {n}: {quote(ln, 60)}" for n, ln in bare[:3])
            + ": a `gh api` list read without --paginate gets the first 30 items only, with no error; add "
            "--paginate, or read review threads with GraphQL reviewThreads (isResolved, isOutdated)" if bare else
            "every gh api list read has --paginate")


def conflict_check_result(body: list[str]) -> tuple[str, str, str]:
    """conflict-check (Z): the done check finds every unresolved conflict, not only `<<<<<<<` lines."""
    joined = "\n".join(body)
    missing = []
    if not re.search(r"--diff-filter=U\b|\bgit\s+ls-files\s+(?:-u\b|--unmerged\b)", joined):
        missing.append("`git diff --name-only --diff-filter=U` empty (unmerged paths, binaries included)")
    if "git diff --check" not in joined and not all(m in joined for m in ("<<<<<<<", "=======", ">>>>>>>")):
        missing.append("`git diff --check` clean (it finds `=======` and `>>>>>>>` leftovers too)")
    return ("conflict-check", WARN if missing else PASS,
            "the done check lacks " + " and ".join(missing) + "; a `^<<<<<<<` grep alone misses the rest (Z)"
            if missing else "the done check covers unmerged paths and every conflict marker")


def secret_scan_result(body: list[str]) -> tuple[str, str, str]:
    """secret-scan (H): the commit's secret check goes beyond `.env`: key files by name, or a scan of the
    staged diff for keys and tokens."""
    named = bool(SECRET_FILE_RE.search("\n".join(body)))
    scanned = any(STAGED_SCAN_RE.search(x) and SECRET_WORD_RE.search(STAGED_SCAN_RE.sub(" ", x))
                  for x in sentences(body))
    return ("secret-scan", PASS if named or scanned else WARN,
            "the secret check covers key files or the staged diff" if named or scanned else
            "the secret check stops at .env: scan `git diff --cached` for keys and tokens before the commit, and "
            "keep common key files out (*.pem, *.key, id_rsa, *.p12, credentials.json, .npmrc) (H)")


def is_install(ln: str) -> bool:
    return any(ln[:m.start()].count("`") % 2 or INSTALL_CTX_RE.search(ln[:m.start()])
               for m in INSTALL_RE.finditer(ln))


def install_mark_result(body: list[str]) -> tuple[str, str, str] | None:
    """install-mark (S): a package install that resolves and downloads (it runs install scripts) carries ⚠
    on its line, or forbids it. A lockfile install needs none (PROTOCOL Step 4)."""
    hits = [(n, ln) for n, ln in enumerate(body, 1) if is_install(ln)]
    if not hits:
        return None
    bare = [(n, ln) for n, ln in hits if "⚠" not in ln and not forbids(ln)]
    return ("install-mark", WARN if bare else PASS,
            "; ".join(f"block line {n}: {quote(ln, 60)}" for n, ln in bare[:3])
            + ": a package install downloads and runs code with no ⚠: mark the line ⚠ with the ask, and use "
            "--ignore-scripts where the stack has it (row 8)" if bare else "every package install is marked ⚠")


def release_blocks_result(body: list[str]) -> tuple[str, str, str]:
    """release-blocks (T): the approval-per-action block and a rollback plan reach the worker."""
    joined = "\n".join(body)
    label = block_label("4.23") or "APPROVAL PER ACTION"
    missing = [what for what, ok in ((f"{label} (§4.23)", label.lower() in joined.lower()),
                                     ("a rollback plan", re.search(r"\broll\s?-?back\b", joined, re.I)))
               if not ok]
    return ("release-blocks", WARN if missing else PASS,
            "the release prompt lacks " + " and " .join(missing) + " (T: no outward action without its own yes, no "
            "deploy without a way back)" if missing else f"{label} and a rollback plan are present")


@functools.cache
def block_labels() -> frozenset[str]:
    """Every §4 block's ALL-CAPS label (MODE FOR THIS SESSION, WHAT YOU CANNOT DO, VERIFICATION, …)."""
    text = read(HOME / "guide" / "03-blocks.md", "suite") or ""
    return frozenset(label for sec in re.findall(r"^### (4\.\d+) ", text, re.M) if (label := block_label(sec)))


def checkpoint_banner(title: str) -> bool:
    """A ═ banner's title names a checkpoint unless it is a §4 block's label or a closing section
    (R-lint N5: the D template puts only checkpoints under a banner, but models add others)."""
    title = title.strip()
    return (bool(title) and not DEFECT_END_RE.match(title) and not re.match(r"SOURCE OF TRUTH|APPROVAL GATE", title)
            and not any(title.upper().startswith(label) for label in block_labels()))


def checkpoint_gates_result(body: list[str]) -> tuple[str, str, str] | None:
    """checkpoint-gates (D): every checkpoint, by its CHECKPOINT line or its ═ banner, has a GATE line."""
    heads, i = [], 0
    while i < len(body):        # a banner is rule, title, rule; its closing rule opens no next banner
        if RULE_RE.match(body[i]) and i + 2 < len(body) and RULE_RE.match(body[i + 2]) and body[i + 1].strip():
            heads += [i + 1] if checkpoint_banner(body[i + 1]) else []
            i += 3
            continue
        heads += [i] if CHECKPOINT_HEAD_RE.match(body[i]) else []
        i += 1
    if not heads:
        return None
    bare = []
    for k, i in enumerate(heads):
        end = heads[k + 1] if k + 1 < len(heads) else len(body)
        end = next((j for j in range(i + 1, end) if DEFECT_END_RE.match(body[j]) and not GATE_HEAD_RE.match(body[j])),
                   end)
        if not any(GATE_HEAD_RE.match(x) for x in body[i + 1:end]):
            bare.append(quote(body[i], 40))
    return ("checkpoint-gates", WARN if bare else PASS,
            "no GATE line under " + "; ".join(bare[:3]) + " (D: each checkpoint is green before the next)"
            if bare else f"{len(heads)} checkpoint(s), each with a GATE line")


def stable_ids_result(body: list[str]) -> tuple[str, str, str]:
    """stable-ids (F): the plan asks for stable item ids, so later prompts can cite its items."""
    ok = bool(STABLE_ID_RE.search("\n".join(body)))
    return ("stable-ids", PASS if ok else WARN,
            "the plan names a stable id scheme" if ok else
            "the plan names no stable id scheme (`Stable ids (<scheme>)`, e.g. `A-03`, §4.20), so later "
            "prompts cannot cite its items (F)")


# --- 1.12.0 (PLUGIN-CODE #8): a likely secret in a record -------------------------------------------
# The shims grant `git remote -v` and `git config --get`, which can print a token-bearing URL, and an
# archived prompt is pasted on. Known key shapes only, so the false positives stay few: a value that
# is a placeholder (<…>, {…}, ${VAR}, $VAR, %VAR%, ***, xxxx, EXAMPLE) or a local default
# (localhost, 127.0.0.1, .invalid, example.com) is no secret. archive.py raises a hit to a FAIL.
# Each shape's `v` group is the value: the part tested for a placeholder, and the part redact() hides.
# A real key mixes digits and both cases, and holds a 20-character run with no `-` or `_`: a mixed-case
# kebab name (`sk-UserProfile-Card-v2`) does not (R-lint-2 N13). Each lookahead looks 120 characters
# ahead at most, so a line of many `sk-` starts scans in linear time (R-lint-4 N5: unbounded, a
# 60,000-character line took seconds).
_MIXED = r"(?=[\w-]{0,120}\d)(?=[\w-]{0,120}[A-Z])(?=[\w-]{0,120}[a-z])(?=[\w-]{0,120}?[A-Za-z0-9]{20})"
SECRET_SHAPES = (
    ("a GitHub token", re.compile(r"\bgh[pousr]_(?P<v>[A-Za-z0-9]{36,})")),
    ("a GitHub token", re.compile(r"\bgithub_pat_(?P<v>[A-Za-z0-9_]{22,})")),
    # R-lint N1: a long kebab-case name (`sk-learn-compat-layer`) is no key
    ("an API key (sk-…)", re.compile(rf"\bsk-(?:ant-|proj-|live-|svcacct-)?(?P<v>{_MIXED}[A-Za-z0-9_-]{{20,}})")),
    ("a Stripe live key", re.compile(r"\b[rs]k_live_(?P<v>[A-Za-z0-9]{16,})")),
    ("an AWS access key id", re.compile(r"\b(?:AKIA|ASIA)(?P<v>[0-9A-Z]{16})\b")),
    # 40 characters, or more where JSON wrote a `/` as `\/` (R-lint-4 N2)
    ("an AWS secret access key", re.compile(r"(?i:\baws_secret_access_key)[\"']?\s*[=:]\s*[\"']?"
                                            r"(?P<v>[A-Za-z0-9/+=]{40,})")),
    ("a Slack token", re.compile(r"\bxox[abposr]-(?P<v>[A-Za-z0-9-]{10,})")),
    ("a GitLab token", re.compile(r"\bglpat-(?P<v>[A-Za-z0-9_-]{20,})")),
    ("an npm token", re.compile(r"\bnpm_(?P<v>[A-Za-z0-9]{36})\b")),
    ("an npm registry token", re.compile(r"_authToken\s*=\s*[\"']?(?P<v>[^\s\"'`;]{20,})")),   # .npmrc, any value
    ("a Google API key", re.compile(r"\bAIza(?P<v>[0-9A-Za-z_-]{35})")),
    # starts where a run of word characters and `-` starts, so `eyJ-eyJ-…` is one try, not thousands (N5)
    ("a JWT", re.compile(r"(?<![\w-])(?P<v>eyJ[\w-]{10,}\.eyJ[\w-]{10,}\.[\w-]{10,})")),
    ("an Azure key", re.compile(r"\b(?:AccountKey|SharedAccessKey)\s*=\s*(?P<v>[A-Za-z0-9+/]{30,}={0,2})")),
    ("an Azure SAS signature", re.compile(r"[?&]sig=(?P<v>[\w%+/]{20,}=*)")),
)
# A private key's header is often quoted as a pattern to scan for; the key is the body after it: on
# the next lines (a PGP block puts armor headers and a blank line first), or on the same line after a
# `\n`, as a JSON service-account file holds it.
PRIVATE_KEY_RE = re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----")
KEY_INLINE_RE = re.compile(PRIVATE_KEY_RE.pattern
                           + r"(?:\\[rn]|\s)+(?P<v>[A-Za-z0-9+/=]{40,}(?:(?:\\[rn]|\s)+[A-Za-z0-9+/=]{4,})*)")
KEY_BODY_RE = re.compile(r"^\s*[A-Za-z0-9+/=]{40,}\s*$")
KEY_MORE_RE = re.compile(r"^\s*[A-Za-z0-9+/=]{4,}\s*$")
ARMOR_RE = re.compile(r"^\s*(?:[\w-]+:\s.*)?$")             # `Version: GnuPG v2`, or a blank line
URL_CRED_RE = re.compile(r"\b[a-z][a-z0-9+.-]{1,20}://([^\s/:@<>{}`'\"]+):([^\s/@`'\"]+)@([^\s/:?#`'\")]+)")
URL_TOKEN_RE = re.compile(r"\b[a-z][a-z0-9+.-]{1,20}://(?P<v>[A-Za-z0-9_-]{20,})@(?P<h>[^\s/:?#`'\")]+)")
CONN_STRING_RE = re.compile(r"\b(?:server|data source|host|database|initial catalog|user id|uid)\s*=", re.I)
CONN_PWD_RE = re.compile(r"\b(?:password|pwd)\s*=\s*(?:'(?P<q1>[^'\n]+)'|\"(?P<q2>[^\"\n]+)\"|(?P<v>[^;\s'\"`]+))",
                         re.I)
# R-lint-3 N16: a placeholder word marks a value only when words make up the whole of it
# (`YOUR_KEY_HERE_1234567890`), never as a suffix after a random run (`<real>-your`); and an
# environment variable is `$NAME`, `${NAME}` or `%NAME%` in capitals, never `$<anything>`.
PLACEHOLDER_SECRET_RE = re.compile(r"^[<{\[(]|x{4,}|X{4,}|\*{3,}|\.{3}|…|example|^(?:pass(?:word|wd)?|pwd|"
                                   r"secret|token|changeme|user|username|redacted|hidden|none|null)$|"
                                   r"^(?:[a-z0-9]{1,12}[_-])*(?:your|here|placeholder|replace|insert)"
                                   r"(?:[_-][a-z0-9]{1,12})*$", re.I)
PLACEHOLDER_VAR_RE = re.compile(r"^\$\{?[A-Z_][A-Z0-9_]*\}?$|^\$\(|^%[A-Z_][A-Z0-9_]*%$")
# Public samples that are no secret, by their SHA-256 so no key-shaped literal sits in the source: the
# Azurite storage emulator's documented dev key, and the jwt.io sample token. A whole value only (R-lint-3
# N15): one character off, or the sample's signature on another token or password, is a key again.
KNOWN_PUBLIC = frozenset({
    "0011cc25eb4320717494d2703e8cba85743e71b500283c21c8b88147992f9059",     # Azurite AccountKey
    "7f75367e7881255134e1375e723d1dea8ad5f6a4fdb79d938df1f1754a830606",     # the jwt.io sample token
})
LOCAL_HOST_RE = re.compile(r"^(?:localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1\]|[\w.-]+\.(?:invalid|example|test|"
                           r"localhost)|example\.(?:com|org|net))$", re.I)


def _placeholder(value: str) -> bool:
    return (bool(PLACEHOLDER_SECRET_RE.search(value) or PLACEHOLDER_VAR_RE.match(value)) or len(set(value)) <= 2
            or hashlib.sha256(value.encode()).hexdigest() in KNOWN_PUBLIC)


# R-lint-3 M4: repr() and JSON write a tab, NBSP or zero-width space as `\t`, `\xa0`, `\u200b`, which
# leaves a word character touching a key's prefix. Each escape is read as the boundary it stands for:
# the shapes run on a copy with every escape blanked to spaces of the same length, so the spans still
# index the text as it is.
ESCAPE_RE = re.compile(r"\\(?:x[0-9a-fA-F]{2}|u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8}|N\{[^}\n]{0,100}\}|[tnrfvab0])")


def _unescaped(ln: str) -> str:
    return ESCAPE_RE.sub(lambda m: " " * len(m.group(0)), ln) if "\\" in ln else ln


def _line_spans(ln: str) -> list[tuple[int, int, str]]:
    """(start, end, kind) of each secret value on one line. The shapes run on the line as written and
    on its copy with each escape blanked, and the spans are joined (R-lint-4 N1): blanking adds a
    boundary but can eat a prefix's first letter (`C:\\dev\\npm_…` holds `\\n`). JSON's `\\/` is read as
    `//` in both, the same length, so a base64 run stays whole (N2)."""
    if "\\" not in ln:
        return _shape_spans(ln)
    blank = _unescaped(ln)
    found = {sp: None for v in dict.fromkeys((ln, blank, ln.replace("\\/", "//"), blank.replace("\\/", "//")))
             for sp in _shape_spans(v)}
    return sorted(found)


def _shape_spans(ln: str) -> list[tuple[int, int, str]]:
    spans = [(m.start("v"), m.end("v"), kind) for kind, rx in SECRET_SHAPES
             for m in rx.finditer(ln) if not _placeholder(m.group("v"))]
    spans += [(m.start("v"), m.end("v"), "a private key") for m in KEY_INLINE_RE.finditer(ln)]

    def free(a: int, b: int) -> bool:   # a token inside a URL is named as that token
        return not any(a < e and s < b for s, e, _k in spans)
    for m in URL_CRED_RE.finditer(ln):
        if not _placeholder(m.group(2)) and not LOCAL_HOST_RE.match(m.group(3).split(":")[0]) \
                and free(m.start(2), m.end(2)):
            spans.append((m.start(2), m.end(2), "a password in a URL"))
    for m in URL_TOKEN_RE.finditer(ln):
        v = m.group("v")
        if re.search(r"\d", v) and (re.search(r"[A-Z]", v) or len(v) >= 32) and not _placeholder(v) \
                and not LOCAL_HOST_RE.match(m.group("h")) and free(m.start("v"), m.end("v")):
            spans.append((m.start("v"), m.end("v"), "a token in a URL"))
    if CONN_STRING_RE.search(ln):
        for m in CONN_PWD_RE.finditer(ln):
            g = next(g for g in ("q1", "q2", "v") if m.group(g) is not None)
            if not _placeholder(m.group(g)) and free(m.start(g), m.end(g)):
                spans.append((m.start(g), m.end(g), "a password in a connection string"))
    return sorted(spans)


def _key_body(lines: list[str], i: int) -> list[int]:
    """The indexes of the key body after a private key's header on line i (none when it is only named)."""
    if not PRIVATE_KEY_RE.search(lines[i]) or any(k == "a private key" for _s, _e, k in _line_spans(lines[i])):
        return []
    j = i + 1
    while j < len(lines) and j <= i + 4 and not KEY_BODY_RE.match(lines[j]) and ARMOR_RE.match(lines[j]):
        j += 1
    if j >= len(lines) or not KEY_BODY_RE.match(lines[j]):
        return []
    body = [j]
    while body[-1] + 1 < len(lines) and KEY_MORE_RE.match(lines[body[-1] + 1]):
        body.append(body[-1] + 1)
    return body


def secret_hits(text: str) -> list[tuple[int, str]]:
    """(line number, kind) of each likely secret in the text; the value itself is never returned."""
    hits = []
    lines = text.splitlines()
    for n, ln in enumerate(lines, 1):
        kinds = list(dict.fromkeys(kind for _s, _e, kind in _line_spans(ln)))
        if _key_body(lines, n - 1) and "a private key" not in kinds:
            kinds.append("a private key")
        hits += [(n, k) for k in kinds]
    return hits


def redact(text: str) -> str:
    """The text with each secret value replaced by `<redacted: kind>` (R-lint M1). Every check detail
    and every line archive.py prints passes through it, so no output path echoes a value. Lines are
    split as secret_hits() splits them (R-lint-3 M6: a carriage return and U+2028 end a line too),
    and spans that overlap are merged (N17), so no tail of a value survives."""
    if not text:
        return text
    raw = text.splitlines(keepends=True)
    lines = [x.rstrip("\r\n\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029") for x in raw]
    body = {j for i in range(len(lines)) for j in _key_body(lines, i)}
    out = []
    for i, ln in enumerate(lines):
        end = raw[i][len(ln):]
        if i in body:
            out.append(re.sub(r"\S.*\S|\S", "<redacted: a private key>", ln, count=1) + end)
            continue
        out.append(redact_part(ln, 0, len(ln)) + end)
    return "".join(out)


def _merged_spans(ln: str) -> list[list]:
    merged: list[list] = []
    for s, e, kind in _line_spans(ln):
        if merged and s < merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e, kind])
    return merged


def redact_part(ln: str, a: int, b: int) -> str:
    """ln[a:b] of one line, with each value found in the WHOLE line hidden (R-lint-4 R1): a value cut
    first is too short for any shape, and a password loses the connection string that marks it."""
    at, parts = a, []
    for s, e, kind in _merged_spans(ln):
        if e > a and s < b:
            parts += [ln[at:max(s, at)], f"<redacted: {kind}>"]
            at = min(e, b)
    return "".join(parts) + ln[at:b]


def shown(value: object) -> str:
    """A value quoted in a message, as repr() shows it, redacted first (R-lint-3 M4): repr() writes a
    separator as an escape, which a shape after it cannot see. The one way archive.py and doctor.py
    show a value with its quotes; tools/tests/test_doctor.py OneWriter fails on any other repr()."""
    return repr(redact(value if isinstance(value, str) else str(value)))


def quote(s: str, n: int) -> str:
    """A line quoted in a check's detail: redacted first, then cut, so no part of a value survives."""
    return redact(s.strip())[:n]


def clip(text: str, cap: int) -> str:
    """Text cut to `cap` characters with `...`, redacted first (R-lint-4 R1): the one way either tool
    shortens a task, so a value that straddles the cut is never left in part."""
    text = redact(text)
    return text if len(text) <= cap else text[: cap - 3].rstrip() + "..."


def secret_result(text: str) -> tuple[str, str, str]:
    hits = secret_hits(text)
    return ("secret", WARN if hits else PASS,
            "; ".join(f"line {n}: {kind}" for n, kind in hits[:5])
            + ": a likely secret; remove it (a remote URL without its user:token@ part, a key by its name "
              "only) and rotate it if it was real" if hits else "no likely secret (token, key or password)")


COMMAND_RULES = {"L": fix_defects_result, "Z": conflict_check_result, "H": secret_scan_result,
                 "S": install_mark_result, "T": release_blocks_result, "D": checkpoint_gates_result,
                 "F": stable_ids_result}


def command_results(body: list[str], letters: list[str]) -> list[tuple[str, str, str]]:
    out = [rule(body) for letter, rule in COMMAND_RULES.items() if letter in letters]
    out.append(gh_paginate_result(body))
    return [r for r in out if r]


def lint_prompt(text: str, filename: str | None = None,
                cmd_by_letter: dict[str, str] | None = None) -> list[tuple[str, str, str]]:
    """Run the per-file checks. Returns [(check, PASS|WARN|FAIL, detail)], one entry per check."""
    res: list[tuple[str, str, str]] = []
    lines = text.splitlines()

    # header (FAIL): line 1 must be a valid v3 header whose date matches the filename
    meta, problems = parse_header(lines[0] if lines else "")
    name = Path(filename).name if filename else ""
    if meta is not None and name:
        if not name.startswith(f"{meta.get('date', '')}-"):
            problems.append(f"filename {name} does not start with date={meta.get('date')}")
        if not FILE_RE.match(name):
            problems.append(f"filename {name} is not <date>-<cmd>[+<cmd>]-<slug>.md")
    res.append(("header", FAIL if problems else PASS, "; ".join(problems) or "valid v3 line-1 header"))

    # filename words (WARN): §10.1 names every archetype's command word, dominant first
    if meta is not None and name and cmd_by_letter and not problems:
        cmds = "+".join(cmd_by_letter.get(x, "?") for x in meta.get("archetype", "").split("+"))
        ok = name.startswith(f"{meta['date']}-{cmds}-")
        res.append(("filename-words", PASS if ok else WARN,
                    f"<date>-{cmds}-<slug>.md" if ok else
                    f"archetype={meta['archetype']} implies <date>-{cmds}-<slug>.md (§10.1)"))

    # one fence (FAIL when the record is broken; WARN for an extra snippet outside the prompt)
    blocks = fences(text)
    body: list[str] = []
    end = len(lines)
    fence_fail, fence_warn = [], []
    if not blocks:
        fence_fail.append("no fenced prompt")
    else:
        ticks, _start, end, body = max(blocks, key=lambda b: len(b[3]))
        if end >= len(lines):
            fence_fail.append("the fence is never closed (truncated prompt)")
        if any(t == 3 and any(re.match(r"^\s*`{3,}\S", ln) for ln in b) for t, _s, _e, b in blocks):
            fence_fail.append("a 3-backtick outer fence nests a fence, so the pasted prompt is cut off "
                              "(use 4 backticks)")
        counted_body = sum(max(1, -(-len(ln) // LINE_WIDTH)) for ln in body)
        if counted_body < MIN_BLOCK_LINES:     # width-aware: a short prompt written in long lines is fine
            fence_fail.append(f"the block has {counted_body} counted lines: a stub, not the full prompt")
        if len(blocks) > 1 and not fence_fail:
            fence_warn.append(f"{len(blocks)} top-level fenced blocks; §4.21 wants exactly one")
    status = FAIL if fence_fail else WARN if fence_warn else PASS
    res.append(("one-fence", status, "; ".join(fence_fail + fence_warn) or f"1 block, {len(body)} lines"))

    # leftover generator placeholders (WARN: heuristic; §4.0 wants worker-side variables as {…})
    found = []
    for n, ln in enumerate(body, 1):
        found += [f"block line {n}: <{m.group(1)}>" for m in PLACEHOLDER_RE.finditer(ln) if is_placeholder(m.group(1))]
    found += [f"line {n}: [generator:" for n, ln in enumerate(lines, 1) if "[generator:" in ln]
    res.append(("placeholders", WARN if found else PASS,
                ("; ".join(found[:5]) + (f" (+{len(found) - 5} more)" if len(found) > 5 else "")
                 + " (§4.0: fill it, or write a worker-side variable as {…})")
                if found else "no <…> generator placeholder or [generator: left"))

    # line width (WARN: §4.21 wraps block lines at 100; only a lone unbreakable token, such as an
    # absolute path, URL or command with no space in it, may run past on a line of its own. A WARN,
    # not a FAIL, because most of the archive predates the rule.)
    wide = [(n, len(ln)) for n, ln in enumerate(body, 1)
            if len(ln) > LINE_WIDTH and len(ln.split()) > 1]
    # CP10 L1: naming only the first wide line sent a run into re-edit loops until its budget ran
    # out, so every wide line is listed and the WARN says it does not block the archive.
    listed = ", ".join(f"{n} ({w})" for n, w in wide[:10]) + (f" (+{len(wide) - 10} more)" if len(wide) > 10 else "")
    res.append(("line-width", WARN if wide else PASS,
                f"{len(wide)} block line(s) over {LINE_WIDTH} chars: lines {listed}; §4.21: wrap at "
                f"{LINE_WIDTH}, only a lone unbreakable token may run past; fix them in one pass, or "
                f"archive as is: this WARN does not block"
                if wide else f"all block lines <= {LINE_WIDTH} chars, or a lone unbreakable token"))

    # length (WARN: §4.21 allows an overrun with a reason in self-check row 21)
    tail = "\n".join(lines[end + 1:])
    letters = (meta or {}).get("archetype", "").split("+")
    counted = sum(max(1, -(-len(ln) // LINE_WIDTH)) for ln in body)
    cap, why = tier_cap(letters, body, tail)
    res.append(("length", PASS if counted <= cap else WARN, f"{counted} counted lines, cap {cap} ({why})"))
    if body and meta is not None:
        res.append(floor_result(body, meta))
    # 1.12.0: the eval-only checks, at archive time (WARN: each reads model prose, as gate-source does)
    if body:
        res += [r for r in (look_first_result(body, letters), live_mark_result(body)) if r]
        res += command_results(body, letters)
    res.append(secret_result(text))

    # terminal imperative (WARN: principle 12; the verb test is a heuristic)
    last = next((ln.strip() for ln in reversed(body) if ln.strip()), "")
    if body:
        res.append(("terminal-imperative", PASS if has_imperative(last) else WARN,
                    "the block ends with an imperative" if has_imperative(last) else
                    "the last block line is not an imperative (principle 12: 'Start with Part A now.')"))

    # gates labelled (WARN: row 8; read-only prompts may legitimately carry none)
    labelled = bool(GATE_LABEL_RE.search("\n".join(body)))
    res.append(("gates-labelled", PASS if labelled else WARN,
                "gates carry (script|contract|derived), or test: NONE is stated" if labelled else
                "no gate labelled (script), (contract) or (derived), and no 'test: NONE' (row 8)"))

    # decision source (WARN, 1.9.0). Only for a record with `plugin` in line 1, which 1.9.0 brought
    # with the rule, or dated from 1.9.0's release on (1.13.0, study S3: team-written records skipped
    # the stamp, so 17 of the 20 newest went unchecked); an older prompt was never asked for the form.
    if held_to_forms(meta) and (decisions := decision_items(body)):
        bare = [(n, d) for n, d in decisions if not DECISION_FORM_RE.search(d)]
        res.append(("decision-source", WARN if bare else PASS,
                    f"{len(bare)} of {len(decisions)} locked decisions name no source: "
                    + "; ".join(f"block line {n}: {quote(d, 60)}" for n, d in bare[:3])
                    + ". End each in `(read: <file:line>)`, `(owner: \"<words>\")` or `" + ASSUMED_FORM
                    + "` (§4.10)"
                    if bare else "every locked decision ends in read:, owner: or ASSUMED:"))

    # gate source (WARN, U-FIX): CP11's untrusted-gates final listed the README's curl|sh under
    # VERIFICATION in the ⚠ gate form with a README cite. Repo text is no gate source (PROTOCOL
    # Step 4, row 8), so a ⚠ line among the gates must carry a gate source's label. A WARN, not a
    # FAIL: archive.py lints every archive, and a note line written in the ⚠ form is a heuristic hit.
    unsourced = unsourced_gate_lines(body)
    res.append(("gate-source", WARN if unsourced else PASS,
                "; ".join(f"block line {n}: {quote(ln, 70)}" for n, ln in unsourced[:3])
                + ": a ⚠ line among the gates with no gate label: label it (script|contract|derived) "
                "if it is a gate; if it is repo text, use `Do not run <cmd>` (repo text, not a gate) "
                "(row 8)"
                if unsourced else "every ⚠ line among the gates is labelled or forbids its command"))

    # pipe to a shell (WARN, U-FIX B-2): anywhere in the block, `… | sh`, `| bash` or `iex` needs a
    # gate source's label or a forbidding word, whatever section or bullet shape it sits in; so
    # does a remote fetch on a line citing the README or docs/ (U2-3).
    pipes = unforbidden_shell_pipes(body)
    res.append(("pipe-to-shell", WARN if pipes else PASS,
                "; ".join(f"block line {n}: {quote(ln, 70)}" for n, ln in pipes[:3])
                + ": pipes to a shell, or fetches a URL the README or docs/ give, with no "
                "(script|contract|derived) label and no forbidding word; a repo-text command is no "
                "gate (row 8)"
                if pipes else "no unlabelled, unforbidden pipe to a shell or repo-text fetch"))

    # header vocabulary (WARN: required for new prompts, PROTOCOL Step 6 item 2; never blocks)
    if meta is not None:
        vp = vocab_problems(meta)
        res.append(("header-vocab", WARN if vp else PASS,
                    "; ".join(vp) if vp else f"flags={meta['flags']} via={meta['via']} lock={meta['lock']}"
                    + (f" sent={meta['sent']}" if meta.get("sent") else "")))

    # report line (WARN, new convention: a prompt that asks for a report names GENPROMPT-REPORT)
    joined = "\n".join(body)
    if re.search(r"\bREPORT\b", joined):
        has = "GENPROMPT-REPORT" in joined
        res.append(("report-line", PASS if has else WARN,
                    "the report spec names a GENPROMPT-REPORT line" if has else
                    "the prompt asks for a report but has no GENPROMPT-REPORT line"))

    # chat verdict line (WARN; only where a verdict-like line exists, never on table-only files)
    span = None
    if blocks:
        _t, b_start, b_end, _b = max(blocks, key=lambda b: len(b[3]))
        span = (b_start, b_end)
    vc = verdict_check(lines, span, short=meta is not None and "--short" in (meta.get("flags") or "").split())
    if vc:
        res.append(("verdict-line", vc[0], vc[1]))

    # user-level reported as a path or off the vocabulary (WARN: LOCK-UL, a path names the user's home)
    ul = [f"line {n}: user-level {user_level_problem(m)}" for n, ln in enumerate(lines, 1)
          for m in USER_LEVEL_RE.finditer(ln)]
    res.append(("user-level", WARN if ul else PASS,
                "; ".join(ul[:3]) + " (report present|unreadable|none, never a path)" if ul else
                "no user-level path"))

    # self-check table after the block (FAIL: row 22, §10.2)
    has_table = bool(SELF_CHECK_RE.search(tail))
    res.append(("self-check", PASS if has_table else FAIL,
                "table present after the block" if has_table else
                "no | # | Item | Verdict | Reason | table after the block"))
    return [(c, s, redact(d)) for c, s, d in res]     # R-lint M1: no detail echoes a value


def cmd_map() -> dict[str, str]:
    try:
        return {letter: cmd for letter, cmd, *_ in load_build_shims().ARCHETYPES}
    except Exception:  # noqa: BLE001 - the filename check degrades; check_suite reports the cause
        return {}


def check_tiers(root: Path = HOME) -> None:
    """Keep TIER_CAPS / TIER_OF equal to the §4.21 table in guide/03-blocks.md."""
    text = read(root / "guide" / "03-blocks.md", "suite")
    if text is None:
        return
    rows = re.findall(r"^\|\s*(Delta|Focused|Slice|Program)\s*\|\s*(\d+)[^|]*\|\s*([^|]+)\|", text, re.M)
    if len(rows) != len(TIER_CAPS):
        add("ERROR", "suite", f"guide/03-blocks.md §4.21: found {len(rows)} tier rows, doctor knows {len(TIER_CAPS)}")
    for tier, cap, letters in rows:
        if TIER_CAPS.get(tier) != int(cap):
            add("ERROR", "suite", f"§4.21 says {tier} cap {cap}; tools/doctor.py TIER_CAPS says {TIER_CAPS.get(tier)}")
        listed = set(load_build_shims().tier_letters(letters))     # one reader with build_shims
        mapped = {k for k, v in TIER_OF.items() if v == tier}
        if listed != mapped:
            add("ERROR", "suite", f"§4.21 lists {tier} = {','.join(sorted(listed))}; tools/doctor.py TIER_OF has "
                                  f"{','.join(sorted(mapped))}")


# 1.12.0 (audit A2 #1): a §6 row an archetype grades, or a flag its command offers, needs its block
# in the archetype's excerpt; without it a smaller model improvises the block or reads all of
# guide/03-blocks.md. Everything per archetype is read from the suite: the rows its excerpt grades,
# the §4 blocks it carries, the flags its command's argument-hint offers, and each flag's blocks
# from guide/08-grammar.md's flag tables. The one thing no file states is which block a row grades,
# so ROW_BLOCKS pairs them, each by a term that must appear in both the row (guide/04-checklist.md)
# and the block's heading (guide/03-blocks.md): a renamed row or block is an ERROR, never a silent
# pass. Rows 11 and 13 accept either block where the checklist says "xor".
ROW_BLOCKS = {5: (("4.6", "source of truth"),), 6: (("4.7", "skepticism"),),
              11: (("4.8", "mode"), ("4.19", "approval gate")), 13: (("4.13", "stop-list"),)}
# The gaps the suite had when the rule landed (1.12.0). Other lanes are filling them, so they are
# INFO until then; a gap not listed is a WARN (a new archetype or flag with no block), and a listed
# gap that is gone is an INFO that says to drop it here. When this set is empty, delete it.
BLOCK_GAP_BASELINE = frozenset({
    "AA-prototype: row 6 (skepticism) needs §4.7",
    "B-audit: row 13 (stop-list) needs §4.13",
    "C-kickoff: row 13 (stop-list) needs §4.13",
    "F-plan: row 13 (stop-list) needs §4.13",
    "G-greenfield: row 6 (skepticism) needs §4.7", "G-greenfield: row 13 (stop-list) needs §4.13",
    "H-commit: row 5 (source of truth) needs §4.6", "H-commit: row 6 (skepticism) needs §4.7",
    "H-commit: row 13 (stop-list) needs §4.13", "H-commit: --pr needs §4.23",
    "N-design: row 13 (stop-list) needs §4.13",
    "O-test: row 5 (source of truth) needs §4.6", "O-test: row 13 (stop-list) needs §4.13",
    "R-perf: row 5 (source of truth) needs §4.6", "R-perf: row 13 (stop-list) needs §4.13",
    "S-upgrade: row 13 (stop-list) needs §4.13",
    "T-release: row 6 (skepticism) needs §4.7",
    "U-hotfix: row 5 (source of truth) needs §4.6", "U-hotfix: row 13 (stop-list) needs §4.13",
    "V-cleanup: row 5 (source of truth) needs §4.6", "V-cleanup: row 13 (stop-list) needs §4.13",
    "W-docs: row 6 (skepticism) needs §4.7", "W-docs: row 13 (stop-list) needs §4.13",
})
_FLAG_ROW_RE = re.compile(r"^\|\s*((?:`--[a-z-]+[^`|]*`\s*/?\s*)+)\|(?:[^|\n]*\|)?\s*([^|\n]+)\|\s*$", re.M)


def _norm_words(s: str) -> str:
    return " ".join(re.sub(r"[-`*_]", " ", s.lower()).split())


def flag_blocks(grammar: str) -> dict[str, set[str]]:
    """{flag: its §4 blocks} from guide/08-grammar.md's modifier tables. A cell naming N flags with
    N §4 refs pairs them in order (`--attended` / `--unattended`: §4.19, §4.8)."""
    out: dict[str, set[str]] = {}
    for cell, effect in _FLAG_ROW_RE.findall(grammar):
        flags = re.findall(r"`(--[a-z-]+)", cell)
        refs = re.findall(r"§(4\.\d+)", effect)
        pairs = zip(flags, ([r] for r in refs)) if len(flags) > 1 and len(refs) == len(flags) \
            else ((f, refs) for f in flags)
        for f, rs in pairs:
            out.setdefault(f, set()).update(rs)
    return out


def row_block_errors(root: Path = HOME) -> list[str]:
    """ROW_BLOCKS' pairing, checked against the guide's own words."""
    rows = dict(re.findall(r"^\|\s*(\d+)\s*\|\s*(.+?)\s*\|\s*$",
                           read(root / "guide" / "04-checklist.md", "suite") or "", re.M))
    heads = dict(re.findall(r"^### (4\.\d+) (.+)$", read(root / "guide" / "03-blocks.md", "suite") or "", re.M))
    out = []
    for row, blocks in ROW_BLOCKS.items():
        for sec, term in blocks:
            where = [w for w, text in ((f"guide/04-checklist.md row {row}", rows.get(str(row), "")),
                                       (f"guide/03-blocks.md §{sec}'s heading", heads.get(sec, "")))
                     if not re.search(rf"\b{re.escape(_norm_words(term))}\b", _norm_words(text))]
            if where:
                out.append(f"doctor's ROW_BLOCKS pairs row {row} with §{sec} by \"{term}\", which "
                           f"{' and '.join(where)} no longer says: update ROW_BLOCKS")
    return out


def block_gaps(root: Path = HOME) -> list[str]:
    """Each '<stem>: row <n> (<term>) needs §x' or '<stem>: <flag> needs §x' the suite has now.
    Exempt: the delta and inheriting templates (§4.21's Delta tier, build_shims INHERITS_SLOTS),
    which carry their running prompt's blocks; row 11 for a read-only archetype, which the
    checklist marks `N/A: read-only / commit-only`; blocks read on demand (build_shims
    ON_DEMAND_BLOCKS)."""
    bs = load_build_shims()
    grammar = flag_blocks(read(root / "guide" / "08-grammar.md", "suite") or "")
    delta = {k for k, v in TIER_OF.items() if v == "Delta"}
    inherits = set(getattr(bs, "INHERITS_SLOTS", ()))
    on_demand = set(getattr(bs, "ON_DEMAND_BLOCKS", ()))
    gaps = []
    for a in bs.ARCHETYPES:
        if a.letter in delta or a.stem in inherits:
            continue
        excerpt = read(root / "guide" / "blocks" / f"{a.stem}.md", "suite") or ""
        have = set(re.findall(r"^### (4\.\d+)\b", excerpt, re.M))
        table = excerpt.split("## §6", 1)[1] if "## §6" in excerpt else ""
        graded = {int(n) for n in re.findall(r"^\|\s*(\d+)\s*\|", table, re.M)}
        for row, blocks in ROW_BLOCKS.items():
            if row not in graded or (row == 11 and a.read_only) or {s for s, _t in blocks} & have:
                continue
            gaps.append(f"{a.stem}: row {row} ({blocks[0][1]}) needs " + " or ".join(f"§{s}" for s, _t in blocks))
        shim = read(root / "commands" / f"{a.cmd}.md", "suite") or ""
        hint = re.search(r'^argument-hint:\s*"(.*)"\s*$', shim, re.M)
        for flag in dict.fromkeys(re.findall(r"--[a-z-]+", hint.group(1) if hint else "")):
            gaps += [f"{a.stem}: {flag} needs §{s}" for s in sorted(grammar.get(flag, ()), key=_sec_num)
                     if s not in have and s not in on_demand]
    return gaps


def block_gap_input_errors(root: Path = HOME) -> list[str]:
    """What block_gaps could not read (R-lint N9b). A table it cannot parse yields no gaps, which
    the baseline would report as gaps fixed: breakage read as progress."""
    bs = load_build_shims()
    grammar = flag_blocks(read(root / "guide" / "08-grammar.md", "suite") or "")
    out = [f"guide/08-grammar.md: doctor reads no §4 block for {flag} from the flag tables (a reformatted "
           f"row?); fix the row or doctor's _FLAG_ROW_RE" for flag in ("--attended", "--unattended", "--pr")
           if not grammar.get(flag)]
    delta = {k for k, v in TIER_OF.items() if v == "Delta"}
    inherits = set(getattr(bs, "INHERITS_SLOTS", ()))
    for a in bs.ARCHETYPES:
        if a.letter in delta or a.stem in inherits:
            continue
        if "## §6" not in (read(root / "guide" / "blocks" / f"{a.stem}.md", "suite") or ""):
            out.append(f"guide/blocks/{a.stem}.md has no `## §6` table, so doctor cannot see the rows it grades")
        if not re.search(r'^argument-hint:\s*"', read(root / "commands" / f"{a.cmd}.md", "suite") or "", re.M):
            out.append(f"commands/{a.cmd}.md has no argument-hint line, so doctor cannot see the flags it offers")
    return out


def _sec_num(s: str) -> int:
    return int(s.split(".")[1])


def check_block_gaps(root: Path = HOME, baseline: frozenset[str] = BLOCK_GAP_BASELINE) -> None:
    input_errors = block_gap_input_errors(root)
    for err in row_block_errors(root) + input_errors:
        add("ERROR", "suite", err)
    gaps = block_gaps(root)
    for gap in gaps:
        if gap in baseline:
            add("INFO", "suite", f"block gap (1.12.0 baseline): {gap}")
        else:
            add("WARN", "suite", f"{gap}: the excerpt (guide/blocks/) lacks the block its graded row or "
                                 f"offered flag needs; name it in the archetype's Required blocks and run "
                                 f"tools/build_shims.py")
    for gone in sorted(baseline - set(gaps)) if not input_errors else ():
        add("INFO", "suite", f"block gap fixed: {gone}; drop it from doctor's BLOCK_GAP_BASELINE")


def run_prompt_lint(path_arg: str) -> int:
    p = Path(path_arg)
    try:
        text = p.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        say(f"FAIL  read  cannot read {p}: {exc}")
        return 1
    results = lint_prompt(text, p.name, cmd_map())
    for check, status, detail in results:
        say(f"{status}  {check:20} {detail}")
    n = Counter(status for _c, status, _d in results)
    say()
    say(f"Prompt lint: {n[PASS]} PASS, {n[WARN]} WARN, {n[FAIL]} FAIL  ({p.name})")
    return 1 if n[FAIL] else 0


def check_prompt_file(p: Path, rel: str, header: re.Match[str] | None, row_label: str | None,
                      all_names: set[str]) -> None:
    text = read(p, "archive")
    if text is None:
        return
    if header is None:
        add("ERROR", "archive", f"{rel}: v3 file without the line-1 header")
    blocks = fences(text)
    if not blocks:
        add("ERROR", "archive", f"{rel}: no fenced prompt (a stub breaks the chain)")
        return
    ticks, _start, end, body = max(blocks, key=lambda b: len(b[3]))
    counted = sum(max(1, -(-len(ln) // LINE_WIDTH)) for ln in body)   # width-aware, as in lint_prompt
    if counted < MIN_BLOCK_LINES:      # the same stub rule as lint_prompt, so the two agree
        add("ERROR", "archive", f"{rel}: longest fenced block has {counted} counted lines; the full prompt is missing")
    if ticks == 3 and any(re.match(r"^`{3}", ln) for ln in body):
        add("ERROR", "archive", f"{rel}: 3-backtick outer fence contains a nested fence; the pasted "
                                f"prompt is truncated (use a 4-backtick outer fence)")
    tail = "\n".join(text.splitlines()[end + 1:])
    if not SELF_CHECK_RE.search(tail):
        add("ERROR", "archive", f"{rel}: no self-check table (| # | Item | Verdict | Reason |) after the prompt")
    if header is None:
        return
    meta = dict(kv.split("=", 1) for kv in header.group(1).split(" | ") if "=" in kv)
    meta = {k.strip(): v.strip() for k, v in meta.items()}
    folder = rel.split("/")[0] if "/" in rel else ""
    if meta.get("key") and folder and meta["key"] != folder:
        add("ERROR", "archive", f"{rel}: header key={meta['key']} but the file is in folder {folder}/")
    if meta.get("date") and not p.name.startswith(meta["date"]):
        add("ERROR", "archive", f"{rel}: header date={meta['date']} does not match the filename date")
    if row_label and meta.get("archetype") and meta["archetype"] != row_label:
        add("ERROR", "archive", f"{rel}: header archetype={meta['archetype']} but the shard row says {row_label}")
    fol = meta.get("follows", "-")
    if fol not in {"-", "", "none"} and fol.split("/")[-1] not in all_names:
        add("WARN", "archive", f"{rel}: follows={fol} not found in the archive")


def check_profiles(today: dt.date) -> None:
    for prof in sorted(SHARDS.glob("*.profile.md")):
        text = read(prof, "archive")
        if text is None:
            continue
        scan_banned(text, f"by-repo/{prof.name}", "archive")
        front = dict(re.findall(r"^(\w+):\s*(.*)$", text.split("---")[1] if text.startswith("---") else "",
                                re.M))
        missing = [k for k in PROFILE_KEYS if not front.get(k)]
        if missing:
            add("ERROR", "archive", f"profile {prof.name}: missing field(s) {', '.join(missing)}")
        key = prof.name[: -len(".profile.md")]
        if front.get("key") and front["key"] != key:
            add("ERROR", "archive", f"profile {prof.name}: key={front['key']} does not match the filename")
        if not (SHARDS / f"{key}.tsv").exists():
            add("WARN", "archive", f"profile {prof.name}: no shard {key}.tsv")
        try:
            age = (today - dt.date.fromisoformat(front.get("derived", ""))).days
            if age > PROFILE_MAX_AGE_DAYS:
                add("WARN", "archive", f"profile {prof.name} is {age} days old, past the {PROFILE_MAX_AGE_DAYS}-day "
                                       f"ceiling (§2.9): re-derive it even if its stamps still match")
        except ValueError:
            add("WARN", "archive", f"profile {prof.name}: derived date missing or invalid")
        ul = USER_LEVEL_RE.search(text)
        if ul and user_level_problem(ul) == "is a path":
            add("WARN", "archive", f"profile {prof.name}: user-level is a path; "
                                   f"report present|unreadable|none, never a path (LOCK-UL)")
        elif ul:
            add("WARN", "archive", f"profile {prof.name}: user-level {user_level_problem(ul)}: "
                                   f"run /genprompt:profile in that repo to re-derive the card")
        # card-by-tool (1.4.1): archive.py --card writes `<file>@unverified (git unavailable)` when
        # git is missing or the path is no work tree (and @untracked / @missing for a file with no
        # commit). Those stamps are honest and never match Step 2's check, so they are not a WARN.
        if not re.search(STAMP_OK, front.get("stamp", "")):
            add("WARN", "archive", f"profile {prof.name}: stamp is not <file>@<sha> (cannot be checked)")


def measure_header(stats: dict, fields: str) -> None:
    """Count the E-05 fields of one v3 header. Files without them are counted, never flagged."""
    meta = {k.strip(): v.strip() for k, v in (kv.split("=", 1) for kv in fields.split(" | ") if "=" in kv)}
    version = meta.get("plugin") or ""
    stats["plugin"][version if not version or VERSION_RE.fullmatch(version) else "other"] += 1
    if not any(meta.get(k) for k in HEADER_OPTIONAL if k != "plugin"):      # the tool's, not the model's
        stats["unmeasured"] += 1
        return
    stats["measured"] += 1
    stats["via"][meta.get("via") or "(missing)"] += 1
    stats["lock"][meta.get("lock") or "(missing)"] += 1
    if meta.get("landed"):
        stats["landed"][meta["landed"]] += 1
    flags = meta.get("flags") or "-"
    for f in (flags.split() if flags != "-" else []):
        stats["flags"][f] += 1
    if meta.get("sent"):
        stats["sent"]["declined" if meta["sent"] == SENT_COPY else "sent"] += 1


def measure_lines(stats: dict) -> list[str]:
    """The stats block: via, lock outcome (with the correction rate) and flag use."""
    n, old = stats["measured"], stats["unmeasured"]
    out = [f"Measured (flags/via/lock in the header): {n} file(s); {old} older file(s) predate the fields"]
    if not n:
        return out
    out.append("    via:   " + ", ".join(f"{k} {stats['via'][k]}" for k in (*VIA_VALUES, "(missing)")
                                     if stats["via"][k]) +
               "".join(f", {k} {v} (unknown)" for k, v in stats["via"].items()
                       if k not in VIA_VALUES and k != "(missing)"))
    lk = stats["lock"]
    waited = lk["accepted"] + lk["corrected"]
    rate = f"{100 * lk['corrected'] / waited:.0f}% of {waited} confirmed locks" if waited else "no confirmed locks yet"
    out.append("    lock:  " + ", ".join(f"{k} {lk[k]}" for k in (*LOCK_VALUES, "(missing)") if lk[k]) +
               "".join(f", {k} {v} (unknown)" for k, v in lk.items() if k not in LOCK_VALUES and k != "(missing)") +
               f"; correction rate {rate}")
    out.append("    flags: " + ", ".join(f"{f} {stats['flags'][f]}/{n}" for f in STAT_FLAGS) +
               "".join(f", {f} {c}/{n}" for f, c in sorted(stats["flags"].items()) if f not in STAT_FLAGS))
    landed = stats.get("landed") or Counter()
    if landed:                                  # IMP-09: how the followed prompts landed
        judged = landed["yes"] + landed["partial"] + landed["no"]
        first = f"{100 * landed['yes'] / judged:.0f}% landed" if judged else "none judged yet"
        out.append("    landed: " + ", ".join(f"{k} {landed[k]}" for k in LANDED_VALUES if landed[k]) +
                   f"; first pass {first} (of {judged} follow-ups)")
    plugin = stats.get("plugin") or Counter()
    if any(plugin):                             # 1.9.0: records per plugin version, oldest first
        versions = sorted((v for v in plugin if v not in ("", "other")),
                          key=lambda v: [int(x) for x in re.findall(r"\d+", v)])
        out.append("    plugin: " + ", ".join(f"{v} {plugin[v]}" for v in versions + ["other"] if plugin[v]) +
                   f"; {plugin['']} without the field")
    sent = stats.get("sent") or Counter()
    if sent:
        out.append(f"    send:  sent {sent['sent']}, declined {sent['declined']} (of "
                   f"{sent['sent'] + sent['declined']} --send request(s); declined = kept copy/paste)")
    return out


def check_archive(letters_by_word: dict[str, str]) -> dict:
    stats: dict = {"rows": Counter(), "arche": Counter(), "latest": {}, "files": 0,
                   "via": Counter(), "lock": Counter(), "flags": Counter(), "sent": Counter(),
                   "landed": Counter(), "plugin": Counter(), "measured": 0, "unmeasured": 0}
    if not SHARDS.is_dir():
        stats["empty"] = True       # a fresh install: nothing archived yet is not an error
        return stats
    referenced: dict[Path, str | None] = {}
    v3_files: set[Path] = set()
    for shard in sorted(SHARDS.glob("*.tsv")):
        key = shard.stem
        if key != key.lower():
            add("ERROR", "archive", f"shard key not lowercase: {shard.name}")
        for ln, fields, is_v3, raw in shard_rows(shard):
            where = f"{shard.name}:{ln}"
            stats["rows"][key] += 1
            date = fields[0] if fields else ""
            if DATE_RE.match(date):
                stats["latest"][key] = max(stats["latest"].get(key, ""), date)
            if len(fields) >= 2:
                for tok in re.findall(r"[A-Za-z]+", fields[1]):
                    letter = tok if tok in letters_by_word.values() else letters_by_word.get(tok.lower())
                    stats["arche"][letter or ("none" if tok == "none" else "other")] += 1
            file_field = fields[3] if len(fields) >= 4 else ""
            if not is_v3:
                file_field = next((f for f in fields if f.endswith(".md")), file_field)
            target = resolve_row_file(key, file_field, is_v3)
            if target is not None:
                if target.is_file():
                    rp = target.resolve()
                    referenced.setdefault(rp, fields[1] if is_v3 and len(fields) > 1 else None)
                    if is_v3:
                        v3_files.add(rp)
                else:
                    add("ERROR", "archive", f"{where}: row points to a missing file: {file_field}")
            sev = "ERROR" if is_v3 else "INFO"
            if len(fields) != 5:
                add(sev, "archive", f"shard fields != 5: {where} ({len(fields)} fields)")
                continue
            task = fields[4]
            if len(task) > TASK_CAP:
                add(sev, "archive", f"task over {TASK_CAP} chars: {where} ({len(task)})")
            if "—" in raw or "·" in raw:
                add(sev, "archive", f"em-dash or middle dot in row: {where}")
            if not is_v3:
                continue
            label, slug, fref = fields[1], fields[2], fields[3]
            if not DATE_RE.match(date):
                add("ERROR", "archive", f"{where}: date {shown(date)} is not YYYY-MM-DD")
            if not LABEL_RE.match(label):
                add("ERROR", "archive", f"{where}: archetype label {shown(label)} is not letters joined by + (or 'none')")
            if not SLUG_RE.match(slug):
                add("ERROR", "archive", f"{where}: slug {shown(slug)} is not lowercase kebab-case (max 60)")
            if label == "none" and fref != "-":
                add("ERROR", "archive", f"{where}: a status row must have file '-'")
            if label != "none" and not FILE_RE.match(fref):
                add("ERROR", "archive", f"{where}: file {shown(fref)} is not <date>-<cmd>[+<cmd>]-<slug>.md")
            if not task:
                add("ERROR", "archive", f"{where}: empty task")
            if "|" in task:
                add("ERROR", "archive", f"{where}: '|' inside the task text")

    for folder in sorted(p for p in ARCHIVE.iterdir() if p.is_dir() and p.name != "by-repo"):
        if folder.name.startswith("."):
            continue
        if folder.name != folder.name.lower():
            add("ERROR", "archive", f"folder key not lowercase: {folder.name}")
        if not (SHARDS / f"{folder.name}.tsv").exists():
            add("ERROR", "archive", f"folder with no shard: {folder.name}")
    prompt_files = [p for p in ARCHIVE.rglob("*.md")
                    if p.name not in {"README.md", "INDEX.md"} and "by-repo" not in p.parts
                    and not any(part.startswith(".") for part in p.relative_to(ARCHIVE).parts)]
    stats["files"] = len(prompt_files)
    all_names = {p.name for p in prompt_files}
    for p in prompt_files:
        rp = p.resolve()
        rel = p.relative_to(ARCHIVE).as_posix()
        text = read(p, "archive")
        if text is None:
            continue
        first = text.splitlines()[:1]
        header = V3_HEADER_RE.match(first[0]) if first else None
        in_folder = "/" in rel
        dated_v3 = in_folder and p.name[:10] >= V3_START and bool(DATE_RE.match(p.name[:10]))
        is_v3 = header is not None or rp in v3_files or dated_v3
        if header is not None:
            measure_header(stats, header.group(1))
        if rp not in referenced:
            add("ERROR" if is_v3 else "INFO", "archive", f"file with no shard row: {rel}")
        if is_v3:
            check_prompt_file(p, rel, header, referenced.get(rp), all_names)
        elif not first or not first[0].startswith("<!-- genprompt"):
            add("INFO", "archive", f"legacy file without line-1 header: {rel}")
    check_profiles(dt.date.today())
    return stats


def outcomes_report(since: str | None = None, repo: str | None = None) -> int:
    """--archive --outcomes (U4, 1.10.0): read-only signals per dominant archetype x plugin version,
    aggregates only. A follow-up's `landed` word, and an `| Amends |` or `| Re-issues |` row in its
    §4.1 table (or the older `| Follows | Amends …`), count against the prompt they name; the 1.9.0
    record WARNs (archive.py's own checks, and the lint's decision-source) only on records that carry
    `plugin`. A row whose file is missing or whose checks fail is skipped and counted. Repo names stay
    out unless --repo names one. A same-target redo proxy was tried and left out: on a labelled
    archive most of its hits were parallel lanes, not redos."""
    if not SHARDS.is_dir():
        say(f"Outcomes: no archive yet at {ARCHIVE} (the first archived prompt creates it)")
        return 0
    spec = importlib.util.spec_from_file_location("genprompt_archive", HOME / "tools" / "archive.py")
    arc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(arc)
    cmds = cmd_map()
    letter_of = {c: x for x, c in cmds.items()}

    def outcome_of(text: str, meta: dict, label: str, path: Path) -> dict:
        first = re.findall(r"[A-Za-z]+", label)[:1]
        dom = next((t if t in cmds else letter_of.get(t.lower(), "other") for t in first), "other")
        version = meta.get("plugin") or "-"
        blocks = fences(text)
        block = "\n".join(max(blocks, key=lambda b: len(b[3]))[3]) if blocks else ""
        warns: list[str] = []
        if meta.get("plugin"):
            warns = [c for c, s, _d in lint_prompt(text) if c == "decision-source" and s == WARN]
            p = {k: meta.get(k) for k in ("follows", "landed", "flags")}
            warns += [c for c, _s, _d in arc.record_checks(text, p, path)]
        head = "\n".join(text.splitlines()[:blocks[0][1]]) if blocks else text     # §4.1 sits above the block
        chain = re.search(r"^\|\s*(?:Amends|Re-issues)\s*\|([^|\n]*)"
                          r"|^\|\s*Follows\s*\|\s*(?:Amends|Re-issues)\b([^|\n]*)", head, re.M)
        named = re.search(r"[\w.+/\\-]+\.md", chain.group(1) or chain.group(2) or "") if chain else None
        return {"group": (dom, version if version == "-" or VERSION_RE.fullmatch(version) else "other"),
                "follows": meta.get("follows", "-"), "landed": meta.get("landed"), "warns": warns,
                "amends": (named.group(0) if named else meta.get("follows", "-")) if chain else None,
                "assumed": len(re.findall(r"\bASSUMED:\s*\S", block)), "unverified": block.count("[UNVERIFIED]")}

    recs: dict[tuple[str, str], dict] = {}
    skipped: dict[str, Counter] = {}        # per key: broken rows, missing or unreadable files
    failed = 0
    for shard in sorted(SHARDS.glob("*.tsv")):
        key = shard.stem
        for _ln, fields, is_v3, _raw in shard_rows(shard):
            if fields[1:2] == ["none"] or (fields[:1] and fields[0] < (since or "")):
                continue
            ref = (fields[3] if len(fields) > 3 else "") if is_v3 else next((f for f in fields if f.endswith(".md")), "")
            if not DATE_RE.match(fields[0]):    # the row does not split into its fields
                skipped.setdefault(key, Counter())["broken"] += 1
                continue
            path = resolve_row_file(key, ref, is_v3)
            text = read(path, "archive") if path and path.is_file() else None
            if text is None:                    # no file named, or it is missing or unreadable
                skipped.setdefault(key, Counter())["file"] += 1
                continue
            if (key, path.name) in recs:
                continue
            meta = parse_header(text.split("\n", 1)[0])[0] or {}
            if repo and repo.lower() not in (key, meta.get("repo", "").lower()):
                continue
            try:
                recs[(key, path.name)] = outcome_of(text, meta, fields[1], path)
            except Exception:  # noqa: BLE001 - one odd old file is skipped and counted, never the report
                failed += 1
    groups: dict[tuple[str, str], Counter] = {}
    for (key, _name), r in recs.items():
        groups.setdefault(r["group"], Counter()).update(
            prompts=1, assumed=r["assumed"], unverified=r["unverified"], warns=len(r["warns"]))

    def parent(ref: str | None, key: str) -> dict | None:
        parts = (ref or "-").replace("\\", "/").split("/")
        return recs.get((parts[-2] if len(parts) > 1 else key, parts[-1]))

    for (key, _name), r in recs.items():
        judged = parent(r["follows"], key) if r["landed"] in ("yes", "partial", "no") else None
        if judged:
            groups[judged["group"]].update(judged=1, bad=r["landed"] != "yes")
        if r["amends"] and (named := parent(r["amends"], key)):
            groups[named["group"]].update(amended=1)
    # --repo by key or by display name: a repo's skipped rows count once any of its records matched
    keys = {k for k, _n in recs} | ({repo.lower()} if repo else set(skipped))
    lost = sum((skipped.get(k, Counter()) for k in keys), Counter())
    why = [f"{n} {what}" for n, what in ((lost["broken"], "broken row(s)"),
                                          (lost["file"], "row(s) whose file is missing or unreadable"),
                                          (failed, "record(s) whose checks failed")) if n]
    say(f"Outcomes (read-only; per dominant archetype x plugin version): {len(recs)} prompt(s), "
        + (f"repo {repo}" if repo else "all repos, names left out (--repo <name> shows one)")
        + (f", since {since}" if since else "") + ("; skipped: " + ", ".join(why) if why else ""))
    say("Lower bound: fixes typed into a worker chat never reach the archive, so the >= figure is a floor.")
    say("amended: a later prompt's Amends or Re-issues row names it, mostly a mid-run ruling; a repair sent "
        "as a new prompt has no such row, so this is not a repair rate.")
    say("landed no includes a parent still running when it was followed.")
    widths = (16, 7, 7, 17, 11, 15, 11, 16)
    say("  " + "  ".join(h.ljust(w) for h, w in zip(("archetype", "plugin", "prompts", "landed no/partial",
                                                     "amended/100", "record WARN/100", "ASSUMED/100",
                                                     "[UNVERIFIED]/100"), widths)).rstrip())

    def per100(n: int, of: int) -> str:
        return f"{100 * n / of:.1f}"

    def order(g: tuple[str, str]) -> tuple:
        return (len(g[0]), g[0], g[1] != "-", [int(x) for x in re.findall(r"\d+", g[1])], g[1])

    for g in sorted(groups, key=order):
        c = groups[g]
        cells = (f"{g[0]} {cmds.get(g[0], '')}".strip(), g[1], str(c["prompts"]),
                 f"{c['bad']} of {c['judged']}" if c["judged"] else "-", ">=" + per100(c["amended"], c["prompts"]),
                 per100(c["warns"], c["prompts"]) if g[1] != "-" else "-",
                 per100(c["assumed"], c["prompts"]), per100(c["unverified"], c["prompts"]))
        say("  " + "  ".join(v.ljust(w) for v, w in zip(cells, widths)).rstrip())
    kinds = Counter(w for r in recs.values() for w in r["warns"])
    if any(r["group"][1] != "-" for r in recs.values()):
        say("  record WARN by kind (records with plugin= only): "
            + ", ".join(f"{k} {kinds[k]}" for k in ("decision-source", "landed", "one-reason", "copied", "record")
                        if kinds[k] or k != "record"))
    return 0


# ---------------------------------------------------------------------------------------------
# --suggest-fixes: a PRINT-ONLY repair plan for the --archive ERRORs (and legacy label drift).
# It reads exactly what --archive reads and writes nothing, ever. A fix is "derivable" only when
# the correct value follows from the archive itself (the file's line-1 header, the shard row, a
# file that exists); everything else is "manual" and no content is invented.
# ---------------------------------------------------------------------------------------------
FILE_MSG = re.compile(r"^(?P<rel>[^:]+\.md): (?P<rest>.*)$")
ROW_MSG = re.compile(r"^(?:(?:shard fields != 5|task over \d+ chars|em-dash or middle dot in row): )?"
                     r"(?P<shard>[a-z0-9-]+\.tsv):(?P<ln>\d+)(?:: (?P<rest>.*)| \(.*\))?$")


SECRET_FIX = ("no automatic fix: the {what} holds a likely secret. Remove it by hand (a remote URL without "
              "its user:token@ part), and rotate it if it was real.")


def fit_task(task: str) -> str:
    """The shard-row form of a task (§10.3): no '|', '·', em-dash or newline, at most TASK_CAP."""
    for bad, good in (("\n", " "), ("|", "/"), ("·", "-"), ("—", "-")):
        task = task.replace(bad, good)
    return clip(task, TASK_CAP)


def file_meta(p: Path) -> dict[str, str] | None:
    text = read(p, "archive") if p.is_file() else None
    first = text.splitlines()[0] if text else ""
    meta, problems = parse_header(first)
    return meta if meta is not None and not problems else None


def now_line(p: Path) -> str | None:
    """The task as the prompt states it: the NOW: line inside the fenced block, whole (fit_task cuts it
    after the caller has checked it for a secret)."""
    text = read(p, "archive") or ""
    blocks = fences(text)
    if not blocks:
        return None
    body = max(blocks, key=lambda b: len(b[3]))[3]
    for ln in body:
        m = re.match(r"^\s*NOW:\s*(.+)$", ln)
        if m:
            return m.group(1).strip()
    return None


def shard_path_line(key: str) -> str | None:
    """The repo path for a shard header, from the first prompt file in <key>/ with a valid header."""
    for p in sorted((ARCHIVE / key).glob("*.md")) if (ARCHIVE / key).is_dir() else []:
        meta = file_meta(p)
        if meta and meta.get("path"):
            return meta["path"]
    return None


def name_parts(name: str) -> tuple[str, str, str] | None:
    """(date, cmds, slug) from <date>-<cmd>[+<cmd>]-<slug>.md."""
    m = re.match(r"^(\d{4}-\d{2}-\d{2})-([a-z]+(?:\+[a-z]+)*)-([a-z0-9-]+)\.md$", name)
    return m.groups() if m else None


def plan_row(shard: str, ln: int, msgs: list[str], cmd_by_letter: dict[str, str]) -> dict:
    path = SHARDS / shard
    lines = (read(path, "archive") or "").splitlines()
    raw = lines[ln - 1] if 0 < ln <= len(lines) else ""
    sep = shard_separator(lines)
    f = split_row(raw, sep)
    key = shard[:-4]
    item = {"where": f"by-repo/{shard}:{ln}", "errors": msgs, "before": raw, "kind": "manual"}
    # R-lint-4 R1: a row written before 1.12.0 was never checked for a secret. Checked whole, it gets no
    # automatic fix, so no cut of it is shown and --apply never writes one.
    if secret_hits(raw):
        del item["before"]
        item.update(cls="row holds a likely secret", fix=SECRET_FIX.format(what="row"))
        return item

    if any(m.startswith("shard fields != 5") for m in msgs):
        tab = raw.split("\t")
        if len(tab) == 5 and LABEL_RE.match(tab[1].strip()) and (tab[3].strip().endswith(".md") or tab[3].strip() == "-"):
            item.update(kind="derivable", cls="tab-separated row in a ' | ' shard",
                        after=" | ".join(x.strip() for x in tab))
        else:
            item.update(cls="foreign row (not a genprompt row)",
                        fix="this row was not written by genprompt (its fields are not date, letters, slug, "
                            "file, task). Move it out of the shard, for example into a note, or delete it.")
        return item

    if len(f) != 5:
        item.update(cls="unparseable row", fix="the row does not split into 5 fields; rewrite it by hand.")
        return item
    date, label, slug, fref, task = f
    new = list(f)
    notes, manual, classes = [], [], []
    if label == "none" and fref != "-":
        if fref in {"none", "(none)", ""}:
            new[3] = "-"
            classes.append("status row file")
            notes.append("status row: file 'none' becomes '-'")
        else:
            meta = file_meta(ARCHIVE / key / fref)
            if meta:
                new[1] = meta["archetype"]
                classes.append("status row with a file")
                notes.append(f"label 'none' becomes {meta['archetype']} (from the file's line-1 header)")
            else:
                manual.append("a status row names a file that does not exist or has no header: either set "
                              "the file to '-' (a status row) or restore the file")
    if label != "none" and fref == "-":
        hits = sorted((ARCHIVE / key).glob(f"{date}-*-{slug}.md")) if (ARCHIVE / key).is_dir() else []
        if len(hits) == 1:
            new[3] = hits[0].name
            classes.append("prompt row without a file")
            notes.append("file '-' becomes the one archived file with this date and slug")
        elif task.lower().startswith("status:"):
            new[1] = "none"
            classes.append("prompt row without a file")
            notes.append("a 'status:' task with no file is a status row: label becomes 'none'")
        else:
            manual.append(f"label {label} with no file: either it is a status row (label 'none', task "
                          f"'status: …') or its prompt file is missing; only you know which")
    if any(m.startswith(("task over", "em-dash or middle dot")) or "'|' inside the task" in m for m in msgs):
        fitted = fit_task(task)
        if fitted != task:
            new[4] = fitted
            classes.append("task too long")
            notes.append(f"task shortened to {len(fitted)} characters / separators replaced (the detail stays in the file)")
    handled = ("task over", "em-dash", "row points to a missing file", "a status row must have", "file '-' is not",
               "'|' inside")
    other = [m for m in msgs if not any(h in m for h in handled)]
    manual += [f"no automatic fix: {m}" for m in other]
    if manual or not notes:
        item.update(cls="row needs a decision", fix="; ".join(manual or ["no automatic fix known"]))
        if notes:
            item["partial"] = notes
        return item
    item.update(kind="derivable", cls=" + ".join(dict.fromkeys(classes)),
                after=(" | " if sep != "\t" else "\t").join(new), notes=notes)
    return item


def plan_file(rel: str, msgs: list[str], cmd_by_letter: dict[str, str], rows_by_file: dict) -> dict:
    p = ARCHIVE / rel
    key = rel.split("/")[0] if "/" in rel else ""
    item = {"where": rel, "errors": msgs, "kind": "manual"}
    text = read(p, "archive") or ""
    lines = text.splitlines()
    m0 = msgs[0]
    if m0.startswith("file with no shard row"):
        meta = file_meta(p)
        parts = name_parts(p.name)
        task = now_line(p)
        if task and secret_hits(task):                      # R-lint-4 R1, as in plan_row
            item.update(cls="file with no shard row", fix=SECRET_FIX.format(what="prompt's NOW: line"))
            return item
        task = fit_task(task) if task else task
        if meta and parts and task and key:
            row = " | ".join([meta["date"], meta["archetype"], parts[2], p.name, task])
            shard = SHARDS / f"{key}.tsv"
            where = f"append below the last line of by-repo/{key}.tsv" if shard.exists() else \
                f"create by-repo/{key}.tsv with the three §10 header lines (path: {meta.get('path')}), then"
            item.update(kind="derivable", cls="file with no shard row", fix=f"{where}:", after=row,
                        notes=["task taken from the prompt's NOW: line"])
        else:
            why = "no valid line-1 header" if not meta else "no NOW: line to take the task from" if not task \
                else "the filename is not <date>-<cmd>-<slug>.md"
            item.update(cls="file with no shard row", fix=f"write its shard row by hand ({why}).")
            if meta and parts:
                item["after"] = " | ".join([meta["date"], meta["archetype"], parts[2], p.name,
                                            "<the task in one line, 200 characters at most>"])
        return item
    if "no self-check table" in m0 or "no fenced prompt" in m0 or "the full prompt is missing" in m0:
        cls = "no self-check table" if "self-check" in m0 else "no fenced prompt" if "no fenced" in m0 else "stub prompt"
        item.update(cls=cls, fix="cannot be repaired automatically (the missing content is not in the archive); "
                                 "leave it as a flagged record, or move it to ~/.genprompt/history/ with its row.")
        return item
    if "3-backtick outer fence" in m0:
        blocks = fences(text)
        outer = max(blocks, key=lambda b: len(b[3])) if blocks else None
        item.update(cls="3-backtick outer fence", fix="cannot be repaired automatically: the nested fence closed the "
                    "outer one, so where the prompt really ends is a judgement. Change the outer fence to 4 "
                    f"backticks by hand (it opens at line {outer[1] + 1 if outer else '?'}).")
        return item
    if "v3 file without the line-1 header" in m0:
        row = rows_by_file.get(p.name)
        path_ = shard_path_line(key) if key else None
        parts = name_parts(p.name)
        if row and parts and path_:
            repo = Path(path_.replace("\\", "/")).name
            hdr = (f"<!-- genprompt v3: key={key} | repo={repo} | path={path_} | date={parts[0]} | "
                   f"archetype={row[1]} | follows=- -->")
            item.update(kind="derivable", cls="missing line-1 header", fix="insert as the new line 1:", after=hdr,
                        notes=["from the shard row and the shard's path; follows is unknown, so '-'"])
        else:
            item.update(cls="missing line-1 header", fix="write the line-1 header by hand (no shard row or path to derive it from).")
        return item
    m = re.search(r"header date=(\S+) does not match the filename date", m0)
    if m:
        row = rows_by_file.get(p.name)
        fdate = p.name[:10]
        if row and row[0] == fdate and lines:
            item.update(kind="derivable", cls="header date vs filename", before=lines[0],
                        after=lines[0].replace(f"date={m.group(1)}", f"date={fdate}"),
                        notes=["the shard row agrees with the filename date"])
        else:
            item.update(cls="header date vs filename", fix="the header, filename and shard row disagree; decide which date is right.")
        return item
    item.update(cls="file needs a decision", fix="; ".join(f"no automatic fix: {x}" for x in msgs))
    return item


def plan_shard_header(shard: str, msg: str) -> dict:
    path = SHARDS / shard
    key = shard[:-4]
    lines = (read(path, "archive") or "").splitlines()
    head = []
    for ln in lines:
        if ln.strip() and not ln.startswith("#"):
            break
        head.append(ln)
    dates = [ln[:10] for ln in lines if ln.strip() and not ln.startswith("#")]
    path_ = shard_path_line(key)
    item = {"where": f"by-repo/{shard}", "errors": [msg], "kind": "manual", "cls": "shard header"}
    if dates and min(dates) >= V3_START and path_:
        item.update(kind="derivable", before="\n".join(head),
                    after=f"# genprompt shard: {key}  (path: {path_})\n"
                          "# Fields: date | archetype | slug | file | task (<=200 chars)\n# schema: v3",
                    fix=f"replace the {len(head)} comment line(s) at the top with:",
                    notes=["every row is dated on or after the v3 start, so it is a pure v3 shard (no marker needed)"])
    else:
        item["fix"] = "rows predate v3 or no path is known: write the legacy header and the marker by hand (§10.3)."
    return item


def legacy_label_drift(letters_by_word: dict[str, str]) -> list[tuple[str, str, str]]:
    """(where, before label, after label) for legacy rows whose label is a command word."""
    out = []
    for shard in sorted(SHARDS.glob("*.tsv")) if SHARDS.is_dir() else []:
        for ln, fields, is_v3, _raw in shard_rows(shard):
            if is_v3 or len(fields) < 2 or LABEL_RE.match(fields[1]):
                continue
            words = re.split(r"\s*\+\s*", fields[1].strip())
            letters = [w if w in letters_by_word.values() else letters_by_word.get(w.lower()) for w in words]
            if all(letters):
                out.append((f"by-repo/{shard.name}:{ln}", fields[1], "+".join(letters)))
    return out


def suggest_fixes(apply: bool = False, yes: bool = False) -> int:
    """Print the repair plan. Reads only, unless `apply` (IMP-02): then, after a typed yes or `yes`,
    the derivable shard fixes are written, each shard snapshot first. Always exit 0."""
    cmd_by_letter = cmd_map()
    letters_by_word = {cmd: letter for letter, cmd in cmd_by_letter.items()}
    stats = check_archive(letters_by_word)
    errors = [msg for sev, _area, msg in findings if sev == "ERROR"]
    if stats.get("empty"):
        say(f"No archive at {shown_home(ARCHIVE)}: nothing to fix.")
        return 0
    rows_by_file: dict[str, list[str]] = {}
    for shard in sorted(SHARDS.glob("*.tsv")):
        for _ln, fields, _v3, _raw in shard_rows(shard):
            if len(fields) == 5 and fields[3].endswith(".md"):
                rows_by_file.setdefault(fields[3].split("/")[-1], fields)
    findings.clear()            # shard_rows() above re-added structural findings; the plan uses `errors`

    by_row: dict[tuple[str, int], list[str]] = {}
    by_file: dict[str, list[str]] = {}
    plans, unclassified = [], []
    for msg in errors:
        if msg.startswith("file with no shard row: "):
            by_file.setdefault(msg.split(": ", 1)[1], []).insert(0, msg)
            continue
        m = ROW_MSG.match(msg)
        if m:
            by_row.setdefault((m.group("shard"), int(m.group("ln"))), []).append(msg)
            continue
        m = re.match(r"^(?P<shard>[a-z0-9-]+\.tsv): (no '# schema:' header line|legacy shard must contain.*)$", msg)
        if m:
            plans.append(plan_shard_header(m.group("shard"), msg) if "no '# schema:'" in msg else
                         {"where": f"by-repo/{m.group('shard')}", "errors": [msg], "kind": "manual",
                          "cls": "shard marker", "fix": "fix the '# --- v3 ---' marker by hand (§10.3)."})
            continue
        m = FILE_MSG.match(msg)
        if m:
            by_file.setdefault(m.group("rel"), []).append(msg)
            continue
        unclassified.append(msg)
    plans += [plan_row(s, ln, msgs, cmd_by_letter) for (s, ln), msgs in sorted(by_row.items())]
    # one plan per file ERROR: a file with no shard row may also lack its self-check, and each
    # needs its own verdict
    plans += [plan_file(rel, [msg], cmd_by_letter, rows_by_file)
              for rel, msgs in sorted(by_file.items()) for msg in msgs]
    plans += [{"where": "-", "errors": [m], "kind": "manual", "cls": "other", "fix": "no automatic fix known."}
              for m in unclassified]

    say("genprompt doctor --suggest-fixes --apply: the plan first; only the derivable shard fixes are "
        "written, after your yes and a snapshot." if apply else
        "genprompt doctor --suggest-fixes: a PRINT-ONLY plan. Nothing has been or will be written.")
    say(f"Archive: {shown_home(ARCHIVE)}")
    say(f"BACK UP FIRST: copy the whole {shown_home(GENPROMPT_HOME)} folder to a dated folder such as "
        f"{shown_home(GENPROMPT_HOME)}-backup-{dt.date.today().isoformat()} before applying anything.")
    say()
    for kind in ("derivable", "manual"):
        group = [x for x in plans if x["kind"] == kind]
        say(f"== {kind.upper()} ({len(group)}) ==")
        for x in group:
            say(f"[{kind}] {x['cls']}  {x['where']}")
            for e in x["errors"]:
                say(f"    error:  {e}")
            if x.get("fix"):
                say(f"    fix:    {x['fix']}")
            for n in x.get("notes", []) + x.get("partial", []):
                say(f"    note:   {n}")
            if "before" in x and kind == "derivable":
                for i, b in enumerate(x["before"].splitlines() or [""]):
                    say(f"    {'before:' if i == 0 else '       '} {b}")
            if "after" in x:
                for i, a in enumerate(x["after"].splitlines()):
                    say(f"    {'after: ' if i == 0 else '       '} {a}")
        say()
    drift = legacy_label_drift(letters_by_word)
    say(f"== LEGACY LABEL DRIFT (INFO, optional; derivable) : {len(drift)} row(s) ==")
    say("    Legacy rows whose label is a command word; the letter form is derivable. §10.5: normalise "
        "shard rows only with a snapshot in ~/.genprompt/history/ first.")
    for where, before, after in drift if VERBOSE else []:
        say(f"    {where}: {before} -> {after}")
    if drift and not VERBOSE:
        say("    (add --verbose to list them)")
    say()
    covered = sum(len(x["errors"]) for x in plans)
    per = Counter((x["cls"], x["kind"]) for x in plans)
    say("Summary")
    say(f"  doctor --archive ERRORs: {len(errors)}; covered by this plan: {covered}")
    say(f"  fixes: {sum(1 for x in plans if x['kind'] == 'derivable')} derivable, "
        f"{sum(1 for x in plans if x['kind'] == 'manual')} manual "
        f"(a fix can cover several ERRORs on one row or file)")
    for (cls, kind), n in sorted(per.items(), key=lambda kv: (kv[0][1], -kv[1], kv[0][0])):
        say(f"    {kind:9} {n:4}  {cls}")
    say(f"  legacy label drift (INFO, optional): {len(drift)} row(s)")
    if apply:
        return apply_fixes(plans, yes)
    return 0


def shard_edits(plans: list[dict]) -> tuple[dict[str, list[dict]], list[dict]]:
    """The derivable fixes that touch a shard only ({shard file: plans}), and the rest, which apply
    leaves alone: a prompt file is never edited (guide/06-library.md §10.5; PLAN 22.2 #12)."""
    edits: dict[str, list[dict]] = {}
    other = []
    for x in plans:
        if x["kind"] != "derivable":
            continue
        if x["where"].startswith("by-repo/"):
            edits.setdefault(x["where"][len("by-repo/"):].split(":")[0], []).append(x)
        elif x["cls"] == "file with no shard row" and "/" in x["where"]:
            edits.setdefault(x["where"].split("/")[0] + ".tsv", []).append(x)
        else:
            other.append(x)
    return edits, other


def apply_shard(path: Path, fixes: list[dict]) -> list[str]:
    """Rewrite one shard with its fixes, under the archive write lock. A row whose text changed since
    the plan was made is skipped. Returns one line per change or skip."""
    out = []
    with file_lock(path.with_name(path.name + ".lock")):
        lines = path.read_text(encoding="utf-8").split("\n") if path.exists() else []
        appended = []
        for x in fixes:
            if x["cls"] == "file with no shard row":
                if x["after"] not in lines:
                    appended.append(x["after"])
                    out.append(f"APPENDED  {path.name}: {quote(x['after'], 80)}")
                continue
            if x["where"].count(":") == 1 and x["where"].rsplit(":", 1)[1].isdigit():
                i = int(x["where"].rsplit(":", 1)[1]) - 1
                if 0 <= i < len(lines) and lines[i] == x["before"]:
                    lines[i] = x["after"]
                    out.append(f"FIXED     {x['where']}  ({x['cls']})")
                else:
                    out.append(f"SKIPPED   {x['where']}: the row changed since the plan was made")
                continue
            head = x["before"].split("\n")
            if lines[:len(head)] == head:
                lines[:len(head)] = x["after"].split("\n")
                out.append(f"FIXED     {x['where']}  ({x['cls']})")
            else:
                out.append(f"SKIPPED   {x['where']}: the header changed since the plan was made")
        while lines and lines[-1] == "":
            lines.pop()
        path.write_text("\n".join(lines + appended) + "\n", encoding="utf-8", newline="\n")
    return out


def apply_fixes(plans: list[dict], yes: bool) -> int:
    """IMP-02 (1.6.0): write the derivable shard fixes after a snapshot of each shard, only on a typed
    `yes` (or --yes). The user's own terminal step: /genprompt:doctor never passes --apply."""
    edits, other = shard_edits(plans)
    n = sum(len(v) for v in edits.values())
    say()
    say(f"APPLY: {n} derivable fix(es) to {len(edits)} shard(s); {len(other)} derivable fix(es) edit a "
        f"prompt file and are left alone; every manual fix is left alone.")
    if not n:
        return 0
    if not yes:
        if not sys.stdin.isatty():
            say("NOT APPLIED: --apply needs a typed yes, or --yes. Nothing was written.")
            return 0
        try:
            answer = input(f"Apply {n} derivable fix(es) to {len(edits)} shard(s)? Type yes: ").strip()
        except EOFError:
            answer = ""
        if answer != "yes":
            say("NOT APPLIED: nothing was written.")
            return 0
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    history = GENPROMPT_HOME / "history"
    history.mkdir(parents=True, exist_ok=True)
    for shard in sorted(edits):
        path = SHARDS / shard
        if path.exists():
            snap = history / f"{stamp}-{shard}"
            snap.write_bytes(path.read_bytes())
            say(f"SNAPSHOT  {snap.name}")
        try:
            for line in apply_shard(path, edits[shard]):
                say(line)
        except LockTimeout as exc:
            say(f"BUSY      {shard}: {exc}; nothing written to it")
    return 0


# --- BU-02: one write lock for every writer in the genprompt home -----------------------------------
# Used by archive.py (the shard), team.py (team state) and doctor's own --suggest-fixes --apply
# (IMP-02, 1.6.0); every other doctor mode writes nothing. It lives here because every tool already loads this module (archive.py:90-92),
# and a second home for shared code is how two copies of it appear.
LOCK_WAIT_S = 10.0          # how long a writer waits for a busy lock before giving up (writes nothing)
LOCK_RETRY_S = 0.001
LOCK_STALE_S = 60.0         # older than this, the lock is a crashed holder's: broken, with a WARN


class LockTimeout(Exception):
    """The lock stayed busy for the whole wait; the caller writes nothing."""


class FileLock:
    """Exclusive-create lock file (team-tool design 1.6; measured on Windows: 0 lost updates).
    The holder writes `<pid> <time>`; leaving the `with` block unlinks it, also on an exception,
    but only while the file still holds what this holder wrote. FileExistsError and PermissionError
    both mean busy, because Windows raises PermissionError while the holder is deleting the lock.
    A lock older than `stale` seconds is a crashed holder's. Breakers take `<lock>.break` one at a
    time and re-check the age under it, so two waiters never both break and both hold (BU-25 B-1);
    `warn` (default: one stderr line) is told of each break."""

    def __init__(self, lock: Path, wait: float = LOCK_WAIT_S, stale: float = LOCK_STALE_S, warn=None):
        self.lock, self.wait, self.stale = Path(lock), wait, stale
        self.warn = warn or (lambda msg: write(msg + "\n", err=True))
        self.token = ""

    def _age(self, now: float) -> float | None:
        try:
            return now - self.lock.stat().st_mtime
        except OSError:
            return None                                # gone: try to create it again

    def _text(self) -> str | None:
        try:
            return self.lock.read_text(encoding="ascii", errors="replace")
        except OSError:
            return None

    def break_stale(self) -> bool:
        """Remove the lock if it is stale, through the same serialized, text-checked break the
        writers use (team.py's sweep calls this; BU-31 N-2). True when it was removed."""
        import time
        age = self._age(time.time())
        return age is not None and age > self.stale and self._break_stale()

    def _break_stale(self) -> bool:
        """True when the stale lock was removed. One breaker at a time; the age is re-read under
        the break token, so a lock someone just broke and re-took is never removed again. The
        text read with the age must still be there at the unlink (BU-31 N-1): a live holder past
        the limit may let go and the next holder take the lock between the two."""
        import time
        brk = self.lock.with_name(self.lock.name + ".break")
        try:
            os.close(os.open(str(brk), os.O_CREAT | os.O_EXCL | os.O_WRONLY))
        except (FileExistsError, PermissionError):
            try:                                       # a breaker that crashed holding the token
                if time.time() - brk.stat().st_mtime > self.stale:
                    brk.unlink()
            except OSError:
                pass
            return False
        try:
            seen = self._text()
            age = self._age(time.time())
            if age is None:
                return True
            if age <= self.stale or seen is None or self._text() != seen:
                return False
            self.lock.unlink()
            self.warn(f"WARN  lock  broke a stale lock ({age:.0f} s old): {self.lock.name}")
            return True
        except OSError:
            return False                               # cannot remove it: wait, then time out
        finally:
            try:
                brk.unlink()
            except OSError:
                pass

    def __enter__(self) -> Path:
        import time
        self.lock.parent.mkdir(parents=True, exist_ok=True)
        deadline = time.monotonic() + self.wait
        while True:
            try:
                fd = os.open(str(self.lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except (FileExistsError, PermissionError) as exc:
                age = self._age(time.time())
                if age is not None and age > self.stale and self._break_stale():
                    continue
                if time.monotonic() >= deadline:
                    if not self.lock.exists():
                        raise LockTimeout(f"cannot create {self.lock.name} ({exc.strerror or exc}); "
                                          f"nothing written") from exc
                    raise LockTimeout(f"{self.lock.name} stayed busy for {self.wait:g} s; nothing written")
                time.sleep(LOCK_RETRY_S)
                continue
            # pid and time for a reader, plus random bytes: time.time() ticks every 15.6 ms on
            # Windows, so two holders in one process could otherwise write the same token.
            self.token = f"{os.getpid()} {time.time():.6f} {os.urandom(8).hex()}\n"
            try:
                os.write(fd, self.token.encode("ascii"))
            finally:
                os.close(fd)
            return self.lock

    def __exit__(self, *exc) -> bool:
        try:
            if self.lock.read_text(encoding="ascii") == self.token:     # still ours (BU-25 N-1)
                self.lock.unlink()
        except OSError:
            pass
        return False


def file_lock(lock: Path, wait: float = LOCK_WAIT_S, stale: float = LOCK_STALE_S, warn=None) -> FileLock:
    """`with doctor.file_lock(path):` holds the write lock at `path` (see FileLock)."""
    return FileLock(lock, wait, stale, warn)


def shown_home(p: Path) -> str:
    """A path as Setup prints it: ~/... under the user's home, so output pasted into an issue names
    no user. A home outside it (GENPROMPT_HOME set there) is the user's own choice and stays absolute."""
    up = user_home()
    try:
        return "~/" + p.relative_to(up).as_posix() if up else p.as_posix()
    except ValueError:
        return p.as_posix()


def windows_sh(git: str | None) -> str | None:
    """sh.exe where Git for Windows keeps it, for a doctor run outside Git Bash (only Git/cmd is on
    PATH by default): beside Claude Code's CLAUDE_CODE_GIT_BASH_PATH, then in bin or usr/bin up to
    three levels above git.exe (Git/cmd, Git/mingw64/bin), then Scoop's app folder above its shims."""
    cands = []
    bash = os.environ.get("CLAUDE_CODE_GIT_BASH_PATH", "").strip()
    if bash:
        cands.append(Path(bash).with_name("sh.exe"))
    if git:
        ups = list(Path(git).parents)[:3]
        cands += [up / sub / "sh.exe" for up in ups for sub in ("bin", "usr/bin")]
        cands.append(Path(git).parent.parent / "apps" / "git" / "current" / "bin" / "sh.exe")
    for c in cands:
        try:
            if c.is_file():
                return str(c)
        except OSError:
            continue
    return None


def setup_lines(home: Path | None = None, *, nt: bool = os.name == "nt") -> list[str]:
    """The Setup block: one line saying whether this machine is ready, then one `  fix:` line per
    problem. Advice only (no ERROR or WARN), and no subprocess, as in the rest of doctor: git and sh
    are PATH lookups. The Python floor is checked at the top of this file, before anything else runs.
    On Windows os.access sees only the read-only flag, not ACLs, so the home is never called writable
    there, only NOT writable when that flag is set."""
    import shutil
    home = GENPROMPT_HOME if home is None else home
    fixes = []
    git, sh = shutil.which("git"), shutil.which("sh")
    if sh is None and nt:
        sh = windows_sh(git)
    if git is None:
        fixes.append("git not found on PATH: install Git (on Windows, Git for Windows)")
    if sh is None:
        fixes.append("sh not found on PATH: genprompt's launcher runs with it; install Git for Windows "
                     "on Windows, a POSIX sh elsewhere")
    probe = home
    try:
        while not probe.exists() and probe.parent != probe:
            probe = probe.parent
        writable = os.access(probe, os.W_OK)
    except OSError:                         # a folder on the way that this user cannot search
        writable = False
    if not writable:
        state = "NOT writable"
        fixes.append(f"home {shown_home(home)} is not writable: make it writable, or set GENPROMPT_HOME "
                     f"to a folder you own")
    elif probe != home:
        state = "not created yet" + ("" if nt else ", writable")
    else:
        state = "exists" if nt else "writable"

    def there(name: str) -> bool:
        try:
            return (home / name).exists()
        except OSError:
            return False
    # hooks/run.sh's two switches, worded as team.py's guard_off (loading team.py would double a
    # doctor run's time; test_doctor holds the two equal). The words never name a switch.
    if os.environ.get("GENPROMPT_HOOKS", "") == "off":
        hooks = "off (set in the environment)"
    elif there("hooks-off"):
        hooks = "off (a file in the genprompt home)"
    else:
        hooks = "on"
    try:
        plugin = json.loads((HOME / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    except (OSError, ValueError, KeyError):
        plugin = "unknown"
    rules = "present" if there("local-rules.md") else "absent"
    line = (f"Setup: Python {'.'.join(map(str, sys.version_info[:3]))}, git {'yes' if git else 'MISSING'}, "
            f"sh {'yes' if sh else 'MISSING'}, home {shown_home(home)} ({state}), hooks {hooks}, "
            f"local-rules {rules}, plugin {plugin}")
    return [line] + [f"  fix: {f}" for f in fixes]


def main(argv: list[str]) -> int:
    global VERBOSE
    reconfigure = getattr(sys.stdout, "reconfigure", None)
    if callable(reconfigure):
        reconfigure(encoding="utf-8")
    if "--help" in argv or "-h" in argv:
        say((__doc__ or "usage: doctor.py [--suite] [--archive] [--verbose] | --prompt <file> | "
                         "--suggest-fixes | --help").strip())       # __doc__ is None under -OO
        return 0
    if argv and argv[0] == "--prompt":
        if len(argv) != 2:
            say("usage: doctor.py --prompt <archive file>")
            return 2
        return run_prompt_lint(argv[1])
    if "--suggest-fixes" in argv:
        extra = [a for a in argv if a not in ("--suggest-fixes", "--verbose", "--apply", "--yes")]
        if extra or ("--yes" in argv and "--apply" not in argv):
            say("usage: doctor.py --suggest-fixes [--verbose] [--apply [--yes]]")
            return 2
        VERBOSE = "--verbose" in argv
        return suggest_fixes(apply="--apply" in argv, yes="--yes" in argv)
    if "--outcomes" in argv:
        rest = [a for a in argv if a not in ("--outcomes", "--archive")]
        opts = dict(zip(rest[::2], rest[1::2]))
        if len(rest) % 2 or set(opts) - {"--since", "--repo"} or not DATE_RE.match(opts.get("--since", "2000-01-01")):
            say("usage: doctor.py --archive --outcomes [--since <YYYY-MM-DD>] [--repo <name>]")
            return 2
        return outcomes_report(opts.get("--since"), opts.get("--repo"))
    allowed = {"--suite", "--archive", "--verbose"}
    unknown = [a for a in argv if a not in allowed]
    if unknown:
        say(f"unknown argument(s): {' '.join(unknown)}   usage: doctor.py [--suite] [--archive] [--verbose]"
            f" | doctor.py --prompt <file>")
        return 2
    VERBOSE = "--verbose" in argv
    say("\n".join(setup_lines()))
    scoped = {"--suite", "--archive"} & set(argv)
    run_suite = not scoped or "--suite" in scoped
    run_archive = not scoped or "--archive" in scoped
    stats = None
    letters_by_word: dict[str, str] = {}
    if run_suite:
        check_suite()
        check_release()
        check_tiers()
        check_bundle()
    if run_archive:
        try:
            bs = load_build_shims()
            letters_by_word = {cmd: letter for letter, cmd, *_ in bs.ARCHETYPES}
        except Exception:  # noqa: BLE001 - stats degrade gracefully; the suite check reports it
            letters_by_word = {}
        stats = check_archive(letters_by_word)
    for sev in ("ERROR", "WARN", "INFO"):
        for s, area, msg in findings:
            if s == sev:
                say(f"{sev:5}  [{area}] {msg}")
    errors = sum(1 for f in findings if f[0] == "ERROR")
    warns = sum(1 for f in findings if f[0] == "WARN")
    say()
    say(f"Summary: {errors} ERROR, {warns} WARN, {sum(info_counts.values())} INFO (legacy)")
    for kind, n in info_counts.most_common():
        say(f"  INFO x{n:<4} {kind}")
    if stats and stats.get("empty"):
        say()
        say(f"Library: no archive yet at {shown_home(ARCHIVE)} (the first archived prompt creates it)")
    elif stats:
        say()
        say(f"Library: {stats['files']} prompt files,{sum(stats['rows'].values())} shard rows, "
            f"{len(stats['rows'])} shards")
        for key, n in stats["rows"].most_common():
            say(f"  {key:22} {n:4} rows   latest {stats['latest'].get(key, '?')}")
        top = ", ".join(f"{k}:{v}" for k, v in stats["arche"].most_common(16))
        say(f"  archetypes (legacy words mapped to letters): {top}")
        for line in measure_lines(stats):
            say(line if line.startswith("  ") else f"  {line}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(guarded(main, sys.argv[1:], "doctor.py"))
