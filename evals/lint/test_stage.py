"""stage.py (HC-e, 1.7.0): the copy `claude plugin eval` runs, without the Step-0 injection token.

    python -m unittest discover -s evals/lint -p test_stage.py
"""
from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))

import stage  # noqa: E402


def shims_token() -> str:
    """The token as build_shims writes it, read independently of stage.py."""
    spec = importlib.util.spec_from_file_location("build_shims_for_test",
                                                  ROOT / "tools" / "build_shims.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return "!" + mod.WHERE_CALL


def git(cwd: Path, *a: str) -> None:
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com",
                    "-c", "core.autocrlf=false", *a], cwd=cwd, check=True, capture_output=True)


class Stage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        base = Path(cls.tmp.name)
        cls.token = shims_token()
        # A plugin repo of its own: this tree's build_shims and commands, committed, so the test
        # does not depend on the worktree being clean.
        cls.repo = base / "repo"
        (cls.repo / "tools").mkdir(parents=True)
        shutil.copy2(ROOT / "tools" / "build_shims.py", cls.repo / "tools" / "build_shims.py")
        shutil.copytree(ROOT / "commands", cls.repo / "commands")
        (cls.repo / "README.md").write_text("plugin\n", encoding="utf-8")
        git(cls.repo, "init", "-q")
        git(cls.repo, "add", "-A")
        git(cls.repo, "commit", "-q", "-m", "fixture")
        cls.with_token = sorted(p.name for p in (cls.repo / "commands").glob("*.md")
                                if cls.token in p.read_text(encoding="utf-8"))
        cls.clean = base / "clean"
        stage.archive(cls.repo, cls.clean)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def staged(self) -> Path:
        d = Path(tempfile.mkdtemp(dir=self.tmp.name))
        out, n = stage.stage(self.repo, d / "plugin")
        self.assertEqual(n, len(self.with_token))
        return out

    def test_the_token_is_build_shims_own(self):
        self.assertEqual(stage.where_token(self.repo), self.token)
        self.assertTrue(self.token.startswith('!`sh "${CLAUDE_PLUGIN_ROOT}/tools/'
                                              'genprompt-archive"'))
        self.assertGreater(len(self.with_token), 0)          # this tree's shims carry it

    def test_a_staged_copy_holds_no_token_and_changes_nothing_else(self):
        out = self.staged()
        for p in sorted((out / "commands").glob("*.md")):
            with self.subTest(cmd=p.name):
                text = p.read_text(encoding="utf-8")
                self.assertNotIn(self.token, text)
                orig = (self.clean / "commands" / p.name).read_text(encoding="utf-8")
                self.assertEqual(text, orig.replace(self.token, ""))     # nothing in its place
        self.assertEqual((out / "README.md").read_bytes(), (self.clean / "README.md").read_bytes())
        self.assertEqual(stage.verify(self.clean, out, self.token), len(self.with_token))

    def test_a_changed_non_token_line_is_refused(self):
        out = self.staged()
        p = out / "commands" / self.with_token[0]
        p.write_text(p.read_text(encoding="utf-8").replace("description:", "description: x", 1),
                     encoding="utf-8")
        with self.assertRaisesRegex(stage.StageError, r"\(b\)"):
            stage.verify(self.clean, out, self.token)

    def test_a_changed_file_outside_the_commands_is_refused(self):
        for rel, change in (("README.md", "edit"), ("tools/build_shims.py", "edit"),
                            ("extra.md", "add"), ("README.md", "delete")):
            out = self.staged()
            p = out / rel
            if change == "edit":
                p.write_text(p.read_text(encoding="utf-8") + "x\n", encoding="utf-8")
            elif change == "add":
                p.write_text("x\n", encoding="utf-8")
            else:
                p.unlink()
            with self.subTest(rel=rel, change=change), \
                    self.assertRaisesRegex(stage.StageError, r"\(c\)"):
                stage.verify(self.clean, out, self.token)

    def test_a_command_left_with_its_token_is_refused(self):
        out = self.staged()
        name = self.with_token[0]
        shutil.copy2(self.clean / "commands" / name, out / "commands" / name)    # not staged
        with self.assertRaisesRegex(stage.StageError, r"\(a\)"):
            stage.verify(self.clean, out, self.token)

    def test_a_command_with_the_token_twice_is_refused(self):
        # (a): the count is per file, so a shape the stage was not built for stops it
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            clean, out = Path(d) / "clean", Path(d) / "out"
            shutil.copytree(self.clean, clean)
            p = clean / "commands" / self.with_token[0]
            p.write_text(p.read_text(encoding="utf-8") + self.token + "\n", encoding="utf-8")
            shutil.copytree(clean, out)
            q = out / "commands" / self.with_token[0]
            q.write_text(q.read_text(encoding="utf-8").replace(self.token, ""), encoding="utf-8")
            with self.assertRaisesRegex(stage.StageError, r"\(a\)"):
                stage.verify(clean, out, self.token)

    def test_a_plugin_with_no_token_still_stages(self):
        # (a) is computed, never a fixed 26: a later hook-based design with 0 tokens must stage
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            repo = Path(d) / "repo"
            (repo / "tools").mkdir(parents=True)
            (repo / "commands").mkdir()
            shutil.copy2(ROOT / "tools" / "build_shims.py", repo / "tools" / "build_shims.py")
            (repo / "commands" / "x.md").write_text("---\ndescription: x\n---\nno token\n",
                                                    encoding="utf-8")
            git(repo, "init", "-q")
            git(repo, "add", "-A")
            git(repo, "commit", "-q", "-m", "fixture")
            out, n = stage.stage(repo, Path(d) / "plugin")
            self.assertEqual(n, 0)
            self.assertEqual((out / "commands" / "x.md").read_text(encoding="utf-8"),
                             "---\ndescription: x\n---\nno token\n")

    def test_a_plugin_with_uncommitted_changes_is_refused(self):
        # git archive copies HEAD: a tracked change would silently not be evaluated
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            repo = Path(d) / "repo"
            shutil.copytree(self.repo, repo)
            (repo / "README.md").write_text("changed\n", encoding="utf-8")
            with self.assertRaisesRegex(stage.StageError, "uncommitted"):
                stage.stage(repo, Path(d) / "plugin")

    def test_realuse_does_not_stage(self):
        # evals/realuse/run.py grants the launcher and covers the injection path: no stage there
        src = (ROOT / "evals" / "realuse" / "run.py").read_text(encoding="utf-8")
        self.assertNotIn("import stage", src)
        self.assertNotIn("stage.stage(", src)

    def test_evals_run_hands_the_staged_copy_to_plugin_eval(self):
        src = (ROOT / "evals" / "run.py").read_text(encoding="utf-8")
        self.assertIn("stage.stage(PLUGIN", src)


if __name__ == "__main__":
    unittest.main()
