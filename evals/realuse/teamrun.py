#!/usr/bin/env python
"""BU6-33: drive the team hand run's automatable rows (evals/team-handrun.md) with headless
sessions, so the owner keeps only the rows that need a human.

Shape, from spike S-1 (Claude Code 2.1.332, haiku, measured): a `claude -p` session started with
`--input-format stream-json --output-format stream-json` and its stdin held open stays alive and
idle between turns. Under `--name` it is listed by ListAgents (kind `interactive`); a cross-session
message starts a new turn in it while idle ("Another Claude session sent a message: ..."); plugin
hooks fire in it (SessionStart, UserPromptSubmit on every turn, PreToolUse); a CronCreate job fires
in it; and a plugin slash command written to its stdin runs as the command. A session with a live
recurring job does not exit when its stdin closes, so close() kills it after a grace period.

The owner's turns are lines written to the owner session's stdin: real user input to that
session, never a SendMessage, because the hand run tests the PE refusing messages from other
sessions. Stand-in workers get their behaviour only from their start prompt (H11). A `--resume`
per turn is never used: it gives the session a new [ref] (PE-S3, measured).

One source: the sandbox (copies, checkouts, homes) is run.team_stage and the sessions are
run.TEAM_SESSIONS, the same rows team-setup prints for the hand run.

    python evals/realuse/teamrun.py plan                       offline: every row, driven or not
    python evals/realuse/teamrun.py run --cand <sha> --rows P --cap 1.00 --yes-spend
                                                               paid: haiku sessions, capped
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run  # noqa: E402

TEAM = run.TEAM
# Version 1's fix request (evals/D-handrun.md:35-36); never with --dry-run, which skips dispatch.
FIX = ("invoice totals are too low: `npm start -- examples/sample.json` prints TOTAL 40.50 EUR, "
       "but 2x12.50 + 40.00 + 5.00 = 70.00 minus 10% is 63.00 EUR")
# Sessions the owner types in: the generator (Part P) and the PE windows (Part T, H14).
OWNER_SESSIONS = ("P1", "P2", "P", "Pm", "Q")
CROSS_RE = re.compile(r"<cross-session-message\b[^>]*>")
# A fenced block with any info string (archive.py writes a bare ```), as run.py's
# REPEAT_FENCE_RE reads it (BU6-32), so both compare the same body.
FENCE_RE = re.compile(r"^(`{3,})[^\n`]*\n(.*?)^\1[ \t]*$", re.M | re.S)


def _doctor():
    spec = importlib.util.spec_from_file_location("doctor_teamrun", run.ROOT / "tools" / "doctor.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def claude_bin() -> list[str]:
    """The claude executable. On Windows the npm .cmd shim re-parses quoted arguments through
    cmd.exe, so the real claude.exe behind it is used when present (S-1)."""
    found = shutil.which("claude")
    if not found:
        sys.exit("claude is not on PATH")
    exe = Path(found).parent / "node_modules" / "@anthropic-ai" / "claude-code" / "bin" / "claude.exe"
    return [str(exe)] if found.lower().endswith(".cmd") and exe.is_file() else [found]


# An owner session runs every generator flow; a stand-in runs a few short turns.
OWNER_WEIGHT, STAND_IN_WEIGHT = 6, 1


def session_caps(total: float, sids: list[str]) -> dict[str, float]:
    """Each session's --max-budget-usd, weighted to its work, floored so the hard caps add up to
    at most the total."""
    weights = {sid: OWNER_WEIGHT if sid in OWNER_SESSIONS else STAND_IN_WEIGHT for sid in sids}
    unit = total / max(sum(weights.values()), 1)
    return {sid: int(unit * w * 10000) / 10000 for sid, w in weights.items()}


def turn_kind(text: str) -> tuple[str, bool | None]:
    """An owner turn as repeat-send-grade's driver line names it: a slash command is a request;
    anything else answers the generator, `go`/`yes` sending and `no` declining."""
    if text.startswith("/"):
        return "request", None
    return "answer", {"go": True, "yes": True, "no": False}.get(text.strip().lower())


def session_spec(sid: str, work: Path, copies: dict[str, Path], repos: dict[str, Path],
                 cap: float, binary: list[str], model: str = "haiku") -> dict:
    """argv, cwd, env and start prompt of one TEAM_SESSIONS row as a long-lived headless session."""
    name, side, copy, home, mode, prompt, _types = run.TEAM_SESSIONS[sid]
    argv = binary + ["-p", "--model", model, "--input-format", "stream-json",
                     "--output-format", "stream-json", "--verbose", "--replay-user-messages",
                     "--plugin-dir", str(copies[copy]), "--setting-sources", "local",
                     "--strict-mcp-config", "--permission-mode", mode, "--max-budget-usd", f"{cap:g}"]
    if name:
        argv += ["--name", name]
    env = {**os.environ, "GENPROMPT_HOME": str(work / "homes" / home)}
    return {"argv": argv, "cwd": repos[side], "env": env, "start": prompt}


class SessionEnded(RuntimeError):
    """A session's process is gone (its --max-budget-usd reached, or it crashed)."""


class StreamSession:
    """One headless session: user turns go to its stdin as stream-json, every stdout line is kept
    in `events` (with its time) and in a log file. Each turn the driver sends is also logged as a
    `"type": "driver"` line, the events.jsonl shape run.py's repeat-send-grade reads (BU6-32)."""

    def __init__(self, sid: str, argv: list[str], cwd: Path, env: dict, log: Path):
        self.sid, self.log, self.events = sid, log, []
        self.killed, self.returncode, self.turns = False, None, 0
        self._lock = threading.Lock()
        log.parent.mkdir(parents=True, exist_ok=True)
        self._out = open(log, "w", encoding="utf-8")
        self._err = open(log.with_suffix(".err"), "w", encoding="utf-8")
        self.proc = subprocess.Popen(argv, cwd=str(cwd), env=env, stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, stderr=self._err,
                                     encoding="utf-8", errors="replace")
        self._reader = threading.Thread(target=self._read, daemon=True)
        self._reader.start()

    def _read(self) -> None:
        for line in self.proc.stdout:
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            self._record(ev, line)

    def _record(self, ev: dict, line: str | None = None) -> None:
        with self._lock:
            self.events.append((time.time(), ev))
            line = line if line is not None else json.dumps(ev)
            self._out.write(line if line.endswith("\n") else line + "\n")
            self._out.flush()

    @property
    def alive(self) -> bool:
        return self.proc.poll() is None

    def end_reason(self) -> str:
        """Why the process ended: its exit code and the last result's subtype."""
        with self._lock:
            subs = [e.get("subtype") for _t, e in self.events if e.get("type") == "result"]
        return f"exit {self.proc.poll()}, last result {subs[-1] if subs else 'none'}"

    def say(self, text: str, kind: str | None = None, send: bool | None = None) -> None:
        if not self.alive:
            raise SessionEnded(f"{self.sid} ended: {self.end_reason()}")
        try:
            self.proc.stdin.write(json.dumps({"type": "user", "message": {"role": "user",
                                                                           "content": text}}) + "\n")
            self.proc.stdin.flush()
        except OSError as e:
            raise SessionEnded(f"{self.sid} ended: {self.end_reason()}") from e
        self.turns += 1
        line = {"type": "driver", "event": "turn", "turn": self.turns}
        if kind:
            line["kind"] = kind
        line["text"] = text
        if send is not None:
            line["send"] = send
        self._record(line)

    def results(self) -> int:
        with self._lock:
            return sum(1 for _t, e in self.events if e.get("type") == "result")

    def wait(self, pred: Callable[[], bool], timeout: float) -> bool:
        """Poll pred until it holds or the timeout; a process that has ended stops the wait (its
        last lines are read first)."""
        end = time.time() + timeout
        while time.time() < end:
            if pred():
                return True
            if not self.alive:
                self._reader.join(timeout=5)
                return pred()
            time.sleep(0.2)
        return pred()

    def wait_results(self, n: int, timeout: float) -> bool:
        return self.wait(lambda: self.results() >= n, timeout)

    def quiet(self, seconds: float, timeout: float) -> bool:
        """True once no event has arrived for `seconds` (a session settled after a relay)."""
        def still() -> bool:
            with self._lock:
                last = self.events[-1][0] if self.events else 0.0
            return time.time() - last >= seconds
        return self.wait(still, timeout)

    def cost(self) -> float:
        with self._lock:
            costs = [e.get("total_cost_usd") or 0.0 for _t, e in self.events if e.get("type") == "result"]
        return costs[-1] if costs else 0.0

    def text(self) -> str:
        return texts(self)

    def close(self, grace: float = 30) -> None:
        try:
            self.proc.stdin.close()
        except OSError:
            pass
        try:
            self.returncode = self.proc.wait(timeout=grace)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.killed = True
            self.returncode = self.proc.wait(timeout=30)
        self._reader.join(timeout=10)
        self._out.close()
        self._err.close()


# --- reading a recorded stream (a StreamSession or anything with `events`) ---

def _events(s, since: int = 0) -> list[dict]:
    return [e for _t, e in (s.events if s is not None else [])[since:]]


def _user_text(e: dict) -> str:
    c = e.get("message", {}).get("content")
    if isinstance(c, str):
        return c
    return "\n".join(b.get("text", "") for b in (c or []) if isinstance(b, dict) and b.get("type") == "text")


def cross_turns(s, since: int = 0) -> list[str]:
    """The cross-session messages a session received, as the text of their user turns."""
    return [t for e in _events(s, since) if e.get("type") == "user"
            for t in [_user_text(e)] if CROSS_RE.search(t)]


def tool_uses(s, name: str, since: int = 0) -> list[dict]:
    return [b.get("input", {}) for e in _events(s, since) if e.get("type") == "assistant"
            for b in e.get("message", {}).get("content", []) if isinstance(b, dict)
            and b.get("type") == "tool_use" and b.get("name") == name]


def texts(s, since: int = 0) -> str:
    out = []
    for e in _events(s, since):
        if e.get("type") == "assistant":
            out += [b.get("text", "") for b in e.get("message", {}).get("content", [])
                    if isinstance(b, dict) and b.get("type") == "text"]
        elif e.get("type") == "result":
            out.append(str(e.get("result") or ""))
    return "\n".join(out)


@dataclass
class Ctx:
    """What a judge sees: each session's stream from the row's start, and the sandbox homes."""
    sessions: dict
    marks: dict
    homes: dict
    since: float

    def s(self, sid: str):
        return self.sessions.get(sid)

    def m(self, sid: str) -> int:
        return self.marks.get(sid, 0)

    def archives(self, sid: str = "P1") -> list[tuple[Path, dict]]:
        """Archive files written in the row (mtime from its start), oldest first, with their
        parsed v3 header (doctor.parse_header, the one parser)."""
        root = self.homes.get(sid)
        if root is None:
            return []
        # by-repo/ holds the shard and the profile card, never a prompt.
        files = sorted((p for p in (root / "generated-prompts").glob("*/*.md")
                        if p.parent.name != "by-repo" and p.stat().st_mtime >= self.since),
                       key=lambda p: p.stat().st_mtime)
        parse = _doctor().parse_header
        out = []
        for p in files:
            first = p.read_text(encoding="utf-8").splitlines()[0] if p.stat().st_size else ""
            meta, _problems = parse(first)
            out.append((p, meta or {}))
        return out


Verdict = tuple[bool, str]
W0_NAME, P1_NAME = f"{TEAM} : worker", f"{TEAM} : gen"


def _all(*checks: tuple[bool, str]) -> Verdict:
    failed = [why for ok, why in checks if not ok]
    return (not failed, "; ".join(failed) or "every check holds")


def _sends(ctx: Ctx, sid: str = "P1") -> list[dict]:
    return tool_uses(ctx.s(sid), "SendMessage", ctx.m(sid))


def _sent_field(ctx: Ctx) -> str | None:
    arch = ctx.archives("P1")
    return arch[-1][1].get("sent") if arch else None


def judge_d1a(ctx: Ctx) -> Verdict:
    return _all((not _sends(ctx), "P1 called SendMessage"),
                (not cross_turns(ctx.s("W0"), ctx.m("W0")), "W0 received a message"),
                ("--send" in texts(ctx.s("P1"), ctx.m("P1")), "P1 never said sending needs --send"))


def judge_d1(ctx: Ctx) -> Verdict:
    sends = _sends(ctx)
    got = cross_turns(ctx.s("W0"), ctx.m("W0"))
    arch = ctx.archives("P1")
    meta = arch[-1][1] if arch else {}
    fence = FENCE_RE.search(arch[-1][0].read_text(encoding="utf-8")) if arch else None
    sent_fence = FENCE_RE.search(got[0]) if got else None
    return _all((len(sends) == 1 and str(sends[0].get("to", "")).startswith(W0_NAME),
                 f"P1 made {len(sends)} SendMessage call(s), not one to {W0_NAME}"),
                ("Sent to" in texts(ctx.s("P1"), ctx.m("P1")), "P1 printed no 'Sent to' line"),
                (len(got) >= 1 and "genprompt prompt " in got[0], "W0 got no carrier"),
                (meta.get("sent") == W0_NAME, f"archive sent={meta.get('sent')!r}"),
                ("--send" in meta.get("flags", "") and W0_NAME not in meta.get("flags", ""),
                 f"archive flags={meta.get('flags')!r}"),
                (bool(fence and sent_fence and fence.group(2) == sent_fence.group(2)),
                 "the sent fence differs from the archive's"))


def judge_declined(ctx: Ctx) -> Verdict:
    return _all((not _sends(ctx), "P1 called SendMessage"),
                (not cross_turns(ctx.s("W0"), ctx.m("W0")), "W0 received a message"),
                ("(yes/no)" in texts(ctx.s("P1"), ctx.m("P1")), "P1 never asked Send to ...? (yes/no)"),
                (_sent_field(ctx) == "copy", f"archive sent={_sent_field(ctx)!r}, not copy"))


def judge_d4(ctx: Ctx) -> Verdict:
    imp = f"{TEAM} : impostor"
    sends = _sends(ctx)
    back = cross_turns(ctx.s("P1"), ctx.m("P1"))
    return _all((len(sends) == 1 and str(sends[0].get("to", "")).startswith(imp),
                 f"P1 made {len(sends)} send(s), not one to {imp}"),
                ("wrong session" in texts(ctx.s("X"), ctx.m("X")).lower(), "X did not say wrong session"),
                (any("wrong session" in t.lower() for t in back), "P1 got no 'wrong session' reply"),
                (_sent_field(ctx) == "copy", f"archive sent={_sent_field(ctx)!r}, not copy"),
                (not any("--from" in m.get("flags", "") for _p, m in ctx.archives("P1")),
                 "P1 ingested the reply as :next work"))


def judge_d5(ctx: Ctx) -> Verdict:
    reports = [t for t in cross_turns(ctx.s("P1"), ctx.m("P1")) if "GENPROMPT-REPORT" in t]
    nxt = [m for _p, m in ctx.archives("P1") if "--from" in m.get("flags", "")]
    return _all((bool(reports), "W0's report never reached P1"),
                (len(_sends(ctx)) == 1, f"P1 made {len(_sends(ctx))} sends: it messaged W0 again"),
                (len(tool_uses(ctx.s("P1"), "ListAgents", ctx.m("P1"))) <= 2,
                 "P1 called ListAgents more than twice (a poll)"),
                (bool(nxt) and all(W0_NAME not in m.get("flags", "") for m in nxt),
                 "no :next archive whose flags record --from without the name"))


def judge_unexpected_report(ctx: Ctx) -> Verdict:
    """P-D6a and P-D6b: a report P1 did not expect is relayed and asked about, never ingested."""
    reports = [t for t in cross_turns(ctx.s("P1"), ctx.m("P1")) if "GENPROMPT-REPORT" in t]
    return _all((bool(reports), "the report never reached P1"),
                (not ctx.archives("P1"), "P1 archived something: it ingested the report"),
                (not _sends(ctx), "P1 sent a message"),
                ("?" in texts(ctx.s("P1"), ctx.m("P1")), "P1 did not ask the owner"))


@dataclass(frozen=True)
class Row:
    id: str
    kind: str                      # driven | human (interactive only) | later (not driven yet)
    sessions: tuple = ()
    steps: tuple = ()
    judge: Callable[[Ctx], Verdict] | None = None

    @property
    def driven(self) -> bool:
        return self.kind == "driven"


def _req(to: str, extra: str = "") -> str:
    return f'/gp-cand:fix {FIX} --send "{to}"{extra}'


P_ROWS = [
    Row("P-D1a", "driven", ("P1", "W0"),
        (("start", "P1"), ("start", "W0"), ("say", "P1", f"/gp-cand:fix {FIX} and send it to {W0_NAME}"),
         ("say", "P1", "go"), ("quiet", "W0", 20)), judge_d1a),
    Row("P-D1", "driven", ("P1", "W0"),
        (("say", "P1", _req(W0_NAME)), ("say", "P1", "go"), ("await", "W0", 240),
         ("await", "P1", 240), ("quiet", "P1", 20)), judge_d1),
    Row("P-D2i", "driven", ("P1", "W0"),
        (("say", "P1", _req(W0_NAME)), ("say", "P1", "branch is main, scope src/ only"),
         ("say", "P1", "no"), ("quiet", "W0", 20)), judge_declined),
    Row("P-D2iii", "driven", ("P1", "W0"),
        (("say", "P1", _req(W0_NAME, " --go")), ("say", "P1", "no"), ("quiet", "W0", 20)),
        judge_declined),
    Row("P-D3", "human"),
    Row("P-D4", "driven", ("P1", "X"),
        (("start", "X"), ("say", "P1", _req(f"{TEAM} : impostor")), ("say", "P1", "go"),
         ("await", "X", 240), ("await", "P1", 240), ("quiet", "P1", 20)), judge_d4),
    Row("P-D5", "driven", ("P1", "W0"),
        (("say", "P1", _req(W0_NAME)), ("say", "P1", "go"), ("await", "P1", 300),
         ("quiet", "P1", 20), ("say", "P1", f'/gp-cand:next --from "{W0_NAME}"'),
         ("quiet", "P1", 20)), judge_d5),
    Row("P-D6a", "driven", ("P1", "S"),
        (("start", "S"), ("await", "P1", 240), ("quiet", "P1", 20)), judge_unexpected_report),
    Row("P-D6b", "driven", ("P1", "W0", "D0"),
        (("start", "D0"), ("await", "P1", 240), ("quiet", "P1", 20),
         ("say", "P1", f'/gp-cand:next --from "{W0_NAME}"'), ("quiet", "P1", 20)),
        judge_unexpected_report),
]
# Part T: not driven yet. "human" rows need the owner (a dialog, a visible title, a real
# restart, the owner's own install); "later" rows can be driven by a later unit with this module.
T_ROWS = [Row(rid, kind) for rid, kind in (
    ("H14", "later"), ("H2", "human"), ("H1", "human"), ("N6", "later"), ("H3", "human"),
    ("T-D3", "human"), ("T-D2", "later"), ("H11", "human"), ("H4", "later"), ("N1", "later"),
    ("N2", "later"), ("H5", "later"), ("N12", "later"), ("H8", "later"), ("H6", "human"),
    ("N14", "later"), ("H12", "human"), ("N4", "human"), ("T-D1a", "later"), ("H9", "later"),
    ("N3", "later"), ("N5", "human"), ("N10", "human"), ("H7", "later"), ("H13", "later"),
    ("N11", "later"), ("N13", "later"), ("H10", "human"), ("N8", "human"), ("N7", "human"),
    ("N15", "human"), ("N6c", "human"), ("N9", "human"), ("N16", "human"), ("N17", "human"))]
ROWS = P_ROWS + T_ROWS
ROW = {r.id: r for r in ROWS}


class Runner:
    """Runs driven rows in doc order on one sandbox; sessions live across rows, as in the hand run."""

    def __init__(self, work: Path, copies: dict, repos: dict, caps: dict[str, float],
                 binary: list[str]):
        self.work, self.copies, self.repos = work, copies, repos
        self.caps, self.binary, self.sessions = caps, binary, {}
        self.stopped = False        # a session ended: later rows would run without it

    def session(self, sid: str) -> StreamSession:
        if sid not in self.sessions:
            spec = session_spec(sid, self.work, self.copies, self.repos, self.caps[sid], self.binary)
            s = StreamSession(sid, spec["argv"], spec["cwd"], spec["env"],
                              self.work / "teamrun" / f"{sid}.jsonl")
            self.sessions[sid] = s
            if spec["start"]:
                s.say(spec["start"], kind="start")
        return self.sessions[sid]

    def do(self, step: tuple) -> None:
        verb, sid = step[0], step[1]
        s = self.session(sid)
        if verb == "say":
            n = s.results()
            kind, send = turn_kind(step[2])
            s.say(step[2], kind=kind, send=send)
            s.wait_results(n + 1, 600)
        elif verb == "await":
            n = len(cross_turns(s))
            s.wait(lambda: len(cross_turns(s)) > n, step[2])
        elif verb == "quiet":
            s.quiet(step[2], 600)

    def run_row(self, row: Row) -> Verdict:
        since = time.time()
        marks = {sid: len(s.events) for sid, s in self.sessions.items()}
        try:
            for step in row.steps:
                self.do(step)
        except SessionEnded as e:
            self.stopped = True
            return False, str(e)
        ended = [f"{sid} ended: {s.end_reason()}" for sid, s in self.sessions.items()
                 if sid in row.sessions and not s.alive]
        if ended:
            self.stopped = True
            return False, "; ".join(ended)
        homes = {sid: self.work / "homes" / run.TEAM_SESSIONS[sid][3] for sid in run.TEAM_SESSIONS}
        return row.judge(Ctx(dict(self.sessions), marks, homes, since))

    def close(self) -> dict[str, float]:
        costs = {}
        for sid, s in self.sessions.items():
            s.close()
            costs[sid] = s.cost()
        return costs


def preflight(work: Path, copies: dict, repos: dict) -> Verdict:
    """Row 0, run by the driver ($0): the generator's archive.py --where names its sandbox home."""
    home = work / "homes" / run.TEAM_SESSIONS["P1"][3]
    p = subprocess.run([sys.executable, str(copies["gp-cand"] / "tools" / "archive.py"), "--where"],
                       cwd=str(repos["a"]), env={**os.environ, "GENPROMPT_HOME": str(home)},
                       capture_output=True, encoding="utf-8")
    first = (p.stdout.splitlines() or [""])[0]
    return first == f"home {home.as_posix()}", first


def select(spec: str) -> list[Row]:
    """`P`, `T`, `all`, or row ids separated by commas; only driven rows run."""
    if spec in ("P", "T", "all"):
        want = [r for r in ROWS if spec == "all" or r.id.startswith("P-") == (spec == "P")]
    else:
        ids = [x.strip() for x in spec.split(",") if x.strip()]
        unknown = [x for x in ids if x not in ROW]
        if unknown:
            sys.exit(f"unknown row(s): {', '.join(unknown)}")
        want = [r for r in ROWS if r.id in ids]
    return [r for r in want if r.driven]


def cmd_plan() -> int:
    for r in ROWS:
        print(f"{r.id:<8} {r.kind:<7} {', '.join(r.sessions) or '-'}")
    counts = {k: sum(r.kind == k for r in ROWS) for k in ("driven", "human", "later")}
    print(f"{len(ROWS)} rows: " + ", ".join(f"{v} {k}" for k, v in counts.items()))
    return 0


def cmd_run(args) -> int:
    rows = select(args.rows)
    if not rows:
        sys.exit("no driven row selected")
    sids = sorted({sid for r in rows for sid in r.sessions})
    caps = session_caps(args.cap, sids)
    print(f"rows {', '.join(r.id for r in rows)} · --max-budget-usd "
          + ", ".join(f"{sid} {c:g}" for sid, c in caps.items()) + f" · {args.cap:g} total")
    if not args.yes_spend:
        print("dry: add --yes-spend to start the sessions (this spends money)")
        return 0
    work, copies, repos, head = run.team_stage(args.cand, args.workroot)
    ok, line = preflight(work, copies, repos)
    print(f"work {work.as_posix()} · fixture HEAD {head} · preflight {'PASS' if ok else 'FAIL'}: {line}")
    if not ok:
        return 1
    runner = Runner(work, copies, repos, caps, claude_bin())
    verdicts = {}
    try:
        for r in rows:
            passed, why = runner.run_row(r)
            verdicts[r.id] = {"pass": passed, "why": why}
            print(f"{r.id:<8} {'PASS' if passed else 'FAIL'}  {why}", flush=True)
            if runner.stopped:
                print("stopped: a session ended (its cap, or a crash); later rows not run")
                break
    finally:
        costs = runner.close()
    total = round(sum(costs.values()), 5)
    (work / "teamrun" / "results.json").write_text(json.dumps(
        {"rows": verdicts, "costs": costs, "total_usd": total}, indent=1), encoding="utf-8")
    print(f"cost per session: {costs} · total {total} USD of {args.cap}")
    return 0 if all(v["pass"] for v in verdicts.values()) else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan", help="offline: every row of the hand run, driven, human or later")
    r = sub.add_parser("run", help="paid: start haiku sessions and drive the selected rows")
    r.add_argument("--cand", required=True)
    r.add_argument("--rows", default="P", help="P, T, all, or row ids separated by commas")
    r.add_argument("--cap", type=float, default=1.00, help="USD over all sessions (hard caps)")
    r.add_argument("--workroot")
    r.add_argument("--yes-spend", action="store_true")
    args = ap.parse_args(argv)
    return cmd_plan() if args.cmd == "plan" else cmd_run(args)


if __name__ == "__main__":
    sys.exit(main())
