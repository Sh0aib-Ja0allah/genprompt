"""1.13.0 (study lane): the rules that answer the saved-prompt study of which commands were redone
most often (redesign 24.7%, slice 9.6%, next 6.1%, fix 5.4%, approve 4.6%). Each test pins one
proposal's rule text on its archetype, so a later edit cannot quietly undo it. Reads files only.
The lint halves of R1 and S3 are pinned in test_prompt_lint (LookFirst, DecisionSource).
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import ROOT  # noqa: E402


def arch(stem: str) -> str:
    return (ROOT / "archetypes" / f"{stem}.md").read_text(encoding="utf-8")


def flat(stem: str) -> str:
    return " ".join(arch(stem).split())


def gen(stem: str) -> str:
    """The Generator section, flattened."""
    t = flat(stem)
    return t[t.index("## Generator"):t.index("## Required blocks")]


def tpl(stem: str) -> str:
    t = flat(stem)
    return t[t.index("## Template"):]


class Redesign(unittest.TestCase):
    def test_r1_a_team_look_stops_for_the_owner_never_my_yes(self):
        g = gen("A-redesign")
        self.assertIn("A team prompt (it carries TEAM, IN A SHARED TREE): LOOK FIRST stops for the owner's yes, "
                      "by that word, never \"my yes\" (in a team, the Prompt Engineer's)", g)
        self.assertIn("whatever the request says, and no later line lifts it", g)


class Slice(unittest.TestCase):
    def test_s1_a_filtered_gate_adds_the_suite_delta(self):
        t = tpl("D-slice")
        self.assertIn("A filtered gate (a test filter, a file list, only the tests the change reaches) adds "
                      "SUITE DELTA", t)
        self.assertIn("one full run at start records the failing tests", t)
        self.assertIn("a new failure blocks done, an old one is listed in the report", t)
        self.assertIn("In a team the Prompt Engineer may own that run once per wave", t)
        # it follows the GATE line, so each checkpoint's gate carries it
        self.assertLess(t.index("GATE: <literal commands>"), t.index("SUITE DELTA"))

    def test_s2_done_in_a_shared_tree_means_committed(self):
        t = tpl("D-slice")
        self.assertIn("A shared tree (an OCCUPIED lock or a team): done also needs `git status --porcelain -- <the unit's "
                      "paths>` to print nothing", t)
        self.assertIn("the report lists each of those paths still uncommitted, as landed partly", t)


if __name__ == "__main__":
    unittest.main()
