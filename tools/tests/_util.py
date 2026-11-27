"""Shared helpers for the tools tests (stdlib only)."""
from __future__ import annotations

import importlib.util
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # the plugin root
FIXTURES = Path(__file__).resolve().parent / "fixtures"


def run_tool(script: Path, *args: str, home: Path | None = None, cwd: Path = ROOT) -> tuple[int, str]:
    """Run a tool as a subprocess and return (exit code, stdout+stderr as text)."""
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    env.pop("GENPROMPT_HOME", None)
    if home is not None:
        env["GENPROMPT_HOME"] = str(home)
    proc = subprocess.run([sys.executable, str(script), *args], cwd=str(cwd), env=env,
                          capture_output=True, encoding="utf-8", errors="replace", check=False)
    return proc.returncode, proc.stdout + proc.stderr


def _letter() -> str:
    """build_shims.LETTER, the one name for an archetype letter (R8-03, the Reviewer's C-1)."""
    spec = importlib.util.spec_from_file_location("build_shims_letter", ROOT / "tools" / "build_shims.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.LETTER


LETTER = _letter()
# An archetype letter, a dash, the command (R8-03). Never a [A-Z] glob, which skips AA-*.md, nor
# [A-X], which also skips Y and Z.
ARCHETYPE_FILE = re.compile(rf"^{LETTER}-[a-z]+\.md$")


def archetype_files(folder) -> list[Path]:
    return sorted(p for p in Path(folder).iterdir() if ARCHETYPE_FILE.match(p.name))


def error_lines(out: str) -> list[str]:
    return [ln for ln in out.splitlines() if ln.startswith("ERROR")]
