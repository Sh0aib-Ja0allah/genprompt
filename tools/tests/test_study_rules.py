"""1.13.0 (study lane): the rules that answer the saved-prompt study of which commands were redone
most often (redesign 24.7%, slice 9.6%, next 6.1%, fix 5.4%, approve 4.6%). Each test pins one
proposal's rule text on its archetype, so a later edit cannot quietly undo it. Reads files only.
The lint halves of R1 and S3 are pinned in test_prompt_lint (LookFirst, DecisionSource).
"""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import ROOT  # noqa: E402

_spec = importlib.util.spec_from_file_location("shims_study_rules", ROOT / "tools" / "build_shims.py")
SHIMS = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(SHIMS)          # C4 (1.14.0): the Required lists live in REQUIRED


def arch(stem: str) -> str:
    return (ROOT / "archetypes" / f"{stem}.md").read_text(encoding="utf-8")


def flat(stem: str) -> str:
    return " ".join(arch(stem).split())


def gen(stem: str) -> str:
    """The Generator section, flattened."""
    t = flat(stem)
    return t[t.index("## Generator"):t.index("## Template")]


def tpl(stem: str) -> str:
    t = flat(stem)
    return t[t.index("## Template"):]


def blocks_section(sec: str) -> str:
    """One `### <sec> ` section of guide/03-blocks.md, flattened."""
    t = (ROOT / "guide" / "03-blocks.md").read_text(encoding="utf-8")
    start = t.index(f"\n### {sec} ")
    end = t.find("\n### ", start + 1)
    return " ".join(t[start:end if end > 0 else len(t)].split())


class Redesign(unittest.TestCase):
    def test_r1_a_team_look_stops_for_the_owner_never_my_yes(self):
        g = gen("A-redesign")
        self.assertIn("A team prompt (it carries TEAM, IN A SHARED TREE): LOOK FIRST's stop is §4.32's team form, "
                      "never \"my yes\" (in a team, the Prompt Engineer's)", g)
        self.assertIn("whatever the request says, and no later line lifts it", g)
        # R-integ113 S2 + N6: one wording, in §4.32, says how the owner's yes reaches a worker
        look = blocks_section("4.32")
        self.assertIn("In a team only the owner's yes counts and the Prompt Engineer never gives it, so the stop "
                      "reads: \"stop, send the pictures to the Prompt Engineer and wait for a prompt whose OWNER'S "
                      "WORDS approve them\".", look)
        self.assertNotIn("OWNER'S WORDS approve", flat("A-redesign"))


class Slice(unittest.TestCase):
    def test_s1_a_filtered_gate_adds_the_suite_delta(self):
        t = tpl("D-slice")
        self.assertIn("A filtered gate (a test filter, a file list, only the tests the change reaches) adds "
                      "SUITE DELTA", t)
        # CP24 slice-filtered-gate: "record any failing tests ... compares the two" named neither the
        # names nor the empty list, so a pass count could stand in for the comparison
        self.assertIn("one full run at start, before any change, lists the failing tests by name, or \"none "
                      "failing, <n> passed\" (or name the last known list and its date)", t)
        self.assertIn("one at the end, after the last change, is compared with that list by name, never by count",
                      t)
        self.assertIn("a new failure blocks done, whatever the filtered gate showed: stop and report it", t)
        self.assertIn("the report gives both lists, an old failure marked already failing", t)
        self.assertIn("In a team the Prompt Engineer may own that run once per wave", t)
        # it follows the GATE line, so each checkpoint's gate carries it
        self.assertLess(t.index("GATE: <literal commands>"), t.index("SUITE DELTA"))

    def test_s2_done_in_a_shared_tree_means_committed(self):
        t = tpl("D-slice")
        # R-integ113 N5: the same form as J-next's
        self.assertIn("A shared tree (an OCCUPIED lock or a team): done also needs `git status --porcelain -uall -- "
                      "<the unit's paths>` to print nothing", t)
        self.assertIn("the report lists each of those paths still uncommitted, as landed partly", t)


class Traps(unittest.TestCase):
    def test_a_trap_resting_on_a_tools_behaviour_is_assumed(self):
        # CP24 slice-shared-tree: a TRAPS line stated which files `node --test` picks up as fact; the
        # ASSUMED form stood only in §4.10's decisions
        traps = blocks_section("4.11")
        self.assertIn("A mechanism no repo file shows (what a `git commit` takes, which files a test runner "
                      "picks up, how a framework behaves) ends in §4.10's ASSUMED form.", traps)
        # every excerpt with the block carries the form it names
        for ex in sorted((ROOT / "guide" / "blocks").glob("*.md")):
            t = ex.read_text(encoding="utf-8")
            if "\n### 4.11 " in t:
                self.assertIn("\n### 4.10 ", t, ex.name)


class ReviewFixes(unittest.TestCase):
    """R-integ113: the review of integ/1.13.0 before its paid test (S1, S3-S5)."""

    def test_s1_the_team_git_line_forbids_chained_git_not_every_pipe(self):
        team = blocks_section("4.28")
        self.assertIn("Git: one plain git command per call, run from this repository's folder; never `git -C`, a "
                      "`cd`, or a git command chained with `&&`, `;` or a pipe.", team)
        self.assertNotIn("a second command chained", team)
        pe = " ".join((ROOT / "utilities" / "prompt-engineer.md").read_text(encoding="utf-8").split())
        self.assertIn("never write `git -C`, a `cd`, a chained git command or a message file in `.git/` into one "
                      "(other commands may pipe).", pe)

    def test_s1_each_git_pipe_and_cd_the_archetypes_write_has_a_team_form(self):
        # §4.15: one git command per call, and the diff kept so it can be re-applied
        fals = blocks_section("4.15")
        self.assertIn("reverse-apply the fix to your own paths only, one git command per call: `git diff {base} "
                      "--output={scratch dir}/fix.diff -- {paths}`, `git apply -R {scratch dir}/fix.diff`, run the "
                      "test, then `git apply {scratch dir}/fix.diff`.", fals)
        self.assertNotIn("| git apply", fals)
        self.assertIn("(in a team, where git takes no pipe: run that `git diff` alone and count its matching `+` "
                      "lines)", tpl("H-commit"))
        self.assertIn("In a team (no git pipe): add `--output={scratch dir}/drift.diff` to the `git diff`, then "
                      "grep that file.",
                      gen("A-redesign"))
        self.assertIn("in a team the filter or the tool's folder flag, never `cd`, because the shell keeps that "
                      "folder for the next git call", tpl("D-slice"))
        # every git pipe left in a template sits beside its team form
        for stem in ("A-redesign", "H-commit"):
            self.assertIn("in a team", flat(stem).lower(), stem)

    def test_s4_investigate_names_the_test_that_should_have_failed(self):
        t = tpl("X-investigate")
        step4 = t[t.index("STEP 4: ROOT CAUSE"):t.index("STEP 5:")]
        self.assertIn("plus the test that should have failed and why it did not: a green suite is no evidence "
                      "here, because the bug lives where the tests miss.", step4)

    def test_s5_the_occupied_tree_inserts_name_their_file(self):
        for stem in ("P-review", "Z-sync"):
            a = flat(stem)
            self.assertIn("[INSERT §4.27 OCCUPIED TREE (guide/blocks/occupied.md), if the occupancy check fired]",
                          a, stem)
            self.assertIn("§4.27 when occupied (guide/blocks/occupied.md)", SHIMS.REQUIRED[stem], stem)
            self.assertTrue((ROOT / "guide" / "blocks" / "occupied.md").is_file())


if __name__ == "__main__":
    unittest.main()
