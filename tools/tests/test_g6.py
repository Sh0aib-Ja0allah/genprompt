"""tools/g6.py: a run must leave the tree as it found it (K-2, 1.11.1).

G6 promises to write nothing. A gate that leaves a file behind (evals/__pycache__/stage.*.pyc did,
1.11.0 audit) turns the run red, and the new files are named. The gates here are stand-ins in a
temporary git repo: the real ones are G6 itself.
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import ROOT  # noqa: E402


def load_g6():
    spec = importlib.util.spec_from_file_location("g6_under_test", ROOT / "tools" / "g6.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def git(cwd: Path, *a: str) -> None:
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *a], cwd=cwd,
                   check=True, capture_output=True)


class TreeUnchanged(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.repo = Path(self._tmp.name) / "repo"
        self.repo.mkdir()
        (self.repo / ".gitignore").write_text("__pycache__/\n*.pyc\n", encoding="utf-8")
        (self.repo / "kept.txt").write_text("tracked\n", encoding="utf-8")
        (self.repo / "old.pyc").write_bytes(b"there before the run")
        git(self.repo, "init", "-q")
        git(self.repo, "add", ".gitignore", "kept.txt")
        git(self.repo, "commit", "-q", "-m", "seed")
        self.g6 = load_g6()
        self.g6.ROOT = self.repo

    def tearDown(self):
        self._tmp.cleanup()

    def test_tree_files_lists_untracked_and_ignored_files_one_by_one(self):
        before = self.g6.tree_files(self.repo)
        self.assertEqual(before, {"old.pyc"})
        (self.repo / "evals" / "__pycache__").mkdir(parents=True)
        (self.repo / "evals" / "__pycache__" / "stage.cpython-312.pyc").write_bytes(b"x")
        (self.repo / "new.txt").write_text("x\n", encoding="utf-8")
        self.assertEqual(self.g6.tree_files(self.repo) - before,
                         {"evals/__pycache__/stage.cpython-312.pyc", "new.txt"})

    def test_tree_files_is_none_outside_a_git_repo(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            self.assertIsNone(self.g6.tree_files(Path(d)))

    def stand_in_gates(self, leak: str | None):
        py, J = sys.executable, self.g6.Job
        say = "print('Summary: 0 ERROR, 0 WARN')"
        write = (f"open({leak!r}, 'w').write('x'); " if leak else "") + say
        return [J("build_shims", "build_shims", [py, "-c", "print('commands: ok')"]),
                J("doctor", "doctor", [py, "-c", write]),
                J("tools/tests", "tools", [py, "-c", "print('Ran 1 test in 0.0s')"]),
                J("evals/lint", "lint", [py, "-c", "print('Ran 1 test in 0.0s')"]),
                J("build_cases", "cases", [py, "-c", "print('0 drifted')"]),
                J("validate", "validate", [py, "-c", "print('ok')"])]

    def run_main(self, gates) -> tuple[int, str]:
        self.g6.jobs = lambda: gates
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = self.g6.main(["--jobs", "2"])
        return code, buf.getvalue()

    def test_a_clean_run_is_green(self):
        # the control: the stand-ins alone are green, so the next test is red for its file only
        code, out = self.run_main(self.stand_in_gates(None))
        self.assertEqual(code, 0, out)
        self.assertIn("ok    tree", out)
        self.assertIn("G6 green in", out)

    def test_a_gate_that_leaves_a_file_turns_g6_red_and_names_it(self):
        code, out = self.run_main(self.stand_in_gates("leak.pyc"))
        self.assertEqual(code, 1, out)
        self.assertIn("FAIL  tree", out)
        self.assertIn("leak.pyc", out)
        self.assertNotIn("old.pyc", out)               # there before the run: not the run's
        self.assertIn("G6 RED in", out)

    def test_times_lists_every_process_slowest_first(self):
        self.g6.jobs = lambda: self.stand_in_gates(None)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(self.g6.main(["--jobs", "1", "--times"]), 0)
        rows = [ln for ln in buf.getvalue().splitlines() if ln.startswith("time ")]
        self.assertEqual(len(rows), 6, buf.getvalue())
        secs = [float(ln.split()[1]) for ln in rows]
        self.assertEqual(secs, sorted(secs, reverse=True))


if __name__ == "__main__":
    unittest.main()
