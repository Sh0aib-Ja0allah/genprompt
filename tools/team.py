"""genprompt team state: the event log, the roster and the owner's yes, and the guard's snapshot.

Usage:  python tools/team.py <subcommand> --team <name> --repo <path> [arguments] [--dry-run]
        subcommands: init, roster, queue, interface, block, message, sent, report, verify, decide,
        status, handover, stop, sweep, resource, closeout (`python tools/team.py <subcommand>
        --help` lists each one's arguments)

The Prompt Engineer of a team (/genprompt:prompt-engineer) runs this tool through Bash; the model
computes no state, table or time itself. The send guard hook imports carrier() from this file.

Files, under the genprompt home (doctor.genprompt_home(), the one place the home is resolved):
  teams/<slug>@<key>/events.jsonl   one JSON object per line, append-only, written under the lock
  teams/<slug>@<key>/guard.json     the snapshot the send guard reads (temp file + os.replace)
  teams/<slug>@<key>/events.lock    present only while a call holds doctor.file_lock()
  teams/<slug>@<key>/owner-turns.jsonl   the prompts the owner typed in the Prompt Engineer's chat
                                    while a question or the roster waited for him, appended by the
                                    hook (1.9.0); read by `decide answer` and `roster yes`; deleted by
                                    the first write that leaves nothing waiting (a pause, a stop)
  teams/<slug>@<key>/STOP           the owner's stop file; this tool never writes it
  teams/STOP                        the owner's stop file for every team on this machine
  teams/_registry/<session>.json    the hook's registration of a Prompt Engineer session; this
                                    tool reads it (and `sweep` deletes old ones), never writes it
  tmp/next-<slug>@<key>-*.json      the PE's draft parts files (PE-E4); `queue draft` only records
                                    them, and `sweep` deletes those of a stopped team
  teams/_resources/<name>/resource.json   a resource lock (PE-E12), written by `resource add`;
  teams/_resources/<name>/slot-<n>/       a slot a worker took with mkdir (owner.txt inside);
                                    `resource break` removes a stale one, never creates one
<slug> is the team name, lowercased, every run of other characters turned into `-` (team-<hash>
when nothing is left); <key> is the repo key of guide/06-library.md §10.1.

Exit codes: 0 done (WARN lines allowed) · 1 done with errors · 2 bad input, nothing written ·
3 refused, nothing written · 4 busy: the lock stayed busy, nothing written.
--dry-run reads everything, takes no lock, writes nothing and prints what it would write.
Paths print POSIX-style, and the home prints as {home}, except under `status --where` and in
`block`, whose STOP and resource paths a worker has to open.
Importing this file has no side effect: no file is read or written, no home is looked up.
GENPROMPT_TEAM_CLOCK=<epoch seconds>[,<+HH:MM>] fixes the clock, and GENPROMPT_TEAM_LOCK_WAIT=<seconds>
shortens the lock wait (tests only).
Standard library only.
"""
from __future__ import annotations

import argparse
import functools
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import shutil
import sys
import textwrap
import time
import unicodedata
from pathlib import Path

EXIT_OK, EXIT_ERRORS, EXIT_INPUT, EXIT_REFUSED, EXIT_BUSY = 0, 1, 2, 3, 4
SCHEMA = 1
FIXED_KEYS = ("v", "seq", "ts", "tz", "ev", "by")
EVENT_KINDS = ("init", "registration", "roster", "queued", "sent", "report", "verified", "blocked",
               "unreachable", "confirm_again", "asked", "decided", "yes", "yes_expired", "stop",
               "tick", "resume", "drafted", "resource", "interface", "built", "setup")
BY = ("pe", "owner", "hook", "tool")
YES_IDLE_S = 8 * 3600              # ruling 1, §10.9 item 2: the yes ends after 8 h with no send
YES_SEND_RESULTS = ("delivered",)  # the `sent` results that count as a send (a copy is not one)
REGISTRATION_LIFE_S = 7 * 86400    # ruling 2: a registration lives 7 days, never past stop
REF_RE = re.compile(r"^[0-9a-f]{6}$")
TS_RE = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
TZ_RE = re.compile(r"^[+-]\d\d:\d\d$")
# Fields fold() indexes directly, per kind: a line without them is damaged (skipped, never repaired).
KIND_FIELDS = {"roster": ("name",), "confirm_again": ("name", "new_ref"), "unreachable": ("name",),
               "queued": ("unit",), "asked": ("qid",), "decided": ("qid",), "drafted": ("unit", "file"),
               "resource": ("name", "action"), "interface": ("id", "text"), "built": ("unit", "to", "file"),
               "setup": ("goal",)}
ADDRESS_RE = re.compile(r"^(?P<name>.+) \[(?P<ref>[0-9a-f]{6})\]$")
REPLACE_RETRY_S = 0.05             # temp file + os.replace: Windows refuses while a reader holds it
RESOURCE_STALE_MIN = 60            # PE-E12, DECIDE 7: a slot held longer shows stale (per resource)
RESOURCE_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")
# Ruling 2 (2026-11-27; the owner: "You decide all but money and sign-in"): the question timer never
# decides these classes; no answer means no. `spend` is money past a cap (a spend inside the cap needs
# no question), `account` is a sign-in or logout, `look` is the owner's eye on a LOOK FIRST picture
# (§4.32, 1.9.0: nobody else can say it looks right), `owner` is any other step only he can give: an
# edit to the repo's contract file, a step that file keeps for him, a report from outside the roster.
# The rest are outward or irreversible actions.
NEVER_AUTO = ("push", "merge", "release", "deploy", "spend", "install", "account", "destructive", "look", "owner")
# The default is the owner's (R-C190b S-1): the timer decides only a question the Prompt Engineer classes
# `technical`, a choice he may leave to it. Every other question, of class `none`, of no class or of a
# NEVER_AUTO class, waits for him, because words cannot tell an owner's question from a technical one.
TIMED = "technical"
# The words only help to name the class: a `technical` question that plainly names one of these is
# refused with the class it needs (OWNER_ONLY, and the contract files below). A question that asks for
# the same thing in other words is not caught here, which is why the default is the owner's.
OWNER_ONLY = (
    ("look", "a LOOK FIRST picture", r"\bLOOK FIRST\b|\bapprov\w*\b[^.?!]{0,40}\b(?:picture|mock-?up|screenshot)\b|"
     r"\b(?:picture|mock-?up|screenshot)\b[^.?!]{0,60}\b(?:approv\w*|looks? (?:right|good|ok))\b"),
    ("spend", "money", r"\b(?:I|we|you)\b[^.?!]{0,40}\b(?:spend|pay(?! down\b| attention\b)|buy|purchase|subscribe)\b|"
     r"\bpaid (?:run|plan|tier|service|api|test|account|subscription|licen[cs]e)\b|"
     r"\b(?:over|past|raise|exceed) (?:the|its|our|your) (?:cap|budget)\b"),
    ("account", "a sign-in", r"(?<![\w./-])/log(?:in|out)\b|\b(?:az|gh auth|npm|docker|gcloud|claude auth|vercel) "
     r"log(?:in|out)\b|\b(?:your|his|the owner's) (?:account|password|credentials?|api key|token)\b"),
    ("owner", "a report from outside the roster", r"\bUse this report from\b|\bWhich session sent this report\b"),
    ("owner", "a session off the roster", r"\bis not on the roster\. Add it as a worker\b"),   # 1.9.1, CP16 N2
    ("owner", "the repo's contract file", r"\bcontract file\b"))
# The owner's witness (R-C190c M-1): what he typed in the Prompt Engineer's chat while a question waited,
# as the hook saw it. `decide answer` takes only words that stand in such a turn.
OWNER_TURNS = "owner-turns.jsonl"
TURN_MAX = 20000                   # characters kept of one typed prompt
# A prompt the Prompt Engineer schedules for itself (the check-in, a question's timer) reaches the hook as
# plain text, as a typed one does. team.py writes both, on one line that starts with this mark, and the
# hook keeps no prompt that starts with it.
SCHEDULED_MARK = "genprompt scheduled:"
# Turns nobody typed, by their text, the only thing the hook sees (PE-S1): one of these tags anywhere, or
# one of these starts. Fail safe: a turn that may not be the owner's is not kept as his.
NOT_TYPED_TAGS = ("<cross-session-message", "<task-notification", "<system-reminder")
NOT_TYPED_STARTS = ("<", "Another Claude session sent a message", SCHEDULED_MARK)
# What a team prompt must carry (1.9.0): the team block of §4.28, or the two things that make a short
# form honest (§4.29, §4.31): it names what it continues, and it says the rest of that still stands.
BLOCK_HEAD = "TEAM, IN A SHARED TREE"
PROMPT_FILE_RE = re.compile(r"\b\d{4}-\d\d-\d\d-[\w+-]+\.md\b")
# The files that bind every session in the tree (guide/01-target-profile.md names them): no lane owns
# one, and a change to one needs the owner's words. A file that CLAUDE.md imports with `@` is not known
# here: the worker's own rule (§4.28) is all that covers it.
LANE_CHANGED = "lane changed"      # a roster event that says nothing about when the session was heard of
CONTRACT_FILE_RE = re.compile(
    r"(?i)(?:^|/)(?:(?:CLAUDE(?:\.local)?|AGENTS|GEMINI)\.md|\.github/copilot-instructions\.md|\.cursorrules|"
    r"\.windsurfrules|\.cursor/rules(?:/.*)?|\.claude/(?:settings(?:\.local)?\.json|rules(?:/.*)?))$")
INTERFACE_RE = re.compile(r"^[A-Za-z0-9][\w-]{0,19}$")
# 1.11.1 (item 12): the contract files guide/01-target-profile.md binds at a repo's root. With none of
# them the team's first unit is :onboard, and `queue add` refuses any other unit until one is queued.
CONTRACT_AT_ROOT = ("CLAUDE.md", ".claude/CLAUDE.md", "AGENTS.md")
ONBOARD = "onboard"
# 1.12.0 (CP20 team haiku): a readiness check is a unit of its own, queued by `setup --ready` ahead of the
# plan's units, so its report never closes a real unit (CP20 P recorded them as ONBOARD and T-03).
READINESS = "readiness"
PARENT_LINES = 8                   # a short form names its parent in its first lines

_cache: dict[str, object] = {}


# --- lazy loads: importing this file must touch nothing -----------------------------------------

def _load(name: str, file: str):
    if name not in _cache:
        spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / file)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _cache[name] = mod
    return _cache[name]


def doctor():
    return _load("genprompt_doctor_for_team", "doctor.py")


def archive():
    return _load("genprompt_archive_for_team", "archive.py")


# --- the carrier: the one definition the send guard compares against ----------------------------

def carrier(file: str, key: str, repo_path: str, pe_name: str) -> str:
    """The three header lines of a team message (guide/06-library.md §10.8 item 6; line 2 is one
    line). The whole message is carrier(...) followed by the archived fenced block, byte for byte."""
    return (f"genprompt prompt {file} for {key} (paste-equivalent)\n"
            f"First run `git rev-parse --show-toplevel`. If it is not {repo_path} (same directory; "
            f"slash style and drive-letter case aside), reply \"wrong session\" to the sender and read "
            f"no further.\n"
            f"When done, send your report with SendMessage to \"{pe_name}\".\n")


def fenced_block(text: str) -> str | None:
    """The archived prompt: the longest backtick fence, opening to closing line (doctor's rule)."""
    found = doctor().fences(text)
    if not found:
        return None
    _t, start, end, _body = max(found, key=lambda b: len(b[3]))
    lines = text.splitlines()
    if end >= len(lines):
        return None
    return "\n".join(lines[start:end + 1])


# --- names, keys, folders, clock ----------------------------------------------------------------

def slugify(team: str) -> str:
    """ASCII folder name: accents and case fold away ("Équipe" -> "equipe"), so two names that
    differ only in accents or case share a folder (init's lead check still refuses a second Prompt
    Engineer there). When a letter has no ASCII form, or nothing is left, a short hash of the name
    is added, so such a name does not collide with its letters-dropped spelling."""
    flat = "".join(ch for ch in unicodedata.normalize("NFKD", team) if not unicodedata.combining(ch))
    s = re.sub(r"[^a-z0-9]+", "-", flat.lower()).strip("-")
    tag = hashlib.sha256(team.encode("utf-8")).hexdigest()[:8]
    if not s:
        return "team-" + tag
    lost = any(ch.isalnum() and not ch.isascii() for ch in flat)
    return f"{s}-{tag}" if lost else s


def repo_key(repo: str) -> str:
    return archive().card_key(repo)


def teams_root(home: Path) -> Path:
    return home / "teams"


def team_dir(home: Path, team: str, repo: str) -> Path:
    return teams_root(home) / f"{slugify(team)}@{repo_key(repo)}"


def registry_dir(home: Path) -> Path:
    return teams_root(home) / "_registry"


def shown(path: Path, home: Path) -> str:
    """A home path as printed everywhere but `status --where`: {home}/..."""
    try:
        return "{home}/" + path.resolve().relative_to(home.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def lock_wait() -> float:
    raw = os.environ.get("GENPROMPT_TEAM_LOCK_WAIT", "").strip()
    try:
        return float(raw) if raw else doctor().LOCK_WAIT_S
    except ValueError:
        return doctor().LOCK_WAIT_S


def now() -> tuple[float, str]:
    """(epoch seconds, local offset +HH:MM)."""
    fixed = os.environ.get("GENPROMPT_TEAM_CLOCK", "").strip()
    if fixed:
        t, _, tz = fixed.partition(",")
        return float(t), tz or "+00:00"
    t = time.time()
    off = time.localtime(t).tm_gmtoff or 0
    sign = "+" if off >= 0 else "-"
    return t, f"{sign}{abs(off) // 3600:02d}:{abs(off) % 3600 // 60:02d}"


def iso(t: float) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


@functools.lru_cache(maxsize=8192)
def epoch(ts: str) -> float:
    # Cached (BU6-31): every read validates every line's ts, and strptime is the slow part of a tick.
    import calendar
    return float(calendar.timegm(time.strptime(ts, "%Y-%m-%dT%H:%M:%SZ")))


def local_hhmm(ts: str, tz: str, today: str | None = None) -> str:
    """HH:MM on the clock the event was written with; `Nov 29 18:05` when not on `today`."""
    sign = -1 if tz.startswith("-") else 1
    hh, _, mm = tz.lstrip("+-").partition(":")
    t = epoch(ts) + sign * (int(hh or 0) * 3600 + int(mm or 0) * 60)
    day = time.strftime("%Y-%m-%d", time.gmtime(t))
    if today is not None and day != today:
        return time.strftime("%b %d %H:%M", time.gmtime(t))
    return time.strftime("%H:%M", time.gmtime(t))


# --- the event log ------------------------------------------------------------------------------

def read_events(folder: Path) -> tuple[list[dict], list[int]]:
    """(events, line numbers that could not be read). A damaged line is skipped, never repaired."""
    return parse_events(read_raw(folder))


def read_raw(folder: Path) -> str:
    """events.jsonl as text ("" when it does not exist), read with one open."""
    try:
        return (folder / "events.jsonl").read_bytes().decode("utf-8", errors="replace")
    except FileNotFoundError:
        return ""


def parse_events(raw: str) -> tuple[list[dict], list[int]]:
    events, damaged = [], []
    for n, line in enumerate(raw.split("\n"), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            damaged.append(n)
            continue
        if not well_formed(obj):
            damaged.append(n)
            continue
        events.append(obj)
    return events, damaged


def well_formed(obj) -> bool:
    """The six fixed keys with their types, and the fields fold() needs for the event's kind."""
    if not isinstance(obj, dict) or any(k not in obj for k in FIXED_KEYS):
        return False
    seq, ts, tz, ev = obj["seq"], obj["ts"], obj["tz"], obj["ev"]
    if not isinstance(seq, int) or isinstance(seq, bool) or seq < 1 or not isinstance(ev, str):
        return False
    if not (isinstance(ts, str) and TS_RE.match(ts) and isinstance(tz, str) and TZ_RE.match(tz)):
        return False
    try:
        epoch(ts)
    except ValueError:                                 # e.g. month 13
        return False
    return all(isinstance(obj.get(k), str) for k in KIND_FIELDS.get(ev, ()))


def seq_gaps(events: list[dict]) -> list[int]:
    seen = sorted(e["seq"] for e in events if isinstance(e.get("seq"), int))
    want = set(range(1, (seen[-1] if seen else 0) + 1))
    return sorted(want - set(seen))


def event_line(seq: int, ev: str, by: str, fields: dict, clock: tuple[float, str]) -> str:
    t, tz = clock
    obj = {"v": SCHEMA, "seq": seq, "ts": iso(t), "tz": tz, "ev": ev, "by": by}
    obj.update(fields)
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


class Busy(Exception):
    pass


class Refused(Exception):
    """A refusal decided under the lock, from the state as it is when the events would be written."""


GUARD_STALE: list[str] = []        # set when guard.json could not be rewritten; main() exits 1


def write_events(folder: Path, new: list[tuple[str, str, dict]], dry: bool,
                 check=None) -> list[str]:
    """Append events under the lock, then rewrite guard.json; returns the lines written. Under
    --dry-run nothing is locked or written and the lines that would be appended are returned.
    `check(state)` runs on the log as read under the hold and returns a refusal or None: a refusal
    decided on a read taken before the lock lets two callers both pass (two PEs running init)."""
    clock = now()
    if dry:
        events, _ = read_events(folder)
        why = check(fold(events)) if check else None
        if why:
            raise Refused(why)
        last = max((e["seq"] for e in events if isinstance(e.get("seq"), int)), default=0)
        return [event_line(last + i + 1, ev, by, f, clock) for i, (ev, by, f) in enumerate(new)]
    folder.mkdir(parents=True, exist_ok=True)
    try:
        with doctor().file_lock(folder / "events.lock", wait=lock_wait()):
            raw = read_raw(folder)                       # one read under the hold (BU6-31)
            events, _ = parse_events(raw)
            why = check(fold(events)) if check else None
            if why:
                raise Refused(why)
            last = max((e["seq"] for e in events if isinstance(e.get("seq"), int)), default=0)
            lines = [event_line(last + i + 1, ev, by, f, clock) for i, (ev, by, f) in enumerate(new)]
            lead = "" if not raw or raw.endswith("\n") else "\n"      # a torn last line stays alone
            with (folder / "events.jsonl").open("a", encoding="utf-8", newline="\n") as h:
                h.write(lead + "".join(ln + "\n" for ln in lines))
            # The log as just written, without reading it again: what was read plus what was added.
            guard_from_log(folder, events + [json.loads(ln) for ln in lines])
            return lines
    except doctor().LockTimeout as exc:
        raise Busy(str(exc)) from exc


def guard_from_log(folder: Path, events: list[dict] | None = None) -> None:
    """Rewrite guard.json from the log (the caller holds the lock). If the replace still fails after
    its retry, say so and fail closed: guard.json keeps `seq` of the last event it was built from,
    so a reader that compares it with events.jsonl sees it is behind (the hook's half, BU-06)."""
    if events is None:
        events, _ = read_events(folder)
    try:
        snap = guard_snapshot(fold(events))
        write_guard(folder, snap)
        if not snap["waiting"]:
            drop_owner_turns(folder)                     # his typed prompts are kept only while he is awaited
    except OSError as exc:
        GUARD_STALE.append(str(exc))
        say(f"FAIL  guard  guard.json not rewritten ({exc.strerror or exc}); "
            "the next locked call rebuilds it")


def rebuild_guard(folder: Path) -> None:
    """Rewrite guard.json from the log under the lock (every locked call does it)."""
    with doctor().file_lock(folder / "events.lock", wait=lock_wait()):
        guard_from_log(folder)


# --- folding the log into state -----------------------------------------------------------------

def fold(events: list[dict]) -> dict:
    """The team's state from its events, in seq order."""
    st: dict = {"init": None, "registration": None, "roster": {}, "stopped": False, "paused": False,
                "last_event": None, "seq": 0, "yes_at": None, "last_send": None, "units": {}, "order": [],
                "questions": {}, "since": {}, "confirm_at": {}, "last_tick": None, "last_tables": None,
                "resources": {}, "reached": {}, "briefed": set(), "interfaces": {}, "holds": {}, "used_turns": set(),
                "setup": None, "events": events}
    for e in sorted(events, key=lambda x: x.get("seq", 0)):
        st["seq"] = max(st["seq"], e.get("seq", 0))
        st["last_event"] = e
        kind = e.get("ev")
        was = {n: r.get("state") for n, r in st["roster"].items()}
        if kind == "init":
            st["init"] = e
            st["stopped"] = False
        elif kind == "registration":
            st["registration"] = e
        elif kind == "setup":                           # 1.12.0: the defaults the PE took; a later one updates
            st["setup"] = {**(st["setup"] or {}), **{k: e[k] for k in ("goal", "plan", "workers", "planner") if k in e}}
            if e.get("done"):                           # R-team2 H1: the latch; nothing takes it back
                st["setup"].update(done=e["ts"], migrated=bool(e.get("migrated")))
            if e.get("turn_id"):                        # R-team2-2 N2: his words that made the sheet smaller
                st["used_turns"].add(e["turn_id"])
        elif kind == "roster":
            r = st["roster"].setdefault(e["name"], {"name": e["name"]})
            new_process(st, e["name"], e.get("ref"))
            for k in ("ref", "role", "lane", "model", "model_stated", "state"):
                if k in e:
                    r[k] = e[k]
        elif kind == "confirm_again":
            r = st["roster"].setdefault(e["name"], {"name": e["name"]})
            new_process(st, e["name"], e["new_ref"])
            r.update(ref=e["new_ref"], state="confirm_again")
        elif kind == "unreachable":
            r = st["roster"].get(e["name"])
            if r is not None:
                r["state"] = "unreachable"
        elif kind == "yes":
            for addr in e.get("names", []):
                m = ADDRESS_RE.match(addr)
                if m and m["name"] in st["roster"]:
                    new_process(st, m["name"], m["ref"])
                    st["roster"][m["name"]].update(ref=m["ref"], state="confirmed")
            st["yes_at"] = e["ts"]
            if e.get("turn_id"):
                st["used_turns"].add(e["turn_id"])
        elif kind == "yes_expired":
            for addr in e.get("names", []):
                m = ADDRESS_RE.match(addr)
                name = m["name"] if m else addr
                if name in st["roster"] and st["roster"][name].get("state") == "confirmed":
                    st["roster"][name]["state"] = "expired"
        elif kind == "stop":
            st["stopped"] = e.get("reason") != "pause"
            st["paused"] = e.get("reason") == "pause"
        elif kind == "sent":
            # A send extends the yes only while the yes is in force (BU-33 S-1): one recorded after
            # it lapsed, before any call wrote yes_expired, must not revive it without the owner.
            marks = [epoch(ts) for ts in (st["yes_at"], st["last_send"]) if ts]
            if (e.get("result") in YES_SEND_RESULTS and st["yes_at"]
                    and epoch(e["ts"]) <= max(marks) + YES_IDLE_S):
                st["last_send"] = e["ts"]
        elif kind == "resource":
            if e["action"] == "add":
                st["resources"][e["name"]] = {"slots": e.get("slots", 1), "gate": e.get("gate", "-"),
                                              "stale_min": e.get("stale_min", RESOURCE_STALE_MIN)}
        elif kind == "resume":
            st["stopped"] = st["paused"] = False
            if st["init"] and isinstance(e.get("nonce"), str) and e["nonce"]:
                st["init"] = dict(st["init"], pe_nonce=e["nonce"])     # the guard follows the new PE
            for r in st["roster"].values():
                if r.get("state") in ("confirmed", "expired"):
                    r["state"] = "confirm_again"
        for n, r in st["roster"].items():               # when each entry came to its state (C-190e)
            if r.get("state") != was.get(n):
                r["state_seq"] = e.get("seq", 0)
        _fold_work(st, e)
        s, u = st["setup"], st["units"].get(e.get("unit")) if kind == "sent" else None
        if (u is not None and s is not None and not s.get("done") and e.get("result") in ("delivered", "copy")
                and u.get("skill") not in SETUP_SKILLS):
            s["done"] = e["ts"]                         # R-team2-2: the latch stands in the send itself too
    return st


AWAITING = ("proposed", "confirm_again", "expired", "held")     # a roster entry that waits for his yes


def waiting_for(st: dict, t: float | None = None) -> list[str]:
    """What waits for the owner: each open question, and the roster (one thing) while an entry waits for his
    yes or his yes has lapsed (C-190e, R-C190d S-4). Nothing during a pause or after a stop (R-C190d S-3)."""
    if st["stopped"] or st["paused"]:
        return []
    t = now()[0] if t is None else t
    until = yes_until(st)
    roster = (any(r.get("state") in AWAITING for r in st["roster"].values())
              or (until is not None and epoch(until) < t))
    return [q["qid"] for q in st["questions"].values() if q["open"]] + (["the roster"] if roster else [])


def waiting(st: dict) -> bool:
    """The hook keeps his typed prompts only while this holds."""
    return bool(waiting_for(st))


def new_process(st: dict, name: str, ref: str | None) -> None:
    """A ref belongs to one process (§10.9 item 3). Under a new one the session has had neither the team
    block nor the interface words the old one had (R-C190b S-2). What its unit was sent stays: each send
    keeps its ref, so a restart neither drops a LOOK FIRST nor the owner's words its unit had (R-C190c S-1)."""
    old = st["roster"].get(name, {}).get("ref")
    if old and ref and ref != old:
        st["briefed"].discard(name)
        st["holds"].pop(name, None)


def _fold_work(st: dict, e: dict) -> None:
    """Units, questions, ticks, and when each session was last heard of."""
    kind, units = e.get("ev"), st["units"]
    stamp = (e["ts"], e["tz"])
    if kind in ("roster", "confirm_again", "unreachable") and e.get("why") != LANE_CHANGED:
        st["since"][e["name"]] = stamp
        if kind == "confirm_again":
            st["confirm_at"][e["name"]] = stamp
    elif kind == "queued":
        u = units.setdefault(e["unit"], {"unit": e["unit"], "failures": [], "sends": 0})
        u.update(title=e.get("title", ""), worker=e.get("worker"), size=e.get("size"),
                 depends=list(e.get("depends") or []), milestone=e.get("milestone") or "-", status="queued",
                 skill=e.get("skill") or "-")
        if e["unit"] not in st["order"]:
            # 1.12.0: readiness checks first, then :onboard (1.11.1, item 12), then the rest in turn
            lead = sum(1 for x in st["order"] if units[x].get("skill") == READINESS)
            if u["skill"] == READINESS:
                st["order"].insert(lead, e["unit"])
            elif u["skill"] == ONBOARD:
                st["order"].insert(lead, e["unit"])
            else:
                st["order"].append(e["unit"])
    elif kind == "sent":
        u = units.get(e.get("unit"))
        m = ADDRESS_RE.match(e.get("to", ""))
        if m:
            st["since"][m["name"]] = stamp
        if m and e.get("result") in ("delivered", "copy"):         # what this session has been sent, by ref
            st["reached"].setdefault(m["name"], []).append((e.get("file"), e.get("unit"), e.get("seq", 0), m["ref"]))
            if e.get("block"):                                     # the team block has reached it (§4.28)
                st["briefed"].add(m["name"])
            st["holds"].setdefault(m["name"], {}).update(e.get("interfaces") or {})
        if u is not None and e.get("result") in ("delivered", "copy"):
            # The base stands from the unit's first send until a check says ok (R-C190 M-3): a ruling or a
            # fix sent meanwhile would else put the unit's own first commits outside its range.
            base = u.get("base")
            if base in (None, "-") or u["status"] in ("queued", "verified"):
                base, u["claimed"] = e.get("base", "-"), []
            u.update(status="inflight", sent=stamp, to=e.get("to"), file=e.get("file"), base=base,
                     report=None)
            u["sends"] += 1
            u.pop("draft", None)                                   # PE-E4: the draft went out
        if u is not None:                                          # 1.11.1: any recorded send ends a pending one
            u.pop("built", None)
    elif kind == "built":
        # 1.11.1 (CP18e H5): `message` built the text; until a `sent` of this unit it is pending, NOT SENT
        u = units.get(e.get("unit"))
        if u is not None:
            u["built"] = {"to": e.get("to"), "file": e.get("file"), "ts": e["ts"], "tz": e["tz"]}
    elif kind == "drafted":
        u = units.get(e["unit"])
        if u is not None:
            u["draft"] = {"file": e["file"], "base": e.get("base", "-"), "ts": e["ts"]}
    elif kind == "report":
        st["since"][e.get("from", "")] = stamp
        u = units.get(e.get("unit"))
        if u is not None:
            # One report fails its unit once, whatever the check of it adds (1.9.0).
            u.update(report=e, reported=stamp, counted=e.get("status") in ("partial", "blocked"))
            u["claimed"] = list(dict.fromkeys([*u.get("claimed", []), *e.get("commits", [])]))
            u.pop("unchecked", None)
            if u["counted"]:
                u["failures"].append((e["status"], stamp))
                u["status"] = "failed"
            else:
                u["status"] = "reported"
    elif kind == "verified":
        u = units.get(e.get("unit"))
        if u is not None:
            # An open check is written as `flagged` with `unchecked` beside it (R-C190b N-1): 1.8.4 takes
            # any other result as ok, so after a rollback it would release the units that wait on this one.
            why = e.get("unchecked") or (e.get("why") if e.get("result") == "unchecked" else None)
            if why:
                u["unchecked"] = why                              # still `reported`: nothing is released on it
                u["unchecked_commits"] = list(e.get("contract_commits") or [])
                if u["status"] in ("flagged", "verified"):
                    u["status"] = "reported"
            elif e.get("result") == "flagged":
                if not u.get("counted"):
                    u["failures"].append(("flagged", stamp))
                u.update(status="flagged", counted=True)
                # every later check looks at these paths again, whichever commits its report lists
                u["flagged_paths"] = sorted({*u.get("flagged_paths", []), *(e.get("outside_lane") or [])})
            else:
                u.pop("flagged_paths", None)
                u["skipped"] = list(e.get("skipped") or [])       # a base the Prompt Engineer moved past them
                if (u.get("report") or {}).get("status") in ("partial", "blocked"):
                    u["status"] = "failed"                        # its commits are real; its work is not done
                else:
                    u["status"], u["failures"] = "verified", []   # Q-7: an ok verify clears it
    elif kind == "interface":
        if e["text"]:
            st["interfaces"][e["id"]] = {"units": list(e.get("units") or []), "text": e["text"], "at": stamp}
        else:                                                     # `interface end`: the units no longer meet
            st["interfaces"].pop(e["id"], None)
    elif kind == "blocked":
        u = units.get(e.get("unit"))
        if u is not None:
            u.update(status="blocked", blocked_by=e.get("by_unit", "-"))
    elif kind == "asked":
        st["questions"][e["qid"]] = dict(e, open=True)
    elif kind == "decided":
        if e.get("turn_id"):
            st["used_turns"].add(e["turn_id"])
        q = st["questions"].get(e["qid"])
        if q is not None:
            q.update(open=False, decided=e)
    elif kind == "tick":
        st["last_tick"] = e
        if e.get("printed") == "tables":
            st["last_tables"] = e


def yes_until(st: dict) -> str | None:
    """Ruling 1 (§10.9 item 2): the yes ends 8 h after the later of the owner's last yes and the
    last delivered send, and at stop and closeout. No other event extends it: the check-in's ticks
    would otherwise keep it alive forever."""
    if st["stopped"] or not any(r.get("state") == "confirmed" for r in st["roster"].values()):
        return None
    marks = [epoch(ts) for ts in (st["yes_at"], st["last_send"]) if ts]
    return iso(max(marks) + YES_IDLE_S) if marks else None


def guard_snapshot(st: dict) -> dict:
    """guard.json, exactly as the send guard reads it (team-tool design 3.2)."""
    init = st["init"] or {}
    return {"v": SCHEMA, "team": init.get("team"), "slug": init.get("slug"), "key": init.get("key"),
            "repo_path": init.get("repo_path"), "pe_name": init.get("pe_name"),
            "pe_nonce": init.get("pe_nonce"), "stopped": bool(st["stopped"]), "paused": bool(st["paused"]),
            # the hook keeps the owner's typed prompts only while this is true (R-C190c M-1)
            "waiting": waiting(st),
            "yes_until": yes_until(st),
            "last_event": st["last_event"]["ts"] if st["last_event"] else None, "seq": st["seq"],
            "roster": [{"name": r["name"], "ref": r.get("ref"), "state": r.get("state")}
                       for r in st["roster"].values()]}


def write_guard(folder: Path, snap: dict) -> None:
    tmp = folder / f"guard.json.{os.getpid()}.tmp"
    tmp.write_text(json.dumps(snap, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    deadline = time.monotonic() + REPLACE_RETRY_S
    while True:
        try:
            os.replace(tmp, folder / "guard.json")
            return
        except PermissionError:
            if time.monotonic() >= deadline:
                tmp.unlink(missing_ok=True)
                raise
            time.sleep(0.001)


def read_guard(path: Path, wait: float = 0.1) -> dict | None:
    """guard.json for a reader (the hook): retry PermissionError up to `wait` seconds, then None.
    None also for a missing or unreadable file; the guard refuses on None."""
    deadline = time.monotonic() + wait
    while True:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else None
        except PermissionError:
            if time.monotonic() >= deadline:
                return None
            time.sleep(0.001)
        except (OSError, ValueError):
            return None


# --- the owner's witness (R-C190c M-1) ------------------------------------------------------------

def record_owner_turn(folder: Path, seq: object, text: str) -> None:
    """The hook's half: append one prompt the owner typed while a question waited, with the log's seq as
    guard.json showed it, so `decide answer` can tell a turn typed after the question from one before.
    A turn typed_by_owner refuses is not kept."""
    if not typed_by_owner(text):
        return
    line = json.dumps({"id": os.urandom(4).hex(), "ts": iso(now()[0]), "seq": seq if isinstance(seq, int) else 0,
                       "text": text[:TURN_MAX]})
    with (folder / OWNER_TURNS).open("a", encoding="utf-8", newline="\n") as f:
        f.write(line + "\n")


def owner_turns(folder: Path) -> list[dict]:
    """The recorded turns; a line that cannot be read is skipped."""
    try:
        raw = (folder / OWNER_TURNS).read_bytes().decode("utf-8", errors="replace")
    except FileNotFoundError:
        return []
    out = []
    for ln in raw.splitlines():
        try:
            t = json.loads(ln)
        except ValueError:
            continue
        if isinstance(t, dict) and isinstance(t.get("seq"), int) and isinstance(t.get("text"), str):
            out.append(t)
    return out


def drop_owner_turns(folder: Path) -> None:
    """Typed prompts are kept only while a question waits."""
    try:
        (folder / OWNER_TURNS).unlink(missing_ok=True)
    except OSError as exc:
        say(f"WARN  turns  {OWNER_TURNS} not deleted ({exc.strerror or exc}); the next write deletes it")


def quoted(text: str) -> str:
    """Words as compared: one space for any run of blanks, no quote marks around them."""
    return same(text).strip("\"“” ")


def turn_lines(t: dict) -> list[tuple[str, str]]:
    """(identity, text) of what a kept turn can answer with: the whole message, and each line of a short one
    (at most 5 lines, 500 characters) that is no slash command and holds no report (R-C190d S-1)."""
    tid, text = str(t.get("id") or f"{t.get('ts')}#{t.get('seq')}"), str(t.get("text", ""))
    out = [(f"{tid}:*", text)]
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if 1 < len(lines) <= 5 and len(text) <= 500 and not text.lstrip().startswith("/") \
            and not any("GENPROMPT-REPORT" in ln for ln in lines):
        out += [(f"{tid}:{i}", ln) for i, ln in enumerate(lines)]
    return out


def turn_used(ident: str, used: set) -> bool:
    """A whole message and any of its lines are one answer each, never two."""
    tid, _, part = ident.rpartition(":")
    return any(u == ident or (u.rpartition(":")[0] == tid and "*" in (part, u.rpartition(":")[2])) for u in used)


TAG_RE = re.compile(r"^\s*(?P<tag>[^:\n]{1,40}?)\s*:\s*(?P<rest>\S.*)$|^\s*(?P<qid>Q-\S+)\s+(?P<rest2>\S.*)$", re.S)


def find_turn(c: "Ctx", since: int, words: str, tags: list[str]) -> tuple[dict | None, str, str]:
    """(the kept turn, the identity of its part, "") that holds `words`, typed after seq `since`: his whole
    message or one line of it, used for nothing else yet. When more than one thing waited as he typed it,
    the part must name what it answers ("Q-1: yes", "A: go"). Else (None, "", why not)."""
    turns = [t for t in owner_turns(c.folder) if t["seq"] >= since]
    if not turns:
        return None, "", "none"
    w, why = quoted(words), "missing"
    names = {x.casefold() for x in tags}
    for t in turns:
        for ident, part in turn_lines(t):
            m = TAG_RE.match(part)
            tag, rest = ((m["tag"] or m["qid"]), (m["rest"] or m["rest2"])) if m else (None, None)
            named = tag is not None and tag.strip().casefold() in names and quoted(rest) == w
            if not named and quoted(part) != w:
                continue
            if turn_used(ident, c.st["used_turns"]):
                why = "used"
                continue
            if not named:
                at = fold([e for e in c.events if e.get("seq", 0) <= t["seq"]])
                crowd = waiting_for(at, epoch(t["ts"]) if TS_RE.match(str(t.get("ts", ""))) else None)
                if len(crowd) > 1:
                    why = "crowd:" + ", ".join(crowd)
                    continue
            return t, ident, ""
    return None, "", why


def turn_refusal(what: str, words: str, why: str, again: str, name: str, since: str) -> str:
    if why == "none":
        return (f"REFUSED {what}: nothing he typed since {since} was kept: show him {again} again now and "
                "record what he types")
    if why == "used":
        return f'REFUSED {what}: "{quoted(words)}" already answered another question: one typed line answers one thing'
    if why.startswith("crowd:"):
        return (f'REFUSED {what}: "{quoted(words)}" was typed while {why[6:]} waited; ask him to name what he answers '
                f'("{name}: {quoted(words)}")')
    return f'REFUSED {what}: "{quoted(words)}" is in no turn the owner typed since it was asked; quote his message as he typed it'


def typed_by_owner(text: str) -> bool:
    """Whether the hook may keep this prompt as one the owner typed: not a tagged or scheduled turn."""
    t = text.lstrip()
    return bool(t) and not t.startswith(NOT_TYPED_STARTS) and not any(tag in text for tag in NOT_TYPED_TAGS)


def checkin_steps() -> list[str]:
    """§10.9 item 8's steps, read from the guide, so the check-in's prompt holds them as written there."""
    try:
        lines = (Path(__file__).resolve().parent.parent / "guide" / "06-library.md").read_text(
            encoding="utf-8").splitlines()
        at = next(i for i, ln in enumerate(lines) if ln.startswith("8. **The check-in**"))
    except (OSError, StopIteration):
        return ["Read guide/06-library.md §10.9 item 8 and run its steps, `team.py status --tick` first"]
    steps: list[str] = []
    for ln in lines[at + 1:]:
        if not ln.strip():
            break
        if ln.startswith("   - "):
            steps.append(ln[5:].strip())
        elif steps:
            steps[-1] += " " + ln.strip()
    return [x.rstrip(";.") for x in steps]


def checkin_prompt(team: str, repo: str) -> str:
    """The check-in job's prompt, on one line (R-C190c M-1): no line of it can stand as the owner's answer."""
    return (f'{SCHEDULED_MARK} the check-in of team "{team}" (guide/06-library.md §10.9 item 8). Each tick: '
            + "; ".join(checkin_steps()) + f'. Every team.py call takes --team "{team}" --repo "{repo}".')


def checkin_job(team: str, repo: str) -> str:
    return f"CronCreate cron \"*/10 * * * *\" recurring, prompt: {checkin_prompt(team, repo)}"


def timer_prompt(team: str, repo: str, qid: str) -> str:
    return (f'{SCHEDULED_MARK} the timer of question {qid} in team "{team}": run team.py decide due --qid {qid} '
            f'--team "{team}" --repo "{repo}", then report its line as printed.')


# --- registrations (the hook's files; read only) ------------------------------------------------

def find_registration(home: Path, nonce: str) -> tuple[Path | None, dict | None, bool]:
    """(path, data, unreadable_seen) for the registry file holding `nonce`."""
    folder = registry_dir(home)
    bad = False
    if not folder.is_dir():
        return None, None, bad
    for p in sorted(folder.glob("*.json")):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            bad = True
            continue
        if isinstance(data, dict) and data.get("nonce") == nonce:
            return p, data, bad
    return None, None, bad


def stop_files(home: Path, folder: Path) -> list[Path]:
    return [p for p in (folder / "STOP", teams_root(home) / "STOP") if p.exists()]


def git(repo: str, *args: str) -> str | None:
    try:
        proc = subprocess.run(["git", "--no-optional-locks", "-C", repo, *args], capture_output=True,
                              encoding="utf-8", errors="replace", timeout=30, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    return proc.stdout.strip() if proc.returncode == 0 else None


def option_rev(*revs) -> str | None:
    """H-1 (1.7.0): the first rev a model gave (--base, --head, --commits) that git would read as
    an option: `--base=--output=<file>` made verify's rev-list write that file. Refused before any
    git call; the git calls that take such a rev also put --end-of-options before it, but plain
    rev-parse prints that word back instead of ending its options, so the refusal guards it."""
    return next((str(r) for r in revs if str(r).startswith("-")), None)


# --- output -------------------------------------------------------------------------------------

def say(msg: str = "") -> None:
    sys.stdout.write(msg + "\n")


def report_damage(damaged: list[int], gaps: list[int]) -> int:
    for n in damaged:
        say(f"WARN  state  line {n} unreadable, skipped")
    if gaps:
        say(f"WARN  state  seq gap: {', '.join(map(str, gaps[:10]))} missing")
    return EXIT_ERRORS if damaged else EXIT_OK


def emit(lines: list[str], dry: bool, home: Path, folder: Path) -> None:
    if dry:
        say("DRY RUN: nothing written")
        for ln in lines:
            say(f"would append  {ln}")
        say(f"would rewrite {shown(folder / 'guard.json', home)}")
    elif lines:
        first, last = json.loads(lines[0])["seq"], json.loads(lines[-1])["seq"]
        say(f"EVENTS    {len(lines)} written (seq {first}" + (f"-{last})" if last != first else ")"))


# --- the context every subcommand starts from ---------------------------------------------------

class Ctx:
    def __init__(self, args):
        self.args = args
        self.dry = bool(getattr(args, "dry_run", False))
        self.home = doctor().genprompt_home()
        self.team, self.repo = args.team, args.repo
        self.folder = team_dir(self.home, self.team, self.repo)
        self.events, self.damaged = read_events(self.folder)
        self.st = fold(self.events)

    def need_state(self) -> bool:
        if self.st["init"] is None:
            say(f"FAIL  state  no team state for {self.team} on {repo_key(self.repo)}; run init")
            return False
        return True

    def write(self, new: list[tuple[str, str, dict]], check=None) -> list[str]:
        return write_events(self.folder, new, self.dry, check)


# --- init ---------------------------------------------------------------------------------------

def other_active_teams(home: Path, key: str, own: Path) -> list[str]:
    out = []
    root = teams_root(home)
    if not root.is_dir():
        return out
    t_now = now()[0]
    for d in sorted(root.glob(f"*@{key}")):
        if d == own or not d.is_dir():
            continue
        st = fold(read_events(d)[0])
        last = st["last_event"]
        if st["init"] and not st["stopped"] and last and t_now - epoch(last["ts"]) < REGISTRATION_LIFE_S:
            out.append(d.name.split("@", 1)[0])
    return out


def nonce_teams(home: Path, nonce: str) -> list[tuple[str, dict]]:
    """(team name, state) of every team whose current Prompt Engineer is this registration."""
    root = teams_root(home)
    if not root.is_dir():
        return []
    out = []
    for d in sorted(root.glob("*@*")):
        if d.is_dir():
            st = fold(read_events(d)[0])
            if st["init"] and st["init"].get("pe_nonce") == nonce:
                out.append((st["init"].get("team") or d.name, st))
    return out


def stale_registration(home: Path, nonce: str, reg: dict) -> str | None:
    """Ruling 2, literally: "a registration lives 7 days, never past stop". Shared by init and
    handover --resume. A `registered_at` that is missing or unreadable is not aged."""
    led = nonce_teams(home, nonce)
    for name, st in led:
        if st["stopped"]:
            return (f"team {name} stopped, and a registration never outlives stop: type the command "
                    "again for a fresh registration")
    reg_ts = reg.get("registered_at")
    try:
        age = now()[0] - epoch(reg_ts) if isinstance(reg_ts, str) else None
    except ValueError:
        age = None
    if not led and age is not None and age > REGISTRATION_LIFE_S:
        return (f"this registration ({reg_ts}) is older than 7 days and leads no team: type the "
                "command again for a fresh registration")
    return None


def cmd_init(c: Ctx) -> int:
    a = c.args
    key, slug = repo_key(c.repo), slugify(c.team)
    reg_path, reg, bad = find_registration(c.home, a.pe_nonce)
    if reg is None:
        if bad:
            say("FAIL  input  a registration file is unreadable; no registration with this nonce was found")
            return EXIT_INPUT
        say("REFUSED no Prompt Engineer registration has this nonce: the hook registers a session "
            "when the owner types the command")
        return EXIT_REFUSED
    why = stale_registration(c.home, a.pe_nonce, reg)
    if why:
        say(f"REFUSED {why}")
        return EXIT_REFUSED

    def refusal(st: dict) -> str | None:
        init, last = st["init"], st["last_event"]
        if init and init.get("pe_nonce") == a.pe_nonce and st["stopped"]:
            return (f"team {c.team} stopped, and a registration never outlives stop: type the command "
                    "again for a fresh registration")
        if (init and init.get("pe_nonce") != a.pe_nonce and not st["stopped"] and last
                and now()[0] - epoch(last["ts"]) < REGISTRATION_LIFE_S):
            return (f"team {c.team} on {key} is led by another Prompt Engineer session (since "
                    f"{local_hhmm(init['ts'], init['tz'])}); take it over here with "
                    "handover --resume --pe-nonce <this session's nonce>, or stop it first")
        return None

    why = refusal(c.st)
    if why:
        say(f"REFUSED {why}")
        return EXIT_REFUSED
    others = other_active_teams(c.home, key, c.folder)
    if others and not a.other_team_ok:
        say(f"REFUSED another active team works on {key}: {', '.join(others)}")
        say("ASK     the owner, once: may a second team work on this repo? Run init again with "
            "--other-team-ok \"<his words>\" after his yes")
        return EXIT_REFUSED
    base = git(c.repo, "rev-parse", "--short", "HEAD") or "-"
    branch = git(c.repo, "branch", "--show-current") or "-"
    fields = {"team": c.team, "slug": slug, "key": key, "repo_path": Path(c.repo).as_posix(),
              "pe_name": a.pe_name, "pe_nonce": a.pe_nonce, "base": base, "branch": branch}
    if others:
        fields["other_team_ok"] = a.other_team_ok
    holds = [p.strip().lower() for p in (a.hold_model or "").split(",") if p.strip()]
    if holds:                                            # PE-E2, DECIDE 1: empty unless the owner sets it
        fields["hold_model"] = holds
    mode = reg.get("mode") or "unknown"
    new = [("init", "pe", fields),
           ("registration", "hook", {"nonce": a.pe_nonce, "registered_at": reg.get("registered_at", "-"),
                                     "mode": mode})]
    try:
        lines = c.write(new, check=refusal)
    except Busy as exc:
        say(f"BUSY  {exc}")
        return EXIT_BUSY
    say(f"TEAM      {c.team} on {key}  ({shown(c.folder, c.home)})")
    reg_ts = reg.get("registered_at")
    say(f"PE        {a.pe_name}" + (f" (registered {reg_ts})" if reg_ts else ""))
    say(f"BASE      {branch} @ {base}")
    say(f"STOP FILE {shown(c.folder / 'STOP', c.home)}  (create it by hand to halt the team)")
    if others:
        say(f"WARN  lanes  another team works on {key}: {', '.join(others)} (the owner said yes)")
    for ln in mode_warn(mode):
        say(ln)
    if not has_contract(c.repo):
        say("CONTRACT  none at the repo root: the team's first unit is :onboard (queue add --skill onboard)")
    emit(lines, c.dry, c.home, c.folder)
    if not c.dry:
        say_setup(c, ask=True, always=True)                # 1.12.0: the next step, never a question
    return EXIT_OK


def mode_warn(mode: str) -> list[str]:
    """The mode line for a registration's permission mode: nothing in bypass mode. init and a
    takeover (handover --resume --pe-nonce) print the same words (BU-48)."""
    if mode == "unknown":
        return ["WARN  mode   unknown: team mode needs bypass mode"]
    if mode != "bypassPermissions":
        return [f"WARN  mode   team mode is supported in bypass mode only (this session: {mode}); "
                "it falls back to copy/paste"]
    return []


# --- setup (1.12.0, CP20 team haiku): one NEXT line per step ------------------------------------
# CP20's Haiku P groped through setup (3 --help calls, 4 refused calls) and, after both readiness
# reports, asked the owner four questions none of which was his to answer (P.jsonl:658). Setup is now
# a state computed from the log: each call prints its step, the defaults that replace questions, and
# the one command to run next. Only a team that recorded `setup` defaults is held to it.

SETUP_STEPS = ("init", "defaults", "roll call", "the go", "queue", "readiness prompts", "first units")
# R-team2 H2: what only the owner decides, so setup may ask it (the NEVER_AUTO classes, his settings, and
# a change of what the team does or who is on it). The Stop hook quotes this same text.
SETUP_OWNER = ("money, a sign-in, a deletion, an install, a push, merge, publish, release or deploy, his own "
               "settings (his contract file, the hooks, the permission mode), a change of scope, goal or roster, "
               "the go on the roster, and a goal when none was given")
# R-team2-2 N1: how a question of his is recorded; the Stop hook's setup hold quotes it as its first branch
SETUP_CLASSES = "|".join(x for x in NEVER_AUTO if x != "look")         # look is the tool's own question
SETUP_RECORD = (f"record it with `team.py decide ask … --class {SETUP_CLASSES}` (owner for a change of scope, goal, "
                "roster or his settings) and keep it as your reply's last line, nothing after it; it then passes")
SETUP_ASK = (f"ASK       the owner nothing at setup but {SETUP_OWNER} (for one of these, {SETUP_RECORD}); every "
             "other choice takes its default, reported as `Decided by the Prompt Engineer at HH:MM: …`")
# 1.12.1 (CP21 team haiku): P asked these two at the TARGET LOCK, before init; steps 1 and 2 print them
EARLY_DEFAULTS = (
    "DEFAULT   a missing or thin contract file: :onboard is the first unit, queued after the go; never asked",
    "DEFAULT   a defect found outside the goal: listed for the closeout; not queued, not asked")
GOAL_ASK = "What should the team work on? (a goal in words, or the plan doc that drives the queue)"
# 1.14.0 (CP23 team haiku, T-D2, P.jsonl:321, :333): after a correction and then a "no" at the roster, P asked and
# then said nothing changed, but never showed the roster again; TEAM.md step 5 shows it and asks again
ROSTER_REPLY = ("DEFAULT   his reply at the roster that is not a go (a correction, a no): apply what his words change "
                "(roster lane, setup --workers), nothing for a no; then show the roster again, headed Roster, and "
                "ask for his go again; nothing is sent")
PLAN_SKILL = "plan"
SETUP_SKILLS = (READINESS, PLAN_SKILL)          # setup's own units: their send is not the team's first work


def tcmd(team: str, repo: str, sub: str, *rest: str) -> str:
    """A team.py call as the Prompt Engineer types it, the team and repo filled in."""
    return " ".join([f'team.py {sub} --team "{team}" --repo "{Path(repo).as_posix()}"', *rest])


def init_line(team: str, repo: str, nonce: str = "<the nonce in the hook's registration line>") -> str:
    """Setup's first step as the Prompt Engineer types it: setup_state's step 1 and (1.12.1) the hook's
    registration line, which fills in the nonce, print this one line."""
    return tcmd(team, repo, "init", f'--pe-name "{team} : Prompt Engineer"', f"--pe-nonce {nonce}")


def given(value: object) -> str | None:
    return value if isinstance(value, str) and value.strip() not in ("", "-") else None


def first_unit(st: dict, name: str) -> dict | None:
    """A session's setup unit: the readiness check of a worker, the plan of the Planner."""
    want = PLAN_SKILL if st["roster"].get(name, {}).get("role") == "planner" else READINESS
    return next((st["units"][x] for x in st["order"]
                 if st["units"][x].get("worker") == name and st["units"][x].get("skill") == want), None)


def report_line(team: str, repo: str, unit: str = "<its unit id>", who: str = "<its session>") -> str:
    """The call that takes a report. 1.14.0 (CP24 R1 P.jsonl:486-524): a report came before any line had printed
    these options, so the Prompt Engineer guessed them, twice, and both were refused."""
    return tcmd(team, repo, "report", f"--unit {unit}", f'--from "{who}"', "--status done|partial|blocked",
                "--head <its HEAD>", "--commits <its shas, or none>", '--header "<its GENPROMPT-REPORT line>"')


# 1.14.0 (CP23 team haiku, P.jsonl:535): `message` takes the archive file's name alone, never its path
BARE_FILE = "--file <the archive file's bare name>"


def send_line(team: str, repo: str, u: dict, w: str) -> str:
    x, to = u["unit"], f'"{w}"'
    what = {READINESS: "a read-only readiness check of its lane (archetype B; its report states repo, branch "
                       "and HEAD, each read by one plain `git <verb>` call from the repo folder, never `git -C` or "
                       "a chained git command, and its permission mode and model as the session states them, and "
                       "whether each STOP path exists, opened with the Read tool, never a shell command)",
            PLAN_SKILL: "the Planner's :plan for the goal (archetype F)",
            ONBOARD: ":onboard, which drafts the contract to a file for review"}.get(
        u.get("skill"), "its prompt with the skill that fits (archetypes/README.md)")
    return (f"{x} to {to} in this turn: {tcmd(team, repo, 'block', '--unit', x, '--to', to)} prints its team block; "
            f"write {what}, archive it, then {tcmd(team, repo, 'message', '--unit', x, '--to', to, BARE_FILE)}"
            " and make the SendMessage its NEXT names")


def built_line(team: str, repo: str, x: str, to: str, f: str) -> str:
    """A prompt built and not sent: its SendMessage, recorded from that send's result only (lane S's rule)."""
    rec = tcmd(team, repo, "sent", f"--unit {x}", f'--to "{to}"', f"--file {f}")
    return (f"SendMessage to \"{to}\", message: the text `team.py message --unit {x}` printed, unchanged; then, when "
            f"its result shows it delivered: {rec} --result delivered; refused or failed: {rec} --result refused "
            '--error "<the first line of that result>"')


def late_step(st: dict, team: str, repo: str) -> str | None:
    """After setup (R-team2 H1): a worker confirmed later gets only its own readiness check, never setup's
    steps again. None for a team from before setup, whose sessions never had one."""
    s = st["setup"] or {}
    if not s.get("done") or s.get("migrated"):
        return None
    roster = st["roster"]
    if any(r.get("state") == "confirmed" and r.get("role") != "planner"
           and not any(u.get("worker") == n for u in st["units"].values()) for n, r in roster.items()):
        return tcmd(team, repo, "setup", "--ready")
    ready = [st["units"][x] for x in st["order"] if st["units"][x].get("skill") == READINESS
             and st["units"][x]["status"] == "queued"
             and (roster.get(st["units"][x].get("worker")) or {}).get("state") == "confirmed"]
    pend = {x: (to, f) for x, to, f in pending_sends(st)}
    u = ready[0] if ready else None
    if u is None:
        return None
    return built_line(team, repo, u["unit"], *pend[u["unit"]]) if u["unit"] in pend else \
        send_line(team, repo, u, u["worker"])


def setup_state(st: dict, team: str, repo: str) -> tuple[int, str, list[str], list[str]]:
    """(the step, 0 once setup is done; the NEXT line's text; the DEFAULT lines of that step; WAITS lines)."""
    def T(sub: str, *rest: str) -> str:
        return tcmd(team, repo, sub, *rest)

    if st["init"] is None:
        return 1, init_line(team, repo), [
            "DEFAULT   the team name: --team if the owner gave it, else the repo's folder name; no interview",
            *EARLY_DEFAULTS], []
    s = st["setup"]
    if s is None:
        return 2, T("setup", "--goal \"<the owner's goal as he typed it, or ->\"",
                    '--plan "<the doc that drives the queue, or ->"', "--workers <n>", "--planner yes|no"), [
            "DEFAULT   workers: one per lane (path sets that share no file), 1 to 4, fewer under machine load (the "
            "count of other sessions ListAgents shows); a Planner only with no plan doc and a goal that needs a "
            "plan; the owner corrects them by typing, never by a question", *EARLY_DEFAULTS], []
    on_report = report_line(team, repo)
    done = f"on each report: {on_report}, then do its NEXT; `status` prints the tables"
    if s.get("done"):                                       # R-team2 H1: no setup step comes back
        return 0, late_step(st, team, repo) or done, [], []
    roster = {n: r for n, r in st["roster"].items() if r.get("state") != "removed"}
    confirmed = [n for n, r in roster.items() if r.get("state") == "confirmed"]
    awaiting = [n for n, r in roster.items() if r.get("state") in AWAITING]
    want = int(s.get("workers") or 0) + (1 if s.get("planner") else 0)
    if len(roster) < want and not confirmed:
        add = T("roster add", '--name "<sheet name>"', "--ref <its 6-hex ref>", "--role worker|planner",
                '--lane "<path>,<path>" (a planner: no --lane)', "--model <the sheet's model>")
        # 1.12.1 (CP22 team haiku): P printed "(name)" cells and asked the owner to name the sessions;
        # the names are setup's to give, so the sheet and the roll call match them.
        names = ([f"{team} : Planner"] if s.get("planner") else []) + \
            [f"{team} : Worker {chr(65 + i)}" for i in range(int(s.get("workers") or 0))]
        if not roster:
            nxt = ("print the team sheet, one row per session named " + ", ".join(f"`{n}`" for n in names) +
                   " (each session's name, role, lane, model, and this session's permission mode) "
                   "and the CLAUDE.md line; the owner opens and names those sessions and types nothing else into "
                   f"them; then ListAgents and, for each sheet name it lists once: {add}. A go he types before "
                   f"all {want} are on the roster does not count, and none is recorded: say so, with no question")
        else:
            nxt = (f"ListAgents again: {len(roster)} of {want} sheet sessions are on the roster; for each new one it "
                   f"lists: {add}. A go he types before all {want} are on it does not count; say so, with no "
                   "question, and name each missing session's two ways out: he opens it as the sheet names it, or "
                   "he types the words that drop it")
        # TEAM.md step 5, H3: a missing session blocks; only the owner's own words drop it, a roster change
        return 3, nxt, ["DEFAULT   the sheet names: " + ", ".join(names) + "; never a blank or a placeholder, "
                        "never asked",
                        "DEFAULT   a sheet session that does not open: wait for it; only the owner's typed words "
                        'drop it (then setup --workers <n> --planner yes|no --words "<his words, as he typed them>"), '
                        "never a go alone", ROSTER_REPLY], []
    if awaiting:
        names = ", ".join(awaiting)
        return 4, (f"show the roster ({T('roster show')}) and end your reply with this line, nothing after it: Type go "
                   f"to confirm this roster: {names}. On his typed go: "
                   + T("roster yes", f'--names "{",".join(awaiting)}"', '--words "<his words, as he typed them>"')), \
            [ROSTER_REPLY], []
    if not confirmed:
        return 3, "ListAgents again: no roster session is confirmed or waiting for the go", [], []
    units, plan = st["units"], given(s.get("plan"))
    if any(first_unit(st, n) is None for n in confirmed):
        return 5, T("setup", "--ready"), ["DEFAULT   each worker's first prompt is a read-only readiness check of its "
                                          "lane, a unit of its own (READY-…); the Planner's is :plan"], []
    workers = [n for n in confirmed if roster[n].get("role") != "planner"]
    onboard = next((x for x in st["order"] if units[x].get("skill") == ONBOARD), None)
    contract = has_contract(repo)
    if not contract and onboard is None and workers:
        return 5, T("queue add", "--unit ONBOARD", f'--worker "{workers[0]}"', "--size Focused", "--skill onboard",
                    '--title "map the repo, draft its contract to a file for review"'), [
            "DEFAULT   no contract file: :onboard first; it drafts the contract to a file for review, and editing the "
            "contract file itself is asked when the draft exists (decide ask --class owner --unit <id> --file <path>)"], []
    # R-team2 L3: the plan doc, which a team Planner may write, ranks under the owner's own words
    truth = (f"DEFAULT   two docs that disagree: the owner's words (his goal, then the contract file), then "
             f"{plan or 'the plan doc'}, then the repo's own truth order")
    real = [x for x in st["order"] if units[x].get("skill") not in (READINESS, ONBOARD, PLAN_SKILL)]
    planner = any(roster[n].get("role") == "planner" for n in confirmed)
    source = f"open id in {plan}" if plan else "item of the goal (ids T-01, T-02, … when it names none)"
    if (given(s.get("goal")) or plan) and not real and not planner:
        return 5, (f"for each {source}: "
                   + T("queue add", "--unit <its id>", '--worker "<the worker whose lane holds it>"',
                       "--size Delta|Focused|Slice|Program", '--title "<its title>"', "--depends <ids it waits on, or ->")
                   + f"; then {T('setup')}"), [truth], []
    pend = pending_sends(st)
    firsts = [first_unit(st, n) for n in confirmed]
    unsent = [u for u in firsts if u and u["status"] == "queued"]
    step = 6 if unsent else 7
    if pend:
        return step, built_line(team, repo, *pend[0]), [], []
    if unsent:
        u = unsent[0]
        return 6, send_line(team, repo, u, u["worker"]), [], []
    rules = ["DEFAULT   a question in a report: decide a technical one here; its answer goes in that worker's next "
             "prompt, never to the owner",
             "DEFAULT   a defect a report finds outside every lane or the goal: list it for the closeout; do not queue "
             "it, do not ask", truth]
    if onboard and not contract:
        rules.append(f"DEFAULT   no contract file: {onboard} drafts one to a file for review; editing the contract file "
                     "waits for the owner's yes, asked when the draft exists")
    settle, sends, waits, out_now = None, [], [], []
    for w in confirmed:
        f = first_unit(st, w)
        if f["status"] == "inflight" and not f.get("report"):
            out_now.append(f["unit"])
            continue
        if f["status"] != "verified":
            settle = settle or f"settle {f['unit']}: {T('verify', '--unit ' + f['unit'])}, then its NEXT"
            continue
        own = [st["units"][x] for x in st["order"] if st["units"][x].get("worker") == w and st["units"][x] is not f]
        if any(u["status"] != "queued" for u in own) or roster[w].get("role") == "planner":
            continue
        free = next((u for u in own if not blocker(st, u)), None)
        if free:
            sends.append(send_line(team, repo, free, w))
        elif own:
            waits.append(f"WAITS     {w}: {own[0]['unit']} waits for {blocker(st, own[0])} (said, not asked)")
        elif not (given(s.get("goal")) or plan or real or planner):
            sends.append(f"ask the owner for the goal, once, as your reply's last line, nothing after it: {GOAL_ASK}")
        elif not planner:
            sends.append(T("queue add", "--unit <its id>", f'--worker "{w}"', "--size Delta|Focused|Slice|Program",
                           '--title "<its title>"') + f" for the next {source}")
        else:
            waits.append(f"WAITS     {w}: its units come from the Planner's plan (said, not asked)")
    if settle or sends:
        return 7, settle or sends[0], rules, waits
    if out_now:
        return 7, ("wait for the readiness reports (end the turn, no question): on each, "
                   + report_line(team, repo, "<its READY id>") + ", then do its NEXT"), rules, waits
    if waits:
        return 7, f"end the turn, no question: on each report, {on_report}, then do its NEXT", rules, waits
    return 0, done, [], []


def setup_on(st: dict, repo: str) -> bool:
    """Setup holds a team that recorded its defaults, until its last step is done or (R-team2 H1) its first
    real unit went out: `setup` recorded done then, and nothing reopens it."""
    s = st["setup"]
    return (s is not None and not s.get("done") and not st["stopped"] and not st["paused"]
            and setup_state(st, (st["init"] or {}).get("team", ""), repo)[0] != 0)


def setup_lines(st: dict, team: str, repo: str, ask: bool = False) -> list[str]:
    n, nxt, rules, waits = setup_state(st, team, repo)
    head = f"SETUP     step {n} of {len(SETUP_STEPS)}: {SETUP_STEPS[n - 1]}" if n else "SETUP     done"
    if not n and (st["setup"] or {}).get("migrated"):
        head += " (team predates setup)"
    return [head, *([SETUP_ASK] if ask and n else []), *rules, *waits, f"NEXT      {nxt}"]


def say_setup(c: "Ctx", ask: bool = False, always: bool = False) -> None:
    """The setup block after a write, from the log as it now stands; only for a team in setup, and after
    it only a late worker's own readiness check."""
    st = c.st if c.dry else fold(read_events(c.folder)[0])
    if always or setup_on(st, c.repo):
        for ln in setup_lines(st, c.team, c.repo, ask):
            say(ln)
        return
    late = late_step(st, c.team, c.repo)
    if late:
        say("LATE      a session confirmed after setup gets its own readiness check first; setup itself is done")
        say(f"NEXT      {late}")


def ready_id(taken: set, name: str) -> str:
    base = "READY-" + (re.sub(r"[^A-Za-z0-9]+", "-", name.rsplit(" ", 1)[-1]).strip("-") or "x")
    uid, i = base, 2
    while uid in taken:
        uid, i = f"{base}-{i}", i + 1
    return uid


def predates_setup(st: dict) -> bool:
    """R-team2 M1: a team from before setup (v1.11.1): no setup record, and a unit already went out."""
    return st["setup"] is None and st["init"] is not None and any(
        u["status"] != "queued" for u in st["units"].values())


def cmd_setup(c: Ctx) -> int:
    a, st = c.args, c.st
    record = any(x is not None for x in (a.goal, a.plan, a.workers, a.planner))
    if (record or a.ready) and st["init"] is None:
        say("REFUSED no team state yet: init comes first")
        say_setup(c, always=True)
        return EXIT_REFUSED
    new: list[tuple[str, str, dict]] = []
    if predates_setup(st):
        workers = [r for r in st["roster"].values() if r.get("state") not in ("removed", None)]
        new.append(("setup", "pe", {"goal": "-", "plan": "-",
                                    "workers": max(1, sum(1 for r in workers if r.get("role") != "planner")),
                                    "planner": any(r.get("role") == "planner" for r in workers),
                                    "done": True, "migrated": True}))
        if record or a.ready:
            say("SKIPPED   the defaults and --ready: a team from before setup keeps its log and its queue as they stand")
        record = a.ready = False
    elif record and (st["setup"] or {}).get("done"):
        say("REFUSED setup is done and its defaults stand: a change of goal, scope or roster is the owner's; ask him "
            "(decide ask --class owner), then queue add or add worker")
        say_setup(c, always=True)
        return EXIT_REFUSED
    if record:
        if a.workers is None and st["setup"] is None:
            say("FAIL  input  the first setup call needs --workers <n> (1 to 8), with --planner yes|no")
            return EXIT_INPUT
        if a.workers is not None and not 1 <= a.workers <= 8:
            say(f"FAIL  input  --workers must be 1 to 8 (got {a.workers})")
            return EXIT_INPUT
        old = st["setup"] or {"goal": "-", "plan": "-", "planner": False}
        fields = {"goal": (a.goal.strip() or "-") if a.goal is not None else old["goal"],
                  "plan": (a.plan.strip() or "-") if a.plan is not None else old["plan"],
                  "workers": a.workers if a.workers is not None else old["workers"],
                  "planner": a.planner == "yes" if a.planner is not None else old["planner"]}
        if st["setup"] is not None and (fields["workers"] < old["workers"] or old["planner"] > fields["planner"]):
            # R-team2-2 N2: a smaller sheet drops a session, and only his typed words drop one (as roster yes)
            words = quoted(a.words or "")
            if not words:
                say('REFUSED a smaller sheet is the owner\'s: add --words "<his words, as he typed them>" that drop '
                    "the session; never on a go alone")
                say_setup(c, always=True)
                return EXIT_REFUSED
            since = max(e.get("seq", 0) for e in c.events if e.get("ev") == "setup")
            turn, ident, why = find_turn(c, since, words, ["roster", "the roster"])
            if turn is None:
                say(turn_refusal("setup", words, why, "which sheet session is missing", "the roster",
                                 "the sheet was recorded"))
                off = team_guard_off(c)
                if off:
                    say(f"WHY       the hooks are off ({off}), so no turn he types is recorded: the sheet stands")
                return EXIT_REFUSED
            fields.update(words=a.words, turn=str(turn.get("ts", "-")), turn_id=ident)
        new.append(("setup", "pe", fields))
    if a.ready:
        confirmed = [n for n, r in st["roster"].items() if r.get("state") == "confirmed"]
        if not confirmed:
            say("REFUSED --ready needs a confirmed roster: the owner's go comes first")
            say_setup(c, always=True)
            return EXIT_REFUSED
        late = bool((st["setup"] or {}).get("done"))     # after setup: only a session with no unit at all
        taken = set(st["units"])
        for n in confirmed:
            if first_unit(st, n) is not None:
                continue
            if late and (st["roster"][n].get("role") == "planner"
                         or any(u.get("worker") == n for u in st["units"].values())):
                continue
            if st["roster"][n].get("role") == "planner":
                uid = "PLAN" if "PLAN" not in taken else ready_id(taken, n).replace("READY-", "PLAN-", 1)
                fields = {"unit": uid, "title": "the plan for the goal", "worker": n, "size": "Focused",
                          "depends": [], "milestone": "-", "skill": PLAN_SKILL}
            else:
                uid = ready_id(taken, n)
                fields = {"unit": uid, "title": "readiness check of its lane (read-only)", "worker": n,
                          "size": "Delta", "depends": [], "milestone": "-", "skill": READINESS}
            taken.add(uid)
            new.append(("queued", "pe", fields))
    if new:
        try:
            lines = c.write(new)
        except Busy as exc:
            say(f"BUSY  {exc}")
            return EXIT_BUSY
        for kind, _by, f in new:
            if kind == "queued":
                say(f"QUEUED    {f['unit']}  {f['title']} ({f['size']}) -> {f['worker']}")
            elif not f.get("migrated"):
                say(f"DEFAULTS  goal {f['goal']} · plan {f['plan']} · workers {f['workers']} · "
                    f"planner {'yes' if f['planner'] else 'no'}")
        emit(lines, c.dry, c.home, c.folder)
    say_setup(c, ask=True, always=True)
    return EXIT_OK


QUESTION_LINE = re.compile(r"\?[\s*_`)\]]*$|\?\s+\(?\d[.)]\s|(?i:\bonce you answer\b|\bneeds? your (?:decision|answer)\b)")
# `status`'s waiting row quotes a question and is not one (gp_hook.STATUS_ROW is the same rule, pinned by a test)
STATUS_ROW = re.compile(r"[-*•]\s+\S+ \(asked [^)]*\):")
# R-team2 H2: the words of a question setup lets the PE ask (SETUP_OWNER). A question recorded with an
# owner class passes before these are read; they only back that up, and fail toward letting a line pass.
# A technical question that names a code hook, a settings file or paying down debt is still technical.
SETUP_MAY_ASK = re.compile(
    r"(?i)\btype go\b|\broster\b|\bwhat should the team work on\b|\bIs the picture of \S+ right\b"
    r"|\bdelet(?:e|es|ed|ing|ion)\b|\bwipe\b|\brm -rf\b"
    r"|\binstall(?:s|ed|ing|ation)?\b|\bpush(?:es|ed|ing)?\b|\bmerg(?:e|es|ed|ing)\b|\bpublish\w*|\breleas(?:e|es|ed|ing)\b"
    r"|\bdeploy\w*"
    r"|\b(?:your|his|the owner'?s|claude code'?s?|genprompt'?s?|user|project|local) settings\b(?!\.)"
    r"|\bsettings(?:\.local)?\.json\b|\bpermission mode\b"
    r"|\b(?:your|his|genprompt'?s?|claude code'?s?|the plugin'?s?|team) hooks?\b(?![/.])|\bthe hooks\b(?![/.])"
    r"|\bhooks\.json\b|\b(?:Stop|PreToolUse|PostToolUse|SessionStart|UserPromptSubmit) hook\b"
    r"|\bscope\b|\balso (?:want|do|take on|include|add|queue)\b|\b(?:outside|beyond) (?:the )?(?:goal|plan)\b"
    r"|\b(?:change|switch|widen|narrow|drop|replace)\b[^.?!]{0,30}\bgoal\b|\bgoal\b[^.?!]{0,30}\b(?:change|instead)\b"
    r"|\bnew goal\b|\b(?:remove|drop|add|retire|replace|close)\b[^.?!]{0,40}\b(?:worker|session|planner)s?\b"
    # R-integ113 N2 (1.14.0): "stop" is his only with a session as its object ("stop Worker B", "stop the
    # Orchard : Planner session"); "Stop here, or set up the team with 2 workers?" is setup's to decide
    r"|\bstop(?: (?:the|that|this|a|one|each|every|all))?(?: [\w-]+(?: :)?)? (?:worker|session|planner)s?\b"
    r"|\bnew (?:worker|session|planner)\b"
    r"|\b(?:go on|carry on|continue|proceed|start)\b[^.?!]{0,40}"            # R-team2-2 N2: a sheet session
    r"\b(?:alone|with (?:one|\d) (?:worker|session)s?|without (?:the )?(?:\S+ )?(?:worker|session|planner))\b"
    r"|\$\s?\d|\bmoney\b|\bbudget\b|\bbilling\b|\bspend\w*|\bcosts?\b"
    r"|\bsign(?:ed|ing)?[- ]?(?:in|out)\b|\blog(?:ged|ging)?[- ]?(?:in|out)\b|\bcredentials?\b|\bapi key\b"
    r"|\bpassword\b|\bauthori[sz]\w*")


# 1.12.1 (CP21 P.jsonl:155, :167): a TARGET LOCK asks too, with no question mark: its Unknown list, and an
# accept that wants `--go` (a line that tells him to reply with it, or the bare command)
LOCK_ASK = re.compile(r"(?i)\bUnknown: I need these\b|\b(?:reply|type|answer|accept)\b[^.?!]{0,80}(?<![\w-])--go\b"
                      r"|^/[\w.-]+:[\w-]+(?:\s+\S+)*\s+--go$")
# Before init, two more asks are his: a goal he did not give, and a second team on a repo that has one
# (§1); a doctor ERROR ends the turn with its fix
# (R-team3 Nit 1: also a team already on the repo, taking one over, and stopping it; 1.13.0: "stop" only beside
# "team" or as "stop it", since the bare word let "Should I stop and run :onboard first?" pass)
STOP_WORD = r"\bstop(?:s|ped|ping)?\b"
# R-integ113 N2 (1.14.0): "team" anywhere near "stop" let "Should I stop and pick the team size?" pass. The team is
# now the stop's object ("stop the team", "stop team Orchard", "stop the Orchard team") or its subject ("team
# Orchard stop", "the team be stopped"), never a team followed by its size, layout, setup, name or workers.
TEAM_WORD = r"\bteam\b(?!\s+(?:name|size|layout|setup|with|workers?|count)\b)"
PRE_INIT_MAY_ASK = re.compile(r"(?i)\bgoal\b|\bwork on\b|\b(?:another|second|other) team\b|\bdoctor\b|(?-i:\bERROR\b)"
                              r"|\balready (?:runs|works|registered|leads)\b|\b(?:take|taking) (?:it )?over\b"
                              rf"|{STOP_WORD}(?: (?:the|that|this|its|your))?(?: [\w-]+)? {TEAM_WORD}"
                              rf"|{TEAM_WORD}(?: [\w-]+)?(?: (?:be|is|was|been|gets?|got))? {STOP_WORD}"
                              r"|\bstop(?:ping)? (?:it|that one)\b")


def setup_asks(st: dict | None, said: str, may: re.Pattern | None = None) -> list[str]:
    """The reply's lines that ask the owner what setup does not let the Prompt Engineer ask (SETUP_OWNER), in
    order: a question line (or a lock's ask) that no open question of his class, no SETUP_MAY_ASK words, no
    owner-only words and no `may` words cover. A status table's waiting row quotes a question and is none."""
    owners = [" ".join(str(q.get("question", "")).split()) for q in (st or {}).get("questions", {}).values()
              if q.get("open") and q.get("class") not in (TIMED, "none")]
    bad = []
    for raw in said.splitlines():
        ln = " ".join(raw.strip().strip("*_`>-").split())
        if not ln or not (QUESTION_LINE.search(ln) or LOCK_ASK.search(ln)) \
                or STATUS_ROW.match(raw.strip().lstrip(">").strip()):
            continue
        if any(q and q in ln for q in owners) or SETUP_MAY_ASK.search(ln) or owner_only({"question": ln}) \
                or (may is not None and may.search(ln)):
            continue
        bad.append(ln)
    return bad


def setup_hold(st: dict, said: str) -> tuple[str, str] | None:
    """For the Stop hook (1.12.0): (the reply's first line that asks the owner what setup does not let it ask,
    setup's NEXT line) while setup's next step is one the Prompt Engineer can take itself; None otherwise,
    after setup is done, and for a team that never recorded setup defaults. The hook quotes both as data."""
    init, s = st.get("init"), st.get("setup")
    if not s or s.get("done") or not init or st.get("stopped") or st.get("paused"):
        return None
    n, nxt, _rules, _waits = setup_state(st, init.get("team", ""), init.get("repo_path", ""))
    if n in (0, 3, 4) or nxt.startswith(("ask the owner", "wait for", "end the turn")):
        return None
    bad = setup_asks(st, said)
    return (bad[0], nxt) if bad else None


def presetup_hold(st: dict | None, said: str) -> str | None:
    """For the Stop hook (1.12.1, CP21 team haiku): the reply's first line that asks the owner what setup
    decides, in the session that typed the team command, before setup's first steps are done: no team yet
    (st None), or init alone (no defaults, no roster, no unit). setup_asks' rules, plus PRE_INIT_MAY_ASK.
    None otherwise: a team from before setup, or one stopped or paused, is never held here."""
    if st is not None and (st.get("init") is None or st.get("setup") is not None or st.get("roster")
                           or st.get("units") or st.get("stopped") or st.get("paused")):
        return None
    bad = setup_asks(st, said, PRE_INIT_MAY_ASK)
    return bad[0] if bad else None


# --- roster -------------------------------------------------------------------------------------

def cmd_roster(c: Ctx) -> int:
    a = c.args
    if not c.need_state():
        return EXIT_INPUT
    roster = c.st["roster"]
    if a.action == "show":
        rc = report_damage(c.damaged, seq_gaps(c.events))
        for r in roster.values():
            say(f"ROSTER    {r['name']} [{r.get('ref') or '-'}] {r.get('state')}"
                f"  lane {','.join(r.get('lane') or []) or '-'}")
        if not roster:
            say("ROSTER    empty")
        return rc
    name = a.name
    new: list[tuple[str, str, dict]] = []
    check = None                                       # a refusal re-decided under the lock
    if a.action == "add":
        if not a.ref or not REF_RE.match(a.ref):
            say(f"FAIL  input  --ref must be the 6-hex ref ListAgents shows (got {a.ref!r})")
            return EXIT_INPUT
        lane = lane_of(a.lane)
        if not lane_ok(c, name, lane):
            return EXIT_INPUT
        new.append(("roster", "pe", {"name": name, "ref": a.ref, "role": a.role, "lane": lane,
                                     "model": a.model or "-", "state": "proposed", "why": "roll call"}))
        msg = f"ROSTER    {name} [{a.ref}] proposed"
    elif a.action == "lane":                             # work moves between files; the yes stays
        lane = lane_of(a.lane)
        if name not in roster or not lane:
            say("FAIL  input  roster lane needs --name of a roster session, and --lane")
            return EXIT_INPUT
        if not lane_ok(c, name, lane):
            return EXIT_INPUT
        new.append(("roster", "pe", {"name": name, "lane": lane, "why": LANE_CHANGED}))
        msg = f"ROSTER    {name}: lane {', '.join(lane)}"
    elif a.action == "seen":
        if not a.ref or not REF_RE.match(a.ref):
            say(f"FAIL  input  --ref must be the 6-hex ref ListAgents shows (got {a.ref!r})")
            return EXIT_INPUT
        r = roster.get(name)
        if r is None:
            say(f"FAIL  input  {name} is not on the roster (add it at the roll call)")
            return EXIT_INPUT
        old, state = r.get("ref"), r.get("state")
        if a.ref == old:
            if state == "unreachable":
                new.append(("roster", "pe", {"name": name, "ref": a.ref, "state": "confirmed",
                                             "why": "seen again with its confirmed ref"}))
                msg = f"ROSTER    {name}: unreachable -> confirmed [{a.ref}]"
            elif a.model:
                msg = f"ROSTER    {name} [{a.ref}] {state}: model stated {a.model}"
            else:
                say(f"ROSTER    {name} [{a.ref}] {state}: no change")
                return EXIT_OK
        elif state == "proposed":
            new.append(("roster", "pe", {"name": name, "ref": a.ref, "state": "proposed",
                                         "why": "new ref before the yes"}))
            msg = f"ROSTER    {name}: proposed [{old}] -> proposed [{a.ref}]"
        elif state == "removed":
            say(f"FAIL  input  {name} was removed from the roster")
            return EXIT_INPUT
        else:
            new.append(("confirm_again", "pe", {"name": name, "old_ref": old, "new_ref": a.ref,
                                                "seen": a.seen}))
            msg = (f"ROSTER    {name}: {state} [{old}] -> confirm_again [{a.ref}]\n"
                   f"WAITING   {name} needs the owner's yes again (new process); nothing is sent to it "
                   f"until then")
        if a.model:
            # PE-E2: the stated model is kept apart from the sheet's `model`; one on the owner's hold
            # list (init --hold-model) holds the session, which the guard refuses (not confirmed).
            ev = {"name": name, "model_stated": a.model, "why": "stated in a report"}
            holds = [p for p in (c.st["init"] or {}).get("hold_model") or [] if p and p in a.model.lower()]
            if holds:
                ev.update(state="held", why="model on the hold list")
                msg += f"\nHELD      {name}: model {a.model} is on the hold list; nothing is sent until the owner says go"
            new.append(("roster", "pe", ev))
    elif a.action == "yes":
        names = [x.strip() for x in (a.names or "").split(",") if x.strip()]
        if not names or not (a.words or "").strip():
            say("FAIL  input  yes needs --names and --words (the owner's words, verbatim)")
            return EXIT_INPUT
        missing = [n for n in names if n not in roster or roster[n].get("state") == "removed"]
        if missing:
            say(f"FAIL  input  not on the roster: {', '.join(missing)}")
            return EXIT_INPUT
        if c.st["stopped"]:
            say("REFUSED the team is stopped: run handover --resume first")
            return EXIT_REFUSED
        s = c.st["setup"]
        if s and not s.get("done"):                     # R-team2-2 N2: setup's go covers the whole sheet
            want = int(s.get("workers") or 0) + (1 if s.get("planner") else 0)
            live = [n for n, r in roster.items() if r.get("state") != "removed"]
            left = [n for n in live if n not in names and roster[n].get("state") != "confirmed"]
            if len(live) < want or len(live) - len(left) < want:
                say(f"REFUSED roster yes: setup's go covers the whole sheet, and {len(live)} of {want} sheet sessions "
                    "are on the roster" + (f" ({', '.join(left)} not named in this yes)" if left else "")
                    + ": a go typed before then confirms nobody")
                say(f"NEXT      {setup_state(c.st, c.team, c.repo)[1]}")
                return EXIT_REFUSED
        # C-190e: his yes on the roster is one he typed, after these entries came to wait for it
        since = max(roster[n].get("state_seq", 0) for n in names)
        words = quoted(a.words)
        tags = ["roster", "the roster"] + [x for n in names for x in (n, n.rsplit(" : ", 1)[-1], n.rsplit(" ", 1)[-1])]
        turn, ident, why = find_turn(c, since, words, tags)
        if turn is None:
            say(turn_refusal("roster yes", words, why, "the roster", names[0].rsplit(" ", 1)[-1],
                             f"{', '.join(names)} came to wait for his yes"))
            off = team_guard_off(c)
            if off:
                say(f"WHY       the hooks are off ({off}), so no turn he types is recorded: nothing is confirmed")
            return EXIT_REFUSED
        addrs = [f"{n} [{roster[n].get('ref')}]" for n in names]
        t_now = now()[0]
        new.append(("yes", "owner", {"names": addrs, "words": a.words, "turn": str(turn.get("ts", "-")),
                                     "turn_id": ident,
                                     "until": iso(t_now + YES_IDLE_S)}))
        msg = "\n".join(f"ROSTER    {n}: {roster[n].get('state')} -> confirmed [{roster[n].get('ref')}]"
                        for n in names)
        built = {n: (roster[n].get("ref"), roster[n].get("state")) for n in names}

        def check(st: dict) -> str | None:
            if st["stopped"]:
                return "the team is stopped: run handover --resume first"
            # BU-33 N-1: the addresses were built from the roster read before the lock; a `roster
            # seen` (a new ref) since then must not let this yes confirm a dead process's old ref.
            moved = [n for n in names if (st["roster"].get(n, {}).get("ref"),
                                          st["roster"].get(n, {}).get("state")) != built[n]]
            if moved:
                return (f"the roster changed since this yes was built ({', '.join(moved)}): show the "
                        "roster again and ask the owner for the new refs")
            return None
    elif a.action == "unreachable":
        if name not in roster:
            say(f"FAIL  input  {name} is not on the roster")
            return EXIT_INPUT
        new.append(("unreachable", "pe", {"name": name, "ref": roster[name].get("ref"), "how": a.how,
                                          "error": first_error_line(a.error or "")}))
        msg = f"ROSTER    {name}: {roster[name].get('state')} -> unreachable"
    elif a.action == "remove":
        if name not in roster:
            say(f"FAIL  input  {name} is not on the roster")
            return EXIT_INPUT
        new.append(("roster", "pe", {"name": name, "state": "removed", "why": "removed"}))
        msg = f"ROSTER    {name}: removed"
    else:                                              # argparse limits the choices
        return EXIT_INPUT
    try:
        lines = c.write(new, check)
    except Busy as exc:
        say(f"BUSY  {exc}")
        return EXIT_BUSY
    say(msg)
    emit(lines, c.dry, c.home, c.folder)
    if a.action == "yes":                                # CP24 R1, R2: only a DEFAULT line named the job, and nobody made it
        say(f"DO NOW    {checkin_job(c.team, c.repo)}  (the check-in, unless CronList shows it)")
    say_setup(c)
    return EXIT_OK


def lane_of(text: str) -> list[str]:
    return [x.strip() for x in (text or "").split(",") if x.strip()]


def lane_ok(c: Ctx, name: str, lane: list[str]) -> bool:
    """A lane holds paths from the repo root. A lane that is empty or in words makes verify flag
    honest units, and a check that flags honest work stops being run."""
    tracked = (git(c.repo, "ls-files", "-z") or "").split("\0")
    for x in lane:
        if CONTRACT_FILE_RE.search(x):
            say(f"FAIL  input  {x} is the repo's contract file and belongs to no lane: a change to it goes to a "
                "worker only with the owner's words (§4.28)")
            return False
        if tracked != [""] and not re.search(r"[*?\[]|^\./|/$", x) and ("/" not in x or " " in x) \
                and not any(in_lane(f, [x]) for f in tracked):
            say(f'FAIL  input  lane entry "{x}" is not a path in this repo: write it from the repo root '
                "(`src/cart/**`; a new file as `./name`, a new folder as `name/`)")
            return False
    bare = [x[2:] if x.startswith("./") else x for x in lane]
    for r in c.st["roster"].values():
        theirs = [] if r["name"] == name or r.get("state") == "removed" else r.get("lane") or []
        for hit in lanes_overlap(bare, [x[2:] if x.startswith("./") else x for x in theirs]):
            say(f"WARN  lanes  {hit} is also in {r['name']}'s lane ({', '.join(theirs)})")
    return True


def first_error_line(err: str) -> str:
    """The platform's error, first line only, without its "Did you mean" part (it names others)."""
    line = (err.strip().splitlines() or [""])[0]
    return re.split(r"\s*Did you mean", line, maxsplit=1)[0].strip()


# --- estimates: samples, sources, one range for several units (design part 4) -------------------

TIERS = ("Delta", "Focused", "Slice", "Program")
MIN_GAP_MIN, MAX_GAP_MIN = 1, 24 * 60       # the bounds of PLAN.md F-8: a rule, not a measurement
NEED = {"this run": 3, "this repo": 5, "the archive": 5}
REPLACED_AFTER_S = 60                        # mtime this long after creation: rewritten (--replace)


def tier_of(letters: str) -> str | None:
    """doctor's tier of an archetype label; the largest tier for a hybrid (tier_cap's rule)."""
    found = [doctor().TIER_OF.get(x) for x in (letters or "").split("+")]
    found = [t for t in found if t]
    return max(found, key=TIERS.index) if found else None


def run_samples(st: dict) -> tuple[dict[str, list[float]], int]:
    """This run: minutes from a unit's send to its report, by size. Second item: negative gaps
    seen (a clock set back), which are dropped, never counted as zero."""
    out: dict[str, list[float]] = {}
    neg = 0
    for u in st["units"].values():
        if u.get("sent") and u.get("reported"):
            gap = (epoch(u["reported"][0]) - epoch(u["sent"][0])) / 60
            if gap < 0:
                neg += 1
            elif MIN_GAP_MIN <= gap <= MAX_GAP_MIN and u.get("size") in TIERS:
                out.setdefault(u["size"], []).append(gap)
    return out, neg


def archive_samples(home: Path, key: str | None) -> dict[str, list[float]]:
    """Archive gaps from a prompt to the prompt whose `follows` names it (never the next file in a
    shard: wrong pairing 810 times in 1,041, measured), by the parent's size. File times are mtime;
    a file rewritten after creation (Windows: mtime more than 60 s after creation) is left out, and
    so are gaps under 1 minute, over 24 hours, negative, or across folders."""
    root = home / "generated-prompts"
    if not root.is_dir():
        return {}
    folders = [root / key] if key else [d for d in root.iterdir() if d.is_dir() and d.name != "by-repo"]
    out: dict[str, list[float]] = {}
    for folder in folders:
        files = {}
        for f in sorted(folder.glob("*.md")) if folder.is_dir() else []:
            try:
                with f.open(encoding="utf-8", errors="replace") as h:
                    meta, _problems = doctor().parse_header(h.readline().rstrip("\n"))
                stt = f.stat()
            except OSError:
                continue
            if meta is None:
                continue
            replaced = os.name == "nt" and stt.st_mtime - stt.st_ctime > REPLACED_AFTER_S
            files[f.name] = (meta, stt.st_mtime, replaced)
        for name, (meta, t, replaced) in files.items():
            parent = files.get(meta.get("follows", "-"))
            if parent is None or replaced or parent[2]:
                continue
            gap = (t - parent[1]) / 60
            size = tier_of(parent[0].get("archetype", ""))
            if size and MIN_GAP_MIN <= gap <= MAX_GAP_MIN:
                out.setdefault(size, []).append(gap)
    return out


def pick(size: str, run: dict, repo: dict, arch: dict) -> tuple[str, list[float]] | None:
    """The first source with enough samples for this size (PLAN.md §4.5 order), else None."""
    for name, pool in (("this run", run), ("this repo", repo), ("the archive", arch)):
        if len(pool.get(size, [])) >= NEED[name]:
            return name, pool[size]
    return None


def dist(minutes: list[float]) -> dict[int, float]:
    """Equal-weight distribution over whole minutes (at least 1)."""
    out: dict[int, float] = {}
    for m in minutes:
        k = max(1, int(round(m)))
        out[k] = out.get(k, 0.0) + 1.0 / len(minutes)
    return out


def convolve(a: dict[int, float], b: dict[int, float]) -> dict[int, float]:
    out: dict[int, float] = {}
    for x, p in a.items():
        for y, q in b.items():
            out[x + y] = out.get(x + y, 0.0) + p * q
    return out


def cdf(d: dict[int, float]) -> list[tuple[int, float]]:
    acc, out = 0.0, []
    for x in sorted(d):
        acc += d[x]
        out.append((x, acc))
    return out


def quantile(d: dict[int, float], q: float) -> int:
    """The smallest value whose CDF is at least q (design 4.3)."""
    for x, c in cdf(d):
        if c >= q - 1e-9:
            return x
    return max(d)


def max_of(dists: list[dict[int, float]]) -> dict[int, float]:
    """The distribution of the latest of several independent finishes: CDF = product of CDFs."""
    xs = sorted({x for d in dists for x in d})
    cdfs = [dict(cdf(d)) for d in dists]
    out, prev = {}, 0.0

    def at(c: dict[int, float], x: int) -> float:
        below = [v for k, v in c.items() if k <= x]
        return max(below) if below else 0.0

    for x in xs:
        f = 1.0
        for c in cdfs:
            f *= at(c, x)
        if f - prev > 1e-12:
            out[x] = f - prev
        prev = f
    return out


def remaining(minutes: list[float], elapsed: float) -> list[float] | None:
    """A unit in flight: only samples longer than its elapsed time, minus it; None if overdue."""
    left = [m - elapsed for m in minutes if m > elapsed]
    return left or None


# --- the two tables (design 4.1) ----------------------------------------------------------------

def fmt_at(t: float, tz: str, today: str) -> str:
    return local_hhmm(iso(t), tz, today)


def today_of(t: float, tz: str) -> str:
    sign = -1 if tz.startswith("-") else 1
    hh, _, mm = tz.lstrip("+-").partition(":")
    return time.strftime("%Y-%m-%d", time.gmtime(t + sign * (int(hh or 0) * 3600 + int(mm or 0) * 60)))


def worker_units(st: dict, worker: str) -> tuple[dict | None, list[dict]]:
    """(the unit in flight, the queued units in order) for one worker."""
    units = [st["units"][u] for u in st["order"] if st["units"][u].get("worker") == worker]
    inflight = next((u for u in units if u["status"] == "inflight"), None)
    return inflight, [u for u in units if u["status"] == "queued"]


def blocker(st: dict, u: dict) -> str | None:
    for d in u.get("depends") or []:
        if st["units"].get(d, {}).get("status") != "verified":
            return d
    return None


def names_contract_file(text: str) -> str | None:
    words = (w.rstrip(".,;:!?)\"'`").lstrip("(\"'`") for w in text.split())
    return next((w for w in words if CONTRACT_FILE_RE.search(w)), None)


def has_contract(repo: str) -> bool:
    return any((Path(repo) / f).is_file() for f in CONTRACT_AT_ROOT)


def pending_sends(st: dict) -> list[tuple[str, str, str]]:
    """(unit, `name [ref]`, file) of each text `message` built that no `sent` has recorded yet, while
    that send can still be made: never after a stop or pause, nor to a session not confirmed at that ref.
    What the hook reads to hold a turn that ends with a send still to make (1.11.1, CP18e H5)."""
    if st["stopped"] or st["paused"]:
        return []
    out = []
    for x in st["order"]:
        b = st["units"][x].get("built")
        m = ADDRESS_RE.match((b or {}).get("to") or "")
        r = st["roster"].get(m["name"]) if m else None
        if r and r.get("state") == "confirmed" and r.get("ref") == m["ref"]:
            out.append((x, b["to"], b["file"]))
    return out


def off_roster_question(name: str) -> str:
    return (f'"{name}" is not on the roster. Add it as a worker? 1. No, send nothing (recommended) '
            "2. Yes: roster add, the roll call, then your go")


def end_with(question: str) -> None:
    """1.11.1 (CP18e N2): the owner's question is the reply's last line; a paragraph after it hides it."""
    say("END       record it with decide ask --class owner, then end your reply with the next line as it "
        "stands; write nothing after it")
    say(question)


def owner_only(q: dict) -> tuple[str, str] | None:
    """(class, what it names) when a question plainly asks for what only the owner can give."""
    text = " ".join([str(q.get("question", "")), *map(str, q.get("options") or [])])
    if names_contract_file(text):
        return "owner", "the repo's contract file"
    return next(((cls, what) for cls, what, rx in OWNER_ONLY if re.search(rx, text, re.I)), None)


def never_decided(q: dict) -> bool:
    """Ruling 2 and R-C190b S-1: the timer decides only a question of class exactly `technical`; any
    other class, `none` included, an unknown one or none at all waits for the owner, because no answer
    means no. So does a `technical` one whose own words name an owner-only thing."""
    return q.get("class") != TIMED or owner_only(q) is not None


def session_rows(st: dict, t_now: float, tz: str, held: dict | None = None) -> list[list[str]]:
    today = today_of(t_now, tz)
    rows = []
    unsent: dict[str, list[str]] = {}
    for x, to, _f in pending_sends(st):
        m = ADDRESS_RE.match(to or "")
        b = st["units"][x]["built"]
        unsent.setdefault(m["name"] if m else to, []).append(f"{x} (built {local_hhmm(b['ts'], b['tz'], today)}")
    for r in st["roster"].values():
        if r.get("state") == "removed":
            continue
        name = r["name"]
        inflight, queued = worker_units(st, name)
        state = r.get("state")
        if name in unsent and state == "confirmed":             # 1.11.1: built is not sent (CP18e H5)
            text = "NOT SENT: " + ", ".join(f"{u}, no SendMessage yet)" for u in unsent[name])
        elif state == "confirm_again":
            at = st["confirm_at"].get(name)
            text = "confirm again: new process" + (f" since {local_hhmm(at[0], at[1], today)}" if at else "")
        elif state == "unreachable":
            text = "unreachable"
        elif state == "expired":
            text = "expired: the owner's yes ended"
        elif state == "proposed":
            text = "waiting for the owner's go"
        elif state == "held":
            text = f"held: model {r.get('model_stated', '?')} on the hold list"
        elif inflight:
            text = "working"
        else:
            q = next((q for q in st["questions"].values() if q["open"] and q.get("source") == f"report:{name}"),
                     None)
            b = blocker(st, queued[0]) if queued else None
            if q:
                text = f"idle: waiting on your decision {q['qid']}"
            elif b:
                text = f"idle: blocked by {b}"
            elif not queued:
                text = "idle: end of its work"
            else:
                text = f"idle: NO REASON (assign {queued[0]['unit']})"
        doing = f"{inflight['unit']} {inflight['title']} ({inflight['size']})" if inflight else "-"
        if inflight and held and name in held:               # PE-E12: the resource it holds
            doing += f" ({', '.join(held[name])})"
        since = st["since"].get(name)
        nxt = "-"
        if queued:
            after = blocker(st, queued[0])                 # PE-E9: what the next unit waits for
            nxt = (queued[0]["unit"] + (f" (after {after})" if after else "")
                   + (" (draft ready)" if queued[0].get("draft") else ""))
        rows.append([name, text, doing, local_hhmm(since[0], since[1], today) if since else "-", nxt])
    return rows


def milestone_rows(st: dict, home: Path, t_now: float, tz: str) -> list[list[str]]:
    key = (st["init"] or {}).get("key")
    run, _neg = run_samples(st)
    repo = archive_samples(home, key) if key else {}
    arch = archive_samples(home, None)
    today = today_of(t_now, tz)
    order = []
    for u in st["order"]:
        m = st["units"][u].get("milestone", "-")
        if m not in order:
            order.append(m)
    rows = []
    for m in order:
        left = [st["units"][u] for u in st["order"]
                if st["units"][u].get("milestone") == m and st["units"][u]["status"] in ("queued", "inflight")]
        if not left:
            continue
        inflight_n = sum(1 for u in left if u["status"] == "inflight")
        units_cell = f"{len(left)}" + (f" ({inflight_n} in flight)" if inflight_n else "")
        rows.append([m, units_cell, *estimate_cells(st, m, run, repo, arch, t_now, tz, today)])
    if not rows:
        rows.append(["all", "0", "done", "-"])
    return rows


def estimate_cells(st, m, run, repo, arch, t_now, tz, today) -> list[str]:
    used: dict[str, dict[str, int]] = {}
    per_worker = []
    for worker in dict.fromkeys(st["units"][u]["worker"] for u in st["order"]):
        inflight, queued = worker_units(st, worker)
        chain = ([inflight] if inflight else []) + queued
        last = max((i for i, u in enumerate(chain) if u.get("milestone") == m), default=-1)
        if last < 0:
            continue
        total: dict[int, float] | None = {0: 1.0}
        for u in chain[:last + 1]:
            src = pick(u.get("size"), run, repo, arch)
            if src is None:
                size = u.get("size")
                return ["no data yet", f"{size}: {len(run.get(size, []))} in this run, {len(repo.get(size, []))} "
                                       f"in this repo, {len(arch.get(size, []))} in the archive (needs 5)"]
            used.setdefault(src[0], {})[u["size"]] = len(src[1])
            pool = src[1]
            if u["status"] == "inflight":
                pool = remaining(pool, (t_now - epoch(u["sent"][0])) / 60)
                if pool is None:
                    return [f"after {fmt_at(t_now, tz, today)}: {u['unit']} is past every sample",
                            basis(used)]
            total = convolve(total, dist(pool))
        per_worker.append(total)
    if not per_worker:
        return ["no data yet", "-"]
    d = max_of(per_worker) if len(per_worker) > 1 else per_worker[0]
    lo, mid, hi = (quantile(d, q) for q in (0.25, 0.5, 0.75))
    return [f"{fmt_at(t_now + lo * 60, tz, today)}-{fmt_at(t_now + hi * 60, tz, today)}, likely "
            f"{fmt_at(t_now + mid * 60, tz, today)}", basis(used)]


def basis(used: dict[str, dict[str, int]]) -> str:
    return "; ".join(f"{src}: " + ", ".join(f"{n} {size}" for size, n in sizes.items())
                     for src, sizes in used.items()) or "-"


def waiting_lines(c: "Ctx", t_now: float, tz: str) -> list[str]:
    st, today = c.st, today_of(t_now, tz)
    out = []
    for q in st["questions"].values():
        if not q["open"]:
            continue
        opts = " ".join(f"{i + 1}. {o}" for i, o in enumerate(q.get("options", [])))
        asked = local_hhmm(q["ts"], q["tz"], today)
        src, cls = q.get("source", "plan"), q.get("class", "none")
        if never_decided(q):
            what = {"owner": "This step", "none": "This question", TIMED: "This question"}.get(cls, cls.capitalize())
            out.append(f"- {q['qid']} (asked {asked}): {q['question']} {what} is yours: it waits.")
        else:
            origin = (", from a worker's report" if src.startswith("report:")
                      else ", from repo text" if src.startswith("repo:") else "")
            due = q.get("due", "-")
            tail = f" Decides itself at {local_hhmm(due, tz, today)} if unanswered." if due != "-" else ""
            out.append(f"- {q['qid']} (asked {asked}{origin}): {q['question']} {opts}.{tail}")
    for r in st["roster"].values():
        if r.get("state") == "confirm_again":
            at = st["confirm_at"].get(r["name"])
            out.append(f"- {r['name']} restarted" + (f" at {local_hhmm(at[0], at[1], today)}" if at else "")
                       + ": confirm it again? (yes / no)")
        elif r.get("state") == "expired":
            out.append(f"- {r['name']}: the owner's yes ended; say go again before any send")
        elif r.get("state") == "held":
            out.append(f"- {r['name']} runs {r.get('model_stated', '?')}, on your hold list: keep it? "
                       f"(say go to confirm it, or remove it)")
    for sl in slot_states(c.home, st, t_now):              # PE-E12: a stale slot is the owner's
        if sl["state"] == "stale":
            out.append(f"- resource {sl['name']} slot-{sl['n']} is stale since "
                       f"{local_hhmm(iso(sl['since']), tz, today)} (held by {sl['who']}): break it with "
                       f"team.py resource break?")
    return out


def resources_root(home: Path) -> Path:
    return teams_root(home) / "_resources"


def slot_states(home: Path, st: dict, t_now: float) -> list[dict]:
    """PE-E12: every slot of every resource this team registered: free, held or stale, with the
    owner.txt the worker wrote (`<name>, <unit>, <time>`) and its time (the file's mtime)."""
    out = []
    for name, res in st.get("resources", {}).items():
        for n in range(1, int(res.get("slots", 1)) + 1):
            d = resources_root(home) / name / f"slot-{n}"
            if not d.is_dir():
                out.append({"name": name, "n": n, "state": "free", "who": "-", "unit": "-", "since": None})
                continue
            owner = d / "owner.txt"
            try:
                parts = [x.strip() for x in re.split(r"[,\n]", owner.read_text(encoding="utf-8")) if x.strip()]
                since = owner.stat().st_mtime
            except OSError:
                parts, since = [], d.stat().st_mtime
            stale = t_now - since > int(res.get("stale_min", RESOURCE_STALE_MIN)) * 60
            out.append({"name": name, "n": n, "state": "stale" if stale else "held",
                        "who": parts[0] if parts else "unknown", "unit": parts[1] if len(parts) > 1 else "-",
                        "since": since, "stale_min": int(res.get("stale_min", RESOURCE_STALE_MIN))})
    return out


def cmd_resource(c: Ctx) -> int:
    """PE-E12: a named resource lock with slots that workers take with mkdir in their own shell."""
    a, st = c.args, c.st
    if not c.need_state():
        return EXIT_INPUT
    t_now, tz = now()
    today = today_of(t_now, tz)
    if a.action == "show":
        slots = slot_states(c.home, st, t_now)
        for sl in slots:
            label = f"RESOURCE  {sl['name']} slot-{sl['n']}"
            if sl["state"] == "free":
                say(f"{label}  free")
            elif sl["state"] == "held":
                say(f"{label}  held by {sl['who']} ({sl['unit']}) since {local_hhmm(iso(sl['since']), tz, today)}")
            else:
                say(f"{label}  STALE since {local_hhmm(iso(sl['since']), tz, today)} ({sl['stale_min']} min)")
        if not slots:
            say("RESOURCE  none")
        return EXIT_OK
    if not RESOURCE_RE.match(a.name or ""):
        say("FAIL  input  --name must be lowercase letters, digits and -, at most 40 characters")
        return EXIT_INPUT
    folder = resources_root(c.home) / a.name
    if a.action == "add":
        stale_min = a.stale_min or RESOURCE_STALE_MIN
        if a.slots < 1 or stale_min < 1 or not a.gate.strip():
            say("FAIL  input  resource add needs --slots >= 1, --gate \"<command>\" and --stale-min >= 1")
            return EXIT_INPUT
        fields = {"name": a.name, "slots": a.slots, "gate": a.gate, "stale_min": stale_min, "action": "add"}
        try:
            lines = c.write([("resource", "pe", fields)])
        except Busy as exc:
            say(f"BUSY  {exc}")
            return EXIT_BUSY
        if not c.dry:
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "resource.json").write_text(json.dumps({"v": SCHEMA, **{k: v for k, v in fields.items()
                                                                               if k != "action"}}) + "\n",
                                                  encoding="utf-8", newline="\n")
        say(f"RESOURCE  {a.name}: {a.slots} slot(s) for `{a.gate}`, stale after {stale_min} min  "
            f"({shown(folder, c.home)})")
        emit(lines, c.dry, c.home, c.folder)
        return EXIT_OK
    # break (DECIDE 8, ruled as recommended): the PE frees a stale slot, with a recorded event;
    # before it is stale only with --force and the owner's words, recorded as the owner's.
    sl = next((x for x in slot_states(c.home, st, t_now) if x["name"] == a.name and x["n"] == a.slot), None)
    if sl is None or sl["state"] == "free" or not a.why.strip():
        say("FAIL  input  resource break needs --name and --slot of a held slot, and --why")
        return EXIT_INPUT
    if sl["state"] != "stale" and not (a.force and a.words.strip()):
        say(f"REFUSED {a.name} slot-{a.slot} is held by {sl['who']} and not stale: wait, or --force with "
            "--words (the owner's words)")
        return EXIT_REFUSED
    forced = sl["state"] != "stale"
    fields = {"name": a.name, "action": "break", "slot": a.slot, "why": a.why, "holder": sl["who"]}
    if forced:
        fields["words"] = a.words
    try:
        lines = c.write([("resource", "owner" if forced else "pe", fields)])
    except Busy as exc:
        say(f"BUSY  {exc}")
        return EXIT_BUSY
    if not c.dry:
        shutil.rmtree(folder / f"slot-{a.slot}", ignore_errors=True)
    say(f"RESOURCE  {a.name} slot-{a.slot} broken ({'the owner said so' if forced else 'stale'}): {a.why}")
    emit(lines, c.dry, c.home, c.folder)
    return EXIT_OK


IDLE_GAP_MIN = 10                  # PE-E11: a wait from a report to the next send counts past this


def cmd_closeout(c: Ctx) -> int:
    """PE-E11: the team's numbers at closeout, from events.jsonl only; writes nothing."""
    import statistics
    if not c.need_state():
        return EXIT_INPUT
    st, init = c.st, c.st["init"]
    units = st["units"]
    if not units:
        say(f"CLOSEOUT  {init['team']} on {init['key']}: no units")
        return EXIT_OK
    per: dict[str, dict] = {}                              # unit -> its timeline
    gaps: dict[str, float] = {}                            # worker -> idle minutes
    last_done: dict[str, float] = {}                       # worker -> its last report or verify time
    decided = {"owner": 0, "pe": 0}
    for e in sorted(c.events, key=lambda x: x.get("seq", 0)):
        kind, t = e.get("ev"), epoch(e["ts"])
        u = per.setdefault(e.get("unit"), {"sends": [], "reports": [], "failures": 0, "first_ok": None,
                                           "fail_before_ok": False, "file": None})
        worker = (units.get(e.get("unit")) or {}).get("worker")
        if kind == "sent" and e.get("result") in ("delivered", "copy"):
            u["sends"].append(t)
            u["file"] = e.get("file")
            if worker in last_done and (t - last_done[worker]) / 60 > IDLE_GAP_MIN:
                gaps[worker] = gaps.get(worker, 0) + (t - last_done[worker]) / 60
            last_done.pop(worker, None)
        elif kind == "report":
            u["reports"].append(t)
            u["counted"] = u["open"] = e.get("status") in ("partial", "blocked")
            if u["open"]:
                u["failures"] += 1
                u["fail_before_ok"] = u["fail_before_ok"] or u["first_ok"] is None
            if worker:
                last_done[worker] = t
        elif kind == "verified":
            if e.get("unchecked") or e.get("result") == "unchecked":
                pass                                             # an open check fails nothing, as in fold()
            elif e.get("result") == "flagged":
                u["failures"] += not u.get("counted")            # one report fails its unit once, as in fold()
                u["counted"] = True
                u["fail_before_ok"] = u["fail_before_ok"] or u["first_ok"] is None
            elif u["first_ok"] is None and e.get("result") == "ok" and not u.get("open"):
                u["first_ok"] = t
            if worker:
                last_done[worker] = t
        elif kind == "decided":
            decided["owner" if e.get("by") == "owner" else "pe"] += 1

    def to_report(tl: dict) -> list[float]:
        out = []
        for s in tl["sends"]:
            nxt = next((r for r in tl["reports"] if r >= s), None)
            if nxt is not None:
                out.append((nxt - s) / 60)
        return out

    def med(xs: list[float]) -> str:
        return f"{round(statistics.median(xs))} min" if xs else "-"

    rows, skills = [], {}
    for w in dict.fromkeys(units[x]["worker"] for x in st["order"]):
        mine = [per.get(x, {}) for x in st["order"] if units[x]["worker"] == w and x in per]
        verified = [tl for tl in mine if tl.get("first_ok") is not None]
        first = [tl for tl in verified if not tl["fail_before_ok"]]
        rows.append([w, str(len(verified)), str(len(first)), str(sum(tl.get("failures", 0) for tl in mine)),
                     med([m for tl in mine for m in to_report(tl)]), f"{round(gaps.get(w, 0))} min"])
    for x in st["order"]:
        tl = per.get(x)
        if not tl or not tl["sends"]:
            continue
        m = re.match(r"^\d{4}-\d\d-\d\d-([a-z]+)-", tl["file"] or "")
        sk = skills.setdefault(m[1] if m else "unknown", {"units": 0, "first": 0, "minutes": []})
        sk["units"] += 1
        sk["first"] += int(tl["first_ok"] is not None and not tl["fail_before_ok"])
        sk["minutes"] += to_report(tl)
    say(f"CLOSEOUT  {init['team']} on {init['key']} (through seq {st['seq']})")
    for ln in table(["Worker", "Verified", "First pass", "Rework", "Median send to report", "Idle"], rows):
        say(ln)
    say("Skills: " + ("; ".join(f"{k} {v['units']} ({v['first']} first pass, median {med(v['minutes'])})"
                                for k, v in skills.items()) or "none sent"))
    say(f"Decisions: {decided['owner']} by the owner, {decided['pe']} by the Prompt Engineer")
    still = [q["qid"] for q in st["questions"].values() if q["open"]]
    say("Open questions: " + (", ".join(still) or "none"))
    never = [x for x in st["order"] if not (per.get(x) or {}).get("sends")]
    say("Never sent: " + (", ".join(never) or "none"))
    return EXIT_OK


def faster_line(st: dict, srows: list[list[str]]) -> str:
    """PE-E15 (DECIDE 5, ruled as recommended): the one change the state shows would free the most
    work, from the first rule that fires. Computed, never guessed; it names no outward action."""
    for name, text, *_ in srows:                            # 0. a built prompt no one sent (1.11.1)
        m = re.match(r"NOT SENT: (\S+) \(built ([^,]+), no SendMessage yet\)", text)
        if m:
            return f"Faster: send {m[1]} to {name}: built at {m[2]}, never sent"
    for name, text, *_ in srows:                            # 1. an owner answer frees an idle worker
        m = re.match(r"idle: waiting on your decision (\S+)$", text)
        if m:
            return f"Faster: your answer on {m[1]} frees {name}"
    for name, text, *_ in srows:                            # 2. an idle worker with nothing assigned
        m = re.match(r"idle: NO REASON \(assign (\S+)\)$", text)
        if m:
            return f"Faster: assign {m[1]} to {name} now"
    units = st["units"]
    for uid in st["order"]:                                 # 3. a large unit others wait on
        u = units[uid]
        waiting = [x for x in st["order"] if uid in (units[x].get("depends") or [])
                   and units[x]["status"] not in ("verified",)]
        if u["status"] == "queued" and u.get("size") in ("Slice", "Program") and len(waiting) >= 2:
            return f"Faster: split {uid} ({u['size']}): {len(waiting)} units wait on it"
    working = [r for r in srows if r[1] == "working"]
    if srows and len(working) == len(srows):               # 4. everyone busy, one lane crowded
        best = max(st["roster"].values(), key=lambda r: len(worker_units(st, r["name"])[1]))
        queued = len(worker_units(st, best["name"])[1])
        lane = lane_prefix((best.get("lane") or ["-"])[0]) or "-"
        if queued >= 3:
            return f"Faster: a worker for lane {lane} ({queued} queued)"
    return "Faster: nothing the state shows"


def unsettled_lines(st: dict) -> list[str]:
    """Reports nothing may be built on yet: flagged, open (UNCHECKED), or, in a log from before
    1.9.0, never checked."""
    units = [st["units"][x] for x in st["order"]]
    who = {u["unit"]: (u.get("report") or {}).get("from", "?") for u in units}
    out = [f"Not settled: {u['unit']} ({who[u['unit']]}): verify flagged it; send a fix, or correct the lane and verify "
           "it again" for u in units if u["status"] == "flagged"]
    for u in units:
        if u["status"] == "reported" and u.get("unchecked") in UNCHECKED:
            why, step = UNCHECKED[u["unchecked"]]
            out.append(f"Not settled: {u['unit']} ({who[u['unit']]}): {why}; "
                       + step.format(w=who[u["unit"]], u=u["unit"], h=(u.get("report") or {}).get("head", "<head>"),
                                     c=", ".join(u.get("unchecked_commits") or []) or "<sha>"))
    old = [u["unit"] for u in units if u["status"] == "reported" and u.get("unchecked") not in UNCHECKED]
    more = f" and {len(old) - 5} more" if len(old) > 5 else ""
    named = named_commits(st)
    for u in units:                                       # R-C190b N-3: ok, on the Prompt Engineer's word
        left = [s for s in u.get("skipped") or [] if not is_named(s, named)]
        if left and u["status"] == "verified":
            out.append(f"Base set by the Prompt Engineer: {u['unit']} is ok, but {len(left)} commits in its range were "
                       f"not compared ({', '.join(left[:5])}{' …' if len(left) > 5 else ''}); a report that names "
                       "them, or the owner's yes to decide ask --class owner --commit <sha>, clears this line")
    return out + ([f"Not settled: {', '.join(old[:5])}{more}: reported, never checked; run verify --unit <id>"]
                  if old else [])


def table(head: list[str], rows: list[list[str]]) -> list[str]:
    return (["| " + " | ".join(head) + " |", "| " + " | ".join("---" for _ in head) + " |"]
            + ["| " + " | ".join(cell.replace("|", "/") for cell in r) + " |" for r in rows])


def build_tables(c: "Ctx", t_now: float, tz: str) -> tuple[list[str], str]:
    """(the printed lines, the digest of what changes: the tables without their time columns)."""
    st = c.st
    slots = slot_states(c.home, st, t_now)
    held: dict[str, list[str]] = {}
    for sl in slots:
        if sl["state"] != "free":
            held.setdefault(sl["who"], []).append(sl["name"])
    srows = session_rows(st, t_now, tz, held)
    mrows = milestone_rows(st, c.home, t_now, tz)
    waiting = waiting_lines(c, t_now, tz)
    today = today_of(t_now, tz)
    lines = []
    guard = team_guard_off(c)
    if guard:                                            # BU-42: the owner must see an off guard
        lines += [f"Guard: OFF ({guard})", ""]
    stops = stop_files(c.home, c.folder)
    if stops:
        lines += [stopped_line(stops, tz, today), ""]
    lines += table(["Session", "State", "Doing now", "Since", "Next"], srows) + [""]
    lines += table(["Milestone", "Units left", "Estimated finish", "Basis"], mrows) + [""]
    lines += ["Waiting on you:", *waiting] if waiting else ["Waiting on you: nothing"]
    for q in st["questions"].values():
        d = q.get("decided")
        if d and d.get("by") == "pe":
            choice = (q.get("options") or ["?"])[d.get("choice", 0)]
            lines.append(f"Decided by the Prompt Engineer at {local_hhmm(d['ts'], d['tz'], today)}: "
                         f"{q['qid']} -> {choice} (recommended; no answer in time)")
    for u in (st["units"][x] for x in st["order"]):
        if len(u["failures"]) >= 2:
            done = ", ".join(f"{k} {local_hhmm(s[0], s[1], today)}" for k, s in u["failures"][:2])
            lines.append(f"Failed twice: {u['unit']} ({done}): do not send it again unchanged; use "
                         f":investigate, another worker, or ask the owner")
    behind = behind_lines(st) + unsettled_lines(st)
    lines += behind
    for r in st["roster"].values():                      # PE-E2: the sheet against the report
        sheet, stated = r.get("model") or "-", r.get("model_stated")
        if r.get("state") != "removed" and stated and sheet != "-" and stated.lower() != sheet.lower():
            lines.append(f"Model: {r['name']} runs {stated}, the sheet says {sheet}")
    lines.append(faster_line(st, srows))                  # PE-E15; not in the digest below
    stable = [[r[0], r[1], r[2], "", r[4]] for r in srows] + [[r[0], r[1], "", r[3]] for r in mrows]
    # The guard and stop states are in the digest, so a switch set or a STOP file made between two
    # ticks prints the tables instead of "no news since" (BU-42, BU-42b).
    stopped = [shown(p, c.home) for p in stops]
    digest = hashlib.sha256(json.dumps([stable, waiting, guard, stopped, behind],
                                       ensure_ascii=False).encode("utf-8")).hexdigest()
    return lines, digest


def stopped_line(stops: list[Path], tz: str, today: str) -> str:
    """The one STOPPED line, for the tables and for a quiet tick (BU-42), with the file's time."""
    at = stops[0].stat().st_mtime
    return f"STOPPED by the owner's file at {fmt_at(at, tz, today)}: no prompt is sent until it is removed"


def guard_off(home: Path) -> str | None:
    """Why the hooks are off, as hooks/run.sh decides it, or None. run.sh exits before any handler
    when GENPROMPT_HOOKS is exactly `off`, or when anything (file or folder) exists at
    <home>/hooks-off. The reason names neither switch: the PE's model reads this output first, and
    only the owner switches the hooks off (BU-38, BU-41)."""
    if os.environ.get("GENPROMPT_HOOKS", "") == "off":
        return "set in the environment"
    if (home / "hooks-off").exists():
        return "a file in the genprompt home"
    return None


def team_guard_off(c: "Ctx") -> str | None:
    """guard_off, plus a third off state (BU-57): a running team (neither stopped nor paused) whose
    Prompt Engineer's registration file is gone. run.sh then finds no registry and exits before the
    guard, so a plain send passes. The reason says what is missing, never how to switch anything."""
    why = guard_off(c.home)
    st = c.st
    nonce = (st.get("init") or {}).get("pe_nonce")
    if why is None and nonce and not st["stopped"] and not st["paused"] \
            and find_registration(c.home, nonce)[0] is None:
        why = "no registration for this team's Prompt Engineer"
    return why


# --- status, queue, message, sent, report, verify, decide, handover, stop, sweep ----------------

def expire_if_idle(c: "Ctx", t_now: float) -> list[tuple[str, str, dict]]:
    until = yes_until(c.st)
    if until and epoch(until) < t_now:
        names = [f"{r['name']} [{r.get('ref')}]" for r in c.st["roster"].values() if r.get("state") == "confirmed"]
        return [("yes_expired", "tool", {"names": names, "reason": "idle"})]
    return []


def cmd_status(c: Ctx) -> int:
    if c.args.where:
        say(f"folder {c.folder.as_posix()}")
        nonce = (c.st["init"] or {}).get("pe_nonce")
        reg_path = find_registration(c.home, nonce)[0] if nonce else None
        say(f"registry {reg_path.as_posix() if reg_path else 'none'}")
        return EXIT_OK
    if not c.need_state():
        return EXIT_INPUT
    rc = report_damage(c.damaged, seq_gaps(c.events))
    t_now, tz = now()
    new = expire_if_idle(c, t_now)
    lines, digest = build_tables(c, t_now, tz)
    if c.args.tick:
        last = c.st["last_tick"]
        quiet = last is not None and last.get("digest") == digest and c.st["last_tables"] is not None
        if quiet:
            lt = c.st["last_tables"]
            guard = team_guard_off(c)
            if guard:                                    # an off guard stays visible (BU-42, N-1)
                say(f"Guard: OFF ({guard})")
            stops = stop_files(c.home, c.folder)
            if stops:                                    # and so does a stop (BU-42, 4m)
                say(stopped_line(stops, tz, today_of(t_now, tz)))
            say(f"no news since {local_hhmm(lt['ts'], lt['tz'], today_of(t_now, tz))}")
        else:
            for ln in lines:
                say(ln)
        if not (c.st["stopped"] or c.st["paused"]):     # no re-create after pause or stop (BU-49)
            say("CHECK-IN  run CronList; re-create the 10-minute job if it is missing, with the prompt handover prints")
        until = yes_until(c.st)
        if until and not new:
            say(f"EXPIRY    the yes for {c.team} ends at {local_hhmm(until, tz, today_of(t_now, tz))} with no activity")
        new.append(("tick", "tool", {"digest": digest, "printed": "quiet" if quiet else "tables"}))
    else:
        for ln in lines:
            say(ln)
    if new:
        try:
            emit(c.write(new), c.dry, c.home, c.folder)
        except Busy as exc:
            say(f"BUSY  {exc}")
            return EXIT_BUSY
    return rc


def lane_prefix(glob: str) -> str:
    return re.split(r"[*?\[]", glob, maxsplit=1)[0]


def lanes_overlap(a: list[str], b: list[str]) -> list[str]:
    hits = []
    for x in a:
        for y in b:
            px, py = lane_prefix(x), lane_prefix(y)
            if px.startswith(py) or py.startswith(px):
                hits.append(x)
    return sorted(set(hits))


def cmd_queue(c: Ctx) -> int:
    a, st = c.args, c.st
    if not c.need_state():
        return EXIT_INPUT
    if a.action == "show":
        for w in dict.fromkeys(st["units"][u]["worker"] for u in st["order"]):
            inflight, queued = worker_units(st, w)
            say(f"QUEUE     {w}: " + ", ".join(([f"{inflight['unit']} (in flight)"] if inflight else [])
                                              + [u["unit"] for u in queued]) or "-")
        if not st["order"]:
            say("QUEUE     empty")
        return EXIT_OK
    if a.action == "next":
        return queue_next(c)
    if a.action == "draft":
        return queue_draft(c)
    if not a.unit or not a.worker or a.size not in TIERS:
        say("FAIL  input  queue add needs --unit, --worker and --size Delta|Focused|Slice|Program")
        return EXIT_INPUT
    if a.unit in st["units"]:
        say(f"FAIL  input  unit {a.unit} is already queued")
        return EXIT_INPUT
    if a.worker not in st["roster"]:
        say(f"FAIL  input  {a.worker} is not on the roster")
        return EXIT_INPUT
    depends = [d.strip() for d in (a.depends or "").split(",") if d.strip()]
    cycle = dependency_cycle(st, a.unit, depends)
    if cycle:
        say(f"FAIL  input  {a.unit} would close a cycle: {' -> '.join(cycle)}")
        return EXIT_INPUT
    unknown = [d for d in depends if d not in st["units"]]
    if unknown:                                          # PE-E9: it would block its unit forever
        say(f"FAIL  input  {a.unit} depends on {', '.join(unknown)}, which is not queued")
        return EXIT_INPUT
    skill = re.sub(r"^/?(?:genprompt)?:?", "", a.skill.strip()).lower()
    if skill == READINESS:                               # R-team2 L1: it would jump ahead of :onboard
        say(f"REFUSED {a.unit}: a readiness check is setup's own unit; `team.py setup --ready` queues one for "
            "each confirmed session that has none")
        return EXIT_REFUSED
    real = [x for x in st["units"] if st["units"][x].get("skill") not in SETUP_SKILLS]
    if skill != ONBOARD and not real and not has_contract(c.repo):    # not mid-run (R-t M3)
        say(f"REFUSED {a.unit}: the repo has no contract file ({', '.join(CONTRACT_AT_ROOT[:-1])} or "
            f"{CONTRACT_AT_ROOT[-1]}), so the team's first unit is :onboard")
        say(f'ADD     first: queue add --unit <id> --worker "<name>" --size Focused --skill onboard --title "map the '
            'repo, draft its contract"; then this unit again')
        return EXIT_REFUSED
    lane = st["roster"][a.worker].get("lane") or []
    for other in other_active_teams(c.home, (st["init"] or {}).get("key", ""), c.folder):
        ost = fold(read_events(teams_root(c.home) / f"{other}@{st['init']['key']}")[0])
        hits = lanes_overlap(lane, [g for r in ost["roster"].values() for g in r.get("lane") or []])
        for g in hits:
            say(f"WARN  lanes  {g} is also owned by team {other} (active)")
    fields = {"unit": a.unit, "title": a.title, "worker": a.worker, "size": a.size, "depends": depends,
              "milestone": a.milestone or "-", **({"skill": skill} if skill else {})}
    try:
        lines = c.write([("queued", "pe", fields)])
    except Busy as exc:
        say(f"BUSY  {exc}")
        return EXIT_BUSY
    say(f"QUEUED    {a.unit}  {a.title} ({a.size}) -> {a.worker}")
    emit(lines, c.dry, c.home, c.folder)
    say_setup(c)
    return EXIT_OK


def dependency_cycle(st: dict, unit: str, depends: list[str]) -> list[str] | None:
    """PE-E9: the path unit -> ... -> unit that queueing `unit` on `depends` would close, else None.
    A log written before the unknown-id check may hold a unit queued on a then-unknown id."""
    graph = {u: list(st["units"][u].get("depends") or []) for u in st["units"]}
    graph[unit] = list(depends)
    path: list[str] = []

    def walk(node: str, seen: set) -> list[str] | None:
        path.append(node)
        for nxt in graph.get(node, []):
            if nxt == unit:
                return path + [unit]
            if nxt not in seen:
                seen.add(nxt)
                found = walk(nxt, seen)
                if found:
                    return found
        path.pop()
        return None

    return walk(unit, {unit})


def queue_draft(c: Ctx) -> int:
    """PE-E4: record the next unit's draft parts file (in {home}/tmp/) and the HEAD it was grounded
    on. The draft itself is never read or written here, and never sent: the guard compares every
    message with an archive file."""
    a, st = c.args, c.st
    u = st["units"].get(a.unit)
    if u is None:
        say(f"FAIL  input  unit {a.unit or '-'} is not queued")
        return EXIT_INPUT
    if u["status"] in ("inflight", "verified"):
        say(f"FAIL  input  {a.unit} is {'in flight' if u['status'] == 'inflight' else 'verified'}: a draft "
            "is for a unit not yet sent")
        return EXIT_INPUT
    if not a.base:
        say("FAIL  input  queue draft needs --base <the HEAD the draft was grounded on>")
        return EXIT_INPUT
    if option_rev(a.base):
        say(f"FAIL  input  {a.base!r} is not a commit: a rev never starts with '-'")
        return EXIT_INPUT
    path = Path(a.file.replace("{home}", str(c.home))) if a.file else None
    if path is not None and not path.is_absolute():
        path = c.home / path
    try:
        inside = path is not None and bool(path.resolve().relative_to((c.home / "tmp").resolve()).parts)
    except ValueError:
        inside = False
    if not inside:
        say(f"FAIL  input  --file must be a parts file under {shown(c.home / 'tmp', c.home)}/")
        return EXIT_INPUT
    file = shown(path, c.home)
    try:
        lines = c.write([("drafted", "pe", {"unit": a.unit, "file": file, "base": a.base})])
    except Busy as exc:
        say(f"BUSY  {exc}")
        return EXIT_BUSY
    say(f"DRAFTED   {a.unit}  base {a.base}  {file}")
    emit(lines, c.dry, c.home, c.folder)
    return EXIT_OK


def draft_lines(c: Ctx, u: dict) -> tuple[str, list[str]]:
    """(the suffix for a NEXT line, the DRAFT line under it) when the unit has a draft."""
    d = u.get("draft")
    if not d:
        return "", []
    head = git(c.repo, "rev-parse", "HEAD")
    base = str(d.get("base", "-"))
    if head and base != "-" and head.startswith(base.lower()):
        return "  draft ready", [f"DRAFT     base {base} = HEAD: archive it as it stands"]
    now_at = head[:len(base)] if head and len(base) >= 4 else (head[:7] if head else "unknown")
    return "  draft ready", [f"DRAFT     base {base}, HEAD now {now_at}: re-check the draft first"]


def pick_next(st: dict, w: str) -> tuple[dict | None, str, list[tuple[str, str]]]:
    """(the unit `w` takes next, where it comes from, the units skipped as blocked); with no unit, the
    reason as `queue next` prints it."""
    inflight, queued = worker_units(st, w)
    if inflight:
        return None, f"none: {inflight['unit']} is in flight", []
    skipped = []
    for u in queued:
        b = blocker(st, u)
        if b:
            skipped.append((u["unit"], b))
            continue
        return u, "own queue", skipped
    running = [g for x in st["order"] if st["units"][x]["status"] == "inflight"
               for g in st["roster"].get(st["units"][x]["worker"], {}).get("lane") or []]
    others = sorted({st["units"][x]["worker"] for x in st["order"]} - {w},
                    key=lambda o: -len(worker_units(st, o)[1]))
    for o in others:
        for u in worker_units(st, o)[1]:
            own_lane = st["roster"].get(o, {}).get("lane") or []
            if u.get("skill") in SETUP_SKILLS:           # a readiness check or plan is that session's own
                continue
            if not blocker(st, u) and not lanes_overlap(own_lane, running):
                return u, f"from {o}'s queue", skipped
    coming = next((st["units"][x] for x in st["order"] if st["units"][x]["status"] == "queued"), None)
    return None, (f"audit: {coming['unit']} (a read-only readiness check)" if coming else "nothing"), skipped


def queue_next(c: Ctx) -> int:
    st, w = c.st, c.args.worker
    if w not in st["roster"]:
        say(f"FAIL  input  {w} is not on the roster")
        return EXIT_INPUT
    u, where, skipped = pick_next(st, w)
    for x, b in skipped:
        say(f"SKIPPED   {x}  blocked by {b}")
    if u is None:
        say(f"NEXT      {where}")
        return EXIT_OK
    tail, extra = draft_lines(c, u)
    say(f"NEXT      {u['unit']}  {u['title']}  ({u['size']}, {where}){tail}")
    for ln in extra:
        say(ln)
    return EXIT_OK


def archive_file(c: Ctx, file: str) -> Path:
    return c.home / "generated-prompts" / (c.st["init"] or {}).get("key", "") / file


def check_archive(c: Ctx, file: str) -> tuple[str | None, str | None]:
    """(the fenced block, None) when the archive file is clean; (None, why) otherwise (PE-E7)."""
    if "/" in file or "\\" in file:
        return None, "the file is a bare archive file name, never a path"
    path = archive_file(c, file)
    if not path.is_file():
        return None, f"no archive file {file} for {(c.st['init'] or {}).get('key')}"
    text = path.read_text(encoding="utf-8")
    meta, problems = doctor().parse_header(text.splitlines()[0] if text else "")
    if meta is None:
        return None, f"{file} has no genprompt v3 line-1 header"
    shard = c.home / "generated-prompts" / "by-repo" / f"{c.st['init']['key']}.tsv"
    lines = shard.read_text(encoding="utf-8").splitlines() if shard.is_file() else []
    sep = doctor().shard_separator(lines)
    if not any(len(f := doctor().split_row(ln, sep)) >= 4 and f[3] == file
               for ln in lines if ln.strip() and not ln.startswith("#")):
        return None, f"{file} has no shard row"
    fails = [f"{chk}: {det}" for chk, s, det in
             archive().archive_checks(text, file, {"path": meta.get("path", "")}, doctor().cmd_map())
             if s == doctor().FAIL]
    if fails:
        return None, f"{file} did not archive clean (" + "; ".join(fails[:3]) + ")"
    block = fenced_block(text)
    if block is None:
        return None, f"{file} has no fenced prompt"
    return block, None


def stands(text: str) -> bool:
    """A sentence that says the rest of the parent stands: "Everything else in the parent stands", "All
    stands". A prompt that only uses the word (a page stands, stand-alone) does not say it."""
    return any(re.search(r"\bstands\b(?![-\w])", s)
               and re.search(r"(?i)\b(?:parent|root|else|rest)\b|^\W*(?:all|everything)\b", s)
               for s in re.split(r"(?<=[.:;])\s+", " ".join(text.split())))


def carries_form(block: str) -> bool:
    """What the send guard asks of a team message, and no more: the team block's heading, or the
    words of a short ruling. `message` asks for both and the rest; all it passes, this passes."""
    return BLOCK_HEAD in block or stands(block)


def has_block(block: str, name: str) -> tuple[bool, str | None]:
    """(the prompt carries the team block of this session, why not). A heading alone tells a worker
    nothing, and another session's block tells it the wrong lane."""
    lines = [ln.strip() for ln in block.splitlines()]
    at = next((i for i, ln in enumerate(lines) if ln.startswith(BLOCK_HEAD)), None)
    if at is None:
        return False, None
    you = re.search(r'(?m)^You are "([^"\n]+)"', "\n".join(lines[at:]))
    if you and you[1] != name:
        return False, f'its team block was printed for "{you[1]}"'
    if not you or not any(ln.startswith("Base: ") for ln in lines[at:]):
        return False, "its team block is only a heading, with no `You are` or no `Base:` line"
    return True, None


def prompt_gap(c: Ctx, name: str, file: str, block: str) -> tuple[str, list[str]] | None:
    """(why a prompt cannot stand in the team, what to add), or None. It carries this session's team
    block (§4.28), or it is a ruling (E or J, §4.29, or a series unit's `Root:`, §4.31) that says the
    rest of its parent stands, for a session that has had the block: the parent it leans on."""
    ok, why = has_block(block, name)
    if ok:
        return None
    full = f"what `team.py block --unit <unit> --to \"{name}\"` prints, before its stop-list"
    if why:
        return why, [f"in its place {full}"]
    lost = f"{name} would not know its lane, its neighbours, the STOP files or where to report"
    lines = [ln.strip() for ln in block.splitlines()[1:-1] if ln.strip()]
    head = " ".join(lines[:PARENT_LINES])
    meta = doctor().parse_header(archive_file(c, file).read_text(encoding="utf-8").partition("\n")[0])[0] or {}
    letters = meta.get("archetype", "")
    # The letter is the Prompt Engineer's choice, so new work under a ruling's letter is told by its shape
    # too: a second letter (J+D is a next unit) or a checkpoint or gate of its own (R-C190b N-4).
    ruling = letters[:1] in ("E", "J") and "+" not in letters and not re.search(r"(?m)^\s*(?:CHECKPOINT\b|GATE:)", block)
    if not ruling and not re.search(r"\bRoot: \S+\.md", head):
        return f"it has no team block (§4.28): {lost}", [full]
    if name not in c.st["briefed"]:
        return f"{name} has never been sent the team block, so a ruling has nothing to lean on", [full]
    ref = c.st["roster"].get(name, {}).get("ref")
    got = [x for x in c.st["reached"].get(name, []) if x[0] != file and x[3] == ref]      # this process's
    named = any(f in PROMPT_FILE_RE.findall(head) or re.search(rf"(?<![\w-]){re.escape(str(u))}(?![\w-])", head)
                for f, u, *_ in got)
    if stands(" ".join(lines) if named else head):
        return None
    last = got[-1][0] if got else "<file>"
    return (f"it has no team block (§4.28) and does not say that its parent stands (§4.29): {lost}",
            [full, "or, in its first lines, " + ("" if named else f"`Parent: {last}` (its last prompt) and ")
             + "`Everything else in the parent stands.`"])


def recipient(c: Ctx, name: str) -> tuple[str | None, str | None]:
    r = c.st["roster"].get(name)
    if r is None:
        return None, f"{name} is not on the roster"
    if r.get("state") != "confirmed":
        return None, f"{name} is {r.get('state')}, not confirmed"
    until = yes_until(c.st)
    if until is None or epoch(until) < now()[0]:
        gone = expire_if_idle(c, now()[0])
        if gone and not c.dry:                     # as `status` does, so the roster waits for his go (R-C190d S-4)
            try:
                c.write(gone)
            except Busy:
                say("WARN  yes    the lapse is not written yet (busy); the next status call writes it")
        return None, "the owner's yes has expired; ask him again"
    return f"{name} [{r['ref']}]", None


def cmd_message(c: Ctx) -> int:
    a = c.args
    if not c.need_state():
        return EXIT_INPUT
    stops = stop_files(c.home, c.folder)
    if stops or c.st["stopped"] or c.st["paused"]:
        say("REFUSED stop file present" if stops else "REFUSED the team is stopped: handover --resume first")
        return EXIT_REFUSED
    to, why = recipient(c, a.to)
    if to is None and a.to not in c.st["roster"]:
        say(f"REFUSED {why}: send nothing")
        end_with(off_roster_question(a.to))
        return EXIT_REFUSED
    if to is None:
        say(f"REFUSED {why}")
        return EXIT_REFUSED
    u = c.st["units"].get(a.unit)
    if u is None:
        say(f"FAIL  input  unit {a.unit} is not queued")
        return EXIT_INPUT
    if u["status"] == "inflight" and not u.get("report") and not a.again:
        at = local_hhmm(u["sent"][0], u["sent"][1])
        say(f"REFUSED {a.unit} was delivered at {at} and has no report: add --again to send it again")
        return EXIT_REFUSED
    block, why = check_archive(c, a.file)
    if block is None:
        say(f"REFUSED {why}")
        return EXIT_REFUSED
    why, add = prompt_gap(c, a.to, a.file, block) or ("", [])
    if not why:
        gap = interface_gap(c, a.to, a.unit, block)
        if gap:
            why = (f"it does not hold interface {gap} as `interface set` recorded it: units that meet build on the "
                   "same words")
            add = [f"what `team.py interface show --id {gap}` prints, unchanged, under the team block"]
    if not why and look_gap(c, a.unit, block):
        why = (f"it calls a LOOK FIRST picture approved, and no prompt of {a.unit} quotes the owner's recorded yes on "
               f"{a.unit}'s picture, given after its last LOOK FIRST: the yes is his alone (§4.32)")
        add = [f"his answer to `decide ask --class look --unit {a.unit}`, as `decide answer` recorded it: OWNER'S WORDS "
               "(<when>, in the Prompt Engineer chat, asked \"<the question that showed the picture>\"): \"<verbatim>\""]
    if why:
        say(f"REFUSED {a.file}: {why}")
        for i, ln in enumerate(add):
            say(("        " if i else "ADD     ") + ln.replace("<unit>", a.unit))
        say("THEN    archive it again with --replace, and repeat this call")
        return EXIT_REFUSED
    init = c.st["init"]
    if c.dry:
        say("DRY RUN: nothing written")
    else:
        try:                                           # 1.11.1: pending until `sent` records the send
            c.write([("built", "pe", {"unit": a.unit, "to": to, "file": a.file})])
        except Busy as exc:
            say(f"BUSY  {exc}")
            return EXIT_BUSY
    sys.stdout.write(carrier(a.file, init["key"], init["repo_path"], init["pe_name"]) + block + "\n")
    sys.stdout.flush()                                 # the lines below come last in a merged stream
    # 1.11.1 (CP18e H5): stdout is the message alone; the last line names the one call still to make
    done = "DRY RUN" if c.dry else "RECORDED"
    sys.stderr.write(f"TO  {to}\n"
                     f"{done}, NOT SENT  {a.unit}: nothing has reached {a.to} yet. After the SendMessage below, "
                     f'record it: team.py sent --unit {a.unit} --to "{to}" --file {a.file} --result delivered\n'
                     f'NEXT      SendMessage to "{to}", message: the text above, from its line "genprompt prompt '
                     f'{a.file} for {init["key"]} (paste-equivalent)" to its last line, unchanged\n')
    return EXIT_OK


def cmd_pending(c: Ctx) -> int:
    """1.11.1: the texts `message` built that no `sent` has recorded. Exit 3 while one waits, so the hook
    (or a check-in) can hold a turn that would end before its send. Read-only."""
    if not c.need_state():
        return EXIT_INPUT
    rows = pending_sends(c.st)
    t_now, tz = now()
    for x, to, file in rows:
        b = c.st["units"][x]["built"]
        say(f"PENDING   {x} -> {to}  ({file}), built {local_hhmm(b['ts'], b['tz'], today_of(t_now, tz))}: NOT SENT")
    for x, to, file in rows[:1]:
        m = ADDRESS_RE.match(to)
        say(f'NEXT      SendMessage to "{to}" with what `team.py message --unit {x} --to "{m["name"] if m else to}" '
            f"--file {file}` prints, then team.py sent")
    if not rows:
        say("PENDING   none")
    return EXIT_REFUSED if rows else EXIT_OK


def template(head: str) -> str:
    """§4.28's fenced template that starts with `head`, read from the guide: one definition."""
    guide = (Path(__file__).resolve().parents[1] / "guide" / "03-blocks.md").read_text(encoding="utf-8")
    section = re.split(r"\n### ", guide[guide.index("### 4.28") + 4:], maxsplit=1)[0]
    return textwrap.dedent(re.search(rf"(?ms)^ *```text\n( *{head}.*?)\n *```$", section)[1])


# --- interfaces between units that meet (1.9.0) --------------------------------------------------
# Units built at once that each carry their own copy of the names, states and load order they share
# drift apart. The words are kept once, here, so copies cannot differ.

def same(text: str) -> str:
    return " ".join(text.split())


def digest_of(text: str) -> str:
    return hashlib.sha256(same(text).encode("utf-8")).hexdigest()[:12]


def interfaces_in(st: dict, block: str) -> dict[str, str]:
    """{interface id: digest} of the interfaces whose words stand in a prompt as they stand now."""
    flat = same(block)
    return {i: digest_of(k["text"]) for i, k in st["interfaces"].items() if same(k["text"]) in flat}


def interface_gap(c: Ctx, name: str, unit: str, block: str) -> str | None:
    """The interface of this unit that a prompt fails to carry. A short form may lean on the copy
    its worker already holds, so long as those are still the recorded words."""
    inside, full = interfaces_in(c.st, block), BLOCK_HEAD in block
    for i, k in c.st["interfaces"].items():
        held = not full and c.st["holds"].get(name, {}).get(i) == digest_of(k["text"])
        if unit in k["units"] and i not in inside and not held:
            return i
    return None


def interface_behind(st: dict) -> list[tuple[str, str, str]]:
    """(interface, unit, session) of each unit in flight whose worker holds other words, or none."""
    return [(i, x, w) for i, k in st["interfaces"].items() for x in k["units"]
            for u in [st["units"].get(x) or {}] for w in [(u.get("to") or "")[:-9]]
            if u.get("status") == "inflight" and st["holds"].get(w, {}).get(i) != digest_of(k["text"])]


def behind_lines(st: dict) -> list[str]:
    return [f"Interface {i}: {x} ({w}) does not have the recorded words: send it a ruling that holds them"
            for i, x, w in interface_behind(st)]


def cmd_interface(c: Ctx) -> int:
    a, st = c.args, c.st
    if not c.need_state():
        return EXIT_INPUT
    if a.action == "show":
        for i, k in st["interfaces"].items():
            if a.id in ("", i):
                say(k["text"])
        if a.id and a.id not in st["interfaces"]:
            say(f"FAIL  input  no interface {a.id}")
            return EXIT_INPUT
        return EXIT_OK
    if a.action == "end":
        if a.id not in st["interfaces"]:
            say(f"FAIL  input  no interface {a.id or '-'}")
            return EXIT_INPUT
        try:
            lines = c.write([("interface", "pe", {"id": a.id, "units": [], "text": ""})])
        except Busy as exc:
            say(f"BUSY  {exc}")
            return EXIT_BUSY
        say(f"INTERFACE {a.id} ended: no prompt needs its words any more")
        emit(lines, c.dry, c.home, c.folder)
        return EXIT_OK
    units = list(dict.fromkeys(x.strip() for x in (a.units or "").split(",") if x.strip()))
    unknown = [x for x in units if x not in st["units"]]
    if not INTERFACE_RE.match(a.id or "") or len(units) < 2 or unknown:
        say("FAIL  input  interface set needs --id, and --units with two or more queued units"
            + (f" (not queued: {', '.join(unknown)})" if unknown else ""))
        return EXIT_INPUT
    path = Path(a.file.replace("{home}", str(c.home))) if a.file else None
    if path is None or not path.is_file():
        say("FAIL  input  --file must be a text file with the interface's lines")
        return EXIT_INPUT
    items = template("INTERFACE").split("\n- ")
    labels = [x.split(": <", 1)[0] for x in items[1:] if ": <" in x]
    given = re.split(rf"(?m)^\W*({'|'.join(labels)}):", path.read_text(encoding="utf-8"))
    parts = {k: same(v) for k, v in zip(given[1::2], given[2::2])}
    missing = [x for x in labels if not parts.get(x)]
    if missing:
        say(f"FAIL  input  {path.name} lacks: " + "; ".join(f"`{x}: …`" for x in missing)
            + ' (write "none" where there is none)')
        return EXIT_INPUT
    bound = names_contract_file(" ".join(parts.values()).replace("`", " "))
    if bound:
        say(f"FAIL  input  {path.name} names {bound}, the repo's contract file: no unit may write it on an "
            "interface's word; it needs OWNER'S WORDS (§4.28)")
        return EXIT_INPUT
    head = same(items[0]).replace("<id>", a.id).replace("<units>", " and ".join(
        x for x in (", ".join(units[:-1]), units[-1])))
    text = "\n".join([*wrap(head), *(ln for x in labels for ln in wrap(f"- {x}: {parts[x]}")),
                      *wrap("- " + items[-1])])
    if a.id in st["interfaces"] and (st["interfaces"][a.id]["text"], st["interfaces"][a.id]["units"]) == (text, units):
        say(f"INTERFACE {a.id}: no change")
        return EXIT_OK
    try:
        lines = c.write([("interface", "pe", {"id": a.id, "units": units, "text": text})])
    except Busy as exc:
        say(f"BUSY  {exc}")
        return EXIT_BUSY
    st["interfaces"][a.id] = {"units": units, "text": text}
    say(f"INTERFACE {a.id} for {', '.join(units)}: `block` prints it, `message` checks it")
    for ln in behind_lines(st):
        say(ln)
    emit(lines, c.dry, c.home, c.folder)
    return EXIT_OK


def team_block(c: Ctx, unit: str, name: str) -> str:
    """§4.28's template with every slot the team state can fill filled in, then the interfaces this
    unit is in. OWNER'S WORDS is left out: only the owner's own words go there."""
    body = template(BLOCK_HEAD)
    st, init = c.st, c.st["init"]
    sessions = [r for r in st["roster"].values() if r.get("state") != "removed"]
    rows = []
    for r in sessions:
        me, inflight = r["name"] == name, worker_units(st, r["name"])[0]
        lane = ", ".join(r.get("lane") or []) or ("read-only" if r.get("role") == "planner" else "not set")
        rows.append(f"| {r['name']}{'  ◀ you' if me else ''} | {lane} | "
                    f"{unit if me else inflight['unit'] if inflight else '-'} |")
    sha = git(c.repo, "rev-parse", "--short", "HEAD") or "-"
    fill = {'"<team> : <role>"': f'"{name}"', "<n>": str(len(sessions)), "<base>": sha,
            "<sha> on <branch>": f"{sha} on {git(c.repo, 'branch', '--show-current') or '-'}",
            "<sha subject>, … (or none)": "none",
            "<team STOP path>": (c.folder / "STOP").as_posix(),
            "<all-teams STOP path>": (teams_root(c.home) / "STOP").as_posix(),
            '"<team> : Prompt Engineer"': f'"{init["pe_name"]}"'}
    out: list[str] = []
    for item in re.split(r"\n(?=\S)", body.split("\nOWNER'S WORDS", 1)[0]):   # a line with its continuations
        text = " ".join(item.split())
        if text.startswith("| <team>"):
            out += [w for row in rows for w in wrap(row)]
            rows = []
            continue
        if "resource lock for a heavy gate" in text:
            text = text.split(": ", 1)[1]
            for res, d in sorted(st["resources"].items()):
                one = text.replace("<heavy gate>", d["gate"] if d["gate"] != "-" else f"using {res}")
                one = one.replace("<resource dir>", (resources_root(c.home) / res).as_posix())
                more = f", up to `slot-{d['slots']}`" if d["slots"] > 1 else ""
                one = one.replace('slot-<n>"`', f'slot-1"`{more}')
                out += wrap("- B" + one[1:].replace("<tries>", str(d["stale_min"])))
            continue
        for slot, value in fill.items():
            text = text.replace(slot, value)
        out += wrap(text)
    return "\n".join(out + [k["text"] for k in st["interfaces"].values() if unit in k["units"]])


def wrap(text: str) -> list[str]:
    """Prompt lines of at most 100 characters (§4.21); a `path with spaces` is never split."""
    kept = re.sub(r"`[^`]*`", lambda m: m[0].replace(" ", "\0"), text)
    return [ln.replace("\0", " ") for ln in textwrap.wrap(
        kept, 100, subsequent_indent="  ", break_long_words=False, break_on_hyphens=False)]


def cmd_block(c: Ctx) -> int:
    a = c.args
    if not c.need_state():
        return EXIT_INPUT
    r = c.st["roster"].get(a.to)
    if r is None or r.get("state") == "removed":
        say(f"FAIL  input  {a.to} is not on the roster")
        return EXIT_INPUT
    if a.unit not in c.st["units"]:
        say(f"FAIL  input  unit {a.unit} is not queued")
        return EXIT_INPUT
    say(team_block(c, a.unit, a.to))
    return EXIT_OK


def mark_archive(c: Ctx, file: str) -> None:
    """§10.9 item 4: line 1 of the archived file says whom it went to. The tool has archive.py write
    it, because a step the model must remember on every send is the one it forgets. The names
    come from the log, read again after the write, so two sends at once, or an `archive.py
    --replace` between two sends, leave every name."""
    names: list[str] | None = None
    for _ in range(3):
        sends = [e for e in read_events(c.folder)[0] if e["ev"] == "sent" and e.get("file") == file]
        went = list(dict.fromkeys(m["name"] for e in sends if e.get("result") == "delivered"
                                  for m in [ADDRESS_RE.match(e.get("to", ""))] if m))
        if went == names:
            return
        names = went
        if not archive().mark_sent(c.home, (c.st["init"] or {}).get("key", ""), file,
                                   names or [doctor().SENT_COPY], team=True):
            say(f"WARN  sent   line 1 of {file} could not be marked; the event log has the send")
            return


def cmd_sent(c: Ctx) -> int:
    a = c.args
    if not c.need_state():
        return EXIT_INPUT
    m = ADDRESS_RE.match(a.to)
    if not m:
        say("FAIL  input  --to must be exactly 'name [ref]'")
        return EXIT_INPUT
    if a.unit not in c.st["units"]:
        say(f"FAIL  input  unit {a.unit} is not queued")
        return EXIT_INPUT
    init = c.st["init"]
    sha, gap, held, named, briefed = "-", None, {}, None, False
    path = archive_file(c, a.file)
    if path.is_file():
        block = fenced_block(path.read_text(encoding="utf-8"))
        if block:
            text = carrier(a.file, init["key"], init["repo_path"], init["pe_name"]) + block
            sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
            gap = prompt_gap(c, m["name"], a.file, block) if a.result in ("delivered", "copy") else None
            briefed = has_block(block, m["name"])[0]
            held = interfaces_in(c.st, block)
            named = re.search(r"(?m)^Base: ([0-9a-f]{7,40}) on ", block)     # what the worker was told
    base = named[1] if named else git(c.repo, "rev-parse", "--short", "HEAD") or "-"
    new = [("sent", "pe", {"unit": a.unit, "to": a.to, "file": a.file, "key": init["key"], "carrier_sha256": sha,
                           "result": a.result, "msg_id": a.msg_id or "-", "base": base,
                           **({"block": True} if briefed else {}), **({"interfaces": held} if held else {})})]
    if a.result == "refused" and a.error.strip().startswith("No agent named"):
        new.append(("unreachable", "pe", {"name": m["name"], "ref": m["ref"], "how": "send-refused",
                                          "error": first_error_line(a.error)}))
    s = c.st["setup"]
    if s and not s.get("done") and a.result in ("delivered", "copy") \
            and c.st["units"][a.unit].get("skill") not in SETUP_SKILLS:     # R-team2 H1: the first real unit is out
        new.append(("setup", "pe", {"goal": s.get("goal", "-"), "done": True}))

    def yes_ended(st: dict) -> str | None:
        # BU-33 S-1, decided under the lock: a yes_expired or stop written after this call's read
        # must not slip past. refused, held and copy are still recorded.
        if a.result not in YES_SEND_RESULTS:
            return None
        until = yes_until(st)
        return "the yes has ended; ask the owner again" if until is None or epoch(until) < now()[0] else None

    try:
        lines = c.write(new, yes_ended)
    except Busy as exc:
        say(f"BUSY  {exc}")
        return EXIT_BUSY
    if not c.dry and a.result in ("delivered", "copy"):
        mark_archive(c, a.file)
    say(f"SENT      {a.unit} -> {a.to}  ({a.file})  {a.result}")
    if gap:                                              # sent past `message`, which refuses it
        say(f"WARN  form   {a.file} went out, but {gap[0]}. Its next prompt must carry the block: build it with "
            "team.py message")
    if any(k == "unreachable" for k, _b, _f in new):
        say(f"ROSTER    {m['name']}: unreachable (the send was refused)")
    emit(lines, c.dry, c.home, c.folder)
    if a.result == "delivered":
        say(f"ON REPORT {report_line(c.team, c.repo, a.unit, m['name'])}  (it may come while you work on another unit)")
    say_setup(c)
    return EXIT_OK


def cmd_report(c: Ctx) -> int:
    a = c.args
    if not c.need_state():
        return EXIT_INPUT
    r = c.st["roster"].get(a.sender)
    if r is None or r.get("state") != "confirmed":
        say(f"REFUSED {a.sender} is not a confirmed roster session; its report is data for the owner")
        return EXIT_REFUSED
    u = c.st["units"].get(a.unit)
    if u is None or not u.get("sent"):
        say(f"REFUSED no send of {a.unit} is recorded; a report is taken only for a unit that was sent")
        return EXIT_REFUSED
    commits = [x for x in re.split(r"[,\s]+", a.commits or "") if x and x.lower() not in ("none", "-")]
    bad = option_rev(a.head, *commits)
    if bad:
        say(f"FAIL  input  {bad!r} is not a commit: a rev never starts with '-'")
        return EXIT_INPUT
    new = [("report", "pe", {"unit": a.unit, "from": a.sender, "status": a.status, "branch": a.branch,
                             "head": a.head, "commits": commits, "header": a.header})]
    try:
        lines = c.write(new)
    except Busy as exc:
        say(f"BUSY  {exc}")
        return EXIT_BUSY
    say(f"REPORT    {a.unit} from {a.sender}: {a.status}, {a.branch} @ {a.head}, {len(commits)} commits listed")
    emit(lines, c.dry, c.home, c.folder)
    # 1.9.0: the report is checked in this same call, because a check that is a step of its own
    # gets skipped.
    ts, tz = now()
    _fold_work(c.st, {"ev": "report", "ts": iso(ts), "tz": tz, **new[0][2]})
    rc = verify_unit(c, a.unit)
    for x in [x for x in c.st["order"] if x != a.unit and c.st["units"][x].get("unchecked") in ("commits", "contract")
              and c.st["units"][x]["status"] == "reported"]:
        r = check_unit(c, x)                             # this report may name the commits it waited for
        if r and r["result"] == "ok" and rc not in (EXIT_INPUT, EXIT_BUSY):
            try:
                c.write([("verified", "tool", r["fields"])])
                say(f"SETTLED   {x}: the commits it waited for are in {a.unit}'s report")
            except Busy:
                break                                    # the status still names it
    if rc in (EXIT_INPUT, EXIT_BUSY):                    # nothing more was written, but the report was
        say(f"NEXT      the report is recorded; run verify --unit {a.unit}")
        return EXIT_ERRORS
    return rc


def in_lane(path: str, lane: list[str]) -> bool:
    import fnmatch
    for g in lane:
        g = g[2:] if g.startswith("./") else g
        g = g + "**" if g.endswith("/") else g
        if fnmatch.fnmatchcase(path, g) or (not any(ch in g for ch in "*?[") and path.startswith(g.rstrip("/") + "/")):
            return True
    return False


def cmd_verify(c: Ctx) -> int:
    """The check `report` runs, again: after a lane was corrected, or with another --base."""
    a = c.args
    if not c.need_state():
        return EXIT_INPUT
    if not (c.st["units"].get(a.unit) or {}).get("report"):
        say(f"FAIL  input  {a.unit} has no report to verify")
        return EXIT_INPUT
    return verify_unit(c, a.unit, a.base)


# What each open check waits for (M-2 of R-C190): `unchecked` is neither ok nor flagged. The unit
# stays `reported`, so nothing that depends on it is released on a check that compared nothing.
UNCHECKED = {
    "head": ("its reported head is no commit here", "record the report again with the --head the worker gave"),
    "commits": ("it lists no commit, and commits in its range are in no report",
                "record it again with --commits if they are its own; else it settles with the report that names them; "
                "if they are the owner's, decide ask --class owner --commit <sha>, his answer, then verify --unit {u}; "
                "if they are no one's here, verify --unit {u} --base {h}"),
    "lane": ("its session has no lane, so its files were not compared",
             "roster lane --name \"{w}\" --lane <paths>, then verify --unit {u}"),
    # No lane owns the contract file, so a change to it that no report names is no worker's honest lane
    # work: it is unruled, or another unit's that has the owner's words (R-C190b M-1), or the owner's own.
    "contract": ("the repo's contract file changed in a commit no report names",
                 "record it again with --commits if it is {w}'s; else, if it is the owner's: decide ask --class owner "
                 "--commit {c}, his answer, then verify --unit {u}")}


def named_commits(st: dict, skip: str = "") -> list[str]:
    """Every commit a report names (but unit `skip`'s), as typed: 7 or more hex characters, never "3" from
    "3 commits"; and every commit the owner said is his own (R-C190c S-2)."""
    return [s.lower() for k, x in st["units"].items() if k != skip
            for s in (x.get("report") or {}).get("commits", []) if re.fullmatch(r"(?i)[0-9a-f]{7,40}", s)] \
        + [q["commit"] for q in st["questions"].values() if q.get("commit") and owners_word(q) is not None]


def is_named(sha: str, named: list[str]) -> bool:
    """A full or short sha against names typed short (reports) or stored full (the owner's --commit)."""
    return any(sha.startswith(n) or n.startswith(sha) for n in named)


def check_unit(c: Ctx, unit: str, base: str = "") -> dict | None:
    """The check itself: {result, lines to print, the `verified` event's fields, next step}, or None
    after printing why git cannot be asked. Every commit this unit reported since its base counts,
    so a later report cannot drop a flagged one. A commit that left the branch does not, but a path an
    earlier check flagged is looked at again, against the unit's own base, until the lane holds it, the
    owner's words name it or it is as it was (R-C190b M-1). A --base that leaves out a reported commit
    is an input error, written nowhere (R-C190c S-2)."""
    u = c.st["units"][unit]
    rep = u["report"]
    own = u.get("base") if u.get("base") not in (None, "-") else c.st["init"].get("base")
    moved = bool(base) and base != own
    base = base or own
    head, last = rep.get("head"), rep.get("commits", [])
    earlier = [x for x in u.get("claimed", []) if x not in last]
    bad = option_rev(base, head, *last)
    if bad:
        say(f"FAIL  input  {bad!r} is not a commit: a rev never starts with '-'")
        return None
    if git(c.repo, "rev-parse", "--is-inside-work-tree") != "true":
        say("FAIL  git    not a git work tree, or git is not available")
        return None
    worker = rep.get("from")
    who = c.st["roster"].get(worker, {})
    lane, planner = who.get("lane") or [], who.get("role") == "planner"
    fails, files, older, full, left_out = [], set(), None, [], []
    lines = [f"VERIFY    {unit}  base {base} .. head {head}  ({len(last)} reported commits"
             + (f", {len(earlier)} from earlier reports)" if earlier else ")")]

    def before(a: str, b: str) -> bool:
        return git(c.repo, "merge-base", "--is-ancestor", "--end-of-options", a, b) is not None

    known = git(c.repo, "cat-file", "-e", "--end-of-options", f"{head}^{{commit}}") is not None
    for sha in (last + earlier) if known else []:
        new = sha in last
        if git(c.repo, "cat-file", "-e", "--end-of-options", f"{sha}^{{commit}}") is None:
            fails += [f"FAIL  commit {sha} does not exist"] if new else []
            continue
        if not before(sha, head) or not before(base, sha) \
                or git(c.repo, "rev-parse", sha) == git(c.repo, "rev-parse", base):       # base..head excludes base
            if new and moved and before(sha, head):
                left_out.append(sha)
            elif new:
                fails.append(f"FAIL  commit {sha} is not between base and head")
                if before(sha, head) and (older is None or before(sha, older)):
                    older = sha
            continue
        full.append(git(c.repo, "rev-parse", sha) or sha)
        shown_files = git(c.repo, "show", "--name-only", "--format=", "--end-of-options", sha) or ""
        files |= {f.strip() for f in shown_files.splitlines() if f.strip()}
    if left_out:
        say(f"FAIL  input  --base {base} leaves the reported commit {', '.join(left_out)} out of base..head; nothing "
            f"written: give a base older than it, or none for {unit}'s own ({own})")
        return None
    # A file that is as it was at the base again needs no ruling: the fix took the change back.
    def changed(f: str, since: str) -> bool:
        return git(c.repo, "diff", "--quiet", "--end-of-options", since, head, "--", f) is None

    kept = [f for f in sorted(files) if changed(f, base)]
    kept += [f for f in u.get("flagged_paths", []) if known and f not in kept and changed(f, own)]
    sent = [(f, b) for f, _x, b, _seq in reached_blocks(c, unit=unit)]     # to every session, every ref (S-1)
    prompts = [b for _f, b in sent]

    fold_case = (git(c.repo, "config", "--get", "core.ignorecase") or "").lower() == "true"

    def about(f: str):                          # his yes on this path in this unit (R-C190c M-2)
        return lambda q: q.get("unit") == unit and (q.get("file") == f or (
            fold_case and str(q.get("file", "")).casefold() == f.casefold()))

    def ruled(f: str) -> bool:                  # the owner's recorded yes on this file, quoted (R-C190b S-4)
        return owners_yes(c, prompts, about(f))

    unruled = [f for f in kept if CONTRACT_FILE_RE.search(f) and not ruled(f)]
    outside = [f for f in kept if not CONTRACT_FILE_RE.search(f) and (lane or planner) and not in_lane(f, lane)]
    listed = (git(c.repo, "rev-list", "--end-of-options", f"{base}..{head}") or "").split() if known else []
    named, theirs = named_commits(c.st), named_commits(c.st, skip=unit)
    unattributed = [s[:7] for s in listed if s not in full and not is_named(s, named)]
    # The contract file, from the whole range: a change to it that this unit's report leaves out is still
    # this unit's to answer for, unless another unit's report names every commit that made it.
    in_range = (git(c.repo, "diff", "--name-only", "--no-renames", "--end-of-options", base, head) or "").splitlines() \
        if known else []
    made = {f: [s for s in (git(c.repo, "rev-list", "--end-of-options", f"{base}..{head}", "--", f) or "").split()
                if not is_named(s, theirs)] for f in in_range if CONTRACT_FILE_RE.search(f) and f not in kept}
    stray = [f for f, shas in made.items() if shas and not ruled(f)]
    shas = sorted({s[:7] for f in stray for s in made[f]})
    skipped = []                                                       # R-C190b N-3: commits a moved base skips
    if base != own and git(c.repo, "merge-base", "--is-ancestor", "--end-of-options", own, base) is not None:
        skipped = [s[:7] for s in (git(c.repo, "rev-list", "--end-of-options", f"{own}..{base}") or "").split()
                   if not is_named(s, named)]
    lines.append(f"FILES     {len(files)} changed by the reported commits")
    lines += [f"FLAGGED   {f}  (" + (f"outside {worker}'s lane: {', '.join(lane)})" if lane
                                     else f"{worker} is a planner with no lane: it writes no repo file)") for f in outside]
    for f in unruled:
        lines.append(f"FLAGGED   {f}  (the repo's contract file, and no prompt of {unit} quotes the owner's recorded yes on "
                     f"it: ask the owner with decide ask --class owner --unit {unit} --file {f})")
        lines += words_notes(c, sent, about(f), f"a yes on {f} in {unit}")
    if unattributed:
        more = f" and {len(unattributed) - 5} more" if len(unattributed) > 5 else ""
        lines.append(f"WARN      unattributed: {', '.join(unattributed[:5])}{more} (in range, in no report; another "
                     "worker's?)")
    lines += fails
    why = None
    if outside or unruled or fails:
        result = "flagged"
        step = (f"{unit} is not settled. Send {worker} a fix, against base {base}"
                + (f"; or, if the lane above is wrong, roster lane --name \"{worker}\" --lane <paths>, then verify "
                   f"--unit {unit}" if outside and lane else "")
                + ("; or, once he has said yes (decide answer), a ruling that quotes it as OWNER'S WORDS, then verify "
                   f"--unit {unit}" if unruled else ""))
        if older:
            parent = git(c.repo, "rev-parse", "--short", f"{older}~1")
            step += f"; or, if {older} is this unit's work, verify --unit {unit} --base {parent}" if parent else ""
    else:
        why = ("head" if not known else "lane" if files and not lane else "contract" if stray
               else "commits" if not full and unattributed else None)
        result = "unchecked" if why else "ok"
        if why:
            lines.append(f"UNCHECKED {unit}: {UNCHECKED[why][0]}")
            step = UNCHECKED[why][1].format(w=worker, u=unit, h=head, c=", ".join(shas) or "<sha>")
        else:
            lines.append("VERIFIED  ok" + (f" on a base the Prompt Engineer set: {len(skipped)} commits in range not "
                                           "compared; " if skipped else ": ")
                         + (f"{len(full)} commits, {len(files)} files, all in lane" if files
                            else "no file changed") + "; the gate figures are still the worker's word")
            step = (f"{unit} stays open ({rep.get('status')}): send what is left, or what unblocks it"
                    if rep.get("status") != "done" else
                    f"queue next --worker \"{worker}\": its next prompt goes out in this turn")
    fields = {"unit": unit, "base": base, "head": head, "commits_checked": last, "files": len(files),
              "outside_lane": outside + unruled, "unattributed": unattributed,
              # an open check is `flagged` to a reader that does not know `unchecked` (R-C190b N-1)
              "result": "flagged" if why else result, **({"unchecked": why} if why else {}),
              **({"contract_commits": shas} if why == "contract" else {}),
              **({"by_base": True, "skipped": skipped} if skipped and result == "ok" else {})}
    return {"result": result, "lines": lines, "step": step, "fields": fields}


def answers_in(block: str) -> list[str]:
    """The owner's answer in each OWNER'S WORDS part of a prompt: the quoted text after `):`, up to the line
    that ends in the closing quote (R-C190c S-4), whatever follows it. Unquoted, the rest of that line."""
    out = []
    for m in re.finditer(r"(?m)^OWNER'S WORDS \(", block):
        rest = block[m.end():]
        head = re.match(r'(?s)[^\n]*?\basked "(?:.*?)"\):', rest) or re.match(r"[^)\n]*\):", rest)
        if not head:
            continue
        body = rest[head.end():].lstrip()
        q = re.match(r'(?s)["“](.*?)["”][ \t]*(?:\n|$)', body)
        out.append(same(q[1] if q else body.split("\n", 1)[0]))
    return out


# A no in his own words, or in the option he chose. Words, not meaning: a no worded otherwise passes this,
# which is why the answer must also be one `decide answer` recorded.
NO_RE = re.compile(r"(?i)^\W*(?:no|nope|not|don'?t|do not|never|leave|stop|deny|reject|decline)\b")


YES_RE = re.compile(r"(?i)^\W*(?:(?:yes|yep|yeah|go ahead|go|ok|okay|sure|approved?|do it|fine|agreed|lgtm|build it)\b"
                    r"|y\W*$)")
# A no or a condition anywhere in it makes a yes-word no yes (R-C190e S-1): "ok but not CLAUDE.md".
BUT_RE = re.compile(r"(?i)\b(?:no|not|don'?t|never|wait|later|but|if|unless|leave|stop|hold|back)\b")


def yes_only(q: dict) -> bool:
    """A question the tool wrote as yes|no (--file, --commit, class look): its yes must say yes (R-C190d S-2)."""
    return bool(q.get("file") or q.get("commit") or q.get("class") == "look")


def is_yes(words: str) -> bool:
    return bool(YES_RE.search(words)) and not NO_RE.search(words) and not BUT_RE.search(words)


def owners_word(q: dict) -> str | None:
    """The owner's yes on a question, as `decide answer` recorded it from a turn he typed, or None: his
    answer was a no (in his words or the option he chose), the timer decided it, or nobody has. On a
    question the tool wrote (--file, --commit), only choice 0 is the yes."""
    d = q.get("decided") or {}
    opts, i = q.get("options") or [], d.get("choice")
    pick = opts[i] if isinstance(i, int) and 0 <= i < len(opts) else ""
    words = quoted(str(d.get("words", "")))
    if d.get("by") != "owner" or not d.get("turn") or NO_RE.search(pick) or NO_RE.search(words):
        return None
    if yes_only(q) and (i != 0 or not is_yes(words)):
        return None
    return words


def owners_yes(c: Ctx, prompts: list[str], about, since: int = 0) -> bool:
    """R-C190b S-4, R-C190c M-2: one of these prompts quotes, verbatim, the owner's yes (owners_word) on a
    question `about` accepts, recorded after seq `since`. The Prompt Engineer's text alone, his no, or his
    yes on another unit, path or picture never passes."""
    said = {a for b in prompts for a in answers_in(b)}
    return any(about(q) and (q.get("decided") or {}).get("seq", 0) > since and owners_word(q) in said
               for q in c.st["questions"].values() if owners_word(q) is not None)


def words_notes(c: Ctx, sent: list[tuple[str, str]], about, what: str) -> list[str]:
    """What each OWNER'S WORDS part of these prompts quotes, when it is not the yes asked for (S-4)."""
    out = []
    for f, b in sent:
        for x in answers_in(b):
            qs = [q for q in c.st["questions"].values() if (q.get("decided") or {}).get("by") == "owner"
                  and quoted(str(q["decided"].get("words", ""))) == x]
            if not qs:
                out.append(f"WHY       OWNER'S WORDS in {f} quote \"{x}\", which no recorded answer matches")
            elif not any(about(q) and owners_word(q) is not None for q in qs):
                out.append(f"WHY       OWNER'S WORDS in {f} quote \"{x}\", the owner's answer to {qs[-1]['qid']}, "
                           f"which is not {what}")
    return list(dict.fromkeys(out))


def reached_blocks(c: Ctx, name: str = "", unit: str = "") -> list[tuple[str, str, str, int]]:
    """(file, unit, fenced prompt, seq of its send) of each prompt sent to this session (or any), under any
    of its refs, of one unit (or any), in the order sent."""
    out = []
    for f, x, seq, _ref in sorted((s for n, xs in c.st["reached"].items() if name in ("", n) for s in xs),
                                  key=lambda s: s[2]):
        p = archive_file(c, f)
        if unit in ("", x) and p.is_file():
            out.append((f, x, fenced_block(p.read_text(encoding="utf-8")) or "", seq))
    return out


PICTURE = r"(?:LOOK FIRST|picture|mock-?up)"
# A LOOK FIRST block's head (§4.32), alone or after a part label: the redesign prompts since 1.9.0 write
# `PART B, LOOK FIRST:` (1.11.1, the redesign audit).
LOOK_HEAD = r"(?m)^[ \t]*(?:[A-Z][A-Z0-9 /-]{0,30},[ \t]*)?LOOK FIRST\b(?:[ \t]*\([^)\n]*\))?:"


def look_gap(c: Ctx, unit: str, block: str) -> bool:
    """The prompt calls a LOOK FIRST picture approved (§4.32) while a LOOK FIRST has gone out to any session,
    under any ref, and no prompt of this unit quotes the owner's yes on this unit's picture (class `look`,
    --unit), given after this unit's last LOOK FIRST (R-C190c M-2): one yes covers one picture of one unit."""
    said = " ".join(re.sub(LOOK_HEAD + r".*\n(?:[- ].*\n)*", "", block).split())     # its own lines
    if not re.search(rf"(?i)\bapprov\w*\b[^.]{{0,60}}\b{PICTURE}\b|\b{PICTURE}\b[^.]{{0,60}}\bapproved\b", said):
        return False
    had = reached_blocks(c)
    looks = [(x, seq) for _f, x, b, seq in had if re.search(LOOK_HEAD, b)]
    if not looks:
        return False
    since = max((seq for x, seq in looks if x == unit), default=0)
    prompts = [b for _f, x, b, seq in had if x == unit and seq > since] + [block]
    return not owners_yes(c, prompts, lambda q: q.get("class") == "look" and q.get("unit") == unit, since)


def verify_unit(c: Ctx, unit: str, base: str = "") -> int:
    r = check_unit(c, unit, base)
    if r is None:
        return EXIT_INPUT
    for ln in r["lines"]:
        say(ln)
    try:
        emit(c.write([("verified", "tool", r["fields"])]), c.dry, c.home, c.folder)
    except Busy as exc:
        say(f"BUSY  {exc}")
        return EXIT_BUSY
    step = r["step"]
    if r["result"] == "ok" and not c.dry:
        st = fold(read_events(c.folder)[0])
        u = st["units"].get(unit) or {}
        if (u.get("report") or {}).get("status") == "done":
            lines, step = next_after(c, st, u.get("worker") or "")
            for ln in lines:
                say(ln)
    say(f"NEXT      {step}")
    return EXIT_OK if r["result"] == "ok" else EXIT_ERRORS


def unreviewed(st: dict) -> int:
    """How many commits the reports name, 0 once a :review (its unit's skill, or its archive file's word) is
    reported done: what utilities/prompt-engineer.md §7 asks for before the closeout."""
    units = st["units"].values()
    if any((u.get("report") or {}).get("status") == "done" and
           (u.get("skill") == "review" or REVIEW_FILE_RE.match(str(u.get("file") or ""))) for u in units):
        return 0
    return len({x for u in units for x in u.get("claimed", []) + (u.get("report") or {}).get("commits", [])})


def review_line(c: Ctx, st: dict) -> str:
    """The :review as a unit of its own, for the confirmed session that wrote the least of the change."""
    names = [n for n, r in st["roster"].items() if r.get("state") == "confirmed"]
    wrote = {n: sum(len(u.get("claimed", [])) for u in st["units"].values() if u.get("worker") == n) for n in names}
    uid, i = "REVIEW", 2
    while uid in st["units"]:
        uid, i = f"REVIEW-{i}", i + 1
    who = min(names, key=lambda n: wrote[n]) if names else "<a confirmed session>"
    return (tcmd(c.team, c.repo, "queue add", f"--unit {uid}", f'--worker "{who}"', "--size Focused", "--skill review",
                 f'--title "review the whole change, {st["init"].get("base")}..HEAD"'))


def finish_step(c: Ctx, st: dict) -> str | None:
    """1.14.0 (CP24 R2 P.jsonl:1131-1199): the last unit was verified, the line said only that its worker idles,
    and the Prompt Engineer closed the team with no :review. None while a unit is open or none was committed."""
    if any(u["status"] != "verified" for u in st["units"].values()) or st["stopped"]:
        return None
    if unreviewed(st):
        return (f"every queued unit is verified: finish as utilities/prompt-engineer.md §7 says. One session runs the "
                f"full gates at HEAD; then the :review of {st['init'].get('base')}..HEAD: {review_line(c, st)}")
    if not any((u.get("report") or {}).get("commits") for u in st["units"].values()):
        return None
    return ("the work and its :review are in. Queue a fix for what the review found; with none, print the two tables "
            "(team.py status), tell him what is left for him, and end the turn: the owner closes the team, or gives "
            f"its next unit, and the check-in runs until then. On his word: {tcmd(c.team, c.repo, 'stop')} --reason closeout")


def next_after(c: Ctx, st: dict, w: str) -> tuple[list[str], str]:
    """1.12.0 (CP20 P.jsonl:637): after a verified done report, the one step that follows, as a whole call:
    setup's while the team is in setup, else that worker's next unit, built and sent in this turn."""
    if setup_on(st, c.repo):
        lines = setup_lines(st, c.team, c.repo, ask=True)
        return lines[:-1], lines[-1][len("NEXT      "):]
    u, where, _skipped = pick_next(st, w)
    pend = {x: (to, f) for x, to, f in pending_sends(st)}
    if u is not None and u["unit"] in pend:              # R-team2 L7: built and not sent: send that one
        return [], built_line(c.team, c.repo, u["unit"], *pend[u["unit"]])
    if u is not None:
        # CP24 R2 P.jsonl:1001: a unit from the queue of a worker that is confirmed, and idle (pick_next takes none
        # whose lane is at work), is that worker's: its lane holds the files, and `verify` flags them in another's
        o = u.get("worker") or w
        mine = o == w or (st["roster"].get(o) or {}).get("state") != "confirmed"
        return [], send_line(c.team, c.repo, u, w if mine else o)
    s = st["setup"] or {}
    if st["setup"] is not None and not (given(s.get("goal")) or given(s.get("plan"))) and where == "nothing":
        return [], f"ask the owner for the goal, once, as your reply's last line, nothing after it: {GOAL_ASK}"
    return [], (finish_step(c, st) if where == "nothing" else None) or \
        f'"{w}" has nothing it can start ({where}): it idles, with its reason in the status table'


SOURCE_RE = re.compile(r"^(plan|report:.+|repo:.+)$")
REVIEW_FILE_RE = re.compile(r"\d{4}-\d{2}-\d{2}-(?:[a-z]+\+)*review[-+]")      # an archive name with the word review
CLASSES = (TIMED, "none", *NEVER_AUTO)


def numbered(options: list[str], recommended: int = -1) -> str:
    """The options as the owner sees them; `--recommended` and `--choice` take these numbers (stored from 0)."""
    return " ".join(f"{i}. {o}" + (" (recommended)" if i - 1 == recommended and "(recommended)" not in o.lower() else "")
                    for i, o in enumerate(options, 1))


def options_of(text: str) -> list[str]:
    """`a|b`, without the numbers the Prompt Engineer typed into them: numbered() prints them (CP24 R1 P.jsonl:614).
    Numbers that do not count the options from 1 are part of the options."""
    got = [o.strip() for o in text.split("|") if o.strip()]
    if all(re.match(rf"{i}[.)]\s+\S", o) for i, o in enumerate(got, 1)):
        got = [re.sub(r"^\d+[.)]\s+", "", o) for o in got]
    return got


def ask_parts(c: Ctx) -> tuple[str, list[str], dict] | str:
    """(question, options, the fields that tie it) for `decide ask`, or why the input is wrong. With --file
    or --commit the tool writes the question, options yes|no, so choice 0 is always the yes (R-C190c M-2, S-2)."""
    a, u = c.args, c.st["units"].get(c.args.unit) if c.args.unit else None
    if a.unit and u is None:
        return f"unit {a.unit} is not queued"
    if (a.cls == "look" or a.file) and not a.unit:
        return "a question of class look, or on the contract file, names its unit: add --unit <id>"
    if a.cls == "look":
        if a.question or a.options or a.file or a.commit:
            return "a look question is the tool's: --class look --unit <id>, and no --question or --options"
        return f"Is the picture of {a.unit} right?", ["yes", "no"], {"unit": a.unit}
    if not (a.file or a.commit):
        return a.question, options_of(a.options or ""), ({"unit": a.unit} if a.unit else {})
    if a.question or a.options or a.cls != "owner" or (a.file and a.commit):
        return "--file or --commit (one of them) goes with --class owner and no --question or --options: the tool writes them"
    if a.file:
        path = a.file.strip().replace("\\", "/")
        path = path[2:] if path.startswith("./") else path
        if not CONTRACT_FILE_RE.search(path):
            return f"{path} is not one of the repo's contract files; a lane holds any other path"
        tracked = (git(c.repo, "ls-files", "-z") or "").split("\0")
        path = next((x for x in tracked if x == path), None) \
            or next((x for x in tracked if x.casefold() == path.casefold()), path)
        return f'May "{u.get("worker")}" change {path} in {a.unit}?', ["yes", "no"], {"unit": a.unit, "file": path}
    sha = None if option_rev(a.commit) else git(c.repo, "rev-parse", "--verify", "-q", "--end-of-options",
                                                  f"{a.commit}^{{commit}}")
    if not sha:
        return f"{a.commit!r} is not a commit here"
    subject = git(c.repo, "log", "-1", "--format=%s", "--end-of-options", sha) or ""
    files = (git(c.repo, "show", "--name-only", "--format=", "--end-of-options", sha) or "").split()
    ct = git(c.repo, "show", "-s", "--format=%ct", "--end-of-options", sha) or ""
    t_now, tz = now()
    when = local_hhmm(iso(float(ct)), tz, today_of(t_now, tz)) if ct.isdigit() else "?"
    shown_files = ", ".join(files[:3]) + (f" and {len(files) - 3} more" if len(files) > 3 else "")
    return (f'Is commit {sha[:7]} "{subject}" ({shown_files or "no file"}; {when}) yours, made outside every unit?',
            ["yes", "no"],
            {**({"unit": a.unit} if a.unit else {}), "commit": sha.lower()})


def source_refusal(c: Ctx, src: str) -> str | None:
    """R-C190c S-3: a `technical` question from the contract file or from a session off the roster is the owner's."""
    kind, _, what = src.partition(":")
    what = what.strip()
    if kind == "repo" and CONTRACT_FILE_RE.search(what.replace("\\", "/")):
        return f"comes from the repo's contract file ({what})"
    if kind == "report" and (c.st["roster"].get(what) or {}).get("state") != "confirmed":
        return f'comes from a report of "{what}", which is no confirmed roster session'
    return None


def cmd_decide(c: Ctx) -> int:
    a = c.args
    if not c.need_state():
        return EXIT_INPUT
    qs = c.st["questions"]
    t_now, tz = now()
    # 1.14.0 (CP24 R3 P.jsonl:197 to :311): the numbers were counted from 0 and said nowhere, so `--recommended
    # 1` named the second option, `--choice 3` of three was refused, and the open question then held the owner's go.
    # They are the options' numbers as he sees them; the log keeps the index from 0.
    recommended, choice = a.recommended - 1, a.choice - 1
    if a.action == "timer":                      # read-only: the one-shot for a technical question
        if a.qid in qs:
            say(f"FAIL  input  {a.qid} was already asked")
            return EXIT_INPUT
        sign = -1 if tz.startswith("-") else 1
        off = sign * (int(tz[1:3]) * 3600 + int(tz[4:6]) * 60)
        at = (int(t_now + off + 300) // 60 + (1 if (t_now + off + 300) % 60 else 0)) * 60
        while time.gmtime(at).tm_min in (0, 30):     # :00 and :30 can fire early (PE-S2)
            at += 60
        g = time.gmtime(at)
        init = c.st["init"]
        say(f"TIMER     CronCreate cron \"{g.tm_min} {g.tm_hour} {g.tm_mday} {g.tm_mon} *\" recurring false, "
            f"prompt: {timer_prompt(init['team'], init['repo_path'], a.qid)}")
        say(f"THEN      decide ask --qid {a.qid} … --class technical --timer <its job id> --due {iso(at - off)}")
        return EXIT_OK
    if a.action == "ask":
        parts = ask_parts(c)
        if isinstance(parts, str):
            say(f"FAIL  input  {parts}")
            return EXIT_INPUT
        question, options, tie = parts
        # --class has no default: a forgotten one must not fail toward the timer (BU-26 N-1).
        if (not a.qid or not question or len(options) < 2 or not SOURCE_RE.match(a.source or "")
                or a.cls not in CLASSES):
            say("FAIL  input  ask needs --qid, --question, 2+ --options (a|b), --recommended <its number, from 1>, "
                "--source plan|report:<name>|repo:<path>, --class " + "|".join(CLASSES)
                # 1.14.0 (CP23 team haiku, P.jsonl:308-317): "for the owner, … --unit --file" sent P to a unit
                + "; his own question (scope, goal, roster, his settings) is --class owner with --question and "
                "--options, no --unit; only an edit to the contract file (--unit <id> --file <path>) or a commit "
                "(--commit <sha>) takes --class owner with no --question or --options")
            return EXIT_INPUT
        if not 0 <= recommended < len(options):
            say(f"FAIL  input  --recommended {a.recommended} is no option: they are numbered from 1: {numbered(options)}")
            return EXIT_INPUT
        if a.qid in qs:
            say(f"FAIL  input  {a.qid} was already asked")
            return EXIT_INPUT
        if a.cls in (TIMED, "none") and setup_on(c.st, c.repo):          # 1.12.0 (CP20 P.jsonl:658)
            say(f"REFUSED {a.qid}: setup asks the owner nothing of class {a.cls}: if it is his ({SETUP_OWNER}), ask it "
                f"again with its class ({SETUP_CLASSES}); else take the default and report it as `Decided by the "
                "Prompt Engineer at HH:MM: …`")
            say(f"NEXT      {setup_state(c.st, c.team, c.repo)[1]}")
            return EXIT_REFUSED
        q = {"qid": a.qid, "source": a.source, "class": a.cls, "question": question, "options": options}
        only = owner_only(q) if a.cls == TIMED else None
        src = source_refusal(c, a.source) if a.cls == TIMED else None
        if only or src:
            say(f"REFUSED {a.qid} " + (f"names {only[1]}" if only else src) + ", and only the owner can rule on that: "
                f"ask it again with --class {only[0] if only else 'owner'} and no --timer")
            return EXIT_REFUSED
        if never_decided(q) and a.timer:
            say(f"REFUSED {a.qid} is never decided for the owner (class: {a.cls}); no timer: delete "
                f"the timer job {a.timer} with CronDelete")
            return EXIT_REFUSED
        fields = {"qid": a.qid, "question": question, "options": options, "recommended": recommended,
                  "source": a.source, "class": a.cls, "timer": a.timer or "-", "due": a.due or "-", **tie}
        try:
            lines = c.write([("asked", "pe", fields)])
        except Busy as exc:
            say(f"BUSY  {exc}")
            return EXIT_BUSY
        if options == ["yes", "no"] and (tie.get("file") or tie.get("commit") or a.cls == "look"):
            say(f"ASK       {question} 1. yes 2. no")
        if never_decided(q):
            say(f"NEVER     {a.qid} waits for the owner: {({'owner': 'this step', 'none': 'this question'}).get(a.cls, a.cls)}"
                " is his")
        else:
            at = local_hhmm(a.due, tz, today_of(t_now, tz)) if a.due else "the timer"
            say(f"AUTO      {a.qid} decides itself at {at} if unanswered (recommended: {options[recommended]})")
        if not tie.get("file") and not tie.get("commit") and a.cls != "look":
            say(f"OPTIONS   {numbered(options, recommended)}")
        say("ANSWER    " + tcmd(c.team, c.repo, "decide answer", f"--qid {a.qid}", "--choice <the number of his option>",
                                '--words "<his words, as he typed them>"'))
        if not (tie.get("file") or tie.get("commit")) and names_contract_file(question):
            say(f"NOTE      a yes to {a.qid} approves no edit of the contract file: for one, ask with --class owner "
                "--unit <id> --file <path>")
        emit(lines, c.dry, c.home, c.folder)
        if re.search(dict((w, rx) for _c, w, rx in OWNER_ONLY)["a session off the roster"], question):
            say("END       end your reply with the next line as it stands; write nothing after it")
            say(f"{question} {numbered(options, recommended)}")
        return EXIT_OK
    q = qs.get(a.qid)
    if q is None:
        say(f"FAIL  input  no question {a.qid}")
        return EXIT_INPUT
    if a.action == "answer":
        if not 0 <= choice < len(q["options"]):
            say(f"FAIL  input  --choice {a.choice} is no option: they are numbered from 1: {numbered(q['options'])}")
            return EXIT_INPUT
        if not (a.words or "").strip():
            say("FAIL  input  answer needs --words (the owner's words, verbatim)")
            return EXIT_INPUT
        if not q["open"]:
            say(f"ALREADY   {a.qid} was decided at {local_hhmm(q['decided']['ts'], q['decided']['tz'])}")
            return EXIT_OK
        # R-C190c M-1, R-C190d: his words, as the hook saw him type them after the question was recorded
        words = quoted(a.words)
        if choice == 0 and yes_only(q) and not is_yes(words):
            say(f'REFUSED {a.qid}: "{words}" is not a yes; ask him to answer yes or no')
            return EXIT_REFUSED
        turn, ident, why = find_turn(c, q["seq"], words, [a.qid])
        if turn is None:
            say(turn_refusal(a.qid, words, why, "the question", a.qid, f"{a.qid} was recorded"))
            off = team_guard_off(c)
            if off:
                say(f"WHY       the hooks are off ({off}), so no turn he types is recorded: the step stays his")
            return EXIT_REFUSED
        try:
            lines = c.write([("decided", "owner", {"qid": a.qid, "choice": choice, "words": a.words,
                                                   "turn": str(turn.get("ts", "-")), "turn_id": ident})])
        except Busy as exc:
            say(f"BUSY  {exc}")
            return EXIT_BUSY
        say(f"DECIDED   by the owner: {a.qid} -> {q['options'][choice]}")
        if q.get("timer", "-") != "-":
            say(f"DO NOW    CronDelete {q['timer']} (the timer)")
        emit(lines, c.dry, c.home, c.folder)
        return EXIT_OK
    # due: the timer fired
    if not q["open"]:
        d = q["decided"]
        who = "the owner" if d.get("by") == "owner" else "the Prompt Engineer"
        say(f"ALREADY   {a.qid} answered by {who} at {local_hhmm(d['ts'], d['tz'], today_of(t_now, tz))}")
        return EXIT_OK
    if never_decided(q):
        only = owner_only(q)
        why = f"it names {only[1]}" if q.get("class") == TIMED and only else f"class: {q.get('class', 'missing')}"
        say(f"REFUSED {a.qid} is never decided for the owner ({why}); no answer means no")
        return EXIT_REFUSED
    try:
        lines = c.write([("decided", "pe", {"qid": a.qid, "choice": q["recommended"], "words": "-"})])
    except Busy as exc:
        say(f"BUSY  {exc}")
        return EXIT_BUSY
    say(f"DECIDED   Decided by the Prompt Engineer at {local_hhmm(iso(t_now), tz)}: {a.qid} -> "
        f"{q['options'][q['recommended']]} (recommended; no answer in 5 min)")
    emit(lines, c.dry, c.home, c.folder)
    return EXIT_OK


def cmd_handover(c: Ctx) -> int:
    a = c.args
    if not c.need_state():
        return EXIT_INPUT
    st, init = c.st, c.st["init"]
    t_now, tz = now()
    today = today_of(t_now, tz)
    if a.resume and stop_files(c.home, c.folder):
        say("REFUSED stop file present: the owner removes it before the team runs again")
        return EXIT_REFUSED
    last = st["last_event"]
    say(f"TEAM      {init['team']} on {init['key']}, base {init['branch']} @ {init['base']}, PE {init['pe_name']}"
        f" (last seen {local_hhmm(last['ts'], last['tz'], today)})")
    say("ROSTER    " + " · ".join(f"{r['name']} [{r.get('ref')}] {r.get('state')}" for r in st["roster"].values()
                                  if r.get("state") != "removed") + "  (refs change on restart: confirm again)")
    for u in (st["units"][x] for x in st["order"] if st["units"][x]["status"] == "inflight"):
        say(f"INFLIGHT  {u['unit']} -> {u['worker']} since {local_hhmm(u['sent'][0], u['sent'][1], today)}  ({u['file']})")
    for w in dict.fromkeys(st["units"][x]["worker"] for x in st["order"]):
        q = worker_units(st, w)[1]
        if q:
            say(f"QUEUE     {w}: " + ", ".join(u["unit"] + (f" (blocked by {blocker(st, u)})" if blocker(st, u) else "")
                                              for u in q))
    for q in st["questions"].values():
        if q["open"]:
            say(f"OPEN      {q['qid']}" + (" never decided for the owner" if never_decided(q) else
                                          f" decides itself at {q.get('due', '-')}"))
    say(f"CHECK-IN  {checkin_job(init['team'], init['repo_path'])}")
    say("NEXT      1. ListAgents roll call  2. roster seen for each  3. the owner's yes for confirm_again rows")
    if not a.resume:
        return EXIT_OK
    reg = None
    if st["stopped"] and not a.pe_nonce:
        say("REFUSED the team stopped, and a registration never outlives stop: type the command "
            "again for a fresh registration, then resume with its --pe-nonce")
        return EXIT_REFUSED
    if a.pe_nonce:
        reg = find_registration(c.home, a.pe_nonce)[1]
        if reg is None:
            say("REFUSED no Prompt Engineer registration has this nonce")
            return EXIT_REFUSED
        why = stale_registration(c.home, a.pe_nonce, reg)
        if why:
            say(f"REFUSED {why}")
            return EXIT_REFUSED
    reconfirm = [r["name"] for r in st["roster"].values() if r.get("state") in ("confirmed", "expired")]
    new = [("resume", "pe", {"nonce": a.pe_nonce or init["pe_nonce"], "reconfirm": reconfirm})]
    if reg is not None:
        new.append(("registration", "hook", {"nonce": a.pe_nonce, "registered_at": reg.get("registered_at", "-"),
                                             "mode": reg.get("mode") or "unknown"}))
    try:
        lines = c.write(new)
    except Busy as exc:
        say(f"BUSY  {exc}")
        return EXIT_BUSY
    if reg is not None:                                  # a takeover is told its mode, as init is
        for ln in mode_warn(reg.get("mode") or "unknown"):
            say(ln)
    say("RECONFIRM roll call, then the owner's yes, before any send")
    emit(lines, c.dry, c.home, c.folder)
    return EXIT_OK


def cmd_stop(c: Ctx) -> int:
    a = c.args
    if not c.need_state():
        return EXIT_INPUT
    if a.reason == "closeout" and unreviewed(c.st):
        say(f"REFUSED closeout: {unreviewed(c.st)} reported commits and no :review of them reported done "
            "(utilities/prompt-engineer.md §7); if the owner wants it closed without one: --reason owner")
        say(f"NEXT      {review_line(c, c.st)}")
        return EXIT_REFUSED
    t_now, tz = now()
    names = [f"{r['name']} [{r.get('ref')}]" for r in c.st["roster"].values() if r.get("state") == "confirmed"]
    stopfile = "present" if stop_files(c.home, c.folder) else "absent"
    new = [("stop", "owner" if a.reason == "owner" else "pe", {"reason": a.reason, "stopfile": stopfile})]
    if names:
        new.append(("yes_expired", "tool", {"names": names, "reason": "stop" if a.reason != "closeout" else "closeout"}))
    try:
        lines = c.write(new)
    except Busy as exc:
        say(f"BUSY  {exc}")
        return EXIT_BUSY
    word = {"owner": "STOPPED", "closeout": "CLOSED", "pause": "PAUSED"}[a.reason]
    say(f"{word:9} {c.team} on {c.st['init']['key']} at {local_hhmm(iso(t_now), tz)} ({a.reason})")
    if names:
        say(f"YES       ended for {len(names)} session(s)")
    timers = [q["timer"] for q in c.st["questions"].values() if q["open"] and q.get("timer", "-") != "-"]
    say("DO NOW    CronDelete the check-in job" + (f", and the timers {', '.join(timers)}" if timers else ""))
    if a.reason in ("owner", "closeout"):
        say("DO NOW    send each worker an :approve prompt: finish the current unit, commit by path, report")
    drafts = [u for u in c.st["units"].values() if u.get("draft")]
    if drafts:
        say(f"DRAFTS    left in tmp/: {len(drafts)} (never archived; delete or reuse)")
    emit(lines, c.dry, c.home, c.folder)
    return EXIT_OK


def cmd_sweep(c: Ctx) -> int:
    a = c.args
    t_now = now()[0]
    gone, rc = [], EXIT_OK
    reg = registry_dir(c.home)
    teams, stopped = {}, []
    root = teams_root(c.home)
    for d in sorted(root.glob("*@*")) if root.is_dir() else []:
        st = fold(read_events(d)[0])
        if st["init"]:
            teams[st["init"].get("pe_nonce")] = st
            if st["stopped"]:
                stopped.append(st)
    for p in sorted(reg.glob("*.json")) if reg.is_dir() else []:
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        st = teams.get(data.get("nonce"))
        if st is not None:
            last = st["last_event"]
            old = st["stopped"] or (last and t_now - epoch(last["ts"]) > REGISTRATION_LIFE_S)
            why = "team stopped" if st["stopped"] else "no team activity for 7 days"
        else:
            try:
                old = t_now - epoch(data.get("registered_at", "")) > REGISTRATION_LIFE_S
            except (ValueError, TypeError):
                old = False
            why = "no team, registered over 7 days ago"
        if old:
            gone.append((p, why))
    # DECIDE 4 (1.6.0, ruled as recommended): a stopped team's drafts (PE-E4) are never archived.
    tmp = c.home / "tmp"
    for st in stopped if tmp.is_dir() else []:
        prefix = f"next-{st['init'].get('slug')}@{st['init'].get('key')}-"
        gone += [(f, "draft of a stopped team") for f in sorted(tmp.glob("next-*.json"))
                 if f.name.startswith(prefix)]
    # A stale events.lock is broken through doctor's serialized, text-checked break, never by a
    # plain unlink: a second, unserialized breaker could delete the next holder's lock (BU-31 N-2).
    lock = c.folder / "events.lock"
    stale_lock = lock.exists() and time.time() - lock.stat().st_mtime > doctor().LOCK_STALE_S
    if c.dry:
        say("DRY RUN: nothing written")
        if stale_lock:
            say(f"would break  {shown(lock, c.home)}  (stale lock)")
    elif stale_lock:
        if doctor().FileLock(lock, warn=lambda msg: None).break_stale():
            say(f"DELETED   {shown(lock, c.home)}  (stale lock)")
        else:                                            # re-taken since it looked stale (BU-37)
            say("SWEEP     lock in use, left")
    for p, why in gone:
        if c.dry:
            say(f"would delete  {shown(p, c.home)}  ({why})")
            continue
        try:
            p.unlink()
            say(f"DELETED   {shown(p, c.home)}  ({why})")
        except OSError as exc:
            say(f"FAIL  sweep  {shown(p, c.home)}: {exc}")
            rc = EXIT_ERRORS
    if a.repair and c.damaged:
        path = c.folder / "events.jsonl"
        raw = path.read_text(encoding="utf-8", errors="replace").split("\n")
        bad = set(c.damaged)
        if c.dry:
            say(f"would move  {len(bad)} damaged line(s) to {shown(c.folder / 'events.damaged.jsonl', c.home)}")
        else:
            try:
                with doctor().file_lock(c.folder / "events.lock", wait=lock_wait()):
                    with (c.folder / "events.damaged.jsonl").open("a", encoding="utf-8", newline="\n") as h:
                        h.write("".join(raw[n - 1] + "\n" for n in sorted(bad)))
                    keep = [ln for n, ln in enumerate(raw, 1) if n not in bad and ln.strip()]
                    path.write_text("".join(ln + "\n" for ln in keep), encoding="utf-8", newline="\n")
            except doctor().LockTimeout as exc:
                say(f"BUSY  {exc}")
                return EXIT_BUSY
            say(f"REPAIRED  {len(bad)} damaged line(s) moved to {shown(c.folder / 'events.damaged.jsonl', c.home)}")
    if not gone and not stale_lock and not (a.repair and c.damaged):
        say("SWEEP     nothing to do")
    return rc


# --- the command line ---------------------------------------------------------------------------

def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="team.py", description="genprompt team state (team mode)")
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("--team", required=True)
        sp.add_argument("--repo", required=True)
        sp.add_argument("--dry-run", action="store_true")
        return sp

    s = common(sub.add_parser("init"))
    s.add_argument("--pe-name", required=True)
    s.add_argument("--pe-nonce", required=True)
    s.add_argument("--other-team-ok", default="")
    s.add_argument("--hold-model", default="")             # PE-E2: comma patterns, case-insensitive

    s = common(sub.add_parser("roster"))
    s.add_argument("action", choices=("add", "lane", "seen", "yes", "unreachable", "remove", "show"))
    s.add_argument("--name", default="")
    s.add_argument("--ref", default="")
    s.add_argument("--role", default="worker", choices=("worker", "planner"))
    s.add_argument("--lane", default="")
    s.add_argument("--model", default="")
    s.add_argument("--seen", default="listing", choices=("listing", "report"))
    s.add_argument("--names", default="")
    s.add_argument("--words", default="")
    s.add_argument("--how", default="not-listed", choices=("send-refused", "not-listed"))
    s.add_argument("--error", default="")

    s = common(sub.add_parser("setup"))                   # 1.12.0: the setup state machine
    s.add_argument("--goal", default=None)
    s.add_argument("--plan", default=None)
    s.add_argument("--workers", type=int, default=None)
    s.add_argument("--planner", default=None, choices=("yes", "no"))
    s.add_argument("--ready", action="store_true")
    s.add_argument("--words", default="")                 # R-team2-2 N2: his words for a smaller sheet

    s = common(sub.add_parser("status"))
    s.add_argument("--where", action="store_true")
    s.add_argument("--tick", action="store_true")

    s = common(sub.add_parser("queue"))
    s.add_argument("action", choices=("add", "next", "show", "draft"))
    s.add_argument("--unit", default="")
    s.add_argument("--worker", default="")
    s.add_argument("--size", default="")
    s.add_argument("--title", default="")
    s.add_argument("--depends", default="")
    s.add_argument("--milestone", default="")
    s.add_argument("--file", default="")                  # queue draft (PE-E4)
    s.add_argument("--base", default="")
    s.add_argument("--skill", default="")                 # 1.11.1: `onboard` is planned first

    s = common(sub.add_parser("interface"))                # 1.9.0: the words units that meet share
    s.add_argument("action", choices=("set", "show", "end"))
    s.add_argument("--id", default="")
    s.add_argument("--units", default="")
    s.add_argument("--file", default="")

    s = common(sub.add_parser("block"))                   # 1.9.0: §4.28, filled in; read-only
    s.add_argument("--unit", required=True)
    s.add_argument("--to", required=True)

    s = common(sub.add_parser("message"))
    s.add_argument("--unit", required=True)
    s.add_argument("--to", required=True)
    s.add_argument("--file", required=True)
    s.add_argument("--again", action="store_true")

    common(sub.add_parser("pending"))                      # 1.11.1: read-only

    s = common(sub.add_parser("sent"))
    s.add_argument("--unit", required=True)
    s.add_argument("--to", required=True)
    s.add_argument("--file", required=True)
    s.add_argument("--result", required=True, choices=("delivered", "refused", "held", "copy"))
    s.add_argument("--msg-id", default="")
    s.add_argument("--error", default="")

    s = common(sub.add_parser("report"))
    s.add_argument("--unit", required=True)
    s.add_argument("--from", dest="sender", required=True)
    s.add_argument("--status", required=True, choices=("done", "partial", "blocked"))
    s.add_argument("--branch", default="-")
    s.add_argument("--head", required=True)
    s.add_argument("--commits", default="")
    s.add_argument("--header", default="")

    s = common(sub.add_parser("verify"))
    s.add_argument("--unit", required=True)
    s.add_argument("--base", default="")

    s = common(sub.add_parser("decide"))
    s.add_argument("action", choices=("timer", "ask", "answer", "due"))
    s.add_argument("--qid", required=True)
    s.add_argument("--question", default="")
    s.add_argument("--options", default="")
    s.add_argument("--recommended", type=int, default=1)     # the option's number as printed, from 1
    s.add_argument("--source", default="plan")
    s.add_argument("--class", dest="cls", default="")     # required on ask, checked there
    s.add_argument("--timer", default="")
    s.add_argument("--due", default="")
    s.add_argument("--choice", type=int, default=0)          # the same; 0: none given
    s.add_argument("--words", default="")
    s.add_argument("--unit", default="")                  # 1.9.0: what the owner's yes covers (R-C190c M-2)
    s.add_argument("--file", default="")
    s.add_argument("--commit", default="")

    common(sub.add_parser("closeout"))                     # PE-E11: read-only

    s = common(sub.add_parser("resource"))                # PE-E12
    s.add_argument("action", choices=("add", "show", "break"))
    s.add_argument("--name", default="")
    s.add_argument("--slots", type=int, default=1)
    s.add_argument("--gate", default="")
    s.add_argument("--stale-min", type=int, default=0)
    s.add_argument("--slot", type=int, default=0)
    s.add_argument("--why", default="")
    s.add_argument("--force", action="store_true")
    s.add_argument("--words", default="")

    s = common(sub.add_parser("handover"))
    s.add_argument("--resume", action="store_true")
    s.add_argument("--pe-nonce", default="")

    s = common(sub.add_parser("stop"))
    s.add_argument("--reason", required=True, choices=("owner", "closeout", "pause"))

    s = common(sub.add_parser("sweep"))
    s.add_argument("--repair", action="store_true")
    return p


COMMANDS = {"init": cmd_init, "setup": cmd_setup, "roster": cmd_roster, "status": cmd_status, "queue": cmd_queue,
            "interface": cmd_interface, "block": cmd_block, "message": cmd_message, "pending": cmd_pending,
            "sent": cmd_sent,
            "report": cmd_report, "verify": cmd_verify,
            "decide": cmd_decide, "handover": cmd_handover, "stop": cmd_stop, "sweep": cmd_sweep,
            "resource": cmd_resource, "closeout": cmd_closeout}


@functools.lru_cache(maxsize=1)
def cached_parser() -> argparse.ArgumentParser:
    """The parser, built once per process (BU6-31: building it was a third of a tick)."""
    return parser()


def main(argv: list[str]) -> int:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8")
    try:
        args = cached_parser().parse_args(argv)
    except SystemExit as exc:                          # argparse: bad input, nothing written
        return EXIT_INPUT if exc.code else EXIT_OK
    if args.cmd == "roster" and args.action not in ("show", "yes") and not args.name:
        say("FAIL  input  --name is required")
        return EXIT_INPUT
    GUARD_STALE.clear()
    c = Ctx(args)
    try:
        rc = COMMANDS[args.cmd](c)
    except Refused as exc:
        say(f"REFUSED {exc}")
        return EXIT_REFUSED
    return EXIT_ERRORS if GUARD_STALE and rc == EXIT_OK else rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
