"""HC-e (1.7.0): the plugin copy `claude plugin eval` runs, without the Step-0 injection token.

`claude plugin eval` on Windows refuses any shell grant ("A shell tool (Bash or PowerShell) was
granted but this machine cannot confine it ... the run was refused rather than run unconfined"),
so every command's Step-0 injection (build_shims: !`<LAUNCHER> --where`) is refused and Claude Code
aborts the command at 0 turns. evals/run.py therefore hands the eval a staged copy: the candidate's
HEAD by `git archive`, with exactly that token deleted from commands/*.md, nothing in its place.
The token is the candidate's own build_shims.WHERE_CALL, so a change there cannot leave the stage
deleting nothing. evals/realuse/run.py does NOT stage: it grants the launcher and covers the
injection path itself.

stage() raises StageError unless (a) the replacements equal the commands/*.md files holding the
token (computed: a design with no token stages with 0), (b) every changed file differs from the
archive by the token alone, and (c) nothing outside commands/*.md changed.
"""
from __future__ import annotations

import importlib.util
import io
import subprocess
import tarfile
import tempfile
from pathlib import Path


class StageError(RuntimeError):
    """The staged copy is not the archive minus the Step-0 token: the eval must not run on it."""


def where_token(plugin: Path) -> str:
    """The Step-0 injection exactly as the plugin's build_shims writes it: `!` + WHERE_CALL."""
    spec = importlib.util.spec_from_file_location("build_shims_for_stage",
                                                  plugin / "tools" / "build_shims.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return "!" + mod.WHERE_CALL


def archive(plugin: Path, dest: Path) -> Path:
    """The plugin's HEAD, as `git archive` gives it, extracted into dest (which must not exist)."""
    tar = subprocess.run(["git", "-C", str(plugin), "archive", "--format=tar", "HEAD"],
                         capture_output=True, check=True).stdout
    dest.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        t.extractall(dest, filter="data")
    return dest


def _files(root: Path) -> dict[str, Path]:
    return {p.relative_to(root).as_posix(): p for p in root.rglob("*") if p.is_file()}


def _is_command(rel: str) -> bool:
    return rel.startswith("commands/") and rel.count("/") == 1 and rel.endswith(".md")


def verify(clean: Path, staged: Path, token: str) -> int:
    """The token replacements in staged against a clean archive; StageError unless (a)-(c) hold."""
    a, b = _files(clean), _files(staged)
    if a.keys() != b.keys():
        raise StageError(f"(c) files added or removed: {sorted(a.keys() ^ b.keys())[:5]}")
    holding = [rel for rel in a if _is_command(rel) and token in a[rel].read_text(encoding="utf-8")]
    replaced = 0
    for rel in sorted(a):
        old, new = a[rel].read_bytes(), b[rel].read_bytes()
        if old == new:
            continue
        if not _is_command(rel):
            raise StageError(f"(c) {rel} changed, and only commands/*.md may")
        text = old.decode("utf-8")
        if new.decode("utf-8", errors="replace") != text.replace(token, ""):
            raise StageError(f"(b) {rel} differs from the archive by more than the token")
        replaced += text.count(token)
    left = [rel for rel in b if _is_command(rel) and token in b[rel].read_text(encoding="utf-8")]
    if replaced != len(holding) or left:
        raise StageError(f"(a) {replaced} token replacement(s) for {len(holding)} command file(s) "
                         f"holding it; still holding it: {left[:5]}")
    return replaced


def stage(plugin: Path, dest: Path) -> tuple[Path, int]:
    """Stage plugin's HEAD at dest without the Step-0 token: (dest, replacements)."""
    status = ["git", "-C", str(plugin), "status", "--porcelain", "--untracked-files=no"]
    dirty = subprocess.run(status, capture_output=True, text=True, check=True).stdout
    if dirty.strip():
        raise StageError(f"{plugin} has uncommitted changes: the stage copies HEAD, so they would "
                         "not be evaluated; commit them first")
    archive(plugin, dest)
    token = where_token(dest)
    for p in sorted((dest / "commands").glob("*.md")):
        text = p.read_bytes().decode("utf-8")
        if token in text:
            p.write_bytes(text.replace(token, "").encode("utf-8"))
    with tempfile.TemporaryDirectory(prefix="gp-stage-clean-", ignore_cleanup_errors=True) as d:
        return dest, verify(archive(plugin, Path(d) / "clean"), dest, token)
