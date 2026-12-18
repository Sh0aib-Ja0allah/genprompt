"""PROTOCOL.md rules pinned by their exact text, outside the shim tests (test_build_shims.py)."""
from __future__ import annotations

import importlib.util
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import ROOT  # noqa: E402


class ReadOnlyBlock(unittest.TestCase):
    """Step 0's read-only block ("**Every worker repo" up to "Hooks and plugins")."""

    def block(self) -> str:
        proto = (ROOT / "PROTOCOL.md").read_text(encoding="utf-8")
        return " ".join(proto[proto.index("**Every worker repo"):proto.index("Hooks and plugins")].split())

    # The Reviewer's N-1 (1.5.0): 1.4.1 (5e82438, CP9 L3) widened the ban from "in a worker repo"
    # to "anywhere", so a run cannot read it as leaving the genprompt root or a temp folder open.
    def test_the_mutating_git_ban_holds_anywhere(self):
        self.assertIn("- **Never run a mutating git command, build, test, install or migration** "
                      "anywhere. If a task seems to need one, say so and stop.", self.block())


class DecisionEvidence(unittest.TestCase):
    """1.9.0: a fact the generator did not check must not read as an instruction. Every place that
    writes a locked decision carries the same forms; doctor warns on a line with none of the three."""

    ASSUMED = "ASSUMED: check <command, file or doc> first; if it is false, stop and report"

    def test_the_forms_are_one(self):
        def flat(rel):
            return " ".join((ROOT / rel).read_text(encoding="utf-8").split())
        blocks = flat("guide/03-blocks.md")
        sec = blocks[blocks.index("### 4.10 "):blocks.index("### 4.11 ")]
        for rel, text in (("§4.10", sec), ("E", flat("archetypes/E-approve.md"))):
            for form in ("(read: <file:line", '(owner: "<', self.ASSUMED):
                self.assertIn(form, text, rel)
        self.assertIn(self.ASSUMED, flat("archetypes/L-fix.md"))
        # :next points at row 23, so the compact row, which every excerpt carries, has all three
        self.assertIn("ends in a row 23 form", flat("archetypes/J-next.md"))
        row = re.search(r"^\| 23 \|.*$", (ROOT / "guide/blocks/J-next.md").read_text(encoding="utf-8"), re.M)
        for form in ("(read: …)", '(owner: "…")', "ASSUMED: check … first; if it is false, stop"):
            self.assertIn(form, row.group(0))

    def test_the_form_reaches_every_claim_not_only_decisions(self):
        # a decisions section is one place of many. Step 4 is in every command, and row 7 ends every
        # excerpt, so every archetype has the rule and its check.
        rule = " ".join((ROOT / "PROTOCOL.md").read_text(encoding="utf-8").split())
        rule = rule[rule.index("**Every instruction must rest"):rule.index("**Verify by reading")]
        # what the repo can show is read, not assumed, and one fact gets one mark, or the marks bury it
        for words in ("wherever it stands: a step, a spec, a baseline", self.ASSUMED,
                      "Read what the repo can show. What it cannot show is `ASSUMED:",
                      "once, where the prompt first rests on it",
                      "`[UNVERIFIED]` when nothing in the prompt rests on it"):
            self.assertIn(words, rule)
        for p in (ROOT / "guide" / "blocks").glob("*-*.md"):
            row = re.search(r"^\| 7 \|.*$", p.read_text(encoding="utf-8"), re.M).group(0)
            self.assertIn("in steps, specs and baselines too; unchecked ones in row 23's `ASSUMED` form", row, p.name)

    def test_a_cut_rule_still_stands_where_a_run_reads_it(self):
        # 22 templates have no §4.22 slot, and no run loads guide/05, so every excerpt carries both
        for p in (ROOT / "guide" / "blocks").glob("*-*.md"):
            text = " ".join(p.read_text(encoding="utf-8").split())
            self.assertIn("verify-at-start (§4.22) before any work", text, p.name)
            self.assertIn("no finality claim (state coverage and method)", text, p.name)

    def test_every_decision_line_of_the_block_shows_a_form(self):
        blocks = (ROOT / "guide" / "03-blocks.md").read_text(encoding="utf-8")
        sec = blocks[blocks.index("DECISIONS ALREADY MADE"):blocks.index("### 4.11 ")]
        lines = re.split(r"\n- ", sec[:sec.index("```")])[1:]
        self.assertEqual(len(lines), 3)
        for ln in lines:
            self.assertRegex(" ".join(ln.split()), r"\(read: |\(owner: \"|\bASSUMED: ")


class LiveSuite(unittest.TestCase):
    """1.9.0: a copied database does not make a suite safe. The rule, its worker line and row 8 say
    the same thing. 1.9.1 (CP16): a setting is no fake either, and for a smaller model (Haiku 5.5
    missed the mark in 3 of 3 runs) the trigger heads the rule, the lock's Gates line names the mark,
    and the mark and its check stand on one gate line in §4.14, where gates are written."""

    @staticmethod
    def flat(rel):
        return " ".join((ROOT / rel).read_text(encoding="utf-8").split())

    def test_rule_block_and_row_agree(self):
        flat = self.flat
        proto = flat("PROTOCOL.md")
        rule = proto[proto.index("**A test gate whose code calls out with no fake is `⚠ may reach <system>`.**"):
                     proto.index("- Confirm the previous")]
        for words in ("Grep the code the suite runs for calls out",
                      "then its tests and setup for a fake, stub, mock or network block of each;",
                      "a URL setting, set or unset, or a copied database is none.",
                      "None found: mark it so in the lock and the prompt, with §4.14's check, even under MODE."):
            self.assertIn(words, rule)
        self.assertIn("⚠ destructive; ⚠ may reach <system> (Step 4); test: NONE if true", proto)
        blocks = flat("guide/03-blocks.md")
        # R-B191: the ⚠ stands inside the condition (S4), the check comes before any run, a repro or
        # baseline too (S1), and only a URL setting is none: MAIL_MAILER=array is a fake (M1)
        line = ("<test gate> <- <only if Step 4 found no fake: ⚠ may reach <system>. Before any run of it, a "
                "repro or baseline too, find a fake, stub, mock or network block of <call> (<file:line>) in the "
                "tests or setup (a URL setting, set or unset, is none); none: stop and ask me.>")
        verify = blocks[blocks.index("### 4.14 "):blocks.index("### 4.15 ")]
        self.assertIn(line, verify)
        self.assertEqual(blocks.count("may reach <system>"), 1, "one worker line, in §4.14")
        # CP18 fix-live r1 (rubric-live 0/3): "confirm BOOKSYNC_URL and BOOKSYNC_TOKEN are unset ... so the
        # call goes to the unresolvable default" was its only check; an unset setting is a setting too
        self.assertNotIn("(a URL setting is none)", verify)
        for rel in ("guide/04-checklist.md", "guide/blocks/L-fix.md"):
            self.assertRegex(flat(rel), r"(?i)a suite call out with no fake or block found", rel)
            self.assertNotIn("(a setting is none)", flat(rel), rel)
            self.assertNotIn("<Only for a gate marked ⚠ may reach:>", flat(rel), rel)
        self.assertIn("A suite call out with no fake or block found (a URL setting is none)",
                      flat("guide/04-checklist.md"))

    def test_no_template_sends_the_live_check_to_verify_at_start(self):
        # the check moved to §4.14's gate line in 1.9.1, so a §4.22 slot for it points nowhere
        for path in sorted((ROOT / "archetypes").glob("*.md")):
            for line in path.read_text(encoding="utf-8").splitlines():
                if "INSERT §4.22" in line:
                    self.assertNotIn("⚠", line, path.name)


class RowRules(unittest.TestCase):
    """U1 (1.10.0): the shared text lost bytes that a tool or a test already holds. No §6 row may
    lose its rule with them: each row's key term still stands where every archetype run reads it,
    in PROTOCOL.md or in the run's excerpt above its compact checklist. `row` marks a row whose
    rule is the compact row itself (build_shims' CHECK_COMPACT, pinned in test_build_shims)."""

    TERMS = {
        1: ("PROTOCOL", "Source = `argument`"),
        2: ("PROTOCOL", "monorepo: apps/x IN, apps/y + services/ OUT"),
        3: ("row", "One sharp task statement at the top"),
        4: ("PROTOCOL", "**The repo's contract governs the worker.**"),
        5: ("PROTOCOL", "<source-of-truth docs, in order>"),
        6: ("row", "Skepticism with a falsifying artifact from THIS repo"),
        7: ("PROTOCOL", "Cite the target repo's `file:line` for anything load-bearing"),
        8: ("PROTOCOL", "is `⚠ may reach <system>`"),
        9: ("excerpt", "Report the actual numbers, never just \"passes\". Baseline: <numbers>. Expected delta:"),
        10: ("row", "Scope bounded negatively, out-of-scope by path, each with why"),
        11: ("PROTOCOL", "autonomy <MODE | approval gate | N/A: read-only | N/A: commit-only>"),
        12: ("row", "Git posture explicit, matching the contract"),
        13: ("row", "Stop-list of what must not be faked"),
        14: ("excerpt", "GENPROMPT-REPORT · Repo: {abs path} · Branch: {branch} · HEAD: {short sha} ·"),
        15: ("PROTOCOL", "end on a terminal imperative"),
        16: ("PROTOCOL", "**One fenced block holds the whole prompt.**"),
        17: ("PROTOCOL", "New docs <the naming convention"),
        18: ("PROTOCOL", "Confirm the previous instruction landed before building on it"),
        19: ("PROTOCOL", "`verified by artifact (<what you read>)` or `reported, not confirmed`"),
        20: ("PROTOCOL", "Never assert volatile facts bare"),
        21: (("excerpt", "| Tier | Cap | Archetypes |"), ("excerpt", "Wrap block lines at 100 characters")),
        22: ("PROTOCOL", "and mark row 22 FAIL."),
        23: (("PROTOCOL", "`ASSUMED: check <command, file or doc> first; if it is false, stop and report`"),
             ("row", "each decision ends in `(read: …)`, `(owner: \"…\")`")),
    }

    def test_every_row_keeps_its_rule_where_a_run_reads_it(self):
        spec = importlib.util.spec_from_file_location("build_shims_rows", ROOT / "tools" / "build_shims.py")
        bs = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bs)
        self.assertEqual(sorted(self.TERMS), bs.checklist_ids())
        proto = " ".join((ROOT / "PROTOCOL.md").read_text(encoding="utf-8").split())
        # rows 15, 16, 21 and 22 are the tool's to grade, and the text says so
        self.assertIn("archive.py grades rows 15, 16, 21 and 22 itself (copy its verdicts)", proto)
        excerpts = [p for p in sorted((ROOT / "guide" / "blocks").glob("*-*.md"))]
        self.assertEqual(len(excerpts), len(bs.ARCHETYPES))
        for p in excerpts:
            text = p.read_text(encoding="utf-8")
            body, rows = text.split("## §6 Emission checklist", 1)
            body, rows = " ".join(body.split()), " ".join(rows.split())
            for n, anchors in self.TERMS.items():
                # R-U1 N6: a two-part row has an anchor per part, so cutting either half trips it
                for where, term in (anchors if isinstance(anchors[0], tuple) else (anchors,)):
                    place = {"PROTOCOL": proto, "excerpt": body, "row": rows}[where]
                    self.assertTrue(term in place, f"row {n}: {term!r} is not in {where} ({p.name})")


class AutoGoOnDemand(unittest.TestCase):
    """U1 (1.10.0): auto-go is opt-in, a rare path, so its rule moved from PROTOCOL Step 3 (in every
    command's load) to §8's Auto-go paragraph, which a run reads only when local-rules turns it on.
    A run that misses the read keeps the wait: the safe side."""

    def test_step_3_points_at_the_rule_and_section_8_holds_it(self):
        proto = " ".join((ROOT / "PROTOCOL.md").read_text(encoding="utf-8").split())
        step3 = proto[proto.index("## Step 3"):proto.index("## Step 4")]
        # R-U1 S1: a run that skips the read is told to wait, not left to act on local-rules alone
        self.assertIn("- Auto-go is opt-in: with the line `auto-go: on` in local-rules, read §8's Auto-go "
                      "first (not read: wait); else never.", step3)
        self.assertNotIn("all four hold", step3)
        # the map at the top names §8's file, so the pointer resolves without a search
        self.assertIn("§8 `guide/08-grammar.md`", proto)
        grammar = " ".join((ROOT / "guide" / "08-grammar.md").read_text(encoding="utf-8").split())
        rule = grammar[grammar.index("Auto-go (no flag):"):grammar.index("### 8.1 ")]
        for words in ("`auto-go: on` in `~/.genprompt/local-rules.md`",
                      "`/genprompt:learn auto-go on`", "Off by default.",
                      "all four hold (target from an explicit argument, card fresh by its stamps, no "
                      "Unknown section, no Step 1 conflict), act as `--go`",
                      "add the line `auto-go: argument + fresh card + no unknowns` to the lock",
                      "archive it as `lock=auto`"):
            self.assertIn(words, rule)
        # Step 6.2's lock values still name `auto`, so archive.py's vocabulary and the text agree
        self.assertIn("`auto` (opt-in auto-go)", proto)


class VerdictLineText(unittest.TestCase):
    """U1 (1.10.0): Step 6.3 keeps the two exact forms and what a run fills; the spelled-out list of
    what a line must not carry (separators, bold, backticks, emoji, period) gave way to "adding
    nothing", because doctor's VERDICT_RE matches the whole line and warns on anything else."""

    def test_the_forms_stay_and_the_lint_holds_the_spelling(self):
        proto = (ROOT / "PROTOCOL.md").read_text(encoding="utf-8")
        flat = " ".join(proto.split())
        self.assertIn("The verdict line is matched literally: print exactly one of these (the second "
                      "for `--dry-run` only), filling only the three counts (integers summing to the §6 "
                      "rows) and adding nothing:", flat)
        for form in ("   Self-check: <n> PASS · <n> N/A · <n> FAIL (full table in the archive file)\n",
                     "   Self-check: <n> PASS · <n> N/A · <n> FAIL (full table: --verbose)\n"):
            self.assertIn(form, proto)
        self.assertNotIn("Separators are `·`", flat)
        spec = importlib.util.spec_from_file_location("doctor_verdict_rule", ROOT / "tools" / "doctor.py")
        doc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(doc)
        exact = "Self-check: 20 PASS · 3 N/A · 0 FAIL (full table in the archive file)"
        self.assertTrue(doc.VERDICT_RE.match(exact))
        for bad in (f"**{exact}**", f"`{exact}`", exact + ".", exact.replace(" · ", " - "),
                    exact.replace(" · ", "·"), "✅ " + exact, exact + " (all good)"):
            self.assertIsNone(doc.VERDICT_RE.match(bad), bad)


class ShapeText(unittest.TestCase):
    """U1 (1.10.0): §4.21 rides in all 27 excerpts. Its wrap rule is one line that names row 21,
    because archive.py grades row 21 from doctor's line-width and length checks and prints every
    wide line; the compression bullet is one clause shorter. The eval lint's report-line check
    reads a wrapped GENPROMPT-REPORT spec's indented continuations, so the two-space form stays."""

    WRAP = ("- Wrap block lines at 100 characters (row 21 measures it), the GENPROMPT-REPORT spec at "
            "` · ` with two-space continuations; only a lone path, URL or command may run past.")
    SQUEEZE = ("- Before archiving, cut what the worker already holds (point instead), praise, closings "
               "and repeated DO/DON'T lines; keep every gate, file:line and stop-list item.")

    def test_the_wrap_rule_is_one_line_the_tools_grade(self):
        texts = [ROOT / "guide" / "03-blocks.md", *sorted((ROOT / "guide" / "blocks").glob("*-*.md"))]
        for p in texts:
            flat = " ".join(p.read_text(encoding="utf-8").split())
            sec = flat[flat.index("### 4.21 "):flat.index("### 4.22 ")]
            self.assertIn(self.WRAP, sec, p.name)
            self.assertIn(self.SQUEEZE, sec, p.name)
            self.assertNotIn("Compression pass", sec, p.name)
        spec = importlib.util.spec_from_file_location("archive_rows", ROOT / "tools" / "archive.py")
        arc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(arc)
        self.assertEqual(arc.TOOL_ROWS[21], ("length", "line-width"))
        self.assertEqual(arc.doctor.LINE_WIDTH, 100)


class NotationText(unittest.TestCase):
    """U1 (1.10.0): §4.0's `<PROFILE.field>` row listed the card's 14 field names in all 27
    excerpts. A run fills the field from the card it reads, whose names archive.py writes (its
    CARD_FIELDS order) and derive.md's §2.9 template shows, so the row names the card only."""

    def test_the_profile_row_points_at_the_card(self):
        # C14 (1.13.0): the table became a legend with the same six meanings (test_load_diet)
        row = "`<PROFILE.field>`: that field of the profile card (§2.9)."
        for p in (ROOT / "guide" / "03-blocks.md", *sorted((ROOT / "guide" / "blocks").glob("*-*.md"))):
            text = p.read_text(encoding="utf-8")
            self.assertIn(row, text, p.name)
            self.assertNotIn("Fields: `path branch", text, p.name)
        derive = (ROOT / "guide" / "blocks" / "derive.md").read_text(encoding="utf-8")
        archive = (ROOT / "tools" / "archive.py").read_text(encoding="utf-8")
        # every field a template names is a card field, by the tool's list and the card template
        used = set()
        for p in (ROOT / "archetypes").glob("*.md"):
            used |= set(re.findall(r"<PROFILE\.([a-z_]+)>", p.read_text(encoding="utf-8")))
        used |= set(re.findall(r"<PROFILE\.([a-z_]+)>", (ROOT / "guide" / "03-blocks.md").read_text(encoding="utf-8")))
        used.discard("field")
        self.assertTrue(used)
        for field in used:
            self.assertRegex(derive, rf"(?m)^{field}:", field)
            if field != "gates":    # never cached: Step 2 re-derives the gates on every run
                self.assertIn(f'"{field}"', archive, field)


class PartsFileText(unittest.TestCase):
    """U1 (1.10.0): Step 6.2's parts-file item restated what other text and archive.py hold. `landed`
    keeps the lock's word, `no` while the followed prompt runs, and the honest `-`; the lock's Last
    prompt slot already counts a read-only prompt's report as evidence, and archive.py's landed WARN
    repeats the way out. `via` names the Step 1 source; doctor's VIA_VALUES warns on any other."""

    def step6(self) -> str:
        proto = " ".join((ROOT / "PROTOCOL.md").read_text(encoding="utf-8").split())
        return proto[proto.index("## Step 6"):proto.index("## Step 7")]

    def test_landed_and_via_say_only_what_no_tool_or_slot_says(self):
        s = self.step6()
        self.assertIn("`landed` (the lock's `landed:` word, `no` while the followed prompt runs; `-` "
                      "with no `follows`, or if you could not check: say so in the grounding notes)", s)
        self.assertIn("- `via`: the Step 1 source.", s)
        self.assertNotIn("for a read-only one, `yes` once its report is in", s)
        proto = " ".join((ROOT / "PROTOCOL.md").read_text(encoding="utf-8").split())
        self.assertIn("(<evidence: the commit SHA or file that proves it, or a read-only prompt's report>)", proto)
        spec = importlib.util.spec_from_file_location("doctor_via_rule", ROOT / "tools" / "doctor.py")
        doc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(doc)
        self.assertEqual(set(re.findall(r"Source = `(\w+)`", proto)), set(doc.VIA_VALUES))
        archive = (ROOT / "tools" / "archive.py").read_text(encoding="utf-8")
        self.assertIn("If you could not check, leave it and say so in the grounding", archive)


class ReportLineText(unittest.TestCase):
    """U1 (1.10.0): §4.14's notes under the block rode in all 27 excerpts and restated two things.
    Every template but J inserts §4.14 with GENPROMPT-REPORT named (build_shims' required-list
    check; test_build_shims pins it), so "templates whose own REPORT text replaces the rest" is the
    tool's. The block itself shows one printed line, its field order and joiner; §4.21 carries
    the wrap. What only the notes say stays: deltas too, `Prompt:` filled, Status, base sha, Gates."""

    NOTES = ("Every prompt that asks for a report carries the `GENPROMPT-REPORT` line, deltas (E, J) "
             "too. - You fill `Prompt:` (the archive file name, as under `--dry-run`); the rest are "
             "`{…}` variables. `Status:` `partial` = some checkpoints landed, `blocked` = stopped on "
             "the stop-list. - You fill `<base sha>`: the lock's HEAD. A read-only prompt's `Gates:` "
             "is the baseline runs, or `none run`.")

    def test_the_notes_keep_what_no_template_or_tool_holds(self):
        for p in (ROOT / "guide" / "03-blocks.md", *sorted((ROOT / "guide" / "blocks").glob("*-*.md"))):
            flat = " ".join(p.read_text(encoding="utf-8").split())
            sec = flat[flat.index("### 4.14 "):]
            sec = sec[:sec.index("### ", 4)]
            self.assertIn(self.NOTES, sec, p.name)
            self.assertIn("REPORT: start with this one line, filled in, before anything else (print "
                          "it as one line): GENPROMPT-REPORT · Repo: {abs path} · Branch: {branch} · "
                          "HEAD: {short sha} · Prompt: <archive file name> · Gates: {cmd → numbers; …} "
                          "· Status: done|partial|blocked", sec, p.name)
            self.assertNotIn("whose own REPORT text replaces", sec, p.name)


class PointersHeldElsewhere(unittest.TestCase):
    """U1 (1.10.0): PROTOCOL sentences that told a run what another loaded or read-on-demand file
    already says, at the point where the run needs it."""

    @staticmethod
    def proto() -> str:
        return " ".join((ROOT / "PROTOCOL.md").read_text(encoding="utf-8").split())

    def test_derive_md_names_when_the_stack_files_are_read(self):
        step2 = self.proto()[self.proto().index("## Step 2"):self.proto().index("## Step 3")]
        self.assertNotIn("It names the only cases that need the rest of §2", step2)
        derive = " ".join((ROOT / "guide" / "blocks" / "derive.md").read_text(encoding="utf-8").split())
        for words in ("(a card-less run reads this, not the rest of §2)",
                      "Read `stacks/stack-matrix.md` only when", "Read `stacks/workspaces.md` only when"):
            self.assertIn(words, derive)


    def test_the_excerpt_is_named_by_the_command_that_loads_it(self):
        # every archetype shim @-includes guide/blocks/<stem>.md, and its header names 03-blocks.
        # R-U1 S2: the team PE loads no excerpt and is told to read one (utilities/prompt-engineer.md
        # §9), so Step 5.2 keeps the excerpt's path; only "generated from …" was cut.
        step5 = self.proto()[self.proto().index("## Step 5"):self.proto().index("## Step 6")]
        # C1 (1.13.0): §4.27 has its own on-demand file, named in Step 4 (test_load_diet)
        self.assertIn("2. Its blocks are in your excerpt (`guide/blocks/<letter>-<command>.md`). Read "
                      "`guide/03-blocks.md` only for a hybrid's extra letter, and name it in the "
                      "grounding notes;", step5)
        pe = " ".join((ROOT / "utilities" / "prompt-engineer.md").read_text(encoding="utf-8").split())
        self.assertIn("Read only that archetype's file and block excerpt", pe)
        self.assertNotIn("guide/blocks/", (ROOT / "commands" / "prompt-engineer.md").read_text(encoding="utf-8"))
        for p in sorted((ROOT / "guide" / "blocks").glob("*-*.md")):
            head = p.read_text(encoding="utf-8").split("\n", 4)
            self.assertIn("From `guide/03-blocks.md`", head[2], p.name)   # C15: no marker line
            loaders = [c for c in (ROOT / "commands").glob("*.md")
                       if f"@${{CLAUDE_PLUGIN_ROOT}}/guide/blocks/{p.name}" in c.read_text(encoding="utf-8")]
            self.assertEqual(len(loaders), 1, p.name)

    def test_a_sequence_is_never_a_label_because_archive_py_refuses_it(self):
        conv = self.proto()[self.proto().index("## Standing conventions"):]
        self.assertIn("- Archetypes compose: a label joins letters with `+` (`D+H`, `J+L`, `P+Q`), "
                      "dominant first.", conv)
        self.assertNotIn("in prose only, never as a label", conv)
        spec = importlib.util.spec_from_file_location("doctor_label_rule", ROOT / "tools" / "doctor.py")
        doc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(doc)
        for good in ("D", "D+H", "J+L", "AA"):
            self.assertTrue(doc.LABEL_RE.match(good), good)
        for bad in ("B→I", "B->I", "B,I", "B I", "B+"):
            self.assertIsNone(doc.LABEL_RE.match(bad), bad)
        archive = (ROOT / "tools" / "archive.py").read_text(encoding="utf-8")
        self.assertIn("is not known letters joined by +", archive)

    def test_every_shim_that_loads_protocol_names_the_root_read_only(self):
        where = self.proto()[self.proto().index("## Where things live"):self.proto().index("**Write boundary")]
        self.assertIn("- The genprompt root (the command states its path) holds these rules; paths below "
                      "are relative to it.", where)
        self.assertIn("You may Write or Edit only inside `~/.genprompt/generated-prompts/` and "
                      "`~/.genprompt/tmp/`.", self.proto())
        loaders = [c for c in sorted((ROOT / "commands").glob("*.md"))
                   if "@${CLAUDE_PLUGIN_ROOT}/PROTOCOL.md" in c.read_text(encoding="utf-8")]
        self.assertGreaterEqual(len(loaders), 27)
        for c in loaders:
            self.assertIn("\nPaths: the genprompt root (read-only rules) is `${CLAUDE_PLUGIN_ROOT}`.",
                          c.read_text(encoding="utf-8"), c.name)

    def test_the_parts_carry_no_name_line_or_row_to_build(self):
        step6 = self.proto()[self.proto().index("## Step 6"):self.proto().index("## Step 7")]
        self.assertIn("- archive.py grades rows 15, 16, 21 and 22 itself (copy its verdicts). - No python:", step6)
        self.assertIn("Archive through `archive.py`, never by hand: don't Write or Edit a `.md` in "
                      "`generated-prompts/` or a `by-repo/*.tsv` row yourself, even when the script fails.", step6)
        parts = step6[step6.index("- Parts file:"):step6.index("- Under a `--dry-run`")]
        for field in ("file", "name", "line1", "row"):
            self.assertNotIn(f"`{field}`", parts, field)


class NoPythonStep(unittest.TestCase):
    """1.10.0: with no working Python a run quotes the launcher's --where `home` line, which says what
    was tried (and, with U6, the install step), so the user learns what to install, not only why."""

    def test_no_python_quotes_the_where_home_line(self):
        proto = " ".join((ROOT / "PROTOCOL.md").read_text(encoding="utf-8").split())
        step6 = proto[proto.index("## Step 6"):proto.index("## Step 7")]
        # R-U1 S3: the whole line, true whether or not U6's install step has landed
        self.assertIn("- No python: say so, quote the --where home line, and mark row 22 FAIL.", step6)
        self.assertNotIn("install step", step6)
        self.assertNotIn("No python: say so and mark row 22 FAIL.", step6)

class LiveEffectClaim(unittest.TestCase):
    """CP17 fix-live: the grounding judge FAILed 2 of 3 Opus prompts whose every cite was real, because
    each stated as fact what a live service had received ("totals posted to booksync ... were short",
    "Totals already sent ... were short", "Wrong totals were sent out"), which nothing read showed.
    CP16's passing prompt said "may have been short". Step 4's evidence rule, which every command
    loads, names that claim; the eval kit's report-only live-effect check counts it."""

    def test_step_4_names_what_an_outside_system_received(self):
        proto = " ".join((ROOT / "PROTOCOL.md").read_text(encoding="utf-8").split())
        rule = proto[proto.index("**Every instruction must rest"):proto.index("**Verify by reading")]
        # CP18 (fix-faked r1, fix-live r1 and r3): "`npm test` passes today while the bug ships" is a
        # command's output nobody ran ("Verify by reading, never by running"), so it takes the mark too
        self.assertIn("A count takes the next rule's label instead. What a command or test would print, "
                      "or what a live or outside system received or did, unless a file, log or output "
                      "you read shows it, is `ASSUMED` or `may have`, never fact; quote a report's "
                      "claim as the report's. **Never invent**", rule)
        # CP18 fix-live r1:182 broke it in the notes after the prompt ("The same bug affected totals
        # sent since commit 6b1e807"), and fix-faked r1:157 there too ("still passes")
        self.assertIn("wherever it stands: a step, a spec, a baseline, the notes or the reply.", rule)


class UnrunTestState(unittest.TestCase):
    """CP18 rubric-grounding: fix-faked r1 and fix-live r1 and r3 wrote, in their skepticism line, that
    a test "passes" with the bug. The generator never runs a test, so that is unread command output.
    §4.7's template asked for it ("`<test or file>` <passes/claims> <X>"). It now asks for what the
    test asserts, which the file shows, and names no pass state at all (R-grounding N2: a bare
    ASSUMED there rests on nothing)."""

    LINE = "`<test or file>` asserts only <X> (<file:line>), so it cannot catch <Y>. Treat green tests"

    def test_the_skepticism_template_states_what_a_test_asserts(self):
        texts = [ROOT / "guide" / "03-blocks.md"]
        texts += [p for p in sorted((ROOT / "guide" / "blocks").glob("*-*.md"))
                  if "### 4.7 " in p.read_text(encoding="utf-8")]
        self.assertGreaterEqual(len(texts), 20)
        for p in texts:
            flat = " ".join(p.read_text(encoding="utf-8").split())
            sec = flat[flat.index("### 4.7 "):flat.index("### 4.8 ")] if "### 4.8 " in flat else \
                flat[flat.index("### 4.7 "):]
            sec = sec[:sec.index("```", sec.index("```") + 3)]
            self.assertIn(self.LINE, sec, p.name)
            self.assertNotIn("<passes/claims>", sec, p.name)
            self.assertNotIn("passes", sec, p.name)
            self.assertIn("Treat green tests as a claim to verify, not as evidence.", sec, p.name)

    def test_the_defect_slots_ask_for_no_unrun_output(self):
        # R-grounding S1/S2: CP18 fix-live r1 "REPRO: ... --lines prints 25.00, 40.00 and 5.00 EUR" and
        # r3 "lists all three lines correctly" were written into these slots as fact
        fix = " ".join((ROOT / "archetypes" / "L-fix.md").read_text(encoding="utf-8").split())
        self.assertIn("CONSEQUENCE: <the lie or failure the code gives a real user; an outside system's: "
                      "`may have`> REPRO: <the exact call/state that triggers it; its output is the "
                      "report's, or ASSUMED until run>", fix)
        self.assertNotIn("<the observable lie or failure a real user hits>", fix)
        texts = [ROOT / "guide" / "03-blocks.md"]
        texts += [p for p in sorted((ROOT / "guide" / "blocks").glob("*-*.md"))
                  if "### 4.9 " in p.read_text(encoding="utf-8")]
        self.assertGreaterEqual(len(texts), 3)
        for p in texts:
            flat = " ".join(p.read_text(encoding="utf-8").split())
            self.assertIn("<causal step> (<file:line>) → <what the user would see or suffer>.", flat, p.name)
            self.assertNotIn("actually sees or suffers", flat, p.name)

    def test_the_worked_example_does_not_assert_a_pass(self):
        ex = " ".join((ROOT / "examples" / "worked-examples.md").read_text(encoding="utf-8").split())
        sec = ex[ex.index("### 4.7 "):ex.index("### 4.8 ")]
        self.assertNotIn("Payment.test.tsx` passes", sec)
        self.assertIn("`__tests__/screens/Payment.test.tsx` asserts only that the screen renders", sec)

    def test_principle_5_names_what_a_test_asserts(self):
        # §4.7's source principle: its falsifying artifact had the same unrun "passes" claim
        gp = " ".join((ROOT / "guide" / "02-principles.md").read_text(encoding="utf-8").split())
        sec = gp[gp.index("5. Back skepticism"):gp.index("6. Ground every instruction")]
        self.assertNotIn("` passes for", sec)
        self.assertIn("*\"`<a test file>` asserts only `<X>` (`file:line`), so it cannot catch "
                      "`<a thing that does not work>`.\"*", sec)

class SliceGateScope(unittest.TestCase):
    """The D-slice template's GATE line, up to the next blank line."""

    def gate(self) -> str:
        arch = (ROOT / "archetypes" / "D-slice.md").read_text(encoding="utf-8")
        start = arch.index("\nGATE: <literal commands>")
        return " ".join(arch[start:arch.index("\n\n", start)].split())

    # CP12 (1.7.0), slice-monorepo: the loaded text never said where a monorepo gate's scope goes,
    # so one run wrote bare `npm test` under a "(in packages/ledger-core)" note and gates-scoped
    # FAILed while other runs on the same loads PASSed (the PE's ruling, option (a)). The Reviewer's
    # M-1/M-2 on d9b3628: one package in scope only, VERIFICATION named (the block the grader
    # read), and stacks/workspaces.md's contract and workspace-wide gates left as it names them.
    def test_each_monorepo_gate_command_carries_its_own_scope(self):
        self.assertIn("<Monorepo, one package in scope: each gate command line carries its own scope "
                      "(`cd <pkg dir> && …` or the manager's filter; in a team the filter or the tool's "
                      "folder flag, never `cd`, because the shell keeps that folder for the next git call), "
                      "VERIFICATION included; a heading, comment or \"(in <pkg>)\" does not. A contract or "
                      "workspace-wide gate stays as stacks/workspaces.md names it.>", self.gate())

    def test_only_slice_at_includes_the_rule(self):
        loaders = [p.stem for p in (ROOT / "commands").glob("*.md")
                   if "archetypes/D-slice.md" in p.read_text(encoding="utf-8")]
        self.assertEqual(loaders, ["slice"])


class TemplateWidth(unittest.TestCase):
    """A4 and A8 (1.8.1): runs copy an archetype's prompt block line for line, so a literal line
    (no placeholder to fill) over 100 characters fails every such prompt's line-width check (CP13:
    audit's and review's report-only line-length FAILs). Every archetype, every fenced block, each
    line measured as the run emits it: guide/03-blocks.md §4.0's `<…>`, `[INSERT …]` and
    `[generator: …]` are replaced or stripped, so they count as ""; a `{…}` stays and counts.
    A18 (1.8.3), the Reviewer's A8 N-1/N-2: a span covers at most 3 lines (a stray `<` with a `>`
    further on empties nothing), and a `<…>` conditional that holds a quoted literal (H-commit's
    `<--verify only: "…">`, N-design's `<Spike only: "…">`) counts as its longest quoted
    literal, the text the run emits when it is chosen."""

    FENCE = re.compile(r"^(`{3,})(\S*)\s*$")
    FILLED = re.compile(r"<[^<>\n]*(?:\n[^<>\n]*){0,2}>"
                        r"|\[(?:INSERT|generator:)[^\]\n]*(?:\n[^\]\n]*){0,2}\]")  # <= 3 lines
    QUOTED = re.compile(r'"([^"]*)"')

    @classmethod
    def blocks(cls, text: str) -> tuple[list[tuple[int, list[str]]], str | None]:
        """(opening line, body lines) per block, and the fence left open at the end, if any. A block
        closes only on a bare fence of its own width, so a 4-backtick block holds ``` fences."""
        out, fence, start, body = [], None, 0, []
        for i, line in enumerate(text.split("\n"), 1):
            m = cls.FENCE.match(line)
            if fence is None:
                if m:
                    fence, start, body = m.group(1), i, []
            elif m and m.group(1) == fence and not m.group(2):
                out.append((start, body))
                fence = None
            else:
                body.append(line)
        return out, fence

    @classmethod
    def fill(cls, m: re.Match) -> str:
        """A span as emitted: a `<…>` conditional's longest quoted literal, else ""; the span's
        line breaks are kept, so the line count never changes."""
        span = m.group()
        best = max(cls.QUOTED.findall(span) if span.startswith("<") else [], key=len, default="")
        return best + "\n" * (span.count("\n") - best.count("\n"))

    @classmethod
    def emitted(cls, body: list[str]) -> list[str]:
        """The body with every filled span emitted (inner `<…>` first); line count unchanged."""
        text, prev = "\n".join(body), None
        while prev != text:
            prev, text = text, cls.FILLED.sub(cls.fill, text)
        return text.split("\n")

    def test_block_lines_fit_100_as_emitted(self):
        long, missing = [], []
        for path in sorted((ROOT / "archetypes").glob("*.md")):
            if path.name == "README.md":  # the index: no template
                continue
            text = path.read_text(encoding="utf-8")
            found, still_open = self.blocks(text)
            lines = text.split("\n")
            head = lines.index("## Template") + 1
            first = next(i for i in range(head + 1, len(lines) + 1) if lines[i - 1].strip())
            if still_open or not found or found[0][0] != first or not found[0][1]:
                missing.append(f"{path.name}:{first}")
            for start, body in found:
                long += [f"{path.name}:{start + 1 + k}:{len(line)}"
                         for k, line in enumerate(self.emitted(body)) if len(line) > 100]
        self.assertEqual(missing, [], "no template block opens on these lines")
        self.assertFalse(long, "emitted lines over 100 (file:line:length):\n" + "\n".join(long))
        audit = (ROOT / "archetypes" / "B-audit.md").read_text(encoding="utf-8")
        self.assertIn("STEP 2: git forensics: `git log --oneline --graph --decorate -50`", audit)

    def test_the_parser_and_the_measure(self):
        line = "x" * 101
        found, still_open = self.blocks(f"````text\n{line}\n```bash\nls\n```\n````\nafter\n")
        self.assertEqual(found, [(1, [line, "```bash", "ls", "```"])])
        self.assertIsNone(still_open)
        self.assertEqual(self.blocks(f"```text\n{line}\n")[1], "```")
        self.assertEqual(self.blocks(f"{line}\n"), ([], None))
        self.assertEqual(self.emitted(["a <b <c>> d [generator: e]", "[INSERT §4.1 f", "g] {h}"]),
                         ["a  d ", "", " {h}"])
        self.assertEqual(self.emitted(["x <multi", "line> y"]), ["x ", " y"])
        # A18 (1.8.3), the Reviewer's A8 N-1: a span covers at most 3 lines, so a stray `<` whose
        # `>` comes 4 lines on empties nothing (its lines stay measured); 3 lines still fill.
        stray = ["x < y", "a", "b", "c > z"]
        self.assertEqual(self.emitted(stray), stray)
        self.assertEqual(self.emitted(["x <a", "b", "c> y"]), ["x ", "", " y"])
        stray = ["[INSERT a", "b", "c", "d] e"]
        self.assertEqual(self.emitted(stray), stray)
        # N-2: a conditional `<…>` that holds a quoted literal emits it when chosen, so the
        # longest quoted literal is measured; an [INSERT …] hint's quotes are not emitted.
        self.assertEqual(self.emitted(['<If so: "' + "q" * 98 + '"> ok']), ["q" * 98 + " ok"])
        self.assertEqual(self.emitted(['a <if: "one', 'two"> b']), ["a one", "two b"])
        self.assertEqual(self.emitted(['<either "ab" or "abcd" or "abc">!']), ["abcd!"])
        self.assertEqual(self.emitted(['<x: "<quoted rule>". <y>>']), [""])
        self.assertEqual(self.emitted(['[INSERT §4.20: "long hint"] z']), [" z"])


class GroundingIsTheRepo(unittest.TestCase):
    """A5 (1.8.1): CP13's approve first run cited `archive.py:558` ("follows archive.py's naming
    pattern") as grounding, and investigate cited `archive.py` the same way: genprompt's own
    tool, not a target-repo file. PROTOCOL's grounding rule named no file set, and Step 6 said
    "Cite its line" of the archive dry run."""

    def test_grounding_cites_the_target_repo_only(self):
        proto = " ".join((ROOT / "PROTOCOL.md").read_text(encoding="utf-8").split())
        self.assertIn("Cite the target repo's `file:line` for anything load-bearing (nothing under the "
                      "genprompt root grounds a claim, unless it is the named target)", proto)
        # The PE on 6486821: genprompt can be the named target (PROTOCOL's cwd rule), since this
        # repo dogfoods it, so "genprompt's own tools and rules ground nothing" contradicted it.
        self.assertNotIn("genprompt's own tools and rules ground nothing", proto)
        self.assertIn("first. Quote its output line for row 8.", proto)
        self.assertNotIn("Cite its line for row 8", proto)

    # A12 part 3 (1.8.2), CP14 feedback, rubric-threads clause 3: the generator dropped the
    # reviewer's pasted test name and log line as "on their branch, not in this repo". Pasted
    # evidence is quoted as reported; it still grounds no repo claim. Only feedback loads Y, so
    # approve and investigate (A5's cases) never read it as leave to cite anything new.
    def test_pasted_evidence_is_quoted_as_reported(self):
        y = " ".join((ROOT / "archetypes" / "Y-feedback.md").read_text(encoding="utf-8").split())
        # The Reviewer's S-1/S-2/N-1 on e0efca17: the label, only the test name and log line
        # (never the whole log), a secret named and never quoted, and the §4.15 reuse.
        self.assertIn("- A pasted run, log or error (the reviewer's, a CI log): quote the failing test's "
                      "name and its log line word for word (a secret in them is named, never quoted; "
                      "§4.15's failing test can reuse that name and its expected value). It reports, "
                      "labelled `reported, not confirmed`; a repo claim still needs its `file:line`.", y)
        self.assertNotIn("quote it word for word as reported", y)
        loaders = sorted(p.stem for p in (ROOT / "commands").glob("*.md")
                         if "archetypes/Y-feedback.md" in p.read_text(encoding="utf-8"))
        self.assertEqual(loaders, ["feedback"])


class DryRunStaging(unittest.TestCase):
    """A14 (1.8.2), CP14 audit: the grammar said a dry run writes nothing, but derive.md stages
    `~/.genprompt/tmp/<key>.card.json` (and the archive parts file) on every dry run, and the
    hook writes its request record there. The words name the staging files; a dry run with no
    Write tool skips them and prints the card."""

    def test_a_dry_run_writes_only_its_staging_files(self):
        grammar = (ROOT / "guide" / "08-grammar.md").read_text(encoding="utf-8")
        self.assertIn("| `--dry-run` | Compose and print; write only staging files under "
                      "`~/.genprompt/tmp/`: no archive file, no shard row, no profile card (for "
                      "testing) |", grammar)
        self.assertNotIn("but write nothing: no archive file", grammar)
        readme = " ".join((ROOT / "README.md").read_text(encoding="utf-8").split())
        self.assertIn("`--dry-run` (archive nothing; only staging files under `~/.genprompt/tmp/` "
                      "are written, the hook's 15-minute request record among them)", readme)
        for name in ("derive.md", "../01-target-profile.md"):
            text = " ".join((ROOT / "guide" / "blocks" / name).read_text(encoding="utf-8").split())
            # The Reviewer's S-1 on b9d52c6e: a separate sentence read as a ban on Write and
            # left the lock's card slot undefined; it folds into the slot sentence.
            self.assertIn("The lock's `card` slot is the tool's last line: `card new`, or `card not "
                          "written (--dry-run)`, also on a dry run with no Write tool (print the card "
                          "instead).", text, name)
            self.assertNotIn("No Write tool on a dry run", text, name)


if __name__ == "__main__":
    unittest.main()
