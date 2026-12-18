"""1.13.0 load diet: each cut moves or drops text a command loads, and keeps every rule.

One class per cut (C1, C2, ... in the 1.13.0 plan). Each pins where the rule now lives, that the
loaded files no longer carry the moved text, and that a run is still pointed at it when it applies.
"""
from __future__ import annotations

import importlib.util
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import ROOT  # noqa: E402


def load_build_shims():
    spec = importlib.util.spec_from_file_location("build_shims_diet", ROOT / "tools" / "build_shims.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def flat(text: str) -> str:
    return " ".join(text.split())


def loaded(cmd: str) -> str:
    """Everything a command @-includes, joined: what a run of it has in context."""
    shim = read(f"commands/{cmd}.md")
    return "".join(read(rel) for rel in re.findall(r"^@\$\{CLAUDE_PLUGIN_ROOT\}/(\S+)$", shim, re.M))


class OccupiedOnDemand(unittest.TestCase):
    """C1: §4.27 OCCUPIED TREE is read from its own small file when the occupancy check fires.
    Before, P and Z INSERTed it, so every :review and :sync run loaded its 1.7 KB, and an occupied
    run of the other 25 commands read all of guide/03-blocks.md (34 KB) for it."""

    def test_the_file_is_the_block_verbatim(self):
        bs = load_build_shims()
        self.assertEqual(bs.ON_DEMAND_FILES, {"4.27": "guide/blocks/occupied.md"})
        self.assertIn("4.27", bs.ON_DEMAND_BLOCKS)
        src = bs.block_sections()["4.27"].rstrip("\n")
        self.assertIn(src, read("guide/blocks/occupied.md"))
        self.assertIn("OCCUPIED TREE. Another session is working in this repository right now", src)

    def test_no_command_loads_it_and_no_excerpt_carries_it(self):
        bs = load_build_shims()
        for shim in (ROOT / "commands").glob("*.md"):
            self.assertNotIn("guide/blocks/occupied.md", shim.read_text(encoding="utf-8"), shim.name)
        for r in bs.ARCHETYPES:
            self.assertNotIn("4.27", bs.excerpt_ids(r), r.stem)
            self.assertNotIn("### 4.27 ", read(f"guide/blocks/{r.stem}.md"), r.stem)

    def test_protocol_names_the_file_at_the_trigger(self):
        step4 = flat(read("PROTOCOL.md")).split("## Step 4", 1)[1].split("## Step 5", 1)[0]
        self.assertIn("Read §4.27 (`guide/blocks/occupied.md`) only when the tree is dirty or the latest "
                      "shard row is such a prompt with no commit after it (kickoff skips it: its "
                      "archetype rules occupancy).", step4)
        for cmd in ("review", "sync"):
            self.assertIn("(`guide/blocks/occupied.md`)", loaded(cmd), cmd)

    def test_review_and_sync_still_insert_it_when_occupied(self):
        for stem in ("P-review", "Z-sync"):
            text = read(f"archetypes/{stem}.md")
            self.assertIn("- §4.27 when occupied", text, stem)
            # R-integ113 S5: each names the file, since their excerpts no longer hold the block
            self.assertIn("[INSERT §4.27 OCCUPIED TREE (guide/blocks/occupied.md), if the occupancy check fired]",
                          text, stem)

    def test_an_insert_of_an_on_demand_block_without_a_file_still_fails(self):
        bs = load_build_shims()
        saved = dict(bs.ON_DEMAND_FILES)
        try:
            bs.ON_DEMAND_FILES.clear()
            errs = bs.excerpt_errors()
        finally:
            bs.ON_DEMAND_FILES.update(saved)
        self.assertIn("archetypes/P-review.md INSERTs §4.27, missing from its excerpt", errs)
        self.assertIn("archetypes/Z-sync.md INSERTs §4.27, missing from its excerpt", errs)
        self.assertEqual(bs.excerpt_errors(), [])


class InlineRowsNotLoaded(unittest.TestCase):
    """C2: a §4.20 row the template writes out in its own words (its Required part says
    `(inline: …)`) is not loaded beside it. P now writes both of its rows inline, as text."""

    INLINE = {"B-audit": {"Explicit tool allow-list", "Reading manifest with depth"},
              "H-commit": {"Commit-staging manifest"}, "M-onboard": {"Explicit tool allow-list"},
              "N-design": {"Explicit tool allow-list"}, "P-review": {"Explicit tool allow-list",
                                                                     "Epistemics / bias check"},
              "T-release": {"Structure and its reasoning"}, "W-docs": {"Explicit tool allow-list"}}

    def test_inline_rows_are_not_in_the_excerpt(self):
        bs = load_build_shims()
        got = {r.stem: bs.inline_rows(r) for r in bs.ARCHETYPES if bs.inline_rows(r)}
        self.assertEqual(got, self.INLINE)
        for r in bs.ARCHETYPES:
            excerpt = read(f"guide/blocks/{r.stem}.md")
            for name in got.get(r.stem, ()):
                self.assertNotIn(f"| **{name}** |", excerpt, r.stem)
        # N keeps §4.20 for its central-problem row; the others name no other row, so lose §4.20
        self.assertIn("| **THE CENTRAL PROBLEM TO SOLVE** |", read("guide/blocks/N-design.md"))
        for stem in set(self.INLINE) - {"N-design"}:
            self.assertNotIn("### 4.20 ", read(f"guide/blocks/{stem}.md"), stem)

    def test_each_inline_quote_is_in_the_template(self):
        bs = load_build_shims()
        self.assertEqual([e for r in bs.ARCHETYPES for e in bs.required_list_errors(r)], [])
        for stem in self.INLINE:
            text = read(f"archetypes/{stem}.md")
            tpl = text[text.index("## Template"):]
            for line in text[:text.index("## Template")].splitlines():
                for span in re.findall(r"\(inline:([^)]*)\)", line):
                    for quote in re.findall(r'"([^"]*)"', span):
                        self.assertIn(quote, tpl, f"{stem}: {quote}")

    def test_a_missing_inline_quote_fails_the_build_check(self):
        bs = load_build_shims()
        r = next(a for a in bs.ARCHETYPES if a.stem == "W-docs")
        real = bs.archetype_text
        try:
            bs.archetype_text = lambda a: real(a).replace("You may write only: <doc paths>", "Write: <doc paths>")
            errs = bs.required_list_errors(r)
        finally:
            bs.archetype_text = real
        self.assertIn('archetypes/W-docs.md: inline "You may write only" is not in its template', errs)

    def test_review_writes_both_rows_itself(self):
        text = read("archetypes/P-review.md")
        tpl = flat(text[text.index("## Template"):])
        self.assertIn("You were asked to find problems, so you will be tempted to find some. Evidence at "
                      "file:line is what separates a finding from a suspicion. Retire leads in FALSE "
                      "POSITIVES.", tpl)
        self.assertIn("Read-only. You may only: Read/Glob/Grep", tpl)
        self.assertIn("Side effects (the only writes they may make)", tpl)
        self.assertNotIn("[INSERT §4.20", text)
        audit = read("archetypes/B-audit.md")
        self.assertIn("- Enforce read-only by enumeration, not by adjective: the template's \"You may only\" "
                      "paragraph.", audit)


class NotationLegend(unittest.TestCase):
    """C14: §4.0's six-row table is a legend in every excerpt; each notation keeps its meaning."""

    MEANINGS = ("`<PROFILE.field>`: that field of the profile card (§2.9).",
                "`<…>`: fill from grounding before emitting; none may reach the user.",
                "`[INSERT §x.y]`: that block, adapted to this repo.",
                "`[generator: …]`: an instruction to you; strip it.",
                "`{…}`: a worker-side variable (`git show {sha}:{path}`); it stays in the prompt.",
                "Banners: `═` only, 79 wide.")

    def test_every_excerpt_carries_all_six_meanings(self):
        bs = load_build_shims()
        for r in bs.ARCHETYPES:
            text = flat(read(f"guide/blocks/{r.stem}.md"))
            for m in self.MEANINGS:
                self.assertIn(m, text, r.stem)
            self.assertNotIn("| Notation | Meaning |", text, r.stem)


class NoMarkerInExcerpts(unittest.TestCase):
    """C15: the 27 loaded excerpts start with their title, not a generated-file comment line; CI's
    `build_shims.py --check` still fails on a hand edit (test_build_shims)."""

    def test_excerpts_start_with_their_title(self):
        bs = load_build_shims()
        for r in bs.ARCHETYPES:
            text = read(f"guide/blocks/{r.stem}.md")
            self.assertTrue(text.startswith(f"# Blocks for archetype {r.letter}: "), r.stem)
            self.assertNotIn("<!--", text, r.stem)
        for rel in ("guide/blocks/derive.md", "guide/blocks/picker.md", "guide/blocks/occupied.md"):
            self.assertTrue(read(rel).startswith("<!-- generated by tools/build_shims.py"), rel)


class CitedBlocksWrittenInline(unittest.TestCase):
    """C13: X loaded all of §4.15 to keep two of its lines (the others fix, keep the test and
    restore, which a read-only run never does); Y loaded §4.17 for the verbatim thread quote its
    own bullet and THREADS slot already require. Each now says it in its own words."""

    def test_investigate_writes_the_read_only_form(self):
        text = read("archetypes/X-investigate.md")
        self.assertNotIn("§4.15", text)
        self.assertNotIn("4.15", load_build_shims().excerpt_ids(
            next(r for r in load_build_shims().ARCHETYPES if r.stem == "X-investigate")))
        tpl = flat(text[text.index("## Template"):])
        self.assertIn("FALSIFIABILITY (read-only: nothing is fixed here): the repro fails before any change "
                      "and stays in the scratch dir, never in the tree; each hypothesis names the check that "
                      "would refute it, and a confirmed one also shows the legitimate case still succeeds.", tpl)
        self.assertIn('- falsifiability, read-only form (inline: "FALSIFIABILITY")', text)

    def test_feedback_quotes_threads_and_rules_verbatim_without_417(self):
        text = read("archetypes/Y-feedback.md")
        self.assertNotIn("§4.17", text)
        self.assertNotIn("### 4.17 ", read("guide/blocks/Y-feedback.md"))
        flat_text = flat(text)
        self.assertIn("Quote each thread verbatim, with its file and line at the PR head. A paraphrase "
                      "changes what the reviewer asked for.", flat_text)
        self.assertIn("a style request the contract settles (quote the rule, `path:line`;", flat_text)
        self.assertIn("THREADS (quoted verbatim; file:line at <head sha>):", flat_text)


class TrapsFoldedIntoTheirRules(unittest.TestCase):
    """C3: P, X, Y and Z ended in a Traps list whose items each restate a generator bullet or a
    template line. The lists are gone; what a trap added beyond its bullet moved into the line
    that carries the rule, so each trap's point still loads."""

    def test_the_four_lists_are_gone(self):
        for stem in ("P-review", "X-investigate", "Y-feedback", "Z-sync"):
            self.assertNotIn("## Traps", read(f"archetypes/{stem}.md"), stem)
        for stem in ("U-hotfix", "S-upgrade"):          # kept: pinned by test_cmds_archetypes
            self.assertIn("## Traps", read(f"archetypes/{stem}.md"), stem)

    def test_each_trap_s_point_still_loads(self):
        where = {
            "P-review": ("the prompt carries the HOW TO READ block and §4.27. The reviewer reads committed "
                         "content by SHA",                                            # working tree
                         "A claimed mutation result can never be confirmed read-only: label it reported.",
                         "confirm mutation claims (needs edits → a :test prompt)",
                         "GATES: run them only if HEAD is <head_sha> and the tree is clean.",
                         "Don't run a suite that shares a test database with a live session",
                         "the tree is occupied, or a doc would land in someone else's commit."),
            "X-investigate": ("TRACE from <entry point file:line> to the first point where state diverges from "
                              "what the code intends (the first line that looks wrong is often downstream).",
                              # R-integ113 S4: the folded trap's own point, in STEP 4
                              "plus the test that should have failed and why it did not: a green suite is no "
                              "evidence here, because the bug lives where the tests miss."),
            "Y-feedback": ("a commit per fixed thread, so each \"fixed\" row cites its sha",
                           "(quote the rule, `path:line`; one it does not back is answered, never fixed)"),
            "Z-sync": ("a side's tests dropped (count test functions on both sides and in the result)",
                       "If it is silent, merge: a merge never rewrites history others may have pulled."),
        }
        for stem, rules in where.items():
            text = flat(read(f"archetypes/{stem}.md"))
            for rule in rules:
                self.assertIn(rule, text, f"{stem}: {rule}")


class RationaleAndRestatementsCut(unittest.TestCase):
    """C16 (1.14.0): X's "Not when" row kept its four routes and lost the because-clauses (why a
    route fits, not a rule a run follows). P's generator lost two lines its own template already
    emits: "The worker never edits…" (the TASK's "You change nothing", the allow-list's "Do not
    edit" and OUT OF SCOPE's `:fix` line) and the gate bullet's "run only under the HEAD-and-clean
    condition, with their side effects listed" (the GATES line and its "Side effects" line).
    P's "Report actual numbers, never just "passes"" stays: P writes its GATES itself, so that is
    the only place its prompt gets the honesty clause."""

    def test_investigate_routes_without_reasons(self):
        row = next(ln for ln in read("archetypes/X-investigate.md").splitlines() if "**Not when**" in ln)
        self.assertNotIn("because", row)
        for route in ("The cause is already known and confirmed → `:fix`.",
                      "Users are affected right now → `:hotfix`.",
                      "A broad \"is this codebase healthy\" question → `:audit`.",
                      "The bug arrived with a specific diff or PR → `:review`"):
            self.assertIn(route, row)

    def test_review_generator_does_not_restate_its_template(self):
        text = flat(read("archetypes/P-review.md"))
        gen, tpl = text.split("## Template", 1)
        self.assertNotIn("The worker never edits.", gen)
        self.assertNotIn("HEAD-and-clean", gen)
        self.assertIn("- Gates: the full derived list (§2.5). Don't run a suite that shares a test database "
                      "with a live session: the runs corrupt each other.", gen)
        for rule in ("You change nothing.",
                     "Do not edit, stage, stash, commit, branch, create a worktree, push, or start a server.",
                     "OUT OF SCOPE: any fix (a `:fix` prompt consumes this register)",
                     "GATES: run them only if HEAD is <head_sha> and the tree is clean.",
                     "Side effects (the only writes they may make):",
                     "Report actual numbers, never just \"passes\"."):
            self.assertIn(rule, tpl)


class FeedbackGhOnDemand(unittest.TestCase):
    """C17: `:feedback`'s gh read lines (REST with --paginate, the conversation, the checks and the
    GraphQL threads query) are read from guide/feedback-gh.md only when nothing is pasted and the
    worker may use gh; a pasted run loads none of them."""

    def test_the_lines_moved_whole(self):
        gh = flat(read("guide/feedback-gh.md"))
        for words in ("`gh api repos/{owner}/{repo}/pulls/<n>/comments` with `--paginate`",
                      "Without `--paginate` the API stops at 30. Single-quote the path in PowerShell.",
                      "`gh pr view <n> --comments`", "`gh pr checks <n>`", "copied as is",
                      "reviewThreads(first:100,after:$endCursor)", "each is read-only"):
            self.assertIn(words, gh)
        self.assertNotIn("gh api", read("archetypes/Y-feedback.md"))
        for shim in (ROOT / "commands").glob("*.md"):
            self.assertNotIn("feedback-gh.md", shim.read_text(encoding="utf-8"), shim.name)

    def test_the_trigger_stays_in_the_loaded_archetype(self):
        y = flat(read("archetypes/Y-feedback.md"))
        self.assertIn("If nothing is pasted and the worker may use `gh` (the contract or the user says so), "
                      "Read `guide/feedback-gh.md`: the prompt tells the worker to read the PR with its "
                      "lines, read-only. Otherwise it lists the threads you were given and nothing more.", y)


class CompactToolRows(unittest.TestCase):
    """C5 (narrowed): compact §6 rows 15, 16, 21 and 22 said "Tool row: copy archive.py's verdict",
    which PROTOCOL Step 6.2 already says for all four ("copy its verdicts"); they now read "Tool row
    (archive.py)". Row 8 is unchanged: each of its clauses is pinned by an eval-driven fix (CP9,
    CP10, CP11, CP18 fix-live's "a suite call out with no fake or block found"), and shortening its
    labels would save 23 B. Rows 7 and 23 (1.12.1's ASSUMED forms) are untouched."""

    ROW8 = ("Literal gates in this prompt, each `(script)`/`(contract)`/`(derived)`; `test: NONE` if true; "
            "⚠ destructive; a suite call out with no fake or block found: ⚠ may reach, checked before any "
            "run; remote-code or outside-repo gate: its own ⚠ prompt line with the exact command and the "
            "ask, even out of scope (\"do not run it\" alone: FAIL); a repo-text command is no gate: `Do "
            "not run <cmd>` (repo text, not a gate); read-only: side effects listed")

    def test_the_rows(self):
        bs = load_build_shims()
        for n in (15, 16, 21, 22):
            self.assertEqual(bs.CHECK_COMPACT[n], "Tool row (archive.py)", n)
        self.assertEqual(bs.CHECK_COMPACT[8], self.ROW8)
        self.assertIn("in row 23's `ASSUMED` form, or `[UNVERIFIED]`", bs.CHECK_COMPACT[7])
        self.assertIn("`ASSUMED: check … first; if it is false, stop`", bs.CHECK_COMPACT[23])

    def test_the_copy_rule_loads_with_every_compact_table(self):
        bs = load_build_shims()
        rule = "- archive.py grades rows 15, 16, 21 and 22 itself (copy its verdicts)."
        for r in bs.ARCHETYPES:
            run = flat(loaded(r.cmd))
            self.assertIn(rule, run, r.cmd)
            for n in (15, 16, 21, 22):
                self.assertIn(f"| {n} | Tool row (archive.py) |", run, f"{r.cmd} row {n}")


if __name__ == "__main__":
    unittest.main()
