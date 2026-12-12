"""IMP-05 (1.6.0): tools/genprompt-archive, the launcher every Step-0 command will call by its full
path through `sh`. It must pick a Python 3 that really runs (the Windows Store `python3` exits 49),
survive MSYS_NO_PATHCONV=1, stay LF, pass every argument to archive.py unchanged, and never fail
on `--where` alone. Every interpreter it can see is a stand-in in a temp folder placed first on
PATH, so nothing here depends on which Pythons this machine has."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import ROOT, run_tool  # noqa: E402

LAUNCHER = ROOT / "tools" / "genprompt-archive"
ARCHIVE = ROOT / "tools" / "archive.py"
SH = shutil.which("sh")
NO_SH = "no `sh` on PATH: the launcher is a POSIX sh script (Git Bash on Windows)"


def _sh_path(p: Path | str) -> str:
    """A path `sh` accepts on every host: forward slashes (Git Bash takes C:/...)."""
    return str(p).replace("\\", "/")


def _where_note() -> str:
    """archive.py's WHERE_NOTE, read from its source: the no-Python launcher cannot import it, so
    this is what keeps the launcher's copy from drifting (H-F2)."""
    import ast
    tree = ast.parse(ARCHIVE.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "WHERE_NOTE" for t in node.targets):
            return ast.literal_eval(node.value)
    raise AssertionError("archive.py defines no WHERE_NOTE")


def _install_line() -> str:
    """doctor.py's INSTALL_PYTHON, read from its source (U6, 1.10.0): the launcher's no-Python lines
    and utilities/doctor.md carry it word for word, and neither can import it."""
    import ast
    tree = ast.parse((ROOT / "tools" / "doctor.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "INSTALL_PYTHON" for t in node.targets):
            return ast.literal_eval(node.value)
    raise AssertionError("doctor.py defines no INSTALL_PYTHON")


def _write_script(folder: Path, name: str, body: str) -> None:
    f = folder / name
    f.write_bytes(("#!/bin/sh\n" + body + "\n").encode("utf-8"))
    f.chmod(0o755)


@unittest.skipIf(SH is None, NO_SH)
class Launcher(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gp-launcher-"))
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        self.home = self.tmp / "home"           # never created: --where only resolves it
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def stand_in(self, name: str, *, works: bool, code: int = 49) -> None:
        """A `python3`/`python`/`py` on the temp PATH: the real interpreter, or one that fails with
        `code`: 49 is the Windows Store alias, 127 is a shell's "not found" (Linux, no Python)."""
        if works:
            _write_script(self.bin, name, f'exec "{_sh_path(sys.executable)}" "$@"')
        else:
            _write_script(self.bin, name, f"exit {code}")

    def env(self, **extra: str) -> dict:
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8",
                   GENPROMPT_HOME=str(self.home))
        env["PATH"] = str(self.bin) + os.pathsep + env.get("PATH", "")
        env.pop("MSYS_NO_PATHCONV", None)
        env.update(extra)
        return env

    def launch(self, *args: str, **extra: str) -> subprocess.CompletedProcess:
        return subprocess.run([SH, _sh_path(LAUNCHER), *args], cwd=str(ROOT), env=self.env(**extra),
                              capture_output=True, encoding="utf-8", errors="replace", check=False)

    def direct(self, *args: str) -> tuple[int, str]:
        return run_tool(ARCHIVE, *args, home=self.home)

    def test_falls_back_when_python3_exits_49(self):
        self.stand_in("python3", works=False)
        self.stand_in("python", works=True)
        self.stand_in("py", works=False)
        proc = self.launch("--where")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn(f"home {self.home.as_posix()}", proc.stdout)

    def test_survives_msys_no_pathconv(self):
        self.stand_in("python3", works=True)
        proc = self.launch("--where", MSYS_NO_PATHCONV="1")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn(f"home {self.home.as_posix()}", proc.stdout)
        self.assertNotIn("No such file", proc.stderr)

    def test_file_is_lf_and_starts_with_sh_shebang(self):
        data = LAUNCHER.read_bytes()
        self.assertTrue(data.startswith(b"#!/bin/sh\n"), data[:20])
        self.assertNotIn(b"\r", data)

    def test_no_python_where_exits_0_other_calls_exit_127(self):
        # U6 (1.10.0): both no-Python lines name the install step, which the lock relays; before,
        # the user saw only `home unknown`. Run on the Windows Store alias's exit 49 and on a
        # shell's 127 for a Python that is not there at all.
        fix = _install_line()
        for code in (49, 127):
            with self.subTest(code=code):
                for name in ("python3", "python", "py"):
                    self.stand_in(name, works=False, code=code)
                where = self.launch("--where")
                self.assertEqual(where.returncode, 0, where.stderr)
                # H-F2 (1.7.0): the git note follows line 1, as archive.py's --where ends with it.
                self.assertEqual(where.stdout.splitlines(),
                                 ["home (unavailable: no working Python 3 found; tried python3, python, "
                                  f"py; {fix})",
                                  _where_note()])
                other = self.launch("--dry-run", "parts.json")
                self.assertEqual(other.returncode, 127)
                self.assertEqual(other.stdout, "")
                self.assertEqual(other.stderr.strip().splitlines(),
                                 [f"genprompt: no working Python 3 found (tried python3, python, py); {fix}"])
                # `--where` with anything after it is not Step 0's call, so it fails like any other call.
                self.assertEqual(self.launch("--where", "x").returncode, 127)

    def test_install_line_is_doctors_word_for_word(self):
        """U6: one install step, in doctor.py (INSTALL_PYTHON), the launcher and utilities/doctor.md,
        which says it when neither python3 nor python runs."""
        fix = _install_line()
        self.assertIn("python.org", fix)
        # Windows' own name for the setting, and only the Store stubs: the Python install manager's
        # python/python3 are app execution aliases too, and turning those off breaks it (R-U6 SHOULD-3).
        self.assertIn("Manage app execution aliases", fix)
        self.assertIn("only App Installer's python.exe and python3.exe", fix)
        self.assertIn(fix.encode("utf-8"), LAUNCHER.read_bytes())
        doctor_md = (ROOT / "utilities" / "doctor.md").read_text(encoding="utf-8")
        self.assertIn(fix, " ".join(doctor_md.split()))             # its prose wraps lines

    def test_one_python_floor_in_the_probe_the_guard_and_the_install_line(self):
        """R-U6 NIT-1: 3.9 (archive.py's str.removeprefix). The launcher's probe, doctor.py's guard
        and the install line name the same floor."""
        import re
        probe = re.findall(r"sys\.version_info >= \((\d+), (\d+)\)", LAUNCHER.read_text(encoding="utf-8"))
        guard = re.findall(r"sys\.version_info < \((\d+), (\d+)\)",
                           (ROOT / "tools" / "doctor.py").read_text(encoding="utf-8"))
        self.assertEqual(probe, [("3", "9")])
        self.assertEqual(guard, [("3", "9")])
        self.assertIn("install Python 3.9+ ", _install_line())

    def test_no_python_note_is_archive_py_where_note_byte_for_byte(self):
        """H-F2: the launcher holds its own copy of the note; both --where outputs end with it."""
        for name in ("python3", "python", "py"):
            self.stand_in(name, works=False)
        no_py = self.launch("--where").stdout.splitlines()
        code, out = self.direct("--where")
        self.assertEqual(code, 0, out)
        self.assertEqual(no_py[-1], out.splitlines()[-1])
        self.assertEqual(no_py[-1], _where_note())
        self.assertIn(_where_note().encode("utf-8"), LAUNCHER.read_bytes())

    def test_where_output_equals_archive_py_where(self):
        self.stand_in("python3", works=True)
        proc = self.launch("--where")
        code, out = self.direct("--where")
        self.assertEqual((proc.returncode, proc.stdout + proc.stderr), (code, out))

    def test_passes_every_argument_through(self):
        self.stand_in("python3", works=True)
        for args in (("--dry-run", "no such parts file.json"), ("--where", "extra"), ("--bogus",)):
            with self.subTest(args=args):
                proc = self.launch(*args)
                code, out = self.direct(*args)
                self.assertEqual((proc.returncode, proc.stdout + proc.stderr), (code, out))


if __name__ == "__main__":
    unittest.main()
