"""1.13.0 (study lane 2): fewer redos for :next, :fix and :approve.

The 1.13.0 saved-prompt study ranked the commands whose prompts later needed a correction, a redo
or a follow-up fix. Each test pins one of its proposals N1-N2, F1-F2 and A1-A2 on the archetype
source (or the picker :auto loads), so a later edit cannot quietly undo it. Reads files only.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import ROOT  # noqa: E402

ASSUMED = "ASSUMED: check <command, file or doc> first; if it is false, stop and report."


def flat(rel: str) -> str:
    return " ".join((ROOT / rel).read_text(encoding="utf-8").split())


def tpl(stem: str) -> str:
    t = flat(f"archetypes/{stem}.md")
    return t[t.index("## Template"):]


def gen(stem: str) -> str:
    """The archetype's `Generator: before emitting` section."""
    t = flat(f"archetypes/{stem}.md")
    return t[t.index("## Generator: before emitting"):t.index("## Template")]


class Next(unittest.TestCase):
    def test_n1_every_fact_handed_on_is_marked_not_only_decisions(self):
        # 5 of :next's 7 redos were an unchecked fact in a Situation or task line, where the 1.9.0
        # forms (decisions only) did not reach.
        g = gen("J-next")
        self.assertIn("Mark every other fact handed on that you did not read this run, in the "
                      "Situation, task and step lines too", g)
        self.assertIn("a number `reported, not confirmed`", g)
        self.assertIn(f"a fact the next unit acts on (how a tool behaves, where a thing sits) `{ASSUMED}`", g)
        # each ASSUMED line also becomes a check the worker runs first (the common §4.22 block)
        # CP24 next-partial run 3: "check: run `npm test` after creating it" cannot run first
        self.assertIn("Each ASSUMED line is also a §4.22 verify-at-start check, run first, so it must work "
                      "before the first change (a probe or a doc, never \"after creating it\").", g)
        # CP23 next-hybrid: 2 of 3 runs marked a line they had read (src/invoice.js:14) ASSUMED
        self.assertIn("A fact you read this run, with its `path:line`, is stated as fact, never ASSUMED, even "
                      "when the worker re-checks it.", g)
        self.assertIn("ends in a row 23 form", g)   # the decision rule it extends stays
        # CP24 next-partial: the report's `node --test` note shaped the next test file's name, but the
        # prompt left the claim out and told only the user it was unchecked
        self.assertIn("A report's note on how a tool behaves that the next unit follows is such a fact even "
                      "when the repo agrees with it: carry it ASSUMED, never drop it.", g)

    def test_a_whole_next_prompt_is_labelled_a_hybrid(self):
        # CP24 next-partial: a whole slice prompt went out as "J: Continuation (slice shape)"
        f = flat("archetypes/J-next.md")
        self.assertIn("Label it in the lock and the header: plain `J` only for a delta on a running prompt you "
                      "have read, or a closeout; a prompt that carries another archetype's blocks is a hybrid, "
                      "`J+D` (a slice or its next checkpoint), `J+L` or `J+E`, never `J (slice shape)`.", f)

    def test_n2_a_partial_parent_names_its_uncommitted_paths_and_holder(self):
        g = gen("J-next")
        self.assertIn("Landed partly (`partial`, or files left uncommitted): before writing the next "
                      "unit, name in the Situation each of the parent's paths that `git status "
                      "--porcelain -uall -- <paths>` still lists, and its holder (this worker, "
                      "another lane or session, nobody).", g)
        # CP24 next-partial run 2 left the parent's doc uncommitted until after the new flag was built
        self.assertIn("The next unit commits or hands over every one of them, docs too, before any new work; "
                      "it never builds on them unnamed.", g)
        # the command it names is one :next may run
        self.assertIn("Bash(git status:*)", (ROOT / "commands" / "next.md").read_text(encoding="utf-8"))


class Fix(unittest.TestCase):
    def test_f1_a_look_defect_gets_the_picture_step(self):
        g = gen("L-fix")
        self.assertIn("A defect in how a screen looks (position, size, colour or spacing on a named "
                      "screen), not in what it does, gets the picture before code: label the prompt "
                      "`L+A` and give that defect A's LOOK FIRST block whole.", g)
        # CP24 fix-look: the generator took the block's own exception ("a change the request spells
        # out"), so the stop came before the commit, after the edit, under a standing approval
        self.assertIn("A request that only says in words how it should look is no exception to that block and "
                      "no approved design.", g)
        self.assertIn("The stop comes before any edit to the screen's file, not before its commit, and MODE's "
                      "STANDING APPROVAL leaves that defect out.", g)
        self.assertIn("If every defect is a look, emit `:redesign` and say so in the lock.", g)
        self.assertIn("Only how a screen looks is wrong → `:redesign`, picture first",
                      flat("archetypes/L-fix.md"))
        # all 3 CP24 runs took §4.32's exceptions, so they stop at the block too
        look = flat("guide/03-blocks.md").split("### 4.32 ", 1)[1]
        self.assertIn("Not for a module, a behaviour fix or a change the request spells out, except an `L+A` "
                      "look defect, which gets it. An approved design (a picture or page, not words) in the "
                      "request keeps only the Reference line", look)
        # A owns the block the hybrid borrows
        self.assertIn("[INSERT §4.32 LOOK FIRST", flat("archetypes/A-redesign.md"))
        # L names no §4.32 itself: that would pull the whole block into every :fix excerpt
        self.assertNotIn("§4.32", flat("archetypes/L-fix.md"))

    def test_f1_auto_routes_a_look_to_redesign(self):
        row = "fix confirmed defects, or a red build (a screen's look: `:redesign`)"
        self.assertIn(row, flat("archetypes/README.md"))
        self.assertIn(f"|{row}|`:fix`|L|", flat("guide/blocks/picker.md"))

    def test_f2_one_commit_and_one_status_line_per_defect(self):
        self.assertIn("Several defects: each gets its own commit (its message names `DEFECT <n>`) "
                      "and its own done, partly or blocked line in the REPORT", gen("L-fix"))
        t = tpl("L-fix")
        self.assertIn("REPORT starting with the GENPROMPT-REPORT line, then `DEFECT <n>: done <SHA> "
                      "| partly: <what is left> | blocked: <on what>` per defect", t)
        self.assertIn("<git posture: one commit per defect,", t)


class Approve(unittest.TestCase):
    def test_a1_a_ruling_names_what_it_replaces_and_is_checked(self):
        g = gen("E-approve")
        self.assertIn("A ruling that changes a running prompt names the line it replaces: "
                      "`REPLACES <prompt file> <item or quoted line>`.", g)
        self.assertIn("check each ruling against the parent's DON'T and OUT OF SCOPE lines: one that "
                      "clashes with a standing line it does not replace fails §6 row 10.", g)
        # R-integ113 N4: row 23 has no clause about a clash; row 10 bounds scope by these lines
        self.assertIn("Scope is bounded negatively", flat("guide/04-checklist.md"))
        self.assertIn("<REPLACES <prompt file> <item or quoted line>, if it changes the running "
                      "prompt>", tpl("E-approve"))

    def test_a2_a_push_or_release_ruling_needs_a_full_run(self):
        g = gen("E-approve")
        self.assertIn("A ruling that clears a push, merge or release asks for one full, unfiltered "
                      "suite run compared with the failing set recorded at the unit's start;", g)
        self.assertIn("A test failing now that was not then blocks it, whatever a filtered gate showed.", g)

    def test_a2_names_a_start_set_when_none_was_recorded_and_who_runs_it_in_a_team(self):
        # R-integ113 S3: only D's SUITE DELTA records a start set, so after a :fix there was none to compare
        g = gen("E-approve")
        self.assertIn("with none recorded, the worker first runs the full suite at the base SHA in a throwaway "
                      "worktree (or names the last green full run, its date and SHA) and compares with that.", g)
        self.assertIn("In a team the Prompt Engineer owns that run once per wave: say who runs it.", g)


if __name__ == "__main__":
    unittest.main()
