"""IMP-11, the short form for rulings (guide/03-blocks.md §4.29, `:approve --short`).

§4.29 is read on demand: no excerpt carries it, while E's archetype cites it. A short ruling's
chat verdict counts the 7 rows of its own check, and archive.py writes one cleanly. The flag
itself is pinned in test_build_shims (per-command flags). Synthetic text only, in temporary
homes.
"""
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import ROOT, run_tool  # noqa: E402

DOCTOR = ROOT / "tools" / "doctor.py"
SHIMS_PY = ROOT / "tools" / "build_shims.py"
ARCHIVE_PY = ROOT / "tools" / "archive.py"


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


DOC = load(DOCTOR, "doctor_short_under_test")
SHIMS = load(SHIMS_PY, "shims_short_under_test")

NAME = "2026-11-27-approve-demo-run-parked.md"
PARENT = "2026-11-27-test-demo-ci-container.md"
BLOCK = "\n".join((
    "```text",
    'RULING 1 for "demo : Worker D": the container run is parked, not failed.',
    f"Parent: {PARENT}",
    "Repo: C:/work/demo (branch main), as in the parent.",
    "Decided by the Prompt Engineer at 12:26.",
    '1. PARKED: "docker version shows a client and no server". Do not start, install or',
    "   reconfigure Docker. Leave the tree as it is; the run repeats on the next candidate.",
    "Gates: no gates: this ruling changes no code.",
    "Everything else in the parent stands: anchor, contract, gates, stop-list, mode, team block and",
    "report address. This ruling approves no push, merge, tag, release or deploy.",
    'Report one GENPROMPT-REPORT line to "demo : Prompt Engineer", with',
    f"Prompt: {NAME}.",
    "Stop here: leave the branch at its current head, then report.",
    "```",
))
S_TABLE = "\n".join((
    "| # | Item | Verdict | Reason |",
    "|---|---|---|---|",
    "| S1 | seven-point test | PASS | a park of a blocked, still-running prompt |",
    "| S2 | parent named, anchor absolute | PASS | Parent line and Repo line |",
    "| S3 | author line | PASS | Decided by the Prompt Engineer at 12:26 |",
    "| S4 | gates, nothing outward | PASS | no gates; forbids an install |",
    "| S5 | worker quoted verbatim | PASS | the worker's blocker quoted |",
    "| S6 | report line, terminal imperative | PASS | GENPROMPT-REPORT names this file |",
    "| S7 | archived by archive.py | PASS | temporary home |",
))
PARTS = {
    "key": "demo", "repo": "demo", "path": "C:/work/demo", "date": "2026-11-27",
    "archetype": "E", "slug": "demo-run-parked", "follows": PARENT,
    "task": f"short ruling: park the container run of {PARENT}",
    # A17 (1.8.3): §10.8 item 5, the parts carry copy; only the hook writes the name after the send
    "flags": "--send --short", "via": "continuation", "lock": "go", "sent": "copy",
    "header_table": f"| Date | 2026-11-27 |\n| Archetype | E (short ruling, §4.29) |\n| Follows | {PARENT} |",
    "grounding": f"Grounding: the parent {PARENT} (sent to demo : Worker D).",
    "prompt": BLOCK,
    "self_check": S_TABLE,
}


def verdict(n_pass: int) -> str:
    return f"Self-check: {n_pass} PASS · 0 N/A · 0 FAIL (full table in the archive file)"


class ShortRuling(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.home = Path(self._tmp.name) / "home"
        self.home.mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def archive(self) -> tuple[int, str, str]:
        src = Path(self._tmp.name) / "parts.json"
        src.write_text(json.dumps(PARTS), encoding="utf-8")
        card = self.home / "generated-prompts" / "by-repo" / "demo.profile.md"   # 1.4.1 WARNs without one
        card.parent.mkdir(parents=True, exist_ok=True)
        card.write_text("---\nrepo: demo\n---\n", encoding="utf-8")
        rc, out = run_tool(ARCHIVE_PY, str(src), home=self.home)
        f = self.home / "generated-prompts" / "demo" / NAME
        return rc, out, f.read_text(encoding="utf-8") if f.exists() else ""

    def test_the_content_floor_names_the_short_ruling(self):
        # C2 (1.7.0): §4.21's floor and the team spec both say a short ruling meets it through
        # its parent, so the floor never asks a ruling for slots its parent carries
        blocks = (ROOT / "guide" / "03-blocks.md").read_text(encoding="utf-8")
        floor = " ".join(blocks[blocks.index("### 4.21"):blocks.index("### 4.22")].split())
        self.assertIn("a short ruling, §4.29, meets it through its parent", floor)
        spec = " ".join((ROOT / "utilities" / "prompt-engineer.md").read_text(encoding="utf-8").split())
        self.assertIn("A short ruling (§4.29) meets the floor through its parent.", spec)

    def test_e_lets_a_short_ruling_skip_its_template_and_list(self):
        # C3 (1.7.0): E's Required blocks would bind a short ruling; the pointer frees it, and
        # §4.29 stays off the list, because a listed block is inserted and §4.29 is on demand
        text = (ROOT / "archetypes" / "E-approve.md").read_text(encoding="utf-8")
        self.assertIn("may use §4.29 in place of the template below, read only then.", " ".join(text.split()))
        # C4 (1.14.0): the list left the loaded file for build_shims REQUIRED; §4.29 is still off it
        self.assertNotIn("4.29", " ".join(SHIMS.REQUIRED["E-approve"]))

    def test_no_excerpt_carries_4_29_while_e_cites_it(self):
        self.assertIn("4.29", SHIMS.ON_DEMAND_BLOCKS)
        self.assertIn("### 4.29 Short ruling", (ROOT / "guide" / "03-blocks.md").read_text(encoding="utf-8"))
        self.assertIn("§4.29", (ROOT / "archetypes" / "E-approve.md").read_text(encoding="utf-8"))
        for p in sorted((ROOT / "guide" / "blocks").glob("*.md")):
            self.assertNotIn("### 4.29", p.read_text(encoding="utf-8"), p.name)
        for r in SHIMS.ARCHETYPES:
            self.assertNotIn("4.29", SHIMS.excerpt_ids(r), r.cmd)

    def test_archive_writes_a_short_ruling_cleanly(self):
        rc, out, text = self.archive()
        self.assertEqual(rc, 0, out)
        self.assertNotIn("WARN", out)
        self.assertNotIn("FAIL", out)
        res = {c: s for c, s, _d in DOC.lint_prompt(text, NAME, DOC.cmd_map())}
        self.assertTrue(res and all(s == "PASS" for s in res.values()), res)

    def test_short_verdict_counts_seven_and_23_warns(self):
        _rc, out, text = self.archive()
        self.assertTrue(text, out)
        chat = text.replace("```\n\n| # | Item |", "```\n\n{v}\n\n| # | Item |", 1)
        self.assertIn("{v}", chat)
        res = {c: (s, d) for c, s, d in DOC.lint_prompt(chat.replace("{v}", verdict(7)), NAME, DOC.cmd_map())}
        self.assertEqual(res["verdict-line"][0], "PASS", res["verdict-line"])
        n = DOC.checklist_rows()
        res = {c: (s, d) for c, s, d in DOC.lint_prompt(chat.replace("{v}", verdict(n)), NAME, DOC.cmd_map())}
        self.assertEqual(res["verdict-line"][0], "WARN", res["verdict-line"])
        self.assertIn("short ruling", res["verdict-line"][1])


if __name__ == "__main__":
    unittest.main()
