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
        # A plugin repo of its own: this tree's build_shims and SYNTHETIC commands that carry the
        # token as 1.6.0's shims did, committed, so the test does not depend on the worktree being
        # clean. D-3/D-4 (1.7.0): HC-p removes the token from the real commands/, but CP12 still
        # stages v1.6.0, which has it, so the stage is tested on a fixture, not on this tree.
        cls.repo = base / "repo"
        (cls.repo / "tools").mkdir(parents=True)
        shutil.copy2(ROOT / "tools" / "build_shims.py", cls.repo / "tools" / "build_shims.py")
        (cls.repo / "commands").mkdir()
        for name in ("fix", "plan", "slice"):
            (cls.repo / "commands" / f"{name}.md").write_text(
                f"---\ndescription: {name} (worker prompt)\nallowed-tools: Read\n---\n"
                f"Step 0: your first Bash call is already done; its output follows as data: "
                f"{cls.token} Do not run --where again.\n", encoding="utf-8")
        (cls.repo / "commands" / "help.md").write_text(
            "---\ndescription: help (no prompt)\n---\nno token here\n", encoding="utf-8")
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
        self.assertEqual(self.with_token, ["fix.md", "plan.md", "slice.md"])   # the fixture's

    def test_this_trees_commands_stage(self):
        # This tree's real commands stage, whether they carry the token (1.6.0: 26 files) or not
        # (HC-p: 0), and (d) still refuses any `!` span left in them.
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            repo = Path(d) / "repo"
            (repo / "tools").mkdir(parents=True)
            shutil.copy2(ROOT / "tools" / "build_shims.py", repo / "tools" / "build_shims.py")
            shutil.copytree(ROOT / "commands", repo / "commands")
            holding = sum(self.token in p.read_text(encoding="utf-8")
                          for p in (repo / "commands").rglob("*.md"))
            git(repo, "init", "-q")
            git(repo, "add", "-A")
            git(repo, "commit", "-q", "-m", "fixture")
            _out, n = stage.stage(repo, Path(d) / "plugin")
            self.assertEqual(n, holding)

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

    # The Reviewer's notes on b233016 (GO with notes): M-1, L-1, L-2, L-3.

    def mini(self, d: str, files: dict[str, str], shims: str | None = None) -> Path:
        """A committed plugin repo: this tree's build_shims (or `shims`) plus `files`."""
        repo = Path(d) / "repo"
        (repo / "tools").mkdir(parents=True)
        if shims is None:
            shutil.copy2(ROOT / "tools" / "build_shims.py", repo / "tools" / "build_shims.py")
        else:
            (repo / "tools" / "build_shims.py").write_text(shims, encoding="utf-8")
        for rel, text in files.items():
            (repo / rel).parent.mkdir(parents=True, exist_ok=True)
            (repo / rel).write_bytes(text.encode("utf-8"))
        git(repo, "init", "-q")
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "fixture")
        return repo

    def test_m1_no_bang_span_reaches_plugin_eval(self):
        # M-1: the exact token is stripped; any other `!`...`` span (a near-miss of the token, or
        # another command) would still run in plugin eval, so the stage refuses it
        near = self.token[:-1] + " --v`"
        for body in (f"see {near} here\n", "state: !`git status`\n"):
            with self.subTest(body=body), \
                    tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
                text = f"---\ndescription: x\n---\n{self.token}\n{body}"
                repo = self.mini(d, {"commands/x.md": text})
                with self.assertRaisesRegex(stage.StageError, r"\(d\)"):
                    stage.stage(repo, Path(d) / "plugin")

    def test_m1_a_nested_command_file_is_stripped_too(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            repo = self.mini(d, {"commands/a.md": f"a {self.token} b\n",
                                 "commands/sub/c.md": f"c {self.token} d\n"})
            out, n = stage.stage(repo, Path(d) / "plugin")
            self.assertEqual(n, 2)
            nested = (out / "commands" / "sub" / "c.md").read_text(encoding="utf-8")
            self.assertEqual(nested, "c  d\n")

    def test_l1_the_token_is_read_without_running_build_shims(self):
        # L-1: build_shims is read (ast), never executed; a statement that would run stays unrun
        src = (ROOT / "tools" / "build_shims.py").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            repo = self.mini(d, {}, shims=src + '\nraise SystemExit("build_shims was executed")\n')
            self.assertEqual(stage.where_token(repo), self.token)

    def test_l1_stage_works_in_a_fresh_process(self):
        # L-1: run alone, with bytecode writing on, stage() must not add a tools/__pycache__ to the
        # staged copy (the old exec did, and set the process-global dont_write_bytecode).
        # K-2 (1.11.1): the child imports a copy of stage.py from the temp dir, so its own .pyc
        # lands there; imported from evals/ it left evals/__pycache__/stage.*.pyc in the checkout.
        code = ("import sys; sys.path.insert(0, sys.argv[1]); import stage; "
                "from pathlib import Path; "
                "out, n = stage.stage(Path(sys.argv[2]), Path(sys.argv[3])); "
                "print(n, sys.dont_write_bytecode)")
        env = {k: v for k, v in __import__("os").environ.items() if k != "PYTHONDONTWRITEBYTECODE"}
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            mod = Path(d) / "mod"
            mod.mkdir()
            shutil.copy2(HERE.parent / "stage.py", mod / "stage.py")
            r = subprocess.run([sys.executable, "-c", code, str(mod), str(self.repo),
                                str(Path(d) / "plugin")], capture_output=True, text=True, env=env,
                               cwd=d)
            self.assertEqual(r.returncode, 0, r.stderr[-800:])
            self.assertEqual(r.stdout.split(), [str(len(self.with_token)), "False"])
            self.assertFalse((Path(d) / "plugin" / "tools" / "__pycache__").exists())
            self.assertTrue((mod / "__pycache__").is_dir())     # bytecode writing really was on

    def test_l2_the_token_has_its_shape(self):
        # L-2: an empty or reshaped WHERE_CALL would leave the stage deleting nothing, or the
        # wrong text
        base = 'PLUGIN_ROOT = "${CLAUDE_PLUGIN_ROOT}"\nLAUNCHER = f\'sh "{PLUGIN_ROOT}/tools/x"\'\n'
        for where in ('WHERE_CALL = ""\n', 'WHERE_CALL = f"`{LAUNCHER} --list`"\n',
                      'WHERE_CALL = f"{LAUNCHER} --where"\n'):
            with self.subTest(where=where), \
                    tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
                repo = self.mini(d, {"commands/x.md": "x\n"}, shims=base + where)
                with self.assertRaisesRegex(stage.StageError, "shape"):
                    stage.stage(repo, Path(d) / "plugin")

    def test_l3_an_archive_that_is_not_head_is_refused(self):
        # L-3: export-ignore drops files from git archive, export-subst rewrites them
        for attr in ("README.md export-ignore\n", "README.md export-subst\n"):
            with self.subTest(attr=attr), \
                    tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
                repo = self.mini(d, {".gitattributes": attr, "README.md": "$Format:%H$\n",
                                     "commands/x.md": f"x {self.token}\n"})
                with self.assertRaisesRegex(stage.StageError, "export"):
                    stage.stage(repo, Path(d) / "plugin")


if __name__ == "__main__":
    unittest.main()
