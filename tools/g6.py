"""G6 in one command, for local runs: the six gates CI runs, at once.

    python tools/g6.py            run them all; exit 1 if any gate is red
    python tools/g6.py --jobs 4   at most 4 processes at a time (default: the CPU count)
    python tools/g6.py --times    also list each process's wall time, slowest first

The gates are the commands CI runs (.github/workflows/ci.yml) and CONTRIBUTING.md names, each run
unchanged as its own process from the repo root: build_shims --check, doctor --suite, the
tools/tests and evals/lint suites (one `unittest discover -p <module>` process per test_*.py
module, so the modules run side by side; the slowest few split by test name, SHARDS), build_cases
--check and `claude plugin validate .`. Each gate's own figure is
printed (a red gate's full output too), then one summary line. Green is what G6 means: every gate
exits 0 and doctor reports 0 ERROR and 0 WARN. CI keeps the serial commands; this runner only
saves wall time on a contributor's machine. It writes nothing; PYTHONDONTWRITEBYTECODE is set for
the gates it starts, so parallel runs never race on .pyc files; each gate's output goes to an
unnamed temp file. A gate that writes anyway turns the run red: every file `git status` shows
after the run that it did not show before (untracked and ignored ones included), and every changed
tracked file whose content the run rewrote, is named (K-2, R-k L2, 1.11.1). `--times`
lists every process's own wall time, slowest first. Standard library only.
"""
from __future__ import annotations

import argparse
import ast
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tools" / "tests"
# The slowest modules start first, so the longest one bounds the wall time and the rest fill in
# around it; any module not named here follows, largest file first. K-3 (1.11.1): the order is
# measured (`--times`, 12-16), slowest first; the 1.10 list started small modules ahead of
# test_hooks and the eval-lint giants.
SLOW_FIRST = ("test_hooks", "test_team", "test_archive", "test_standin_guard", "test_teamrun",
              "test_cp9", "test_structural")
# K-3 (1.11.1): one module in one process left seven cores idle for the last ten minutes while
# test_hooks (one class, 106 tests) ran alone. A module named here runs as that many processes:
# its test method names (read with ast, never imported) are dealt out in file order, and each
# process selects its share with `-k *.<name>`, so every test still runs exactly once, in its
# own class, with its own fixtures.
SHARDS = {"test_hooks": 4, "test_team": 3, "test_archive": 2, "test_standin_guard": 2}


class Job:
    def __init__(self, gate: str, label: str, cmd: list[str]):
        self.gate, self.label, self.cmd = gate, label, cmd
        self.proc: subprocess.Popen | None = None
        self.sink = None
        self.out, self.code, self.secs, self.start = "", None, 0.0, 0.0


def test_methods(path: Path) -> list[str]:
    """The test method names (unittest's `test` prefix) defined in any class of a module, once
    each, in file order. An inherited test keeps its name, so one name selects every copy."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    seen: dict[str, None] = {}
    for cls in (n for n in tree.body if isinstance(n, ast.ClassDef)):
        for f in cls.body:
            if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)) and f.name.startswith("test"):
                seen.setdefault(f.name)
    return list(seen)


def shards(path: Path, n: int) -> list[list[str]]:
    """A module's test names dealt into n shares (none empty); one share means run it whole."""
    names = test_methods(path) if n > 1 else []
    n = min(n, len(names))
    return [names[i::n] for i in range(n)] if n > 1 else [names]


def jobs() -> list[Job]:
    py = sys.executable
    suites = []                                         # (gate, start dir, module file), each module alone
    for gate, rel in (("tools/tests", "tools/tests"), ("evals/lint", "evals/lint")):
        suites += [(gate, rel, p) for p in (ROOT / rel).glob("test_*.py")]
    suites.sort(key=lambda s: (SLOW_FIRST.index(s[2].stem) if s[2].stem in SLOW_FIRST else len(SLOW_FIRST),
                               -s[2].stat().st_size, s[2].name))
    claude = shutil.which("claude")
    out = []
    for gate, rel, p in suites:
        cmd = [py, "-m", "unittest", "discover", "-s", rel, "-p", p.name]
        shares = shards(p, SHARDS.get(p.stem, 1))
        if len(shares) == 1:
            out.append(Job(gate, f"{rel}/{p.name}", cmd))
            continue
        for i, names in enumerate(shares, 1):
            out.append(Job(gate, f"{rel}/{p.name} [{i}/{len(shares)}]",
                           cmd + [a for n in names for a in ("-k", f"*.{n}")]))
    out += [Job("doctor", "doctor --suite", [py, "tools/doctor.py", "--suite"]),
            Job("build_shims", "build_shims --check", [py, "tools/build_shims.py", "--check"]),
            Job("build_cases", "build_cases --check", [py, "evals/build_cases.py", "--check"]),
            Job("validate", "claude plugin validate",
                [claude, "plugin", "validate", "."] if claude else [])]
    return out


def run(all_jobs: list[Job], width: int) -> None:
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    waiting, running = list(all_jobs), []
    while waiting or running:
        while waiting and len(running) < width:
            j = waiting.pop(0)
            j.start = time.perf_counter()
            if not j.cmd:                                   # `claude` is not on PATH
                j.out, j.code = "claude not found on PATH: the plugin validate gate did not run", 127
                continue
            # Output goes to an unnamed temp file, never a pipe: a pipe nobody reads fills up and
            # stalls a verbose gate for good.
            j.sink = tempfile.TemporaryFile()
            j.proc = subprocess.Popen(j.cmd, cwd=ROOT, env=env, stdout=j.sink, stderr=subprocess.STDOUT)
            running.append(j)
        done = [j for j in running if j.proc.poll() is not None]
        if not done:
            time.sleep(0.05)
            continue
        for j in done:
            j.secs = time.perf_counter() - j.start
            j.code = j.proc.returncode
            j.sink.seek(0)
            j.out = j.sink.read().decode("utf-8", errors="replace").replace("\r\n", "\n")
            j.sink.close()
            running.remove(j)


def tree_state(root: Path) -> dict[str, str] | None:
    """Every path `git status` lists under root, one by one, untracked and ignored ones included:
    {path: its status, plus its content hash for a changed tracked file still on disk}, so a file
    already edited before the run and rewritten by it shows too (R-k L2). None when git cannot say
    (no git, or not a work tree). Reads only: `git hash-object` without -w writes no object."""
    def git(*a: str, data: bytes | None = None):
        return subprocess.run(["git", *a], cwd=root, input=data, capture_output=True)
    try:
        r = git("status", "--porcelain=v1", "-z", "--ignored=traditional", "--untracked-files=all")
    except OSError:
        return None
    if r.returncode != 0:
        return None
    fields = iter(r.stdout.decode("utf-8", errors="replace").split("\0"))
    state: dict[str, str] = {}
    for e in fields:
        if len(e) < 4:
            continue
        state[e[3:]] = e[:2]
        if e[0] in "RC":
            next(fields, None)                          # the rename's source path follows
    tracked = [p for p, st in state.items() if st not in ("??", "!!") and (root / p).is_file()]
    if tracked:
        h = git("hash-object", "--stdin-paths", data="\n".join(tracked).encode("utf-8"))
        if h.returncode != 0:
            return None
        for p, digest in zip(tracked, h.stdout.decode("ascii", errors="replace").split()):
            state[p] += " " + digest
    return state


def ran(out: str) -> tuple[int, int]:
    """(tests run, tests skipped) from unittest's closing lines."""
    m = re.search(r"^Ran (\d+) tests? in", out, re.M)
    s = re.search(r"skipped=(\d+)", out)
    return (int(m[1]) if m else 0), (int(s[1]) if s else 0)


def last_line(out: str, pattern: str) -> str:
    hits = [ln.strip() for ln in out.splitlines() if re.search(pattern, ln)]
    return hits[-1] if hits else "(no figure printed)"


def report(all_jobs: list[Job], wall: float, before: dict[str, str] | None = None,
           after: dict[str, str] | None = None, times: bool = False) -> int:
    red: list[str] = []
    by_gate: dict[str, list[Job]] = {}
    for j in all_jobs:
        by_gate.setdefault(j.gate, []).append(j)
    for gate in ("build_shims", "doctor", "tools/tests", "evals/lint", "build_cases", "validate"):
        js = by_gate[gate]
        bad = [j for j in js if j.code != 0]
        if gate == "build_shims":
            fig = "; ".join(last_line(js[0].out, p) for p in (r"^commands:", r"^docs:"))
        elif gate == "doctor":
            fig = last_line(js[0].out, r"^Summary:")
            m = re.search(r"(\d+) ERROR, (\d+) WARN", fig)
            if not m or m[1] != "0" or m[2] != "0":
                bad = bad or js                             # G6 green is 0 ERROR and 0 WARN
        elif gate in ("tools/tests", "evals/lint"):
            n = sum(ran(j.out)[0] for j in js)
            skipped = sum(ran(j.out)[1] for j in js)
            fig = (f"Ran {n} tests ({len(js)} process{'es' if len(js) > 1 else ''}), "
                   + ("OK" if not bad else f"FAILED in {', '.join(j.label for j in bad)}")
                   + (f" (skipped={skipped})" if skipped else ""))
        elif gate == "build_cases":
            fig = last_line(js[0].out, r"drifted")
        else:
            fig = last_line(js[0].out, r"\S") if js[0].out.strip() else "(no output)"
        secs = max(j.secs for j in js)
        print(f"{'FAIL' if bad else 'ok  '}  {gate:12} {secs:6.1f} s  {fig}")
        if bad:
            red.append(gate)
            for j in bad:
                print(f"----- {j.label} (exit {j.code}) -----")
                print(j.out.rstrip())
                print(f"----- end {j.label} -----")
    # K-2 (1.11.1): G6 writes nothing, so the run must leave no new file, ignored ones included
    # (evals/__pycache__/stage.cpython-312.pyc came from a test that turned bytecode back on), and
    # (R-k L2) rewrite, restore or delete no file either.
    if before is None or after is None:
        print("note  tree               git status failed: written files not checked")
    elif before != after:
        new = sorted(set(after) - set(before))
        gone = sorted(set(before) - set(after))
        changed = sorted(p for p in set(before) & set(after) if before[p] != after[p])
        parts = [f"{w} {', '.join(ps)}" for w, ps in (("new:", new), ("rewritten:", changed),
                                                     ("gone:", gone)) if ps]
        print(f"FAIL  tree               {len(new) + len(changed) + len(gone)} file(s) changed by "
              f"the run: {'; '.join(parts)}")
        red.append("tree")
    else:
        print("ok    tree               no file written, rewritten or removed")
    if times:
        for j in sorted(all_jobs, key=lambda j: -j.secs):
            print(f"time {j.secs:7.1f} s  {j.label}")
    if red:
        print(f"G6 RED in {wall:.1f} s: {', '.join(red)}")
        return 1
    print(f"G6 green in {wall:.1f} s: 6 gates, 0 ERROR, 0 WARN, tree unchanged")
    return 0


def main(argv: list[str]) -> int:
    reconfigure = getattr(sys.stdout, "reconfigure", None)
    if callable(reconfigure):                            # gate output carries UTF-8 (validate's tick)
        reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(prog="g6.py", description="Run the six G6 gates at once.")
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 4, help="processes at a time")
    ap.add_argument("--times", action="store_true", help="list each process's wall time")
    a = ap.parse_args(argv)
    all_jobs = jobs()
    before = tree_state(ROOT)
    t = time.perf_counter()
    run(all_jobs, max(1, a.jobs))
    wall = time.perf_counter() - t
    return report(all_jobs, wall, before, tree_state(ROOT), a.times)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
