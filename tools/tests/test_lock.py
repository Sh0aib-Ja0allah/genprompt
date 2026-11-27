"""BU-02: the shared write lock (doctor.file_lock) and archive.py's shard write under it. Every
write goes to a temporary folder or a temporary GENPROMPT_HOME, never to ~/.genprompt."""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import FIXTURES, ROOT  # noqa: E402

TOOLS = ROOT / "tools"
BODY = (FIXTURES / "lint" / "2026-10-07-slice-s02-lint-pass.md").read_text(encoding="utf-8").split("\n", 1)[1]


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


DOC = load(TOOLS / "doctor.py", "doctor_lock_test")


def parts(slug: str) -> dict:
    return {"key": "lock-demo", "repo": "lock-demo", "path": "/srv/repos/lock-demo",
            "date": "2026-10-07", "archetype": "D", "follows": "-", "slug": slug,
            "task": f"Slice {slug}: lock test", "flags": "-", "via": "cwd", "lock": "accepted",
            "body": BODY}


# One worker process: archives its own prompts into the one shared shard. The shard read is slowed
# by 20 ms (a slow disk), which widens the read-to-write window: a lock that does not cover the read
# loses rows every run, one that covers read and write loses none.
WORKER = """
import importlib.util, io, contextlib, sys, time
spec = importlib.util.spec_from_file_location("archive_worker", sys.argv[1])
archive = importlib.util.module_from_spec(spec)
spec.loader.exec_module(archive)
real = archive.new_shard_text
def slow(*a, **k):
    out = real(*a, **k)
    time.sleep(0.02)
    return out
archive.new_shard_text = slow
bad = 0
for src in sys.argv[2:]:
    with contextlib.redirect_stdout(io.StringIO()):
        bad += archive.main([src]) not in (0, 1)
sys.exit(1 if bad else 0)
"""


class FileLockUnit(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.lock = Path(self._tmp.name) / "state" / "events.lock"

    def tearDown(self):
        self._tmp.cleanup()

    def test_permission_error_on_create_counts_as_busy(self):
        real_open, calls = os.open, []

        def flaky(path, flags, *a):
            calls.append(path)
            if len(calls) <= 2:
                raise PermissionError(13, "being deleted")      # what Windows raises (measured)
            return real_open(path, flags, *a)

        with mock.patch.object(DOC.os, "open", flaky):
            with DOC.file_lock(self.lock, wait=5) as held:
                self.assertTrue(held.exists())
        self.assertEqual(len(calls), 3)
        self.assertFalse(self.lock.exists())

    def test_stale_lock_older_than_60s_is_broken_with_a_warning(self):
        self.lock.parent.mkdir(parents=True)
        self.lock.write_text("99999 0\n", encoding="ascii")
        old = time.time() - 120
        os.utime(self.lock, (old, old))
        said = []
        with DOC.file_lock(self.lock, wait=1, warn=said.append):
            self.assertIn(str(os.getpid()), self.lock.read_text(encoding="ascii"))
        self.assertEqual(len(said), 1)
        self.assertIn("broke a stale lock", said[0])

    def test_busy_lock_times_out_and_writes_nothing(self):
        self.lock.parent.mkdir(parents=True)
        self.lock.write_text("4242 1.0\n", encoding="ascii")    # a live holder (fresh mtime)
        t0 = time.monotonic()
        with self.assertRaises(DOC.LockTimeout):
            with DOC.file_lock(self.lock, wait=0.2):
                self.fail("entered a lock someone else holds")
        self.assertGreaterEqual(time.monotonic() - t0, 0.2)
        self.assertEqual(self.lock.read_text(encoding="ascii"), "4242 1.0\n")   # holder's lock kept

    def test_lock_released_on_exception(self):
        with self.assertRaises(ValueError):
            with DOC.file_lock(self.lock):
                self.assertTrue(self.lock.exists())
                raise ValueError("boom inside the hold")
        self.assertFalse(self.lock.exists())
        with DOC.file_lock(self.lock, wait=0.2):              # free again at once
            pass


class ArchiveUnderLock(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.home = Path(self._tmp.name) / "home"
        self.shard = self.home / "generated-prompts" / "by-repo" / "lock-demo.tsv"

    def tearDown(self):
        self._tmp.cleanup()

    def write_parts(self, slug: str) -> str:
        src = Path(self._tmp.name) / f"{slug}.json"
        src.write_text(json.dumps(parts(slug)), encoding="utf-8")
        return str(src)

    def rows(self) -> list[str]:
        return [ln for ln in self.shard.read_text(encoding="utf-8").splitlines()
                if ln.strip() and not ln.startswith("#")]

    def test_two_processes_lose_no_update(self):
        # Two writers archive into one shard at once. archive.py reads the shard, then rewrites it
        # (new_shard_text, then write_text); with the read outside the lock a row is lost.
        n = 25
        jobs = [[self.write_parts(f"w{w}-{i:02d}") for i in range(n)] for w in (1, 2)]
        env = dict(os.environ, GENPROMPT_HOME=str(self.home), PYTHONDONTWRITEBYTECODE="1",
                   PYTHONIOENCODING="utf-8")
        procs = [subprocess.Popen([sys.executable, "-c", WORKER, str(TOOLS / "archive.py"), *job], env=env)
                 for job in jobs]
        codes = [p.wait(timeout=300) for p in procs]
        self.assertEqual(codes, [0, 0])
        slugs = sorted(r.split(" | ")[2] for r in self.rows())
        self.assertEqual(slugs, sorted(f"w{w}-{i:02d}" for w in (1, 2) for i in range(n)))

    def test_archive_shard_write_holds_the_lock(self):
        archive = load(TOOLS / "archive.py", "archive_lock_test")
        lock = self.shard.with_name(self.shard.name + ".lock")
        seen, real = [], archive.new_shard_text

        def spy(*a, **k):
            seen.append(lock.exists())
            return real(*a, **k)

        src = self.write_parts("held")
        with mock.patch.dict(os.environ, {"GENPROMPT_HOME": str(self.home)}), \
                mock.patch.object(archive, "new_shard_text", spy), \
                mock.patch.object(archive, "say", lambda *_a, **_k: None):
            code = archive.main([src])
        self.assertEqual(code, 0)
        self.assertTrue(seen and seen[-1], f"the shard was not re-read under the lock: {seen}")
        self.assertEqual(len(self.rows()), 1)
        self.assertFalse(lock.exists())
