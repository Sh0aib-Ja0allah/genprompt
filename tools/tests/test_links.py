"""1.9.0: README's team mode and hooks moved to TEAM.md and HOOKS.md, and its known issues to their
own heading (KNOWN-ISSUES.md since 1.10.0). Every relative link in the repo's Markdown, and every
`#anchor` on one, must still name a file that exists and a heading that file has (GitHub's anchor
rule), so a later move cannot leave a dead link behind. Links inside fenced blocks and code spans
are text, not links, and are skipped."""
from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import ROOT  # noqa: E402

LINK = re.compile(r"!?\[[^\]]*\]\(\s*([^)\s]+)(?:\s+\"[^\"]*\")?\s*\)")
HTML = re.compile(r"""<(?:img|a)\b[^>]*?\b(?:src|href)=["']([^"']+)["']""", re.I)
HEADING = re.compile(r"^ {0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
FENCE = re.compile(r"^ {0,3}(```|~~~)")


def markdown_files() -> list[Path]:
    try:
        out = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z", "--", "*.md"],
                             capture_output=True, check=True).stdout.decode("utf-8")
        return [ROOT / p for p in out.split("\0") if p]
    except (OSError, subprocess.CalledProcessError):        # not a git checkout: walk the tree
        found = []
        for dirpath, dirnames, filenames in os.walk(ROOT):
            dirnames[:] = [d for d in dirnames if (not d.startswith(".") or d == ".github")
                           and d not in {"__pycache__", "dist", "docs", "node_modules"}]
            found += [Path(dirpath) / f for f in filenames if f.endswith(".md")]
        return found


def prose_lines(text: str):
    """(line number, line) outside fenced blocks, with code spans blanked."""
    fence = None
    for n, line in enumerate(text.split("\n"), 1):
        m = FENCE.match(line)
        if m:
            fence = None if fence == m.group(1) else (fence or m.group(1))
            continue
        if fence is None:
            yield n, re.sub(r"`+[^`]*`+", "", line)


def slug(heading: str) -> str:
    """GitHub's anchor for a heading: the rendered text, lower case, punctuation dropped, spaces to -."""
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", heading)       # a link keeps its text
    text = re.sub(r"<[^>]+>", "", text).replace("`", "")
    text = re.sub(r"(\*\*|__|\*)", "", text)
    return re.sub(r"[^\w\- ]", "", text.lower()).replace(" ", "-")


def anchors(path: Path) -> set[str]:
    seen: dict[str, int] = {}
    out = set()
    for _n, line in prose_lines(path.read_text(encoding="utf-8")):
        m = HEADING.match(line)
        if not m:
            continue
        base = slug(m.group(2))
        k = seen.get(base, 0)
        seen[base] = k + 1
        out.add(base if k == 0 else f"{base}-{k}")
    return out


def dead_links() -> list[str]:
    bad, cache = [], {}
    for md in markdown_files():
        for n, line in prose_lines(md.read_text(encoding="utf-8")):
            for target in LINK.findall(line) + HTML.findall(line):
                if re.match(r"[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith(("<", "//")):
                    continue                                       # a URL, or a placeholder
                if "{" in target or "<" in target:
                    continue
                path, _, anchor = target.partition("#")
                dest = (md.parent / path).resolve() if path else md
                where = f"{md.relative_to(ROOT).as_posix()}:{n}: {target}"
                if ROOT.resolve() not in dest.parents and dest != ROOT.resolve():
                    bad.append(where + " (outside the repo)")
                elif not dest.exists():
                    bad.append(where + " (no such file)")
                elif anchor and dest.suffix == ".md":
                    if dest not in cache:
                        cache[dest] = anchors(dest)
                    if anchor not in cache[dest]:
                        bad.append(where + " (no such heading)")
    return bad


class Links(unittest.TestCase):
    def test_the_anchor_rule_matches_githubs(self):
        for heading, want in (("Team mode (EXPERIMENTAL)", "team-mode-experimental"),
                              ("Known issues in 1.9.0", "known-issues-in-190"),
                              ("Step 0's `--where` lines and the dry-run record",
                               "step-0s---where-lines-and-the-dry-run-record"),
                              ("12. Keeping this current", "12-keeping-this-current"),
                              ("The [README](README.md) **map**", "the-readme-map")):
            self.assertEqual(slug(heading), want, heading)

    def test_links_in_code_are_text(self):
        # a code span and a fenced block hold text, not links
        text = "See [x](#nowhere) and `[y](#nowhere)`.\n```\n[z](#nowhere)\n```\n# Here\n[w](#here)\n"
        lines = [(n, l) for n, l in prose_lines(text)]
        found = [t for _n, l in lines for t in LINK.findall(l)]
        self.assertEqual(found, ["#nowhere", "#here"])

    def test_every_relative_link_and_anchor_resolves(self):
        self.assertGreater(len(markdown_files()), 20)
        self.assertEqual(dead_links(), [])

    def test_the_moved_sections_are_linked_from_readme(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for target in ("TEAM.md", "HOOKS.md", "KNOWN-ISSUES.md", "HOOKS.md#switching-the-hooks-off"):
            self.assertTrue(f"]({target})" in readme, target)      # no 18 K dump on a miss


def section(text: str, heading: str) -> str:
    """From `heading` (a whole line) to the next heading of the same or a higher level."""
    level = heading.split(" ")[0]
    start = text.index(f"\n{heading}\n") + 1
    nxt = re.search(rf"^#{{1,{len(level)}}} ", text[start + len(heading):], re.M)
    return text[start:start + len(heading) + nxt.start()] if nxt else text[start:]


def install_python() -> str | None:
    """doctor.py's INSTALL_PYTHON, read without importing doctor; None before U6 (1.10.0) lands it."""
    tree = ast.parse((ROOT / "tools" / "doctor.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "INSTALL_PYTHON" for t in node.targets):
            return ast.literal_eval(node.value)
    return None


class FrontDoor(unittest.TestCase):
    """U3 (1.10.0): README is the front door. Its known issues (23% of it in 1.9.0) moved to
    KNOWN-ISSUES.md, leaving a short box for the default two-chat loop, and Quick start walks
    through a first prompt. The caps keep it from growing back."""

    @classmethod
    def setUpClass(cls):
        cls.readme = (ROOT / "README.md").read_text(encoding="utf-8")
        cls.known = (ROOT / "KNOWN-ISSUES.md").read_text(encoding="utf-8")

    def test_readme_stays_short(self):
        # 1.11.0 raised both caps once (17,618 B and 300 lines at 1.10.0): `:humanize` adds a short
        # section and R1 puts its one exception into both read-only promises, word for word
        self.assertLessEqual(len(self.readme.encode("utf-8")), 19_500)
        self.assertLessEqual(self.readme.count("\n"), 320)

    def test_the_box_has_three_bullets_and_links_the_known_issues(self):
        box = section(self.readme, "## Before you rely on it")
        self.assertLessEqual(len(box.encode("utf-8")), 700, box)
        self.assertEqual(len(re.findall(r"^- ", box, re.M)), 3, box)
        self.assertIn("](KNOWN-ISSUES.md)", box)
        self.assertEqual(re.findall(r"^## Known issues", self.readme, re.M), [])

    def test_the_known_issues_name_this_release(self):
        # a release that forgets to move the heading fails here, so old issues cannot pass as new
        version = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
        first = re.search(r"^## (.+)$", self.known, re.M)
        self.assertEqual(first.group(1), f"Known issues in {version}")
        self.assertEqual(len(re.findall(r"^## ", self.known, re.M)), 1)
        for group in ("### Hooks off", "### Team mode"):
            self.assertIn(f"\n{group}\n", self.known)

    def test_the_first_prompt_walkthrough(self):
        quick = section(self.readme, "## Quick start")
        walk = section(quick, "### Your first prompt")
        self.assertLessEqual(len(walk.encode("utf-8")), 1_200, walk)
        self.assertEqual(len(re.findall(r"^\d\. ", walk, re.M)), 5, walk)
        self.assertIn("--go", walk)
        self.assertIn("/add-dir <path>", walk)
        install = install_python()
        self.assertIsNotNone(install)       # U6 (1.10.0)
        # the no-Python case is U6's install line, word for word; the home line is in Step 0's reply,
        # not the lock, and the lock and the prompt still come (R-U3)
        self.assertIn(" ".join(install.split()), " ".join(walk.split()))
        self.assertNotIn("in the lock)", walk)
        self.assertIn("you still get the lock and the prompt", " ".join(walk.split()))


if __name__ == "__main__":
    unittest.main()
