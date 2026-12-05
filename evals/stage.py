"""HC-e (1.7.0): the plugin copy `claude plugin eval` runs, without the Step-0 injection token.

`claude plugin eval` on Windows refuses any shell grant ("A shell tool (Bash or PowerShell) was
granted but this machine cannot confine it ... the run was refused rather than run unconfined"),
so every command's Step-0 injection (build_shims: !`<LAUNCHER> --where`) is refused and Claude Code
aborts the command at 0 turns. evals/run.py therefore hands the eval a staged copy: the candidate's
HEAD by `git archive`, with exactly that token deleted from commands/**/*.md, nothing in its place.
The token is the candidate's own build_shims.WHERE_CALL, read with ast and never executed (L-1), so
a change there cannot leave the stage deleting nothing. evals/realuse/run.py does NOT stage: it
grants the launcher and covers the injection path itself.

stage() raises StageError unless (a) the replacements equal the command files holding the token
(computed: a design with no token stages with 0), (b) every changed file differs from the archive
by the token alone, (c) nothing outside commands/**/*.md changed, and (d, M-1) no command file
still holds a `!` span of Claude Code's shape, so no shell injection reaches plugin eval. It also
refuses a token of the wrong shape (L-2), uncommitted changes, and an archive that is not HEAD:
export-ignore or export-subst in .gitattributes, or a file set other than `git ls-tree` (L-3).
"""
from __future__ import annotations

import ast
import io
import re
import subprocess
import tarfile
import tempfile
from pathlib import Path

SPAN_RE = re.compile(r"!`[^`]+`")       # Claude Code's `!` injection span
NOT_PLAIN = "build_shims: WHERE_CALL is not a plain string of names it defines"


class StageError(RuntimeError):
    """The staged copy is not the archive minus the Step-0 token: the eval must not run on it."""


def _literal(node: ast.expr, known: dict[str, str]) -> str:
    """A str constant, or an f-string of constants and names already read; else StageError."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        parts = []
        for v in node.values:
            if isinstance(v, ast.Constant) and isinstance(v.value, str):
                parts.append(v.value)
            elif (isinstance(v, ast.FormattedValue) and v.conversion == -1 and v.format_spec is None
                  and isinstance(v.value, ast.Name) and v.value.id in known):
                parts.append(known[v.value.id])
            else:
                raise StageError(NOT_PLAIN)
        return "".join(parts)
    raise StageError(NOT_PLAIN)


def where_token(plugin: Path) -> str:
    """The Step-0 injection exactly as the plugin's build_shims writes it: `!` + WHERE_CALL, read
    with ast (L-1: the candidate's code never runs here)."""
    path = plugin / "tools" / "build_shims.py"
    known: dict[str, str] = {}
    for node in ast.parse(path.read_text(encoding="utf-8"), filename=str(path)).body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id in ("PLUGIN_ROOT", "LAUNCHER", "WHERE_CALL")):
            known[node.targets[0].id] = _literal(node.value, known)
    token = "!" + known.get("WHERE_CALL", "")
    if not (token.startswith("!`") and token.endswith(" --where`") and "`" not in token[2:-1]):
        raise StageError(f"build_shims: the Step-0 token has the wrong shape: {token!r}")
    return token


def archive(plugin: Path, dest: Path) -> Path:
    """The plugin's HEAD, as `git archive` gives it, extracted into dest (which must not exist)."""
    tar = subprocess.run(["git", "-C", str(plugin), "archive", "--format=tar", "HEAD"],
                         capture_output=True, check=True).stdout
    dest.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        t.extractall(dest, filter="data")
    return dest


def _git(plugin: Path, *args: str, stdin: str | None = None) -> str:
    return subprocess.run(["git", "-C", str(plugin), *args], input=stdin, capture_output=True,
                          text=True, encoding="utf-8", check=True).stdout


def _archive_is_head(plugin: Path) -> None:
    """L-3: git archive drops export-ignore files and rewrites export-subst ones; refuse both."""
    files = _git(plugin, "ls-files", "-z")
    out = _git(plugin, "check-attr", "-z", "--stdin", "export-ignore", "export-subst", stdin=files)
    f = out.split("\0")
    hits = [f"{f[i]} ({f[i + 1]})" for i in range(0, len(f) - 2, 3) if f[i + 2] == "set"]
    if hits:
        raise StageError(f"git archive is not HEAD: export attributes set on {hits[:5]}")


def _files(root: Path) -> dict[str, Path]:
    return {p.relative_to(root).as_posix(): p for p in root.rglob("*") if p.is_file()}


def _is_command(rel: str) -> bool:
    return rel.startswith("commands/") and rel.endswith(".md")


def verify(clean: Path, staged: Path, token: str) -> int:
    """The token replacements in staged against a clean archive; StageError unless (a)-(d) hold."""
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
            raise StageError(f"(c) {rel} changed, and only commands/**/*.md may")
        text = old.decode("utf-8")
        if new.decode("utf-8", errors="replace") != text.replace(token, ""):
            raise StageError(f"(b) {rel} differs from the archive by more than the token")
        replaced += text.count(token)
    left = [rel for rel in b if _is_command(rel) and token in b[rel].read_text(encoding="utf-8")]
    if replaced != len(holding) or left:
        raise StageError(f"(a) {replaced} token replacement(s) for {len(holding)} command file(s) "
                         f"holding it; still holding it: {left[:5]}")
    spans = [f"{rel}: {m.group(0)[:60]}" for rel in sorted(b) if _is_command(rel)
             for m in [SPAN_RE.search(b[rel].read_text(encoding="utf-8"))] if m]
    if spans:
        raise StageError(f"(d) a `!` span would still reach plugin eval: {spans[:5]}")
    return replaced


def stage(plugin: Path, dest: Path) -> tuple[Path, int]:
    """Stage plugin's HEAD at dest without the Step-0 token: (dest, replacements)."""
    if _git(plugin, "status", "--porcelain", "--untracked-files=no").strip():
        raise StageError(f"{plugin} has uncommitted changes: the stage copies HEAD, so they would "
                         "not be evaluated; commit them first")
    _archive_is_head(plugin)
    archive(plugin, dest)
    head = set(_git(plugin, "ls-tree", "-r", "-z", "--name-only", "HEAD").split("\0")) - {""}
    if set(_files(dest)) != head:
        raise StageError(f"git archive is not HEAD: {sorted(set(_files(dest)) ^ head)[:5]} differ "
                         "from git ls-tree (export-ignore?)")
    token = where_token(dest)
    for rel, p in sorted(_files(dest).items()):
        if _is_command(rel):
            text = p.read_bytes().decode("utf-8")
            if token in text:
                p.write_bytes(text.replace(token, "").encode("utf-8"))
    with tempfile.TemporaryDirectory(prefix="gp-stage-clean-", ignore_cleanup_errors=True) as d:
        return dest, verify(archive(plugin, Path(d) / "clean"), dest, token)
