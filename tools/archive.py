"""genprompt archive writer: write one prompt file and its shard row, deterministically.

Usage:  python3 tools/archive.py [--dry-run | --replace] [<parts.json> | -]   (default: stdin)
        python3 tools/archive.py --card [--dry-run] [<parts.json> | -]   (write the profile card)
        python3 tools/archive.py --where   (print the resolved home; read-only, see below)

The generator composes the parts; this tool does the writing, so the archive follows §10
(guide/06-library.md) and PROTOCOL Step 6 every time instead of depending on the model.

Input: one JSON object.
  required  key, date, archetype, slug, task
  prompt    repo, path, follows (default "-"), and the body: either "body" (everything after
            line 1) or the parts "header_table", "grounding", "prompt" (the fenced block, fences
            included), "self_check", and optional "rule" (the transferable rule)
  vocab     flags, via, lock: required for every new prompt (values pinned in PROTOCOL Step 6
            item 2), written as trailing header fields; a missing or unknown value is a WARN from
            the lint (header-vocab), never a block
  plugin    never read from the parts: the tool writes this plugin's version as line 1's last
            field (1.9.0), or leaves it out when plugin.json is missing
  sent      only with --send (guide/06-library.md §10.8): "copy" (item 5: the hook writes the
            bare session name after the yes and the send; anything else, or no sent, is refused,
            exit 2), or with --team the ", "-joined bare names the prompt went to (§10.9 item 4;
            each distinct, none ending in ","; a bad name, or no sent, is refused); omitted otherwise
  status    archetype "none" writes only a status row (file "-"); task must start "status:"

Order: WRITE FIRST, THEN VALIDATE. The prompt is already printed in chat and may already be pasted
to a worker, so a gap in the archive (a broken follows chain) is worse than a flagged file. The shard
is re-read and rewritten inside one hold of doctor.file_lock (by-repo/<key>.tsv.lock), so two
writers at once keep both rows; a lock that stays busy for 10 s is a FAIL (exit 1), never a lost row.
  1. structural fields (key, date, letters, slug, repo/path) must be usable to name the record;
     if not, nothing can be written (exit 2). The task is normalised to fit the row (§10.3:
     <= 200 chars, no '|', '·', em-dash or newline) and each change is printed as WARN.
  2. writes <home>/generated-prompts/<key>/<date>-<cmd>[+<cmd>]-<slug>.md with the exact line-1
     header and appends the 5-field row below the last line of by-repo/<key>.tsv (a new shard
     first gets the three §10 header lines).
  3. runs doctor's per-file lint (the same code as `doctor.py --prompt`) on the file as written
     and checks that the row parses back into the same 5 fields.
     Three checks are stricter here than in the lint, because an archived prompt is pasted on (R11):
     naming the generator's environment or credentials (the OS temp dir and so the Claude
     scratchpad, ~/.claude, ~/.ssh, ~/.aws, ~/.gnupg, ~/.kube, ~/.docker) in any spelling is a
     FAIL (home-path; the header's `path` value, a `Repo:` line and anything at or under the repo
     are exempt; other home paths are fine), and a `user-level:` slot that is not
     present/unreadable/none is a FAIL, not a WARN. So is a likely secret (1.12.0: a token in a
     remote URL, a known key prefix, a connection string's password), in the record or the task
     (a status row's task too, checked before it is cut to 200 characters); it is named by kind and
     line, every printed line is redacted, and a --card section holding one, a stamp_files entry
     included, is not written (exit 4).
  IMP-02 (1.6.0): these checks run on the composed text BEFORE anything is written; a FAIL ->
  "NOT ARCHIVED", nothing written, the parts file kept, exit 4. After the write, a FAIL that only
  the written state can show (the shard row, the lock) -> "ARCHIVED WITH ERRORS", exit 1. WARN only
  -> exit 0.
     Three more WARNs are about the record, not the prompt, and never block (1.9.0): `landed` left
     open though `follows` names a prompt, one reason pasted down the self-check, and grounding
     notes or self-check reasons copied from an earlier prompt (record_warnings).
  4. after a clean run (exit 0), parts files (*.json) directly in <home>/tmp/ older than 7 days are
     deleted, never this run's own file and never anything outside <home>/tmp/ (R13).

An existing file is never overwritten by accident (exit 3, nothing written). --replace is the
deliberate fix-and-re-archive path: it overwrites that same file and rewrites its shard row in
place (never a second row). --dry-run writes nothing and prints what it would write plus the lint.
A parts file whose `flags` records --dry-run is always a dry run: without the CLI flag the run
prints "dry-run signalled in parts: not written", then the dry-run output, and exits as one.
So is a fresh dry-run record the UserPromptSubmit hook wrote for the key (1.8.0): it prints
"dry-run request recorded by the hook: not written" instead.
GENPROMPT_HOME overrides the genprompt home (default ~/.genprompt), through doctor.genprompt_home().
--where prints `home <absolute path>`, `local-rules <path> (present|absent)`, `user-level
<present|unreadable|none>` and `card <path> (present|absent)` for the cwd's git work tree, or
for a cwd with no git that holds a manifest (`card none` elsewhere, in the user's home or its
~/.claude, or inside the genprompt root or home) and writes nothing, so the generator
learns the home and reads a cached card before surveying the repo (E-21; 1.3.1 C1, card-first).
A fifth line, `note "Permission to use Bash has been denied" refuses only that command, ...`
(WHERE_NOTE), repeats PROTOCOL's refused-call and git rules in the output read right before the
first git call (1.5.0, CP10 L3; reworded to quote the denial, 1.6.0, CP11 attempt 3 L3; --card
only when Step 2 needs it, 1.6.0 CP11 attempt 6; both card cases and "in this turn, never a
follow-up", 1.6.0 CP11 attempt 7).
The user-level word comes from one stat of the user's own ~/.claude/CLAUDE.md, which is never
opened, read or listed, and its path is never printed, so the generator never probes it (1.4.1:
a probe's denial named the absolute home and a run copied it into chat).

--card (card-by-tool, 1.4.1) writes the profile card <home>/generated-prompts/by-repo/<key>.profile.md
from the parts file's `card` section, in the §2.9 template's layout. The parts file also carries
the request's `flags` at its top level, exactly as prompt parts do (`--go --dry-run`, or `-`):
no `flags` exits 2 and writes nothing, and `--dry-run` there is a dry run (1.6.0, CP11 a2 L1).
So is a fresh dry-run record the hook wrote for the card's key, tmp/<key>.request.json (1.8.0).
A flag token outside Step 6's flag names (`--DRY-RUN`, `--go,--dry-run`) exits 2 and writes
nothing too (1.7.0, P1-4); prompt parts keep the lint's header-vocab WARN.
  required  repo, path, derived (YYYY-MM-DD), user_level, stamp_files (the manifests and the
            contract, repo-relative)
  optional  key (default: the path's basename, lowercased, `_` and spaces turned into `-`), branch,
            default_branch, scope, stack, role, contract, ancestors, truth, docnaming, code_roots,
            forbidden, blockers ("-" when absent)
  Stamps come from git, never from the generator: `<file>@<git log -1 --format=%h -- <file>>`, plus
  ` dirty` when `git status` shows the file changed, or `<file>@untracked` when it has no commit
  (`<file>@missing` when it does not exist).
  With no git, or a path outside a git work tree, every stamp is exactly
  `<file>@unverified (git unavailable)`; such a card never matches PROTOCOL Step 2's stamp check,
  so it is re-derived every run. user_level must be present, unreadable or none (LOCK-UL): any
  other value, a missing field or a newline in a field exits 2 and writes nothing. It prints one
  card-state line, the value of the lock's Stack `card` slot: `card new` after a write, or
  `card not written (--dry-run)` under --dry-run (or `--dry-run` in the parts' flags), which never
  writes. An existing card is replaced: a card is a cache, not a record.

Exit codes: 0 archived (warnings allowed) · 1 archived with errors (or dry run with errors) ·
2 bad input, nothing written · 3 refused: the file exists and --replace was not given ·
4 refused: a check FAILED on the composed prompt, nothing written (IMP-02); also a dry run whose
secret or user-level check FAILED, and a --card section holding a likely secret (1.12.0).
Standard library only.
"""
from __future__ import annotations

import importlib.util
import datetime as dt
import functools
import json
import re
import os
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True

_spec = importlib.util.spec_from_file_location("genprompt_doctor", Path(__file__).resolve().parent / "doctor.py")
doctor = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(doctor)

KEY_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
EXIT_OK, EXIT_ERRORS, EXIT_INPUT, EXIT_EXISTS, EXIT_REFUSED = 0, 1, 2, 3, 4
BODY_PARTS = ("header_table", "grounding", "prompt", "self_check", "rule")
USAGE = ("usage: archive.py [--dry-run | --replace] [<parts.json> | -]  |  "
         "archive.py --card [--dry-run] [<parts.json> | -]  |  archive.py --where")
USER_LEVELS = ("present", "unreadable", "none")
CARD_REQUIRED = ("repo", "path", "derived", "user_level", "stamp_files")
CARD_BODY = ("branch", "default_branch", "scope", "stack", "role", "contract", "ancestors", "truth",
             "docnaming", "code_roots", "forbidden", "blockers")
STAMP_NO_GIT = "unverified (git unavailable)"
CARD_NEW, CARD_DRY = "card new", "card not written (--dry-run)"
# M-1: //host/share, \\host\share, the \\?\ and \\.\ device paths, and (D-M1b) the NT object
# prefix \??\ (\??\UNC\host\share, \??\C:\x), which Win32 opens too.
UNC_RE = re.compile(r"^(?:[\\/]{2}|\\\?\?\\)")
DRIVE_RE = re.compile(r"^[A-Za-z]:")                   # D-M1c: C:\x, C:/x and drive-relative c:x
DOTDOT_RE = re.compile(r"(?:^|[\\/])\.\.(?:[\\/]|$)")
# CP10 L3 (1.5.0): --where's last line, read right before the run's first git call. It names no
# path and no off switch. CP11 attempt 3 L3 (1.6.0): it quotes the harness's denial words, which
# say "STOP", because a run that met them after a refused `git -C` stopped and never archived.
# CP11 attempt 7 L3 (1.6.0): "the archive and any --card Step 2 needs" left the timing open, and a
# card-less run archived bare and left the card to a follow-up turn. The row names both cases and
# this turn; it is --where output, not a rule file, so its length costs no rule bytes.
WHERE_NOTE = ('note "Permission to use Bash has been denied" refuses only that command, '
              'not Bash: never stop or call Bash unavailable; still run archive.py bare, in this '
              'turn, never a follow-up: card missing or stale -> read derive.md and run --card first '
              '(no git needed); card fresh -> no --card; then the archive; on a dry run both '
              'take --dry-run; one git verb per call, never git -C')
TMP_KEEP_DAYS = 7
REPO_ANCHOR_RE = re.compile(r"^\W*Repo:")          # the prompt's `Repo:` anchor line (§4.14)
PATH_CHAR = re.compile(r"[\w.-]")


def _norm(path: str) -> str:
    """Compare paths the same way everywhere: one forward slash per separator, lowercase."""
    return re.sub(r"[\\/]+", "/", path).lower()


def _forms(path: str) -> list[str]:
    """A normalised path plus its Git Bash spelling (c:/users/x -> /c/users/x)."""
    p = _norm(path).rstrip("/")
    m = re.match(r"^([a-z]):(/.*)$", p)
    return [p, f"/{m.group(1)}{m.group(2)}"] if m else [p]


# R11 (scope ruling): only the generator's environment and credentials FAIL. The temp dir covers
# the Claude scratchpad; AppData as a whole, .config, Downloads, the genprompt home and every
# other home path are fine. Known gap, accepted (evals only): a split workspace beside a repo that
# itself sits in the temp dir (<tmp>/app-split-s02/w1 next to <tmp>/app) FAILs, because only the
# repo path and what is under it are exempt.
SENSITIVE_UNDER_HOME = (".claude", ".ssh", ".aws", ".gnupg", ".kube", ".docker", "appdata/local/temp")


def sensitive_roots() -> list[str]:
    """Every spelling (normalised) of the paths a prompt must not name: <home>/<each of
    SENSITIVE_UNDER_HOME> absolute, Git Bash, ~/ and $HOME forms, and the OS temp dir."""
    out = []
    home = doctor.user_home()
    for tail in SENSITIVE_UNDER_HOME:
        if home is not None:
            out += _forms(f"{home}/{tail}")
        out += [f"~/{tail}", f"$home/{tail}", f"${{home}}/{tail}"]
    try:
        tmp = tempfile.gettempdir()
        for t in {tmp, os.path.realpath(tmp)}:
            out += _forms(t)
    except OSError:
        pass
    return sorted({r for r in out if "/" in r and not re.fullmatch(r"/?[a-z]?:?/?", r)},
                  key=len, reverse=True)


def _names(ln: str, root: str, repos: list[str]) -> bool:
    """True when the normalised line names root (whole path segments) outside every repo form."""
    start = 0
    while (i := ln.find(root, start)) >= 0:
        start = i + 1
        end = i + len(root)
        if (end < len(ln) and PATH_CHAR.match(ln[end])) or (i > 0 and PATH_CHAR.match(ln[i - 1])):
            continue                                   # ~/.claude-mem, src/tmp: not the root
        if any(ln.startswith(r, i) and (i + len(r) == len(ln) or not PATH_CHAR.match(ln[i + len(r)]))
               for r in repos):
            continue                                   # at or under the repo: exempt first
        return True
    return False


def sensitive_path_lines(text: str, repo_path: str, roots: list[str]) -> list[int]:
    """Line numbers naming a sensitive root (R11). Exempt: the line-1 header's `path=` value, a
    `Repo:` anchor line, and anything at or under the repo path."""
    repos = [r for r in _forms(repo_path or "") if r]
    hits = []
    for n, raw in enumerate(text.splitlines(), 1):
        if n == 1 and raw.startswith("<!-- genprompt"):
            raw = re.sub(r"(\|\s*path=)[^|]*", r"\1", raw)
        if REPO_ANCHOR_RE.match(raw):
            continue
        ln = _norm(raw)
        if any(_names(ln, root, repos) for root in roots):
            hits.append(n)
    return hits


# Raised from the lint's WARN: an archived prompt is pasted on, so a path to the user's home config
# (LOCK-UL) and a likely secret (1.12.0, PLUGIN-CODE #8) refuse the record, as a credential folder does.
STRICT_CHECKS = ("user-level", "secret")


def archive_checks(text: str, name: str, p: dict, cmd_by_letter: dict[str, str]) -> list:
    """doctor's prompt lint, with the user-level and secret WARNs raised to FAIL, plus the home-path
    check and the secret check on the task that goes into the shard row."""
    res = [(c, doctor.FAIL if c in STRICT_CHECKS and s == doctor.WARN else s, d)
           for c, s, d in doctor.lint_prompt(text, name, cmd_by_letter)]
    task_hits = doctor.secret_hits(str(p.get("task") or ""))
    if task_hits:
        res.append(("secret", doctor.FAIL, f"the task (the shard row) holds {task_hits[0][1]}: remove it"))
    hits = sensitive_path_lines(text, p.get("path") or "", sensitive_roots())
    res.append(("home-path", doctor.FAIL if hits else doctor.PASS,
                f"line {', '.join(map(str, hits[:5]))}: names the temp dir or scratchpad, ~/.claude "
                f"or a credential folder (use a {{slot}})" if hits else
                "no temp, ~/.claude or credential path"))
    return res


# IMP-03 (1.6.0): four self-check rows are mechanical, so archive.py decides them from its own
# checks and writes them into the stored table, whatever the model wrote there: 15 (terminal
# imperative), 16 (one fence, no placeholder), 21 (length, line width) and 22 (archived). The model
# keeps the other 19 rows. A short ruling's S-table (no rows 15, 16, 21, 22) is left alone.
TOOL_ROWS = {15: ("terminal-imperative",), 16: ("one-fence", "placeholders"), 21: ("length", "line-width")}
_TABLE_ROW = re.compile(r"^\|\s*(\d+)\s*\|(.*)\|\s*$")


def tool_verdicts(results: list, model: dict[int, tuple[str, str]], dry: bool) -> dict[int, tuple[str, str]]:
    """{row: (verdict, reason)} for rows 15, 16, 21 and 22 from archive_checks' results. A WARN is a
    FAIL, except on row 21, where the model's own reason may say why an overrun ships (§4.21)."""
    by = {c: (s, d) for c, s, d in results}
    out = {}
    for row, checks in TOOL_ROWS.items():
        got = [(c, *by[c]) for c in checks if c in by]
        bad = [(c, s, d) for c, s, d in got if s != doctor.PASS]
        if not bad:
            out[row] = ("PASS", "tool: " + "; ".join(f"{c} PASS" for c, _s, _d in got))
            continue
        text = "; ".join(f"{c} {s} ({d})" for c, s, d in bad)
        why = model.get(row, ("", ""))[1].strip()
        if row == 21 and all(s == doctor.WARN for _c, s, _d in bad) and why and not why.startswith("tool:"):
            out[row] = ("PASS", f"tool: {text}; why it ships: {why}")
        else:
            out[row] = ("FAIL", f"tool: {text}")
    fails = sum(1 for _c, s, _d in results if s == doctor.FAIL)
    out[22] = (("N/A", f"tool: dry run; lint {fails} FAIL") if dry else
               ("PASS", "tool: archived by archive.py (exit 0 unless a later check fails)") if not fails else
               ("FAIL", f"tool: {fails} check(s) FAILED"))
    return out


def self_check_rows(text: str) -> tuple[int, dict[int, tuple[int, list[str]]]]:
    """(line index of the self-check header, {row: (line index, cells)}) for the last table."""
    lines = text.split("\n")
    heads = [i for i, ln in enumerate(lines) if doctor.SELF_CHECK_RE.match(ln)]
    if not heads:
        return -1, {}
    rows = {}
    for i in range(heads[-1] + 2, len(lines)):
        m = _TABLE_ROW.match(lines[i])
        if not m:
            if lines[i].strip():
                break
            continue
        rows[int(m.group(1))] = (i, [c.strip() for c in m.group(2).split("|")])
    return heads[-1], rows


def apply_tool_rows(text: str, results: list, dry: bool) -> tuple[str, dict[int, tuple[str, str]], list[str]]:
    """The text with rows 15, 16, 21 and 22 rewritten from the checks, the verdicts, and one note per
    row where the model's verdict differed. Unchanged when the table lacks those rows."""
    head, rows = self_check_rows(text)
    if head < 0 or not all(r in rows for r in (15, 16, 21, 22)):
        return text, {}, []
    model = {r: (cells[1] if len(cells) > 1 else "", cells[-1] if len(cells) > 2 else "")
             for r, (_i, cells) in rows.items()}
    verdicts = tool_verdicts(results, model, dry)
    lines = text.split("\n")
    notes = []
    for r, (verdict, reason) in verdicts.items():
        i, cells = rows[r]
        item = cells[0] if cells else f"row {r}"
        if model[r][0] and model[r][0] != verdict:
            notes.append(f"row {r}: model {model[r][0]} -> tool {verdict}")
        lines[i] = f"| {r} | {item} | {verdict} | {reason.replace('|', '/')} |"
    return "\n".join(lines), verdicts, notes


def say_tool_rows(verdicts: dict[int, tuple[str, str]], notes: list[str]) -> None:
    if verdicts:
        say("SELF-CHECK  tool rows  " + " · ".join(f"{r} {verdicts[r][0]}" for r in sorted(verdicts)))
    for n in notes:
        say(f"NOTE  {n}")


# 1.9.0: a record can say a check was made that was not: `landed=-` on a prompt that follows one, one
# reason pasted down a whole self-check table, grounding notes reused across units. archive.py says
# so. WARN only, and once: the prompt is already printed. The thresholds sit well clear of honest
# records: a table's commonest reason fills either a small part of its PASS rows or nearly all of
# them, and prompts written as one batch share their notes within the hour.
ONE_REASON_SHARE = 0.5
COPY_BATCH_S = 3600         # the same notes this recently are one running batch: sharing is honest
COPY_FILES = 40             # the newest files of the key's folder that are read, so the cost is bounded
COPY_MAX_BYTES = 1_000_000  # a longer file is no prompt: skipped
COPY_MIN_CHARS = 80         # shorter notes ("Grounded by: git status") can honestly repeat
GROUNDING_RE = re.compile(r"^\W*(?:grounded by\b|grounding(?: notes)?\W*$|grounding(?: notes)?:)", re.I)


# "landed was not checked", "could not see whether it landed": the notes already say why `landed` is open.
# A comma ends the reach, so "P1 landed (a1b2c3d), CI was not checked" does not count.
_UNCHECKED = (r"(?:\b(?:not|cannot|unable\s+to|no\s+way\s+to)|n['’]t)\s+(?:\w+\s+){0,2}?"
              r"(?:check|verif|confirm|read|see|tell|know|establish)\w*|\bun(?:checked|verified|confirmed|known)\b"
              r"|\bleft\s+open\b")
LANDED_UNCHECKED_RE = re.compile(rf"\blanded\b[^.;,]{{0,60}}?(?:{_UNCHECKED})|(?:{_UNCHECKED})[^.;,]{{0,60}}?\bland(?:ed)?\b",
                                 re.I)


def grounding_of(text: str) -> str:
    """The grounding notes of an archived prompt: from their label to the prompt's fence, on one
    line. Empty when there is no label."""
    lines = text.splitlines()
    blocks = doctor.fences(text)
    end = max(blocks, key=lambda b: len(b[3]))[1] if blocks else len(lines)
    start = next((i for i in range(1, end) if GROUNDING_RE.match(lines[i])), end)
    return " ".join(" ".join(lines[start:end]).split())


def model_rows(text: str) -> list[tuple[str, str, str]]:
    """(verdict, reason compared, reason as written) of the self-check rows the model wrote, so not rows
    15, 16, 21 and 22. The compared form is lowercased; only the written one is ever quoted."""
    return [(cells[1].upper(), " ".join(cells[-1].lower().split()).rstrip(" .;"),
             " ".join(cells[-1].split()).rstrip(" .;"))
            for r, (_i, cells) in sorted(self_check_rows(text)[1].items())
            if r not in (*TOOL_ROWS, 22) and len(cells) > 2]


def model_reasons(text: str) -> list[tuple[str, str]]:
    """(verdict, reason) of the self-check rows the model wrote, the reason lowercased to compare."""
    return [(verdict, why) for verdict, why, _raw in model_rows(text)]


def one_reason(text: str) -> tuple[int, int, str] | None:
    """(rows sharing it, PASS rows, the reason as first written) when one reason fills at least half the
    PASS rows. R-lint-2 M3: the quote is the written reason, never the lowercased key, which redact()
    cannot read (a lowercased key matches no shape)."""
    rows = [(why, raw) for verdict, why, raw in model_rows(text) if verdict.startswith("PASS")]
    reasons = [why for why, _raw in rows]
    if len(reasons) < 5:
        return None
    top = max(set(reasons), key=lambda w: (reasons.count(w), w))
    n = reasons.count(top)
    return (n, len(reasons), next(raw for why, raw in rows if why == top)) \
        if n >= ONE_REASON_SHARE * len(reasons) else None


@functools.lru_cache(maxsize=4096)
def _notes(path: str, mtime_ns: int, size: int) -> dict[str, object]:
    """An earlier prompt's grounding notes and self-check reasons, parsed once per process: doctor
    --outcomes runs the copy check on every record of a folder. mtime_ns and size key a changed file anew."""
    old = Path(path).read_text(encoding="utf-8-sig")
    return {"grounding notes": grounding_of(old), "self-check reasons": model_reasons(old)}


def copied_from(text: str, target: Path, now: float | None = None) -> list[tuple[str, str, float]]:
    """[(what, file, hours before)] when the grounding notes or the model's self-check reasons are word
    for word those of an earlier prompt in this key's folder. Only the newest prompt with the same
    content counts: within COPY_BATCH_S it is the batch this one belongs to, and nothing is said; so a
    reuse after a gap is said once, not again for every prompt that follows it. This same file and a
    `-reissue-<n>` of its slug are the same request. `now` is the clock the files' mtimes come from."""
    ground, reasons = grounding_of(text), [] if one_reason(text) else model_reasons(text)
    wanted = ({"grounding notes": ground} if len(ground) >= COPY_MIN_CHARS else {}) | \
        ({"self-check reasons": reasons} if len(reasons) >= 5 else {})

    def unit(name: str) -> str:
        return re.sub(r"-reissue-\d+$", "", name[:-len(".md")])

    # The record's own clock, when the caller gives it, passes over a prompt written after this one (doctor
    # --outcomes reads old records); a dry run's local clock may lag a share's mtimes, so it gets no cutoff.
    # The check rests on mtimes: an archive restored or synced with its mtimes reset says nothing here.
    cutoff = float("inf") if now is None else now
    now = time.time() if now is None else now
    files, own = [], unit(target.name)
    try:
        for e in os.scandir(target.parent) if wanted else ():
            try:
                if e.name.endswith(".md") and unit(e.name) != own and (st := e.stat()).st_mtime <= cutoff:
                    files.append((st.st_mtime, e.name, st.st_size, st.st_mtime_ns))
            except OSError:                          # a dangling link, or a file gone meanwhile
                continue
    except OSError:                                  # the first prompt of a key has no folder yet
        return []
    out = []
    for mtime, name, size, mtime_ns in sorted(files, reverse=True)[:COPY_FILES]:
        if not wanted:
            break
        if size > COPY_MAX_BYTES:
            continue
        try:
            notes = _notes(str(target.parent / name), mtime_ns, size)
            same = [what for what, mine in wanted.items() if notes[what] == mine]
        except (OSError, ValueError):                # unreadable, not UTF-8, or a damaged table
            continue
        for what in same:
            del wanted[what]
            if now - mtime > COPY_BATCH_S:
                out.append((what, name, (now - mtime) / 3600))
    return out


def record_warnings(text: str, p: dict, target: Path, dry: bool = False) -> list[tuple[str, str, str]]:
    """The WARNs on a record that cannot be trusted later, each with the way to mend it."""
    # a staged send is left alone: the hook attaches this file on the yes, and a second archive run
    # would find its record staged already
    mend = ("leave this record, it is staged to be sent, and get it right in the next prompt"
            if p.get("send_request") else "correct the parts file" if dry else
            "correct the parts file and re-run once with --replace")
    out = []
    follows = p.get("follows") or "-"
    # a short ruling's parent is still running by definition (§4.29, test 1), so it is not asked; nor is
    # a record whose notes say that `landed` could not be checked, which is what Step 6 asks for
    if follows not in ("-", "none") and (p.get("landed") or "-") == "-" \
            and "--short" not in str(p.get("flags") or "").split() \
            and not LANDED_UNCHECKED_RE.search(grounding_of(text)):
        out.append(("landed", f"follows {follows}, but landed is open: yes, partial, or no (also while it "
                              f"still runs)? If you could not check, leave it and say so in the grounding "
                              f"notes. Else {mend}"))
    same = one_reason(text)
    if same:
        n, total, why = same
        out.append(("one-reason", f"{n} of {total} PASS rows give one reason, {doctor.shown(doctor.quote(why, 60))}: name what in the "
                                  f"prompt meets each row; {mend}"))
    # after the write, the record's own mtime is the folder's clock (a share may run on another one)
    copied = copied_from(text, target, None if dry else target.stat().st_mtime)
    if copied:
        by_file: dict[tuple[str, float], list[str]] = {}
        for what, name, hours in copied:
            by_file.setdefault((name, hours), []).append(what)
        said = ", and the ".join(f"{' and the '.join(what)} are word for word those of {name} ({hours:.0f} h "
                                 f"before)" for (name, hours), what in by_file.items())
        out.append(("copied", f"the {said}: write what was read and checked for this prompt, or say it is "
                              f"reused and was not read again; {mend}"))
    return [(check, doctor.WARN, msg) for check, msg in out]


def record_checks(text: str, p: dict, target: Path, dry: bool = False) -> list[tuple[str, str, str]]:
    """record_warnings, or one WARN when it cannot run: an advisory check never fails an archive."""
    try:
        return record_warnings(text, p, target, dry)
    except Exception as exc:  # noqa: BLE001 - whatever an old file holds, this record stands
        return [("record", doctor.WARN, f"the record checks could not run ({type(exc).__name__}); "
                                        f"this prompt is not affected")]


def prune_tmp(home: Path, keep: Path | None, now: float | None = None) -> int:
    """Delete parts files (*.json) directly in <home>/tmp/ older than TMP_KEEP_DAYS (R13). Never
    this run's file, never a link, never anything that resolves outside <home>/tmp/."""
    tmp = home / "tmp"
    if tmp.is_symlink() or not tmp.is_dir():
        return 0
    tmp_r = tmp.resolve()
    keep_r = keep.resolve() if keep is not None else None
    cutoff = (time.time() if now is None else now) - TMP_KEEP_DAYS * 86400
    gone = 0
    for f in tmp.iterdir():
        try:
            if f.suffix.lower() != ".json" or f.is_symlink() or not f.is_file():
                continue
            r = f.resolve()
            if r.parent != tmp_r or r == keep_r or f.stat().st_mtime >= cutoff:
                continue
            f.unlink()
            gone += 1
        except OSError:
            continue
    return gone


def say(msg: str = "") -> None:
    doctor.write(f"{msg}\n")      # R-lint M1: the one redacting writer, so no line printed echoes a secret


# A folder with no git still names its card when it holds a manifest (PROTOCOL Step 1 rule 3):
# the stack matrix's detection files (stacks/stack-matrix.md). An agent contract alone does not.
PROJECT_FILES = ("package.json", "deno.json", "deno.jsonc",
                 "composer.json", "pubspec.yaml", "go.mod", "pyproject.toml", "requirements.txt",
                 "Pipfile", "Gemfile", "mix.exs", "pom.xml", "build.gradle", "build.gradle.kts",
                 "Cargo.toml", "CMakeLists.txt", "Package.swift", "Pulumi.yaml")
PROJECT_GLOBS = ("*.csproj", "*.sln", "*.tf")


def project_folder(d: Path) -> bool:
    """A folder with a manifest of its own (not its parents')."""
    return any((d / f).is_file() for f in PROJECT_FILES) or \
        any(next(d.glob(g), None) is not None for g in PROJECT_GLOBS)


def cwd_key(home: Path, cwd: Path | None = None) -> str | None:
    """The key of --where's `card` line (None prints `card none`): the git work tree holding the
    cwd, keyed as PROTOCOL Step 2 / derive.md step 7 keys it (the top-level folder's name, lowercased, `_`
    and spaces turned into `-`). Found by walking up to a `.git` entry, so no git call is needed.
    With no git, a cwd that is a project folder (a manifest in it) names its own card the same
    way, because --card writes no-git cards too (1.4.1, CP9 L4: `card none` there sent runs past
    derive.md and the card). A cwd inside the genprompt root or home, the user's own home, the
    user's ~/.claude or anything in it, or a no-git folder with no manifest prints `card none`
    (PROTOCOL Step 1 rule 3). Two path-only tests guard the user's own folders, with or without
    git (1.4.1, review S-3): the cwd is tested first, before any `.git` is looked for, so the
    walk-up never stats ~/.claude/.git and the user-level folder is never probed; and a repo the
    walk-up finds at the home itself (a home-wide repo) or at ~/.claude is never a project, so
    no card is keyed by the user name or `.claude`. A repo of its own below the home still is."""
    here = (cwd or Path.cwd()).resolve()
    user = doctor.user_home()
    user = user.resolve() if user is not None else None

    def users_own(p: Path) -> bool:
        if user is None:
            return False
        user_claude = user / ".claude"
        return p == user or p == user_claude or user_claude in p.parents

    if users_own(here):
        return None
    top = next((d for d in (here, *here.parents) if (d / ".git").exists()), None)
    root = Path(__file__).resolve().parents[1]
    if top is None:
        if not project_folder(here):
            return None
        top = here
    if users_own(top) or any(top == x or x in top.parents for x in (root, home.resolve())):
        return None
    if doctor.secret_hits(top.name):            # R-lint-3 M5: its lowercased key would show most of it
        return None
    return re.sub(r"[_ ]", "-", top.name.lower())


def cwd_card(home: Path, cwd: Path | None = None) -> str:
    """The `card` line of --where: the card cwd_key names, present or absent, or `card none`."""
    key = cwd_key(home, cwd)
    if key is None:
        return "card none"
    card = home / "generated-prompts" / "by-repo" / f"{key}.profile.md"
    return f"card {card.as_posix()} ({'present' if card.is_file() else 'absent'})"


def user_level(user_home: Path | None = None) -> str:
    """The `user-level` word of --where (LOCK-UL by tool, 1.4.1): one os.stat of the user's own
    ~/.claude/CLAUDE.md, which is never opened, read or listed. `none` only when it does not exist
    (or `.claude` is not a folder); `unreadable` when the stat fails any other way, when it is not
    a regular file, or when the home cannot be found (nothing was checked, so nothing is claimed)."""
    home = doctor.user_home() if user_home is None else user_home
    if home is None:
        return "unreadable"
    try:
        st = os.stat(home / ".claude" / "CLAUDE.md")
    except (FileNotFoundError, NotADirectoryError):
        return "none"
    except OSError:
        return "unreadable"
    return "present" if stat.S_ISREG(st.st_mode) else "unreadable"


def where_lines(cwd: Path | None = None) -> list[str]:
    """--where's five rows for `cwd` (default the process's): home, local-rules, user-level, card
    and WHERE_NOTE. One function, so the UserPromptSubmit hook's preload (HC-p, 1.7.0) and the
    fallback `--where` call print the same text."""
    home = doctor.genprompt_home()
    rules = home / "local-rules.md"
    return [f"home {home.as_posix()}",
            f"local-rules {rules.as_posix()} ({'present' if rules.is_file() else 'absent'})",
            f"user-level {user_level()}",
            cwd_card(home, cwd),
            WHERE_NOTE]


# Unit 4 (1.8.0), the 1.7.0 known issue: under a typed --dry-run request, a --card call that left
# --dry-run off its command line AND its parts' flags still wrote the card. The UserPromptSubmit
# hook now records the typed request's own word for the target's card key (a `--repo` value, else
# the cwd's), and --card and the archive treat a fresh dry-run record as --dry-run. Treat-as-dry,
# not refuse: the lock's card slot stays truthful and no recovery loop starts; a wrong dry costs
# one re-derive next run. The record is per repo, not per session: within the TTL it applies to
# any later call for that key, from any session (R-2: 15 minutes keeps that window short). A
# record past the TTL, or none (hooks off, a Skill-tool call), leaves both calls as they were.
REQUEST_TTL_S = 15 * 60


def request_file(home: Path, key: str) -> Path:
    return home / "tmp" / f"{key}.request.json"


def mark_request(cwd: Path | None, dry: bool, key: str | None = None) -> bool:
    """The hook's record of a typed where-command's --dry-run word, for `key` (a `--repo` target's)
    or else the cwd's card key; False when there is no valid key or the home cannot be written
    (then both calls work as before)."""
    home = doctor.genprompt_home()
    key = key if key is not None else cwd_key(home, cwd)
    if key is None or not KEY_RE.match(key):
        return False
    rec = request_file(home, key)
    tmp = rec.with_name(f"{rec.name}.{os.getpid()}.tmp")
    # C-4: a hook cut off mid-write leaves its temp file (since 1.8.1 B7 the hook writes before its
    # 3 s --where join, so only Claude Code's 10 s hook timeout or a crash cuts it); sweep any older
    # than a minute, so a writer still at work keeps its own.
    now = dt.datetime.now().timestamp()
    for old in rec.parent.glob("*.request.json.*.tmp"):
        try:
            if now - old.stat().st_mtime > 60:
                old.unlink()
        except OSError:
            continue                                  # gone already, or another writer's
    try:
        rec.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_text(json.dumps({"dry_run": dry, "at": dt.datetime.now().timestamp()}),
                       encoding="utf-8", newline="\n")
        os.replace(tmp, rec)
    except OSError:
        tmp.unlink(missing_ok=True)
        return False
    return True


def requested_dry(home: Path, key: str) -> bool:
    """Whether the hook recorded a dry-run request for this card key within REQUEST_TTL_S."""
    try:
        rec = json.loads(request_file(home, key).read_text(encoding="utf-8"))
        age = dt.datetime.now().timestamp() - float(rec["at"])
    except (OSError, ValueError, TypeError, KeyError):
        return False
    return rec.get("dry_run") is True and 0 <= age <= REQUEST_TTL_S


def read_parts(arg: str | None) -> str:
    # N-4 (1.8.0): a BOM is stripped on stdin too, as utf-8-sig strips it in a file
    if arg in (None, "-"):
        return sys.stdin.read().removeprefix("\ufeff")
    return Path(arg).read_text(encoding="utf-8-sig")


def load_parts(arg: str | None) -> dict:
    return parse_parts(read_parts(arg))


def parse_parts(raw: str) -> dict:
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("the input must be one JSON object")
    # R-lint-4 N4: JSON allows a lone `\ud800` escape, which no UTF-8 file can hold: the record write
    # failed half-way and left a 0-byte record. Bad input, refused before anything is written.
    try:
        json.dumps(data, ensure_ascii=False).encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError("the input holds a lone surrogate (a \\ud800-\\udfff escape with no pair), which "
                         "UTF-8 cannot hold; fix that character in the parts file") from None
    return {k: (v.strip() if isinstance(v, str) and k not in BODY_PARTS + ("body",) else v)
            for k, v in data.items()}


def field_secrets(p: dict) -> list[str]:
    """Where a likely secret sits in the parts, by field, never by value. The prompt's own parts
    (body, prompt, grounding, …) are left to the lint, which names the line; any other field, or a
    field's name, is refused here whatever its type."""
    out = []
    for k, v in p.items():
        if doctor.secret_hits(str(k)):
            out.append("a field's name holds a likely secret")
            continue
        if k in (*BODY_PARTS, "body") and isinstance(v, str):
            continue
        hits = doctor.secret_hits(v if isinstance(v, str) else json.dumps(v))
        if hits:
            out.append(f"{'the task (the shard row)' if k == 'task' else f'the {k} field'} holds {hits[0][1]}")
    return out


def structural_problems(p: dict, cmd_by_letter: dict[str, str]) -> list[str]:
    """Problems that make it impossible to name or place the record. Nothing is written."""
    out = []
    status = p.get("archetype") == "none"
    need = ["key", "date", "archetype", "slug", "task"] + ([] if status else ["repo", "path"])
    out += [f"missing field: {k}" for k in need if not p.get(k)]
    # R-lint-3 N19: a list or a number where a string goes is bad input (exit 2), not a traceback
    out += [f"{k} must be a string" for k in (*need, "repo", "path", "follows", "flags", "via", "lock", "sent",
                                              "landed", "body", *BODY_PARTS)
            if k in p and p[k] is not None and not isinstance(p[k], str)]
    if out:
        return out
    if not KEY_RE.match(p["key"]):
        out.append(f"key {doctor.shown(p['key'])} is not lowercase kebab-case (§10.1)")
    if not doctor.DATE_RE.match(p["date"]):
        out.append(f"date {doctor.shown(p['date'])} is not YYYY-MM-DD")
    if not doctor.SLUG_RE.match(p["slug"]):
        out.append(f"slug {doctor.shown(p['slug'])} is not lowercase kebab-case, 60 characters at most")
    if not status:
        letters = p["archetype"].split("+")
        if not doctor.LABEL_RE.match(p["archetype"]) or any(x not in cmd_by_letter for x in letters):
            out.append(f"archetype {doctor.shown(p['archetype'])} is not known letters joined by +")
        if not (p.get("body") or p.get("prompt")):
            out.append("missing the body: give 'body', or the parts with at least 'prompt'")
    elif not p["task"].startswith("status:"):
        out.append("a status row's task must start with 'status:'")
    for k in ("repo", "path", "follows", "flags", "via", "lock", "sent"):
        if isinstance(p.get(k), str) and (" | " in p[k] or "-->" in p[k] or "\n" in p[k]):
            out.append(f"{k} contains ' | ', '-->' or a newline, which would break the line-1 header")
    sent, flags = p.get("sent"), str(p.get("flags") or "").split()
    send, team = "--send" in flags, "--team" in flags
    # S-3 (1.8.2) and A17 (1.8.3), §10.8 item 5: the parts always carry copy and only the hook
    # writes a name, after the yes and the send; a missing sent is refused too, as mark_sent needs
    # ` | sent=copy` and the hook would skip without a word. A team record (§10.9 item 4) keeps
    # its ", "-joined names, each a bare session name.
    if sent != doctor.SENT_COPY and (p.get("send_request") or (send and not team)):
        why = "a send_request" if p.get("send_request") else "--send"
        got = "sent missing" if sent is None else f"sent={doctor.shown(sent)}"
        out.append(f"{got} with {why}: sent must be copy; the hook writes "
                   "the name after the yes and the send (§10.8 item 5)")
    elif send and team and sent is None:
        # 1.9.0: only a WARN before, so a team send could leave no trace in the archive
        out.append("sent missing with --send --team: give the bare session names the prompt goes to, "
                   "joined by \", \", or copy (§10.9 item 4)")
    elif send and team and sent != doctor.SENT_COPY:
        names = str(sent).split(", ")
        # A17 N-2: SENT_NAME_RE stays loose (mark_sent and doctor share it), so it passes a name
        # ending in "," and checks each name alone; the team list also needs distinct names.
        dup = next((n for i, n in enumerate(names) if n in names[:i]), None)
        if not all(doctor.SENT_NAME_RE.match(n) for n in names):
            out.append(f"sent={doctor.shown(sent)} with --send --team: each name must be a bare session name "
                       "(no [ref]), joined by \", \", or copy (§10.9 item 4)")
        elif any(n.endswith(",") for n in names):
            out.append(f"sent={doctor.shown(sent)} with --send --team: a name ends in ','; names are joined "
                       "by \", \" with none after the last (§10.9 item 4)")
        elif dup is not None:
            out.append(f"sent={doctor.shown(sent)} with --send --team: {doctor.shown(dup)} is named twice; each session "
                       "is named once (§10.9 item 4)")
    return out


def normalise_task(task: str) -> tuple[str, list[str]]:
    """Make the task fit a shard row (§10.3). Returns (task, what changed)."""
    notes = []
    for bad, good, name in (("\r", "", "carriage return"), ("\n", " ", "newline"), ("|", "/", "'|'"),
                            ("·", "-", "middle dot"), ("—", "-", "em-dash")):
        if bad in task:
            task = task.replace(bad, good)
            notes.append(f"replaced {name}")
    if len(task) > doctor.TASK_CAP:
        task = doctor.clip(task, doctor.TASK_CAP)
        notes.append(f"cut to {doctor.TASK_CAP} characters")
    return task, notes


def plugin_version(root: Path = doctor.HOME) -> str | None:
    """The version in the plugin's own plugin.json, or None when there is no usable one: a skill
    folder may keep it elsewhere or not at all, and a missing version never fails an archive."""
    try:
        v = json.loads((root / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8-sig"))["version"]
        return v if doctor.VERSION_RE.fullmatch(v) else None
    except (OSError, ValueError, TypeError, KeyError, IndexError):
        return None


def header_line(p: dict) -> str:
    """Line 1. `plugin` is this plugin's version, never the parts' (1.9.0):
    without it no release's prompts could be told from another's."""
    fields = [("key", p["key"]), ("repo", p["repo"]), ("path", p["path"]), ("date", p["date"]),
              ("archetype", p["archetype"]), ("follows", p.get("follows") or "-")]
    p = {**p, "plugin": plugin_version()}
    fields += [(k, p[k]) for k in doctor.HEADER_OPTIONAL if p.get(k)]
    return "<!-- genprompt v3: " + " | ".join(f"{k}={v}" for k, v in fields) + " -->"


def compose(p: dict) -> str:
    if p.get("body"):
        body = p["body"].strip("\n")
    else:
        body = "\n\n".join(p[k].strip("\n") for k in BODY_PARTS if p.get(k))
    return f"{header_line(p)}\n\n{body}\n"


def file_name(p: dict, cmd_by_letter: dict[str, str]) -> str:
    cmds = "+".join(cmd_by_letter[x] for x in p["archetype"].split("+"))
    return f"{p['date']}-{cmds}-{p['slug']}.md"


def new_shard_text(shard: Path, p: dict, row_fields: list[str], replace_file: str | None) -> tuple[str, str, str]:
    """(new shard text, the row, 'appended'|'replaced'|'new shard'). Rows go below the last line
    (§10.3); with replace_file, the existing row for that file is rewritten in place instead."""
    if not shard.exists():
        row = " | ".join(row_fields)
        head = (f"# genprompt shard: {p['key']}  (path: {p.get('path') or '-'})\n"
                "# Fields: date | archetype | slug | file | task (<=200 chars)\n"
                "# schema: v3\n")
        return head + row + "\n", row, "new shard"
    old = shard.read_text(encoding="utf-8-sig")
    lines = old.splitlines()
    sep = doctor.shard_separator(lines)
    row = ("\t" if sep == "\t" else " | ").join(row_fields)
    if replace_file:
        hits = [i for i, ln in enumerate(lines)
                if ln.strip() and not ln.startswith("#") and len(f := doctor.split_row(ln, sep)) >= 4
                and f[3] == replace_file]
        if hits:
            lines[hits[0]] = row
            for i in reversed(hits[1:]):          # an earlier duplicate is folded into one row
                del lines[i]
            return "\n".join(lines) + "\n", row, "replaced"
    return (old if old.endswith("\n") or not old else old + "\n") + row + "\n", row, "appended"


SHARD_READ_ERRORS = (OSError, UnicodeDecodeError)     # new_shard_text's read and decode


def unreadable_shard(shard: Path, exc: Exception) -> str:
    """BU-50c: the one line for a shard that cannot be read or decoded; nothing is archived.
    BU-50d: a PermissionError is another program holding the shard open (Windows), so busy."""
    if isinstance(exc, PermissionError):
        return (f"NOT ARCHIVED: the shard {shard} is in use by another program (PermissionError), "
                f"so nothing was written. Close what holds it, then re-run.")
    return (f"NOT ARCHIVED: the shard {shard} is not valid UTF-8 or cannot be read "
            f"({type(exc).__name__}), so nothing was written. Fix or move that file, then re-run.")


def report_lint(results) -> tuple[int, int]:
    for check, status, detail in results:
        say(f"{status}  {check:20} {detail}")
    return (sum(1 for _c, s, _d in results if s == doctor.FAIL),
            sum(1 for _c, s, _d in results if s == doctor.WARN))


# --- card-by-tool (1.4.1) -------------------------------------------------------------------------

def _git(repo: str, *args: str) -> str | None:
    """stdout of a read-only git call in repo, or None when git is missing or the call fails.
    M1c-1: pathspecs are literal, so a stamp file such as `:(top)x`, `:/x` or `:!x` names a file in
    the card's folder and never git's magic outside it."""
    try:
        proc = subprocess.run(["git", "--no-optional-locks", "--literal-pathspecs", "-C", repo, *args],
                              capture_output=True,
                              encoding="utf-8", errors="replace", timeout=30, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    return proc.stdout if proc.returncode == 0 else None


def card_stamps(repo: str, files: list[str]) -> list[str]:
    """One `<file>@<short sha>[ dirty]` per file, from git. No git or no work tree: every stamp is
    `<file>@unverified (git unavailable)`. A file with no commit is `<file>@untracked` (or
    `<file>@missing` when it does not exist)."""
    if not Path(repo).is_dir() or (_git(repo, "rev-parse", "--is-inside-work-tree") or "").strip() != "true":
        return [f"{f}@{STAMP_NO_GIT}" for f in files]
    out = []
    for f in files:
        sha = _git(repo, "log", "-1", "--format=%h", "--", f)
        if sha is None:
            out.append(f"{f}@{STAMP_NO_GIT}")
            continue
        sha = sha.strip()
        if not sha:
            out.append(f"{f}@{'untracked' if (Path(repo) / f).exists() else 'missing'}")
            continue
        dirty = (_git(repo, "status", "--porcelain", "--", f) or "").strip()
        out.append(f"{f}@{sha}" + (" dirty" if dirty else ""))
    return out


def stamp_file_problem(f: str) -> str | None:
    """D-M1c: a stamp file reaches `git -C <path> log -- <f>`, so it names a file inside the card's
    folder. None when it does; else the one line that says why not. M1c-2: a control character
    (a NUL crashed the git call) is refused before anything else."""
    if any(ord(ch) < 32 for ch in f):
        return (f"card: stamp_files entry {doctor.shown(f)} holds a control character: a stamp file is a "
                f"repo-relative file name inside the card's folder")
    f = f.strip()
    kind = ("a UNC or device path" if UNC_RE.match(f) else
            "an absolute path" if f[:1] in ("/", "\\") else
            "a drive-letter path" if DRIVE_RE.match(f) else
            "a path with a `..` part" if DOTDOT_RE.search(f) else None)
    return kind and (f"card: stamp_files entry {doctor.shown(f)} is {kind}: a stamp file is a repo-relative "
                     f"file name inside the card's folder")


def card_secrets(c: dict) -> list[str]:
    """A likely secret in any card field, `stamp_files` entries included (R-lint-2 H2): a card is read
    into every prompt for the repo. 1.12.0: `repo` may be a remote URL that `git remote -v` printed."""
    out = []
    for k, v in c.items():
        if doctor.secret_hits(str(k)):
            out.append("card: a field's name holds a likely secret; drop it")
            continue
        for name, s in [(f"{k} entry", x) for x in v] if isinstance(v, list) else [(k, v)]:
            if hits := doctor.secret_hits(s if isinstance(s, str) else json.dumps(s)):
                out.append(f"card: {name} holds {hits[0][1]}; a card is read into every prompt for the repo: "
                           f"drop it (a remote URL without its user:token@ part)")
    return out


def card_problems(c) -> list[str]:
    """Why a card section cannot be written (nothing is written then)."""
    if not isinstance(c, dict):
        return ["the parts file has no `card` object"]
    if secrets := card_secrets(c):       # R-lint-3 M4/M5: nothing else is said, so no field is shown
        return secrets
    out = [f"card: missing field: {k}" for k in CARD_REQUIRED if not c.get(k)]
    if isinstance(c.get("path"), str) and UNC_RE.match(c["path"]):
        out.append("card: path is a UNC or device path (//, \\\\, \\\\?\\, \\\\.\\ or \\??\\): a card "
                   "names a local repo folder, and no git or file call is made for this one")
    ul = c.get("user_level")
    if ul and ul not in USER_LEVELS:
        out.append(f"card: user_level must be present, unreadable or none, never a path or other "
                   f"value (LOCK-UL); got {doctor.shown(ul)}")
    files = c.get("stamp_files")
    if files and (not isinstance(files, list) or not all(isinstance(f, str) and f.strip() for f in files)):
        out.append("card: stamp_files must be a list of repo-relative file names")
    elif files:
        out += [p for p in map(stamp_file_problem, files) if p]
    if c.get("derived") and not doctor.DATE_RE.match(str(c["derived"])):
        out.append(f"card: derived {doctor.shown(c['derived'])} is not YYYY-MM-DD")
    out += card_secrets(c)
    key = c.get("key") or card_key(str(c.get("path") or ""))
    if not KEY_RE.match(key):
        out.append(f"card: key {doctor.shown(key)} is not lowercase kebab-case (§10.1)")
    for k, v in c.items():
        if k != "stamp_files" and not isinstance(v, str):
            out.append(f"card: {k} must be a string")
        elif isinstance(v, str) and ("\n" in v or "\r" in v):
            out.append(f"card: {k} contains a newline, which would break the card")
    return out


def card_key(path: str) -> str:
    """derive.md step 7: the directory basename, lowercased, `_` and spaces turned into `-`."""
    return re.sub(r"[_ ]", "-", re.split(r"[\\/]", path.rstrip("\\/"))[-1].lower()) if path else ""


def card_text(c: dict, stamps: list[str]) -> str:
    """The card in the §2.9 template's layout (guide/01-target-profile.md)."""
    v = {k: (c.get(k) or "-") for k in CARD_BODY}
    return ("---\n"
            f"repo:     {c['repo']}\n"
            f"path:     {c['path']}\n"
            f"key:      {c.get('key') or card_key(c['path'])}\n"
            f"derived:  {c['derived']}\n"
            f"stamp:    {' ; '.join(stamps)}\n"
            "---\n"
            f"branch:          {v['branch']}\n"
            f"default_branch:  {v['default_branch']}\n"
            f"scope:       {v['scope']}\n"
            f"stack:       {v['stack']}\n"
            f"role:        {v['role']}\n"
            f"contract:    {v['contract']}\n"
            f"ancestors:   {v['ancestors']} · user-level: {c['user_level']}\n"
            f"truth:       {v['truth']}\n"
            f"docnaming:   {v['docnaming']}\n"
            f"code_roots:  {v['code_roots']}\n"
            f"forbidden:   {v['forbidden']}\n"
            f"blockers:    {v['blockers']}\n"
            "gates:       NOT CACHED: always re-derived at runtime (§2.5)\n")


def write_card(p: dict, dry: bool) -> int:
    """--card: write (or, dry, only show) the profile card; print the lock's card-state line last."""
    c = p.get("card")
    problems = card_problems(c)
    for msg in problems:
        say(f"FAIL  card  {msg}")
    if problems:
        say("CARD NOT WRITTEN: fix the card section and re-run.")
        return EXIT_REFUSED if isinstance(c, dict) and card_secrets(c) else EXIT_INPUT
    stamps = card_stamps(c["path"], [f.strip() for f in c["stamp_files"]])
    text = card_text(c, stamps)
    home, key = doctor.genprompt_home(), c.get("key") or card_key(c["path"])
    card = home / "generated-prompts" / "by-repo" / f"{key}.profile.md"
    if not dry and requested_dry(home, key):
        say("dry-run request recorded by the hook: not written")
        dry = True
    if any(s.endswith(f"@{STAMP_NO_GIT}") for s in stamps):
        say(f"WARN  card  git unavailable: stamps are '{STAMP_NO_GIT}', so this card is re-derived every run")
    if dry:
        say(f"DRY RUN: would write {card}")
        doctor.write(text)
        say(CARD_DRY)
        return EXIT_OK
    card.parent.mkdir(parents=True, exist_ok=True)
    card.write_text(text, encoding="utf-8", newline="\n")
    say(f"CARD      {card}")
    say(f"stamp     {' ; '.join(stamps)}")
    say(CARD_NEW)
    return EXIT_OK


# JC-1 (1.8.0): a plain `yes` to `Send to …? (yes/no)` holds no grant, so the command turn that
# asks archives first (sent=copy) and stages the session's record, which the UserPromptSubmit hook
# created on the `--send` request (hooks/gp_hook.py); the hook then attaches the exact message to
# the yes and, after a real SendMessage, mark_sent rewrites sent=copy (docs/design-JC-1-send-turn.md).
SEND_TTL_S = 2 * 3600


def send_dir(home: Path) -> Path:
    return home / "tmp" / "send"


def write_json_atomic(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(data))
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def read_send(home: Path, sid: str) -> dict | None:
    """This session's send record, or None. A stale or unreadable one is deleted when read."""
    path = send_dir(home) / f"{sid}.json"
    try:
        rec = json.loads(path.read_text(encoding="utf-8"))
        fresh = time.time() - float(rec["at"]) <= SEND_TTL_S
    except FileNotFoundError:
        return None
    except (OSError, ValueError, TypeError, KeyError):
        rec, fresh = None, False
    if not fresh or not isinstance(rec, dict) or rec.get("session_id") != sid:
        path.unlink(missing_ok=True)
        return None
    return rec


def stage_send(home: Path, p: dict, file: str) -> str:
    """The archive's line for a `send_request` in the parts: the session record with this nonce
    gets the archived file and the names (sent=copy). Parts with a `send_request` and any other
    `sent` never get here: structural_problems refuses them (§10.8 item 5; S-3, 1.8.2)."""
    nonce, name = str(p.get("send_request")), str(p.get("send_to") or "")
    for path in sorted(send_dir(home).glob("*.json")):
        try:
            rec = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue                                  # not this request's record
        if not isinstance(rec, dict) or rec.get("nonce") != nonce:
            continue
        if rec.get("file") or not doctor.SENT_NAME_RE.match(name) \
                or not doctor.SENT_NAME_RE.match(str(p.get("send_from") or "")) \
                or time.time() - float(rec.get("at", 0)) > SEND_TTL_S:
            break
        rec.update(file=file, key=p["key"], repo_path=p.get("path") or "", send_to=name,
                   send_from=p["send_from"], staged_at=time.time())
        write_json_atomic(path, rec)
        return f"SEND      staged for {name}: on a plain `yes` the hook attaches the message"
    return ("WARN  send     not staged (no fresh, unstaged hook record for this send_request, or "
            "send_to/send_from is not a bare session name): on a yes, Read the archived file and send it")


def mark_sent(home: Path, key: str, file: str, name: str | list[str], team: bool = False) -> bool:
    """sent=copy -> sent=<name> in an archived file's line-1 header, after a real send; nothing
    else in the file changes, its time included. False when the file, its header or a name does not
    fit. With `team` (§10.9 item 4; team.py calls it) `name` is the list of every session the file
    went to: it replaces the field, and the flags gain `--send --team`."""
    names = name if isinstance(name, list) else [name]
    if not KEY_RE.match(key) or "/" in file or "\\" in file or not names \
            or not all(doctor.SENT_NAME_RE.match(n) for n in names):
        return False
    path = home / "generated-prompts" / key / file
    try:
        first, sep, rest = path.read_text(encoding="utf-8").partition("\n")
    except OSError:
        return False
    if team:
        meta, problems = doctor.parse_header(first)
        if meta is None or problems:
            return False
        flags = [f for f in meta.get("flags", "-").split() if f != "-"]
        meta.update(flags=" ".join(flags + [f for f in ("--send", "--team") if f not in flags]), sent=", ".join(names))
        order = [*doctor.HEADER_KEYS, *(k for k in doctor.HEADER_OPTIONAL if k in meta)]
        order += [k for k in meta if k not in order]      # a newer plugin's field stays, last
        new = "<!-- genprompt v3: " + " | ".join(f"{k}={meta[k]}" for k in order) + " -->"
        if new == first:
            return True
    else:
        new, n = re.subn(r"(?<= \| )sent=copy(?= \| | -->)", lambda _m: f"sent={names[0]}", first)
        if n != 1 or not first.startswith("<!-- genprompt v3: "):
            return False
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    # Windows refuses os.replace while a reader (the send guard) holds the file. The send is already in
    # team.py's log, so a refusal here is a False its caller reports, never a crash (R-C190b N-2).
    try:
        was = path.stat()
        tmp.write_text(new + sep + rest, encoding="utf-8", newline="\n")
        os.utime(tmp, ns=(was.st_atime_ns, was.st_mtime_ns))
        os.replace(tmp, path)
    except OSError:
        tmp.unlink(missing_ok=True)
        return False
    return True


def main(argv: list[str]) -> int:
    reconfigure = getattr(sys.stdout, "reconfigure", None)
    if callable(reconfigure):
        reconfigure(encoding="utf-8")
    if "--where" in argv:
        if argv != ["--where"]:
            say(USAGE)
            return EXIT_INPUT
        for row in where_lines():
            say(row)
        return EXIT_OK
    dry, replace, card = "--dry-run" in argv, "--replace" in argv, "--card" in argv
    rest = [a for a in argv if a not in ("--dry-run", "--replace", "--card")]
    if len(rest) > 1 or any(a.startswith("--") for a in rest) or (dry and replace) or (card and replace):
        say(USAGE)
        return EXIT_INPUT
    if card:
        try:
            raw = read_parts(rest[0] if rest else None)
            p = parse_parts(raw) if raw.strip() else None
        except (OSError, ValueError) as exc:
            say(f"FAIL  input  {exc}")
            return EXIT_INPUT
        # CP11 attempt 5, L2 (1.6.0): a card-fresh run called --card with nothing on stdin, got a bare
        # JSON parse error, and fell back to deriving. Empty input names the case and the way out.
        if p is None:
            say("FAIL  input  card input is empty: on a card-fresh run do not call --card; the card "
                "you read stands. To write or refresh a card, pass its JSON on stdin or as a file.")
            say("CARD NOT WRITTEN: no card input.")
            return EXIT_INPUT
        # CP11 attempt 2, L1 (1.6.0): card parts carried no `flags`, so a --card call that left off
        # --dry-run under a --dry-run request wrote the card. Card parts now carry the request's
        # flags as prompt parts do, and none at all is bad input: refused before the home is touched.
        flags = p.get("flags")
        if not isinstance(flags, str) or not flags.strip():
            say("FAIL  input  card parts need `flags`: the request's flag names, space-separated "
                "(`--go --dry-run`), or `-`, as in prompt parts")
            say("CARD NOT WRITTEN: add the request's flags to the parts file and re-run.")
            return EXIT_INPUT
        # P1-4 (1.7.0): a misspelt --dry-run (`--DRY-RUN`, `--go,--dry-run`) is not --dry-run, so
        # the card was written. Card flags hold Step 6's flag names (the lint's header-vocab list)
        # or `-` alone; anything else is bad input. Prompt parts keep the lint's WARN (§10).
        unknown = [] if flags.split() == ["-"] else \
            [t for t in flags.split() if t not in doctor.known_flags()]
        if unknown:
            say(f"FAIL  input  card parts' `flags`: unknown flag {' '.join(unknown)}; record the "
                "request's flag names, space-separated, or `-`")
            say("CARD NOT WRITTEN: fix the flags in the parts file and re-run.")
            return EXIT_INPUT
        if not dry and "--dry-run" in flags.split():
            say("dry-run signalled in parts: not written")
            dry = True
        return write_card(p, dry)
    try:
        p = load_parts(rest[0] if rest else None)
    except (OSError, ValueError) as exc:
        say(f"FAIL  input  {exc}")
        return EXIT_INPUT
    # Dry-run guard (1.4.0 fix, CP8 L1): a parts file whose pinned `flags` vocabulary records
    # --dry-run is never archived, even when the CLI flag was left off; the run is downgraded to a
    # dry run and exits as one, so the generator does not enter §10.6 recovery. Only `flags`
    # triggers it (no free-text match that could skip a real archive). 1.8.0: a generator that
    # records neither still gets a dry run when the hook recorded a dry-run request for the key
    # (requested_dry); with no record (hooks off, a Skill-tool call, --repo) the gap remains.
    if not dry and "--dry-run" in str(p.get("flags") or "").split():
        say("dry-run signalled in parts: not written")
        dry, replace = True, False
    elif not dry and isinstance(p.get("key"), str) and KEY_RE.match(p["key"]) \
            and requested_dry(doctor.genprompt_home(), p["key"]):
        say("dry-run request recorded by the hook: not written")
        dry, replace = True, False

    # R-lint H1/N2 and R-lint-3 M4/M5: every field is checked whole, before any is shown, cut to 200
    # characters (the task), lowercased into a card key (the path) or written: a status row has no
    # record for archive_checks to read, and a changed value is one redact() cannot see.
    secrets = field_secrets(p)
    if secrets:
        for msg in secrets:
            say(f"FAIL  secret               {msg}: remove it (a remote URL without its user:token@ part), "
                f"and rotate it if it was real")
        say("NOT ARCHIVED: a likely secret; nothing was written. Fix the parts file and re-run.")
        return EXIT_REFUSED
    cmd_by_letter = doctor.cmd_map()
    if not cmd_by_letter:
        say("FAIL  setup  cannot load the archetype table from tools/build_shims.py")
        return EXIT_INPUT
    problems = structural_problems(p, cmd_by_letter)
    for msg in problems:
        say(f"FAIL  fields  {msg}")
    if problems:
        say("NOT ARCHIVED: these fields name the record, so nothing could be written. Fix them and re-run.")
        return EXIT_INPUT
    p["task"], notes = normalise_task(p["task"])
    for note in notes:
        say(f"WARN  task  {note}")

    archive = doctor.genprompt_home() / "generated-prompts"      # resolved per run (E-21)
    shard = archive / "by-repo" / f"{p['key']}.tsv"
    target = None if p["archetype"] == "none" else archive / p["key"] / file_name(p, cmd_by_letter)
    row_fields = [p["date"], p["archetype"], p["slug"], target.name if target else "-", p["task"]]
    if target is not None and target.exists() and not replace and not dry:
        say(f"REFUSED  {target} already exists; an archive file is a record. A new request: pick "
            f"a new slug (`<slug>-reissue-<n>`); --replace only re-archives this same request "
            f"(§10.6).")
        return EXIT_EXISTS
    text = compose(p) if target is not None else ""
    # 1.4.1 (CP9 L3): a run whose own git was denied skipped the card step and archived silently.
    # A prompt (not a status row) of a non-dry-run request with no card for its repo says so,
    # in the dry run too, so the run can still write it. A WARN only: nothing is created here.
    repo_key = card_key(str(p.get("path") or ""))
    if target is not None and repo_key and "--dry-run" not in str(p.get("flags") or "").split() \
            and not (archive / "by-repo" / f"{repo_key}.profile.md").is_file():
        # 1.4.1 (CP9 L4): two no-git runs read "first" as optional and the card as needing git
        # 1.6.0 (CP11 attempt 7 L3): a run saw this as its last tool output and still deferred the
        # card to "a follow-up turn", so the line says in this turn, not a follow-up
        say(f"WARN  card     no profile card for {repo_key}: derive it and run archive.py --card "
            f"now, in this turn, not a follow-up; no git is needed (PROTOCOL Step 2)")
    verdicts, notes = {}, []
    if target is not None and "--short" not in str(p.get("flags") or "").split():
        # IMP-03: rows 15, 16, 21 and 22 come from the checks, not from the model
        text, verdicts, notes = apply_tool_rows(text, archive_checks(text, target.name, p, cmd_by_letter), dry)

    if dry:
        say("DRY RUN: nothing written.")
        say_tool_rows(verdicts, notes)
        fails, refused = 0, False
        if target is not None:
            exists = " (exists: needs --replace)" if target.exists() else ""
            say(f"would write  {target}  ({len(text.splitlines())} lines){exists}")
            say(f"line 1       {text.splitlines()[0]}")
            checks = archive_checks(text, target.name, p, cmd_by_letter)
            fails, _warns = report_lint(checks + record_checks(text, p, target, dry=True))
            # R-lint-2 N12: a check the real run refuses on (a secret, a user-level path) exits 4 here too,
            # not 1, which §10.6 reads as "archived, re-run with --replace"
            refused = any(c in STRICT_CHECKS and s == doctor.FAIL for c, s, _d in checks)
        # Only the dry run reads the shard outside the hold, for its preview; a real run reads it
        # in the hold below, so a parallel writer's half-done write is never read (BU-50b).
        try:
            _shard_new, row, how = new_shard_text(shard, p, row_fields,
                                                  target.name if (replace and target is not None) else None)
        except SHARD_READ_ERRORS as exc:
            say(unreadable_shard(shard, exc))
            return EXIT_INPUT
        say(f"would update {shard} ({how})")
        say(f"row          {row}")
        return EXIT_REFUSED if refused else EXIT_ERRORS if fails else EXIT_OK

    # 0. IMP-02 (1.6.0): check the composed text first; a FAIL writes nothing. The parts file stays
    # in tmp/ (never deleted), so the prompt is never lost: fix it there and re-run.
    if target is not None:
        pre = archive_checks(text, target.name, p, cmd_by_letter)
        if any(s == doctor.FAIL for _c, s, _d in pre):
            fails, _warns = report_lint(pre)
            say_tool_rows(verdicts, notes)
            say(f"NOT ARCHIVED: {fails} check(s) FAILED (listed above); nothing was written. Fix the "
                f"parts file and re-run.")
            return EXIT_REFUSED

    def write_record() -> None:                    # 1. write the record
        if target is not None:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8", newline="\n")

    shard.parent.mkdir(parents=True, exist_ok=True)
    try:  # BU-02: re-read and rewrite the shard in one hold, so a parallel writer's row is kept
        with doctor.file_lock(shard.with_name(shard.name + ".lock")):
            try:  # BU-50c: read the shard before the record, so an unreadable one writes nothing
                shard_new, row, how = new_shard_text(shard, p, row_fields,
                                                     target.name if (replace and target is not None) else None)
            except SHARD_READ_ERRORS as exc:
                say(unreadable_shard(shard, exc))
                return EXIT_INPUT
            write_record()
            shard.write_text(shard_new, encoding="utf-8", newline="\n")
            # Read back for the row check while still holding the lock: after it, a parallel
            # writer's write_text (truncate, then write) can be caught half done (BU-50).
            shard_lines = shard.read_text(encoding="utf-8").splitlines()
    except doctor.LockTimeout as exc:
        write_record()                             # a busy lock still leaves the record to fix
        say(f"FAIL  shard-lock           {exc}")
        say(f"ARCHIVED WITH ERRORS: {target} was written, but the shard row was not written (the lock "
            f"stayed busy). Re-run with --replace." if target is not None else
            "NOT ARCHIVED: the shard row was not written (the lock stayed busy). Re-run it.")
        return EXIT_ERRORS

    # 2. validate what is on disk: the file, and that the row parses back into the same 5 fields
    fails = warns = 0
    if target is not None:
        fails, warns = report_lint(archive_checks(target.read_text(encoding="utf-8"), target.name, p,
                                                  cmd_by_letter) + record_checks(text, p, target))
    sep = doctor.shard_separator(shard_lines)
    rows = [doctor.split_row(ln, sep) for ln in shard_lines if ln.strip() and not ln.startswith("#")]
    if row_fields not in rows:
        say(f"FAIL  shard-row            the row does not parse back as {doctor.shown(row_fields)}")
        fails += 1
    elif target is not None and sum(1 for r in rows if len(r) >= 4 and r[3] == target.name) != 1:
        say(f"FAIL  shard-row            {target.name} has more than one row in {shard.name}")
        fails += 1

    where = f"{target}" if target is not None else f"status row in {shard.name}"
    if fails:
        say(f"ARCHIVED WITH ERRORS: {where} was written, but {fails} check(s) FAILED (listed above). "
            f"Report the archive row as FAIL; fix the prompt and re-run with --replace.")
        return EXIT_ERRORS
    say(f"ARCHIVED  {where}" + (f"  ({warns} warning(s))" if warns else ""))
    say(f"ROW       {shard.name} ({how}): {row}")
    if target is not None and p.get("send_request"):
        say(stage_send(doctor.genprompt_home(), p, target.name))
    say_tool_rows(verdicts, notes)
    src = Path(rest[0]) if rest and rest[0] != "-" else None
    pruned = prune_tmp(doctor.genprompt_home(), src)
    if pruned:
        say(f"PRUNED    {pruned} parts file(s) older than {TMP_KEEP_DAYS} days from tmp/")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(doctor.guarded(main, sys.argv[1:], "archive.py"))
