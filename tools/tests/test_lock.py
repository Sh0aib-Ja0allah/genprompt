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
        bad += archive.main([src]) != 0
sys.exit(1 if bad else 0)
"""

# An unremovable stale lock must still end in LockTimeout, not a busy loop (run in a subprocess, so a
# spin is caught by the timeout instead of hanging the suite).
SPIN = """
import importlib.util, os, sys, time
from pathlib import Path
spec = importlib.util.spec_from_file_location("doctor_spin", sys.argv[1])
doctor = importlib.util.module_from_spec(spec); spec.loader.exec_module(doctor)
lock = Path(sys.argv[2]); lock.parent.mkdir(parents=True, exist_ok=True)
lock.write_text("99999 0\\n", encoding="ascii"); old = time.time() - 600; os.utime(lock, (old, old))
real = Path.unlink
def stuck(self, *a, **k):
    if self == lock:
        raise PermissionError(13, "held open by another program")
    return real(self, *a, **k)
Path.unlink = stuck
try:
    with doctor.file_lock(lock, wait=0.3, warn=lambda m: None):
        print("ENTERED")
except doctor.LockTimeout as exc:
    print("TIMEOUT", exc)
"""


class FileLockUnit(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.lock = Path(self._tmp.name) / "state" / "events.lock"

    def tearDown(self):
        self._tmp.cleanup()

    def stale(self) -> None:
        self.lock.parent.mkdir(parents=True, exist_ok=True)
        self.lock.write_text("99999 0\n", encoding="ascii")
        old = time.time() - 600
        os.utime(self.lock, (old, old))

    def test_two_breakers_of_one_stale_lock_never_both_hold_it(self):
        # BU-25 B-1: B stats the stale lock; before B acts, A breaks it and takes a fresh one. B must
        # not then delete A's fresh lock on the strength of its earlier stat.
        self.stale()
        a = DOC.file_lock(self.lock, wait=5, warn=lambda m: None)
        b = DOC.file_lock(self.lock, wait=0.3, warn=lambda m: None)
        real_stat, state = Path.stat, {"a_in": False, "a_text": None}

        def stat_then_a_runs(path, *args, **kw):
            st = real_stat(path, *args, **kw)
            if path == self.lock and not state["a_in"]:
                state["a_in"] = True
                a.__enter__()                                  # A breaks L0 and holds L1
                state["a_text"] = self.lock.read_text(encoding="ascii")
            return st                                          # B keeps the stale L0 stat

        with mock.patch.object(Path, "stat", stat_then_a_runs):
            with self.assertRaises(DOC.LockTimeout):
                with b:
                    self.fail("B holds the lock while A holds it too")
        self.assertEqual(self.lock.read_text(encoding="ascii"), state["a_text"])   # A's lock survived
        a.__exit__(None, None, None)
        self.assertFalse(self.lock.exists())

    def test_unremovable_stale_lock_times_out_instead_of_spinning(self):
        # BU-25 S-1: when the stale lock cannot be removed, the wait must still end.
        proc = subprocess.run([sys.executable, "-c", SPIN, str(TOOLS / "doctor.py"), str(self.lock)],
                              capture_output=True, encoding="utf-8", timeout=20, check=False)
        self.assertIn("TIMEOUT", proc.stdout, proc.stdout + proc.stderr)

    def test_a_holder_past_the_stale_limit_does_not_delete_the_next_holders_lock(self):
        # BU-25 N-1: release unlinks only the lock this holder wrote.
        first = DOC.file_lock(self.lock, wait=1, warn=lambda m: None)
        first.__enter__()
        old = time.time() - 600
        os.utime(self.lock, (old, old))                        # the first holder hung past 60 s
        with DOC.file_lock(self.lock, wait=1, warn=lambda m: None):
            mine = self.lock.read_text(encoding="ascii")
            first.__exit__(None, None, None)                   # the late holder lets go
            self.assertTrue(self.lock.exists())
            self.assertEqual(self.lock.read_text(encoding="ascii"), mine)
        self.assertFalse(self.lock.exists())

    def test_a_lock_replaced_between_the_age_read_and_the_unlink_survives(self):
        # BU-31 N-1: the stale holder lets go and the next holder takes the lock after the breaker
        # read the age; the breaker must see the text changed and leave the fresh lock alone.
        self.stale()
        fl = DOC.file_lock(self.lock, warn=lambda m: None)
        real = DOC.FileLock._age

        def age_then_replace(inst, now):
            age = real(inst, now)
            self.lock.unlink()
            self.lock.write_text("4242 fresh\n", encoding="ascii")
            return age

        with mock.patch.object(DOC.FileLock, "_age", age_then_replace):
            self.assertFalse(fl._break_stale())
        self.assertEqual(self.lock.read_text(encoding="ascii"), "4242 fresh\n")
        self.assertFalse(self.lock.with_name(self.lock.name + ".break").exists())

    def test_two_holders_in_one_clock_tick_still_release_only_their_own_lock(self):
        # time.time() ticks every 15.6 ms on Windows: a token of pid and time alone was the same
        # for two holders in one process, and the late one deleted the next holder's lock.
        with mock.patch("time.time", return_value=1796025600.0):
            self.test_a_holder_past_the_stale_limit_does_not_delete_the_next_holders_lock()

    def test_a_lock_that_cannot_be_created_says_so(self):
        # BU-25 N-3: no lock file and still no way in is "cannot create", not "busy".
        def refuse(path, flags, *a):
            raise PermissionError(13, "folder is read-only")
        with mock.patch.object(DOC.os, "open", refuse):
            with self.assertRaises(DOC.LockTimeout) as ctx:
                with DOC.file_lock(self.lock, wait=0.1):
                    pass
        self.assertIn("cannot create", str(ctx.exception))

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

    def test_the_shard_row_check_reads_under_the_lock(self):
        # Under load a parallel writer's write_text (truncate, then write) could be read half done
        # by the row check after the lock was let go: "the row does not parse back", a false FAIL.
        # Here any shard read outside the lock sees what such a read would: an empty file, and is
        # counted. BU-50b (Reviewer N-1): a real archive reads the shard only in the hold, its
        # first read too, so the shard is seeded with a row (new_shard_text reads only a shard
        # that exists) and no read outside the lock is allowed.
        archive = load(TOOLS / "archive.py", "archive_check_lock_test")
        lock = self.shard.with_name(self.shard.name + ".lock")
        real = Path.read_text
        outside = []

        def torn_outside_the_lock(path, *a, **k):
            if path == self.shard and not lock.exists():
                outside.append(path.name)
                return ""
            return real(path, *a, **k)

        seed, src = self.write_parts("seed"), self.write_parts("checked")
        with mock.patch.dict(os.environ, {"GENPROMPT_HOME": str(self.home)}), \
                mock.patch.object(archive, "say", lambda *_a, **_k: None):
            self.assertEqual(archive.main([seed]), 0)
        with mock.patch.dict(os.environ, {"GENPROMPT_HOME": str(self.home)}), \
                mock.patch.object(Path, "read_text", torn_outside_the_lock), \
                mock.patch.object(archive, "say", lambda *_a, **_k: None):
            code = archive.main([src])
        self.assertEqual(code, 0)
        self.assertEqual(outside, [], "a real archive read the shard outside the lock")
        self.assertEqual(len(self.rows()), 2)
        self.assertFalse(lock.exists())

    def test_a_busy_shard_lock_is_archived_with_errors_and_adds_no_row(self):
        # BU-25 S-2: the lock-timeout path of archive.py: exit 1, the FAIL line, the file written,
        # no row added, and the --replace advice (there is a file to fix).
        import functools
        archive = load(TOOLS / "archive.py", "archive_timeout_test")
        lock = self.shard.with_name(self.shard.name + ".lock")
        lock.parent.mkdir(parents=True)
        lock.write_text("4242 1.0\n", encoding="ascii")          # a live holder
        said = []
        src = self.write_parts("busy")
        quick = functools.partial(archive.doctor.file_lock, wait=0.2)
        with mock.patch.dict(os.environ, {"GENPROMPT_HOME": str(self.home)}), \
                mock.patch.object(archive.doctor, "file_lock", quick), \
                mock.patch.object(archive, "say", lambda m="": said.append(m)):
            code = archive.main([src])
        self.assertEqual(code, 1)
        self.assertTrue(any(m.startswith("FAIL  shard-lock           ") for m in said), said)
        self.assertTrue(any("the shard row was not written" in m and "--replace" in m for m in said), said)
        self.assertTrue((self.home / "generated-prompts" / "lock-demo" / "2026-10-07-slice-busy.md").is_file())
        self.assertFalse(self.shard.exists())
        self.assertEqual(lock.read_text(encoding="ascii"), "4242 1.0\n")

    # BU-50c: a lone 0x80 byte, as a cut multibyte character leaves it; the shard never decodes.
    UNREADABLE = (b"# genprompt shard: lock-demo\n# schema: v3\n"
                  b"2026-10-06 | D | old | 2026-10-06-slice-old.md | caf\x80 cut\n")

    def run_on_an_unreadable_shard(self, slug: str, *flags: str) -> tuple[int, list[str], Path]:
        archive = load(TOOLS / "archive.py", f"archive_unreadable_{slug}")
        self.shard.parent.mkdir(parents=True, exist_ok=True)
        self.shard.write_bytes(self.UNREADABLE)
        said, src = [], self.write_parts(slug)
        with mock.patch.dict(os.environ, {"GENPROMPT_HOME": str(self.home)}), \
                mock.patch.object(archive, "say", lambda m="": said.append(m)):
            code = archive.main([src, *flags])
        return code, said, self.home / "generated-prompts" / "lock-demo" / f"2026-10-07-slice-{slug}.md"

    def assert_nothing_archived(self, code: int, said: list[str]) -> None:
        self.assertEqual(code, 2, said)
        line = f"NOT ARCHIVED: the shard {self.shard} is not valid UTF-8 or cannot be read"
        self.assertTrue(any(m.startswith(line) and "Fix or move that file" in m for m in said), said)
        self.assertEqual(self.shard.read_bytes(), self.UNREADABLE)
        self.assertFalse(self.shard.with_name(self.shard.name + ".lock").exists())

    def test_an_unreadable_shard_archives_nothing(self):
        for flags in ((), ("--dry-run",)):
            code, said, target = self.run_on_an_unreadable_shard("unread", *flags)
            self.assert_nothing_archived(code, said)
            self.assertFalse(target.exists(), flags)

    def test_an_unreadable_shard_keeps_the_old_record_on_replace(self):
        target = self.home / "generated-prompts" / "lock-demo" / "2026-10-07-slice-kept.md"
        target.parent.mkdir(parents=True)
        target.write_bytes(b"the old record\n")
        code, said, _ = self.run_on_an_unreadable_shard("kept", "--replace")
        self.assert_nothing_archived(code, said)
        self.assertEqual(target.read_bytes(), b"the old record\n")

    def test_a_busy_shard_says_busy_and_archives_nothing(self):
        # BU-50d: another program holding the shard open (a Windows PermissionError on the read) is
        # busy, not broken: its own line, the same exit 2, and nothing written.
        seeded = (b"# genprompt shard: lock-demo\n# schema: v3\n"
                  b"2026-10-06 | D | old | 2026-10-06-slice-old.md | old\n")
        self.shard.parent.mkdir(parents=True)
        self.shard.write_bytes(seeded)
        lock = self.shard.with_name(self.shard.name + ".lock")
        target = self.home / "generated-prompts" / "lock-demo" / "2026-10-07-slice-held.md"
        real = Path.read_text

        def held_open(path, *a, **k):
            if path == self.shard:
                raise PermissionError(13, "The process cannot access the file", str(path))
            return real(path, *a, **k)

        line = (f"NOT ARCHIVED: the shard {self.shard} is in use by another program (PermissionError), "
                "so nothing was written. Close what holds it, then re-run.")
        for flags in ((), ("--dry-run",)):
            archive = load(TOOLS / "archive.py", "archive_busy_shard")
            said, src = [], self.write_parts("held")
            with mock.patch.dict(os.environ, {"GENPROMPT_HOME": str(self.home)}), \
                    mock.patch.object(Path, "read_text", held_open), \
                    mock.patch.object(archive, "say", lambda m="": said.append(m)):
                code = archive.main([src, *flags])
            self.assertEqual(code, 2, (flags, said))
            self.assertIn(line, said, flags)
            self.assertFalse(target.exists(), flags)
            self.assertEqual(self.shard.read_bytes(), seeded)
            self.assertFalse(lock.exists())
