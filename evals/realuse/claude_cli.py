"""How the evals start `claude` (CP20 ruling 2). On Windows `claude` on PATH is often the npm
`claude.cmd` shim, and cmd.exe stops a command line at 8,191 characters ("The command line is too
long."): realuse/run.py's compare line, mostly its --disallowedTools list, is about 16,000. The shim
only starts the claude.exe beside it with the same arguments, so that exe is called directly, where
CreateProcess allows 32,767. Before any call, guard() measures the final line and refuses, at no
cost, one past the launcher's limit."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

WINDOWS = os.name == "nt"
SHIM_LIMIT = 8_000          # cmd.exe: 8,191, less room for its own `/c "..."` wrapper
NATIVE_LIMIT = 32_000       # CreateProcess: 32,767
SHIM_SUFFIXES = (".cmd", ".bat")
# The npm shim's last line: "%dp0%\node_modules\@anthropic-ai\claude-code\bin\claude.exe"   %*
SHIM_TARGET = re.compile(r'"%dp0%\\([^"%]+?\.exe)"', re.IGNORECASE)


NPM_EXE = Path("node_modules", "@anthropic-ai", "claude-code", "bin", "claude.exe")


def behind_shim(shim: Path) -> Path | None:
    """The .exe an npm .cmd shim starts (read from the shim, else npm's usual place beside it), or
    None when there is none, as with an older shim that runs node on a .js file."""
    try:
        m = SHIM_TARGET.search(shim.read_text(encoding="utf-8", errors="replace"))
    except OSError:
        m = None
    # split at either slash, so the shim's backslashes make a path off Windows too (CI, tests)
    exe = shim.parent / (Path(*re.split(r"[\\/]", m.group(1))) if m else NPM_EXE)
    return exe if exe.is_file() else None


def resolve(found: str | None = None) -> str | None:
    """`claude` on PATH, or the claude.exe behind it when it is an npm .cmd shim; None if absent."""
    found = found or shutil.which("claude")
    if found and found.lower().endswith(SHIM_SUFFIXES):
        exe = behind_shim(Path(found))
        return str(exe) if exe else found
    return found


def refusal(cmd: list[str]) -> str | None:
    """Why `cmd` cannot start on this host, or None. Off Windows there is no such limit here."""
    if not WINDOWS or not cmd:
        return None
    shim = str(cmd[0]).lower().endswith(SHIM_SUFFIXES)
    limit = SHIM_LIMIT if shim else NATIVE_LIMIT
    n = len(subprocess.list2cmdline([str(c) for c in cmd]))
    if n <= limit:
        return None
    return (f"refused before any claude call ($0): the command line is {n:,} characters, past the "
            f"{limit:,} allowed for {Path(cmd[0]).name} ("
            + ("cmd.exe stops an npm .cmd shim at 8,191, and no claude.exe was found behind it"
               if shim else "CreateProcess stops at 32,767") + "). Shorten the argument list.")


def guard(cmd: list[str]) -> None:
    """Exit with refusal(cmd) before a call that could not start; nothing is spent."""
    why = refusal(cmd)
    if why:
        raise SystemExit(why)
