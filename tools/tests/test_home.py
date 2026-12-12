"""E-21: every tool resolves the genprompt home through ONE helper, doctor.genprompt_home(), which
honours GENPROMPT_HOME. Nothing here touches the real ~/.genprompt: the home-relative case
redirects HOME/USERPROFILE to a temp dir and every write goes to a temp GENPROMPT_HOME."""
from __future__ import annotations

import ast
import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import FIXTURES, ROOT, run_tool  # noqa: E402

TOOLS = ROOT / "tools"
PASS_FILE = FIXTURES / "lint" / "2026-10-07-slice-s02-lint-pass.md"
REL_FILE = Path("generated-prompts") / "lint-demo" / PASS_FILE.name


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


DOC = load(TOOLS / "doctor.py", "doctor_home_test")

# CP10 L3 (1.5.0): --where prints a fifth line, the cue a run reads right before its first git
# call. The line checks below drop it the way test_archive drops USER_LEVEL_ROW, so they compare
# the first four lines unchanged; test_where_ends_with_the_refused_call_cue pins it.
WHERE_NOTE = ('note "Permission to use Bash has been denied" refuses only that command, '
              'not Bash: never stop or call Bash unavailable; still run archive.py bare, in this '
              'turn, never a follow-up: card missing or stale -> read derive.md and run --card first '
              '(no git needed); card fresh -> no --card; then the archive; on a dry run both '
              'take --dry-run; one git verb per call, never git -C')
WHERE_NOTE_ROW = re.compile("^" + re.escape(WHERE_NOTE) + r"\r?\n", re.M)


def drop_note(out: str) -> str:
    return WHERE_NOTE_ROW.sub("", out, count=1)


def where_tool(script: Path, *args: str, home: Path, cwd: Path) -> tuple[int, str]:
    """run_tool with the cue row dropped (see WHERE_NOTE)."""
    code, out = run_tool(script, *args, home=home, cwd=cwd)
    return code, drop_note(out)


def run_where(home: Path, user_home: Path, cwd: Path = ROOT) -> tuple[int, str]:
    """archive.py --where with a fake user home (HOME and USERPROFILE), so its user-level word does
    not depend on the machine running the test."""
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8",
               GENPROMPT_HOME=str(home), HOME=str(user_home), USERPROFILE=str(user_home))
    proc = subprocess.run([sys.executable, str(TOOLS / "archive.py"), "--where"], cwd=str(cwd),
                          env=env, capture_output=True, encoding="utf-8", errors="replace",
                          check=False)
    return proc.returncode, drop_note(proc.stdout + proc.stderr)


def parts() -> dict:
    return {"key": "lint-demo", "repo": "lint-demo", "path": "/srv/repos/lint-demo",
            "date": "2026-10-07", "archetype": "D", "follows": "-", "slug": "s02-lint-pass",
            "task": "Slice S02: add the settings page", "flags": "-", "via": "cwd",
            "lock": "accepted", "body": PASS_FILE.read_text(encoding="utf-8").split("\n", 1)[1]}


class Helper(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name).resolve()

    def tearDown(self):
        self._tmp.cleanup()

    def test_unset_or_blank_means_the_default_home(self):
        for env in ({}, {"GENPROMPT_HOME": ""}, {"GENPROMPT_HOME": "   "}):
            self.assertEqual(DOC.genprompt_home(env), Path.home() / ".genprompt", env)

    def test_absolute_value_is_used_as_is(self):
        self.assertEqual(DOC.genprompt_home({"GENPROMPT_HOME": str(self.tmp)}), self.tmp)
        self.assertEqual(DOC.genprompt_home({"GENPROMPT_HOME": f"  {self.tmp}  "}), self.tmp)

    def test_tilde_is_expanded_against_the_user_home(self):
        fake = {"HOME": str(self.tmp), "USERPROFILE": str(self.tmp)}
        with mock.patch.dict(os.environ, fake):
            got = DOC.genprompt_home({"GENPROMPT_HOME": "~/probe-home"})
        self.assertEqual(got, self.tmp / "probe-home")
        self.assertTrue(got.is_absolute())

    def test_relative_value_becomes_absolute(self):
        old = os.getcwd()
        os.chdir(self.tmp)
        try:
            got = DOC.genprompt_home({"GENPROMPT_HOME": "sandbox"})
        finally:
            os.chdir(old)
        self.assertEqual(got, self.tmp / "sandbox")

    def test_module_constants_follow_the_helper(self):
        self.assertEqual(DOC.GENPROMPT_HOME, DOC.genprompt_home())
        self.assertEqual(DOC.ARCHIVE, DOC.GENPROMPT_HOME / "generated-prompts")


class OneResolver(unittest.TestCase):
    """No tool resolves the home on its own: Path.home(), expanduser() and the GENPROMPT_HOME
    variable appear in tools/*.py only inside doctor.genprompt_home() and doctor.user_home() (R11:
    the user's own home, which archive.py checks prompts against and, in --where, stats one file
    of for the user-level word, never reading it)."""

    PATTERN = re.compile(r"Path\.home\(|expanduser\(|environ[^\n]*GENPROMPT_HOME")

    def test_only_the_helper_resolves_the_home(self):
        tree = ast.parse((TOOLS / "doctor.py").read_text(encoding="utf-8"))
        fns = [n for n in tree.body if isinstance(n, ast.FunctionDef)
               and n.name in ("genprompt_home", "user_home")]
        self.assertEqual(len(fns), 2)
        allowed = {no for fn in fns for no in range(fn.lineno, fn.end_lineno + 1)}
        stray = []
        for py in sorted(TOOLS.glob("*.py")):
            for no, line in enumerate(py.read_text(encoding="utf-8").splitlines(), 1):
                code = line.split("#", 1)[0]
                if self.PATTERN.search(code) and not (py.name == "doctor.py" and no in allowed):
                    stray.append(f"{py.name}:{no}: {line.strip()}")
        self.assertEqual(stray, [])


class ToolsHonourTheOverride(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name).resolve()
        self.src = self.tmp / "parts.json"
        self.src.write_text(json.dumps(parts()), encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def test_archive_resolves_the_home_per_run_not_at_import(self):
        # Imported first, pointed at the sandbox afterwards: the write must still land there.
        arch = load(TOOLS / "archive.py", "archive_home_test")
        home = self.tmp / "late-home"
        with mock.patch.dict(os.environ, {"GENPROMPT_HOME": str(home)}), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            code = arch.main([str(self.src)])
        self.assertEqual(code, 0, out.getvalue())
        self.assertTrue((home / REL_FILE).exists())

    def test_archive_relative_home_resolves_against_cwd(self):
        code, out = run_tool(TOOLS / "archive.py", str(self.src), home=Path("rel-home"), cwd=self.tmp)
        self.assertEqual(code, 0, out)
        self.assertTrue((self.tmp / "rel-home" / REL_FILE).exists(), out)

    def test_where_prints_the_resolved_home_and_writes_nothing(self):
        home, user = self.tmp / "where-home", self.tmp / "user-home"
        user.mkdir()
        code, out = run_where(home, user)
        self.assertEqual(code, 0, out)
        self.assertEqual(out.splitlines(), [f"home {home.as_posix()}",
                                            f"local-rules {home.as_posix()}/local-rules.md (absent)",
                                            "user-level none",
                                            "card none"])   # cwd is the genprompt root
        self.assertFalse(home.exists())
        home.mkdir()
        (home / "local-rules.md").write_text("auto-go: on\n", encoding="utf-8")
        _code, out = run_where(home, user)
        self.assertTrue(out.splitlines()[1].endswith("local-rules.md (present)"), out)

    # 1.3.1 C1: --where names the cwd repo's card, so Step 0 reads it before any repo survey.
    def test_where_names_the_cwd_repo_card(self):
        home = self.tmp / "h"
        repo = self.tmp / "My_Repo App"
        (repo / ".git").mkdir(parents=True)
        (repo / "src").mkdir()
        card = home / "generated-prompts" / "by-repo" / "my-repo-app.profile.md"
        code, out = where_tool(TOOLS / "archive.py", "--where", home=home, cwd=repo / "src")
        self.assertEqual(code, 0, out)
        self.assertEqual(out.splitlines()[-1], f"card {card.as_posix()} (absent)")
        self.assertFalse(home.exists())
        card.parent.mkdir(parents=True)
        card.write_text("key: my-repo-app\n", encoding="utf-8")
        _code, out = where_tool(TOOLS / "archive.py", "--where", home=home, cwd=repo)
        self.assertEqual(out.splitlines()[-1], f"card {card.as_posix()} (present)")
        bare = self.tmp / "no-git"
        bare.mkdir()
        _code, out = where_tool(TOOLS / "archive.py", "--where", home=home, cwd=bare)
        self.assertEqual(out.splitlines()[-1], "card none")

    # CP9 L4 (1.4.1): in a no-git project folder --where said `card none`, the word used where no
    # card applies; 4 of 15 runs then skipped derive.md and the card, though archive.py writes and
    # checks no-git cards by path. A no-git folder with a manifest (rule 3's word) gets the line.
    def test_where_names_the_card_of_a_no_git_project_folder(self):
        home, user = self.tmp / "gp-home", self.tmp / "user-home"
        user.mkdir()
        for marker in ("package.json", "app.csproj"):
            with self.subTest(marker=marker):
                repo = self.tmp / f"No_Git {marker.replace('.', '-')}"
                repo.mkdir()
                (repo / marker).write_text("{}\n", encoding="utf-8")
                key = re.sub(r"[_ ]", "-", repo.name.lower())
                card = home / "generated-prompts" / "by-repo" / f"{key}.profile.md"
                code, out = run_where(home, user, cwd=repo)
                self.assertEqual(code, 0, out)
                self.assertEqual(out.splitlines()[-1], f"card {card.as_posix()} (absent)")
                self.assertFalse(home.exists(), "--where writes nothing")
                card.parent.mkdir(parents=True, exist_ok=True)
                card.write_text("key: x\n", encoding="utf-8")
                _code, out = run_where(home, user, cwd=repo)
                self.assertEqual(out.splitlines()[-1], f"card {card.as_posix()} (present)")
                shutil.rmtree(home)

    def test_where_keeps_card_none_where_no_card_applies(self):
        home, user = self.tmp / "gp-home", self.tmp / "user-home"
        user.mkdir()
        (user / "package.json").write_text("{}\n", encoding="utf-8")   # the user's home itself
        empty = self.tmp / "empty-folder"                                 # no git, no manifest
        empty.mkdir()
        (empty / "notes.txt").write_text("x\n", encoding="utf-8")
        inside = home / "work"                                            # inside the genprompt home
        inside.mkdir(parents=True)
        (inside / "package.json").write_text("{}\n", encoding="utf-8")
        # Review N-1: a contract alone is not a manifest (rule 3, PROTOCOL Step 1)
        contract = self.tmp / "contract-only"
        contract.mkdir()
        (contract / "CLAUDE.md").write_text("rules\n", encoding="utf-8")
        # Review S-1: the user's own Claude folder and anything in it are never a project, even
        # with a manifest there (the fake user home's, never the real one)
        user_claude = user / ".claude"
        user_claude_sub = user_claude / "plugins" / "some-plugin"
        user_claude_sub.mkdir(parents=True)
        for d in (user_claude, user_claude_sub):
            (d / "package.json").write_text("{}\n", encoding="utf-8")
        for cwd in (user, empty, inside, contract, user_claude, user_claude_sub):
            with self.subTest(cwd=cwd.name):
                code, out = run_where(home, user, cwd=cwd)
                self.assertEqual(code, 0, out)
                self.assertEqual(out.splitlines()[-1], "card none")

    # Review S-3 and the home-wide repo (1.4.1): with ~/.claude under git, or the home itself a
    # git work tree, the walk-up found that `.git` and keyed a card by `.claude` or the user name.
    # The user home and ~/.claude are never a project, with or without git (fake homes only).
    def test_where_keeps_card_none_for_a_git_tracked_user_home(self):
        home = self.tmp / "gp-home"

        def fake_user(name: str) -> Path:
            user = self.tmp / name
            user.mkdir()
            return user

        def where_card(user: Path, cwd: Path) -> str:
            code, out = run_where(home, user, cwd=cwd)
            self.assertEqual(code, 0, out)
            return out.splitlines()[-1]

        # (1) ~/.claude is its own git repo: cwd = ~/.claude and a folder inside it
        user = fake_user("user-claude-git")
        claude_dir = user / ".claude"
        (claude_dir / ".git").mkdir(parents=True)
        (claude_dir / "plugins").mkdir()
        for cwd in (claude_dir, claude_dir / "plugins"):
            with self.subTest(case=1, cwd=cwd.name):
                self.assertEqual(where_card(user, cwd), "card none")
        # (2) the home is a git work tree: cwd = the home and cwd = ~/.claude
        user = fake_user("user-home-git")
        (user / ".git").mkdir()
        (user / ".claude").mkdir()
        for cwd in (user, user / ".claude"):
            with self.subTest(case=2, cwd=cwd.name):
                self.assertEqual(where_card(user, cwd), "card none")
        # (3) the home is a git work tree: cwd = ~/notes walks up to the home itself
        notes = user / "notes"
        notes.mkdir()
        with self.subTest(case=3, cwd="notes"):
            self.assertEqual(where_card(user, notes), "card none")
        # (4) control: a project in its own repo under a git-tracked home keeps its card line
        app = user / "code" / "app"
        (app / ".git").mkdir(parents=True)
        card = home / "generated-prompts" / "by-repo" / "app.profile.md"
        with self.subTest(case=4, cwd="app"):
            self.assertEqual(where_card(user, app), f"card {card.as_posix()} (absent)")

    def test_where_ends_with_the_refused_call_cue(self):
        # CP10 L3 (1.5.0): a run read PROTOCOL's refused-call rule long before its first git call,
        # then took a refused `git -C` as Bash being off and never archived. --where's output is
        # the text it reads right before that call, so the cue sits there, after the four lines.
        home, user = self.tmp / "gp-home", self.tmp / "user-home"
        user.mkdir()
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8",
                   GENPROMPT_HOME=str(home), HOME=str(user), USERPROFILE=str(user))
        proc = subprocess.run([sys.executable, str(TOOLS / "archive.py"), "--where"], cwd=str(ROOT),
                              env=env, capture_output=True, encoding="utf-8", check=False)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        lines = proc.stdout.splitlines()
        self.assertEqual(len(lines), 5, proc.stdout)
        self.assertEqual([ln.split()[0] for ln in lines[:4]], ["home", "local-rules", "user-level", "card"])
        self.assertEqual(lines[4], WHERE_NOTE)
        self.assertEqual(drop_note(proc.stdout).splitlines(), lines[:4])
        self.assertNotIn("/", WHERE_NOTE.replace("--", ""))      # names no path, home or other
        self.assertFalse(home.exists(), "--where writes nothing")

    def test_where_cue_runs_card_only_when_step_2_needs_it(self):
        # N-1 (1.8.0): every run reads this row before its first git call (from 1.7.0 the hook
        # preload attaches it; on 1.6.0 the command's inlined `--where` Step 0 printed it), so an
        # unconditional "run ... for --card and the archive" kept sending card-fresh runs to
        # --card (CP11 attempts 5 and 6). Same words as
        # PROTOCOL's retry rule, "still" kept (b7-1), and no longer than the 1.6.0 row's 242 bytes
        # plus that word: it is per-run context.
        # CP11 attempt 7 L3 (1.6.0): "the archive and any --card Step 2 needs" left the timing open;
        # a card-less run archived bare and put the card off to a follow-up turn. The row now names
        # both cases and this turn. It is --where output, not a rule file (0 rule bytes), so it may
        # run longer than PROTOCOL's clause (Reviewer: about 360 B).
        arc = load(TOOLS / "archive.py", "archive_where_cue_test")
        self.assertEqual(arc.WHERE_NOTE, WHERE_NOTE)
        note = arc.WHERE_NOTE
        self.assertIn('note "Permission to use Bash has been denied" refuses only that command', note)
        self.assertIn("never stop or call Bash unavailable", note)
        self.assertIn("still run archive.py bare, in this turn, never a follow-up", note)
        self.assertIn("card missing or stale -> read derive.md and run --card first", note)
        self.assertIn("card fresh -> no --card", note)
        # A1 (1.8.1): "the archive (--dry-run on a dry run)" bound the flag to the archive alone,
        # and dry-run runs called --card bare (A5b: CP12 L1 1, CP13 L1 3). The flag now has its
        # own clause naming both calls (Reviewer N-1).
        self.assertIn("then the archive; on a dry run both take --dry-run;", note)
        self.assertNotIn("then the archive (--dry-run on a dry run)", note)
        self.assertNotIn("any --card Step 2 needs", note)
        self.assertNotIn("for --card and the archive", note)
        self.assertLessEqual(len(note.encode("utf-8")), 380)

    def test_where_takes_no_other_argument(self):
        code, out = run_tool(TOOLS / "archive.py", "--where", str(self.src), home=self.tmp / "h")
        self.assertEqual(code, 2, out)
        self.assertFalse((self.tmp / "h").exists())

    # CP9 L1 (1.4.1): a run that probed the user-level folder itself got a Glob denial naming the
    # absolute home and copied it into chat. --where reports the word, so no model touches the path.
    def test_where_reports_user_level_as_one_word_never_a_path(self):
        home, user = self.tmp / "gp-home", self.tmp / "user-home"
        user.mkdir()
        word = re.compile(r"user-level (present|unreadable|none)")

        def check(expected: str) -> None:
            code, out = run_where(home, user)
            self.assertEqual(code, 0, out)
            lines = out.splitlines()
            ul = [ln for ln in lines if ln.startswith("user-level")]
            self.assertEqual(ul, [f"user-level {expected}"], out)
            self.assertRegex(ul[0], word)
            self.assertNotIn("/", ul[0])
            self.assertNotIn("\\", ul[0])
            self.assertTrue(lines[-1].startswith("card "), out)   # card stays last
            self.assertNotIn(user.as_posix().lower(), out.replace("\\", "/").lower())

        check("none")                                   # no .claude folder
        (user / ".claude").write_text("", encoding="utf-8")
        check("none")                                   # .claude is a file: no such contract
        (user / ".claude").unlink()
        contract = user / ".claude" / "CLAUDE.md"
        contract.parent.mkdir()
        contract.write_text("user rules\n", encoding="utf-8")
        before = contract.stat().st_mtime_ns
        check("present")
        self.assertFalse(home.exists())                 # --where writes nothing
        self.assertEqual(sorted(p.name for p in user.rglob("*")), [".claude", "CLAUDE.md"])
        self.assertEqual(contract.stat().st_mtime_ns, before)
        if os.name != "nt" and hasattr(os, "geteuid") and os.geteuid() != 0:
            (user / ".claude").chmod(0)                 # the stat of the file is refused
            try:
                check("unreadable")
            finally:
                (user / ".claude").chmod(0o755)

    def test_user_level_is_unreadable_when_the_stat_fails_or_the_home_is_unknown(self):
        arch = load(TOOLS / "archive.py", "archive_user_level_test")
        user = self.tmp / "user-home"
        (user / ".claude").mkdir(parents=True)
        (user / ".claude" / "CLAUDE.md").write_text("x\n", encoding="utf-8")
        self.assertEqual(arch.user_level(user), "present")
        self.assertEqual(arch.user_level(self.tmp / "nobody"), "none")
        with mock.patch.object(arch.os, "stat", side_effect=PermissionError("denied")):
            self.assertEqual(arch.user_level(user), "unreadable")
        with mock.patch.object(arch.doctor, "user_home", return_value=None):
            self.assertEqual(arch.user_level(), "unreadable")

    def test_user_level_never_opens_reads_or_lists_the_folder(self):
        arch = load(TOOLS / "archive.py", "archive_user_level_noread_test")
        user = self.tmp / "user-home"
        (user / ".claude").mkdir(parents=True)
        (user / ".claude" / "CLAUDE.md").write_text("secret\n", encoding="utf-8")

        def refuse(*_a, **_k):
            raise AssertionError("the user-level check opened, read or listed something")
        with contextlib.ExitStack() as stack:
            for target, name in [("builtins", "open"), ("io", "open"), ("os", "open"),
                                 ("os", "listdir"), ("os", "scandir"), ("os", "walk")]:
                stack.enter_context(mock.patch(f"{target}.{name}", side_effect=refuse))
            for name in ("open", "read_text", "read_bytes", "iterdir", "glob", "rglob"):
                stack.enter_context(mock.patch.object(Path, name, side_effect=refuse))
            self.assertEqual(arch.user_level(user), "present")

    def test_suggest_fixes_backup_line_names_the_active_home(self):
        home = self.tmp / "fixture-home"
        shutil.copytree(FIXTURES / "bad", home)
        code, out = run_tool(TOOLS / "doctor.py", "--suggest-fixes", home=home)
        self.assertEqual(code, 0, out)
        backup = next((ln for ln in out.splitlines() if ln.startswith("BACK UP FIRST")), "")
        # R-U6: shown as ~/... under the user's home, so a pasted report names no user.
        self.assertIn(DOC.shown_home(home), backup)
        self.assertNotIn("~/.genprompt", backup)


if __name__ == "__main__":
    unittest.main()
