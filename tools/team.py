"""genprompt team state: the event log, the roster and the owner's yes, and the guard's snapshot.

Usage:  python tools/team.py <subcommand> --team <name> --repo <path> [arguments] [--dry-run]

The Prompt Engineer of a team (/genprompt:prompt-engineer) runs this tool through Bash; the model
computes no state, table or time itself. The send guard hook imports carrier() from this file.

Files, under the genprompt home (doctor.genprompt_home(), the one place the home is resolved):
  teams/<slug>@<key>/events.jsonl   one JSON object per line, append-only, written under the lock
  teams/<slug>@<key>/guard.json     the snapshot the send guard reads (temp file + os.replace)
  teams/<slug>@<key>/events.lock    present only while a call holds doctor.file_lock()
  teams/<slug>@<key>/STOP           the owner's stop file; this tool never writes it
  teams/STOP                        the owner's stop file for every team on this machine
  teams/_registry/<session>.json    the hook's registration of a Prompt Engineer session; this
                                    tool reads it (and `sweep` deletes old ones), never writes it
<slug> is the team name, lowercased, every run of other characters turned into `-` (team-<hash>
when nothing is left); <key> is the repo key of guide/06-library.md §10.1.

Exit codes: 0 done (WARN lines allowed) · 1 done with errors · 2 bad input, nothing written ·
3 refused, nothing written · 4 busy: the lock stayed busy, nothing written.
--dry-run reads everything, takes no lock, writes nothing and prints what it would write.
Paths print POSIX-style, and the home prints as {home}, except under `status --where`.
Importing this file has no side effect: no file is read or written, no home is looked up.
GENPROMPT_TEAM_CLOCK=<epoch seconds>[,<+HH:MM>] fixes the clock, and GENPROMPT_TEAM_LOCK_WAIT=<seconds>
shortens the lock wait (tests only).
Standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

EXIT_OK, EXIT_ERRORS, EXIT_INPUT, EXIT_REFUSED, EXIT_BUSY = 0, 1, 2, 3, 4
SCHEMA = 1
FIXED_KEYS = ("v", "seq", "ts", "tz", "ev", "by")
EVENT_KINDS = ("init", "registration", "roster", "queued", "sent", "report", "verified", "blocked",
               "unreachable", "confirm_again", "asked", "decided", "yes", "yes_expired", "stop",
               "tick", "resume")
BY = ("pe", "owner", "hook", "tool")
YES_IDLE_S = 8 * 3600              # ruling 1: the yes ends after 8 h with no team event
REGISTRATION_LIFE_S = 7 * 86400    # ruling 2: a registration lives 7 days, never past stop
REF_RE = re.compile(r"^[0-9a-f]{6}$")
ADDRESS_RE = re.compile(r"^(?P<name>.+) \[(?P<ref>[0-9a-f]{6})\]$")
REPLACE_RETRY_S = 0.05             # temp file + os.replace: Windows refuses while a reader holds it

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
    s = re.sub(r"[^a-z0-9]+", "-", team.lower()).strip("-")
    return s or "team-" + hashlib.sha256(team.encode("utf-8")).hexdigest()[:8]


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


def epoch(ts: str) -> float:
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
    path = folder / "events.jsonl"
    events, damaged = [], []
    if not path.is_file():
        return events, damaged
    raw = path.read_bytes().decode("utf-8", errors="replace")
    for n, line in enumerate(raw.split("\n"), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            damaged.append(n)
            continue
        if not isinstance(obj, dict) or any(k not in obj for k in FIXED_KEYS):
            damaged.append(n)
            continue
        events.append(obj)
    return events, damaged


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


def write_events(folder: Path, new: list[tuple[str, str, dict]], dry: bool) -> list[str]:
    """Append events under the lock, then rewrite guard.json; returns the lines written. Under
    --dry-run nothing is locked or written and the lines that would be appended are returned."""
    clock = now()
    if dry:
        events, _ = read_events(folder)
        last = max((e["seq"] for e in events if isinstance(e.get("seq"), int)), default=0)
        return [event_line(last + i + 1, ev, by, f, clock) for i, (ev, by, f) in enumerate(new)]
    folder.mkdir(parents=True, exist_ok=True)
    try:
        with doctor().file_lock(folder / "events.lock", wait=lock_wait()):
            events, _ = read_events(folder)
            last = max((e["seq"] for e in events if isinstance(e.get("seq"), int)), default=0)
            lines = [event_line(last + i + 1, ev, by, f, clock) for i, (ev, by, f) in enumerate(new)]
            path = folder / "events.jsonl"
            lead = ""
            if path.is_file() and path.stat().st_size:
                with path.open("rb") as h:
                    h.seek(-1, os.SEEK_END)
                    lead = "" if h.read(1) == b"\n" else "\n"     # a torn last line stays alone
            with path.open("a", encoding="utf-8", newline="\n") as h:
                h.write(lead + "".join(ln + "\n" for ln in lines))
            events, _ = read_events(folder)
            write_guard(folder, guard_snapshot(fold(events)))
            return lines
    except doctor().LockTimeout as exc:
        raise Busy(str(exc)) from exc


def rebuild_guard(folder: Path) -> None:
    """Rewrite guard.json from the log under the lock (every locked call does it)."""
    with doctor().file_lock(folder / "events.lock", wait=lock_wait()):
        events, _ = read_events(folder)
        write_guard(folder, guard_snapshot(fold(events)))


# --- folding the log into state -----------------------------------------------------------------

def fold(events: list[dict]) -> dict:
    """The team's state from its events, in seq order."""
    st: dict = {"init": None, "registration": None, "roster": {}, "stopped": False, "paused": False,
                "last_event": None, "seq": 0, "yes_at": None, "units": {}, "order": [],
                "questions": {}, "events": events}
    for e in sorted(events, key=lambda x: x.get("seq", 0)):
        st["seq"] = max(st["seq"], e.get("seq", 0))
        st["last_event"] = e
        kind = e.get("ev")
        if kind == "init":
            st["init"] = e
            st["stopped"] = False
        elif kind == "registration":
            st["registration"] = e
        elif kind == "roster":
            r = st["roster"].setdefault(e["name"], {"name": e["name"]})
            for k in ("ref", "role", "lane", "model", "state"):
                if k in e:
                    r[k] = e[k]
        elif kind == "confirm_again":
            r = st["roster"].setdefault(e["name"], {"name": e["name"]})
            r.update(ref=e["new_ref"], state="confirm_again")
        elif kind == "unreachable":
            r = st["roster"].get(e["name"])
            if r is not None:
                r["state"] = "unreachable"
        elif kind == "yes":
            for addr in e.get("names", []):
                m = ADDRESS_RE.match(addr)
                if m and m["name"] in st["roster"]:
                    st["roster"][m["name"]].update(ref=m["ref"], state="confirmed")
            st["yes_at"] = e["ts"]
        elif kind == "yes_expired":
            for addr in e.get("names", []):
                m = ADDRESS_RE.match(addr)
                name = m["name"] if m else addr
                if name in st["roster"] and st["roster"][name].get("state") == "confirmed":
                    st["roster"][name]["state"] = "expired"
        elif kind == "stop":
            st["stopped"] = e.get("reason") != "pause"
            st["paused"] = e.get("reason") == "pause"
        elif kind == "resume":
            st["stopped"] = st["paused"] = False
            for r in st["roster"].values():
                if r.get("state") in ("confirmed", "expired"):
                    r["state"] = "confirm_again"
        _fold_work(st, e)
    return st


def _fold_work(st: dict, e: dict) -> None:
    """Units and questions (BU-04 reads them; nothing here in the core)."""
    return None


def yes_until(st: dict) -> str | None:
    """Ruling 1: the yes ends 8 h after the last team event (and at stop and closeout)."""
    if st["stopped"] or not any(r.get("state") == "confirmed" for r in st["roster"].values()):
        return None
    last = st["last_event"]
    return iso(epoch(last["ts"]) + YES_IDLE_S) if last else None


def guard_snapshot(st: dict) -> dict:
    """guard.json, exactly as the send guard reads it (team-tool design 3.2)."""
    init = st["init"] or {}
    return {"v": SCHEMA, "team": init.get("team"), "slug": init.get("slug"), "key": init.get("key"),
            "repo_path": init.get("repo_path"), "pe_name": init.get("pe_name"),
            "pe_nonce": init.get("pe_nonce"), "stopped": bool(st["stopped"]),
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

    def write(self, new: list[tuple[str, str, dict]]) -> list[str]:
        return write_events(self.folder, new, self.dry)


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
    init = c.st["init"]
    last = c.st["last_event"]
    if (init and init.get("pe_nonce") != a.pe_nonce and not c.st["stopped"] and last
            and now()[0] - epoch(last["ts"]) < REGISTRATION_LIFE_S):
        say(f"REFUSED team {c.team} on {key} is led by another Prompt Engineer session (since "
            f"{local_hhmm(init['ts'], init['tz'])}); run handover there, or stop it first")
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
    mode = reg.get("mode") or "unknown"
    new = [("init", "pe", fields),
           ("registration", "hook", {"nonce": a.pe_nonce, "registered_at": reg.get("registered_at", "-"),
                                     "mode": mode})]
    try:
        lines = c.write(new)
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
    if mode == "unknown":
        say("WARN  mode   unknown: team mode needs bypass mode")
    elif mode != "bypassPermissions":
        say(f"WARN  mode   team mode is supported in bypass mode only (this session: {mode}); "
            "it falls back to copy/paste")
    emit(lines, c.dry, c.home, c.folder)
    return EXIT_OK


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
    if a.action == "add":
        if not a.ref or not REF_RE.match(a.ref):
            say(f"FAIL  input  --ref must be the 6-hex ref ListAgents shows (got {a.ref!r})")
            return EXIT_INPUT
        lane = [x.strip() for x in (a.lane or "").split(",") if x.strip()]
        new.append(("roster", "pe", {"name": name, "ref": a.ref, "role": a.role, "lane": lane,
                                     "model": a.model or "-", "state": "proposed", "why": "roll call"}))
        msg = f"ROSTER    {name} [{a.ref}] proposed"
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
            new.append(("roster", "pe", {"name": name, "model": a.model, "why": "stated in a report"}))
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
        addrs = [f"{n} [{roster[n].get('ref')}]" for n in names]
        t_now = now()[0]
        new.append(("yes", "owner", {"names": addrs, "words": a.words,
                                     "until": iso(t_now + YES_IDLE_S)}))
        msg = "\n".join(f"ROSTER    {n}: {roster[n].get('state')} -> confirmed [{roster[n].get('ref')}]"
                        for n in names)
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
        lines = c.write(new)
    except Busy as exc:
        say(f"BUSY  {exc}")
        return EXIT_BUSY
    say(msg)
    emit(lines, c.dry, c.home, c.folder)
    return EXIT_OK


def first_error_line(err: str) -> str:
    """The platform's error, first line only, without its "Did you mean" part (it names others)."""
    line = (err.strip().splitlines() or [""])[0]
    return re.split(r"\s*Did you mean", line, maxsplit=1)[0].strip()


# --- status (BU-03: --where only) ---------------------------------------------------------------

def cmd_status(c: Ctx) -> int:
    if c.args.where:
        say(f"folder {c.folder.as_posix()}")
        nonce = (c.st["init"] or {}).get("pe_nonce")
        reg_path = find_registration(c.home, nonce)[0] if nonce else None
        say(f"registry {reg_path.as_posix() if reg_path else 'none'}")
        return EXIT_OK
    say("FAIL  input  status without --where is not built yet")
    return EXIT_INPUT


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

    s = common(sub.add_parser("roster"))
    s.add_argument("action", choices=("add", "seen", "yes", "unreachable", "remove", "show"))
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

    s = common(sub.add_parser("status"))
    s.add_argument("--where", action="store_true")
    s.add_argument("--tick", action="store_true")
    return p


COMMANDS = {"init": cmd_init, "roster": cmd_roster, "status": cmd_status}


def main(argv: list[str]) -> int:
    reconfigure = getattr(sys.stdout, "reconfigure", None)
    if callable(reconfigure):
        reconfigure(encoding="utf-8")
    try:
        args = parser().parse_args(argv)
    except SystemExit as exc:                          # argparse: bad input, nothing written
        return EXIT_INPUT if exc.code else EXIT_OK
    if args.cmd == "roster" and args.action not in ("show", "yes") and not args.name:
        say("FAIL  input  --name is required")
        return EXIT_INPUT
    c = Ctx(args)
    return COMMANDS[args.cmd](c)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
