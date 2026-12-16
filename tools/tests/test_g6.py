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

    def test_tree_state_lists_untracked_and_ignored_files_one_by_one(self):
        before = self.g6.tree_state(self.repo)
        self.assertEqual(set(before), {"old.pyc"})
        (self.repo / "evals" / "__pycache__").mkdir(parents=True)
        (self.repo / "evals" / "__pycache__" / "stage.cpython-312.pyc").write_bytes(b"x")
        (self.repo / "new.txt").write_text("x\n", encoding="utf-8")
        self.assertEqual(set(self.g6.tree_state(self.repo)) - set(before),
                         {"evals/__pycache__/stage.cpython-312.pyc", "new.txt"})

    def test_tree_state_is_none_outside_a_git_repo(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            self.assertIsNone(self.g6.tree_state(Path(d)))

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

    # R-k L2: a gate that rewrites a tracked file is a write too, on a clean or a dirty tree.
    def test_a_gate_that_rewrites_a_tracked_file_turns_g6_red(self):
        code, out = self.run_main(self.stand_in_gates("kept.txt"))
        self.assertEqual(code, 1, out)
        self.assertIn("FAIL  tree", out)
        self.assertIn("kept.txt", out)

    def test_a_dirty_file_rewritten_again_turns_g6_red(self):
        (self.repo / "kept.txt").write_text("edited before the run\n", encoding="utf-8")
        code, out = self.run_main(self.stand_in_gates("kept.txt"))
        self.assertEqual(code, 1, out)
        self.assertIn("kept.txt", out)

    def test_a_dirty_tree_the_run_leaves_alone_is_green(self):
        (self.repo / "kept.txt").write_text("edited before the run\n", encoding="utf-8")
        code, out = self.run_main(self.stand_in_gates(None))
        self.assertEqual(code, 0, out)
        self.assertIn("ok    tree", out)

    def test_times_lists_every_process_slowest_first(self):
        self.g6.jobs = lambda: self.stand_in_gates(None)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(self.g6.main(["--jobs", "1", "--times"]), 0)
        rows = [ln for ln in buf.getvalue().splitlines() if ln.startswith("time ")]
        self.assertEqual(len(rows), 6, buf.getvalue())
        secs = [float(ln.split()[1]) for ln in rows]
        self.assertEqual(secs, sorted(secs, reverse=True))


MINI = '''import unittest


class Base(unittest.TestCase):
    def test_a(self):
        pass

    def test_ab(self):
        pass


class Sub(Base):
    def test_c(self):
        pass


class Other(unittest.TestCase):
    def test_d(self):
        pass

    def helper(self):
        pass
'''


class Shards(unittest.TestCase):
    """K-3 (1.11.1): a sharded module still runs every test exactly once."""

    # R-k L1: against the ids unittest's loader finds (imports only, nothing runs), not a second
    # read of the file: a test from an imported base, a setattr or `test_x = f` is in the loader's
    # list and would be in no share.
    @staticmethod
    def loaded_ids(start: Path, name: str, patterns: list[str] | None = None) -> list[str]:
        loader = unittest.TestLoader()
        loader.testNamePatterns = patterns
        keep = list(sys.path)
        try:
            suite = loader.discover(str(start), pattern=name, top_level_dir=str(start))
        finally:
            sys.path[:] = keep

        def walk(s):
            for t in s:
                yield from walk(t) if isinstance(t, unittest.TestSuite) else [t.id()]
        return list(walk(suite))

    def assert_shares_cover(self, start: Path, name: str, shares: list[list[str]]) -> None:
        whole = self.loaded_ids(start, name)
        self.assertTrue(whole, name)
        got = [i for share in shares for i in self.loaded_ids(start, name, [f"*.{n}" for n in share])]
        self.assertEqual(sorted(got), sorted(whole), name)       # every test once: none lost, none twice

    def test_the_sharded_modules_are_dealt_out_whole_and_once(self):
        g6 = load_g6()
        for stem, n in g6.SHARDS.items():
            path = next(p for d in ("tools/tests", "evals/lint") for p in (ROOT / d).glob(f"{stem}.py"))
            shares = g6.shards(path, n)
            self.assertEqual(len(shares), n, stem)
            self.assertTrue(all(shares), stem)
            self.assert_shares_cover(path.parent, path.name, shares)

    def test_the_cover_check_sees_a_test_the_file_parse_misses(self):
        # the control for the test above: a generated test is found by the loader, not by ast
        g6 = load_g6()
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            mod = Path(d) / "test_gen.py"
            mod.write_text(MINI + "\n\nsetattr(Other, 'test_made', lambda self: None)\n", encoding="utf-8")
            with self.assertRaises(AssertionError):
                self.assert_shares_cover(Path(d), mod.name, g6.shards(mod, 2))

    def test_a_sharded_module_runs_the_same_tests_as_a_whole_one(self):
        g6 = load_g6()
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            root = Path(d)
            (root / "tools" / "tests").mkdir(parents=True)
            (root / "evals" / "lint").mkdir(parents=True)
            (root / "tools" / "tests" / "test_mini.py").write_text(MINI, encoding="utf-8")
            g6.ROOT, g6.SHARDS = root, {"test_mini": 3}
            mine = [j for j in g6.jobs() if j.gate == "tools/tests"]
            self.assertEqual([j.label for j in mine],
                             [f"tools/tests/test_mini.py [{i}/3]" for i in (1, 2, 3)])
            env = dict(__import__("os").environ, PYTHONDONTWRITEBYTECODE="1")
            ids = []
            for j in mine:
                r = subprocess.run(j.cmd + ["-v"], cwd=root, env=env, capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr)
                ids += [ln.split(" ... ")[0] for ln in r.stderr.splitlines() if " ... ok" in ln]
            # test_a's pattern must not also pick test_ab; Sub runs its inherited tests too
            self.assertEqual(sorted(ids), sorted([
                "test_a (test_mini.Base.test_a)", "test_ab (test_mini.Base.test_ab)",
                "test_a (test_mini.Sub.test_a)", "test_ab (test_mini.Sub.test_ab)",
                "test_c (test_mini.Sub.test_c)", "test_d (test_mini.Other.test_d)"]))


if __name__ == "__main__":
    unittest.main()
