"""Seed the next-series case's root archive into the case's own genprompt home (B11, 1.8.2).

usage: python seed.py <repo> <home>      (scaffold-lib.sh series_root_seeded: $PWD and $HOME)

The case tests §4.31's detection of a series (guide/03-blocks.md), so the root its report names,
2026-10-02-fix-invoice-money.md, must be in the archive the generator walks. It is written the way
the generator writes one: tools/archive.py on a parts file (Reviewer condition on B11), never by
hand. The key and path are the repo's own (the eval's cwd), as the generator derives them; the
prompt text is the case's (build_cases.SERIES_ROOT, one source).

Only this case's home is touched: the archive goes to <home>/.genprompt (GENPROMPT_HOME is set to
it for archive.py, so one inherited from elsewhere is never written), the repo must be inside
<home> (the eval's layout: <tmp>/home/cwd), and a home that already has a .genprompt is refused
(a fresh case home has none). A fresh real home (a CI box with no ~/.genprompt yet) looks the
same, so the seed also needs the eval scaffold's marker, GENPROMPT_EVAL_SCAFFOLD=1, which only
scaffold-lib.sh's series_root_seeded sets (Reviewer N-1 on B11): a hand run writes nothing. Afterwards
the seed record, structural.seed_record(home) (the run's temp root beside <home>, never inside it:
B14, Reviewer N-2 on B11), holds each seeded file's digest, so lint/structural.py's no-writes check
skips exactly those files, unchanged. Since that record goes to <home>'s parent, the home must be
the eval's <tmp>/home or sit below the temp dir (B15, Reviewer N-1 on B14).
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

FIXTURES = Path(__file__).resolve().parent.parent
PLUGIN = FIXTURES.parent.parent
sys.dont_write_bytecode = True     # no __pycache__ in the plugin's source tree
sys.path.insert(0, str(PLUGIN / "evals"))
sys.path.insert(0, str(PLUGIN / "evals" / "lint"))
import build_cases  # noqa: E402
import structural  # noqa: E402   the seed record's place, one source

ROOT_FILE = "2026-10-02-fix-invoice-money.md"
MARKER = "GENPROMPT_EVAL_SCAFFOLD"


def root_prompt() -> str:
    """The root's fenced prompt: SERIES_ROOT without its two intro lines."""
    return build_cases.SERIES_ROOT.split("\n\n", 1)[1]


def parts(repo: Path) -> dict:
    key = repo.name.lower().replace("_", "-").replace(" ", "-")
    body = ("\n| Field | Value |\n|---|---|\n| Repo | ledgerlite, branch main |\n"
            "| Archetype | L: Fix |\n\n"
            "Grounding: the defects are the case's (evals/build_cases.py SERIES_ROOT); seeded for "
            "the next-series eval.\n\n````text\n" + root_prompt() + "\n````\n\n"
            "| # | Item | Verdict | Reason |\n|---|---|---|---|\n"
            "| 21 | Length | PASS | the root of a fix series |\n")
    return {"key": key, "repo": "ledgerlite", "path": repo.as_posix(), "date": "2026-10-02",
            "archetype": "L", "follows": "-", "slug": "invoice-money",
            "task": "Fix D1 and D2 in src/invoice.js, one unit each", "flags": "-", "via": "cwd",
            "lock": "accepted", "body": body}


def digests(root: Path) -> dict[str, str]:
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()}


def scratch_home(home: Path) -> bool:
    """Whether home.parent may take the seed record: the eval's layout names the home "home"
    (<tmp>/home), or its parent is below the temp dir (not the temp root, which other runs share).
    A real home's parent (/home, C:/Users) is neither. home is resolved."""
    tmp = Path(tempfile.gettempdir()).resolve()
    return home.name == "home" or tmp in home.parent.parents


def seed(repo: Path, home: Path) -> Path:
    if os.environ.get(MARKER) != "1":
        sys.exit(f"seed: {MARKER}=1 is not set (only the eval scaffold runs this seed): nothing written")
    repo, home = repo.resolve(), home.resolve()
    if home == repo or home not in repo.parents:
        sys.exit(f"seed: the repo is not inside the case home ({repo.name}): nothing written")
    if not scratch_home(home):
        sys.exit(f"seed: the home ({home.name}) is not the eval's <tmp>/home and not below the temp "
                 "dir: nothing written")
    gp = home / ".genprompt"
    if gp.exists():
        sys.exit("seed: the home already has a .genprompt (not a fresh case home): nothing written")
    fd, src = tempfile.mkstemp(suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(parts(repo), f)
    try:
        p = subprocess.run([sys.executable, str(PLUGIN / "tools" / "archive.py"), src],
                           capture_output=True, text=True, encoding="utf-8", errors="replace",
                           env={**os.environ, "GENPROMPT_HOME": str(gp)})
    finally:
        os.unlink(src)
    if p.returncode != 0:
        sys.exit(f"seed: archive.py exit {p.returncode}\n{p.stdout}{p.stderr}")
    structural.seed_record(home).write_text(json.dumps(digests(gp), indent=1), encoding="utf-8")
    return gp / "generated-prompts" / parts(repo)["key"] / ROOT_FILE


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__.splitlines()[2])
    seed(Path(sys.argv[1]), Path(sys.argv[2]))
