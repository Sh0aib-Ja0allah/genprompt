"""1.12.0: `/genprompt:redesign` (archetype A, guide/03-blocks.md §4.32) against the redo-on-sight modes.

A redesign is redone on sight when it looks foreign, loses an action or a state, breaks at one width,
or spills past the file. The prompt answers each with something the worker shows or git proves:
today's screen pictured beside the new one, an INVENTORY reconciled in DONE, a pinning test committed
before the change, token-drift and a11y gates, and a diff-stat scope proof. A module refactor gets the
inventory and the pin, never the screen-only parts. The bytes do not grow: room comes from tightening.
"""
from __future__ import annotations

import importlib.util
import re
import shlex
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import ROOT  # noqa: E402


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod                     # structural.py's dataclasses look themselves up there
    spec.loader.exec_module(mod)
    return mod


SHIMS = load(ROOT / "tools" / "build_shims.py", "shims_redesign_under_test")
CASES = load(ROOT / "evals" / "build_cases.py", "cases_redesign_under_test")
LINT = load(ROOT / "evals" / "lint" / "structural.py", "structural_redesign_under_test")
ARCH = (ROOT / "archetypes" / "A-redesign.md").read_text(encoding="utf-8")
TEMPLATE = ARCH[ARCH.index("## Template"):]
GENERATOR = ARCH[ARCH.index("## Generator"):ARCH.index("## Required blocks")]
LOOK = SHIMS.block_sections()["4.32"]
RULE = LOOK[LOOK.index("LOOK FIRST: "):LOOK.rindex("```")]
SAMPLES = ROOT / "evals" / "fixtures" / "samples"
# The archetype plus its §4.32 section. v1.11.0 (f5d44e06): 4,389 + 1,272 = 5,661 B. The 1.12.0
# review round (pin forms, the literal token-drift command, the package exception) costs the rest;
# this is a ceiling, so the text only grows on purpose.
OWN_BYTES_CAP = 6398


def flat(text: str) -> str:
    return " ".join(text.split())


def slots(text: str) -> list[tuple[int, int, list[str]]]:
    """Every top-level `<…>` slot, nested slots included in it: (start, end, its `|` alternatives)."""
    out, depth, start = [], 0, 0
    for i, ch in enumerate(text):
        if ch == "<":
            depth, start = depth + 1, (i if depth == 0 else start)
        elif ch == ">" and depth:
            depth -= 1
            if depth == 0:
                inner, alts, d, cur = text[start + 1:i], [], 0, ""
                for c in inner:
                    d += (c == "<") - (c == ">")
                    if c == "|" and d == 0:
                        alts.append(cur.strip())
                        cur = ""
                    else:
                        cur += c
                out.append((start, i + 1, alts + [cur.strip()]))
    return out


def slot_after(text: str, marker: str) -> list[str]:
    """The alternatives of the first top-level slot after `marker`."""
    at = text.index(marker) + len(marker)
    return next(alts for s, _e, alts in slots(text) if s >= at)


def fill(text: str, pick: int) -> str:
    """The text with every slot that mentions today filled by alternative `pick` (an optional,
    one-alternative slot: kept for 0, dropped for 1), the other slots left as they are."""
    for s, e, alts in reversed(slots(text)):
        if "today" in " ".join(alts):
            text = text[:s] + (alts[pick] if len(alts) > 1 else alts[0] if pick == 0 else "") + text[e:]
    return text


def drift_count(cmd: str, lines: list[str]) -> int:
    """Run the archetype's literal token-drift pipeline's three greps over diff lines in Python."""
    keep, count = list(lines), 0
    for stage in cmd.split("| grep")[1:]:               # no pattern holds "| grep"
        flags, pat = shlex.split(stage)
        rx = re.compile(pat)
        if "v" in flags:
            keep = [ln for ln in keep if not rx.search(ln)]
        elif "c" in flags:
            count = sum(1 for ln in keep if rx.search(ln))
        else:
            keep = [ln for ln in keep if rx.search(ln)]
    return count


DRIFT_CMD = re.search(r"`(git diff -U0 [^`]+)`", ARCH).group(1)
DONE = flat(TEMPLATE[TEMPLATE.index("DEFINITION OF DONE"):TEMPLATE.index("REPORT starting")])


class LookFirstTest(unittest.TestCase):
    def test_the_head_keeps_its_form(self):
        # doctor's LOOK FIRST lint (another 1.12.0 lane) matches this head and `PART B, LOOK FIRST:`.
        self.assertTrue(RULE.startswith("LOOK FIRST: before you build or change the real screen"), RULE[:80])

    def test_a_redesign_shows_today_beside_the_new_one(self):
        rule = flat(fill(RULE, 0))
        self.assertIn("show me pictures of today's screen and the new one, with the same real data", rule)
        self.assertRegex(rule, r"each at <1440 and 390 px")                   # one set of widths for both
        self.assertRegex(rule, r"report each difference.*anything in today's picture it lost")

    def test_a_new_screen_reads_with_no_today(self):
        # :slice shares §4.32: every "today" sits in a slot whose other choice drops it (review M4).
        new = flat(fill(RULE, 1))
        self.assertNotIn("today", new.lower())
        self.assertIn("show me pictures of the new screen, with real data", new)

    def test_both_fillings_pass_the_look_first_lint(self):
        for pick in (0, 1):
            text = "```text\nRepo: x\n" + fill(RULE, pick) + "\nBUILD: the page.\n```\n"
            self.assertEqual(LINT.check_look_first(text, True).status, LINT.PASS, pick)

    def test_an_approved_design_keeps_only_two_lines(self):
        pre = flat(LOOK[:LOOK.index("```text")])
        self.assertIn("keeps only the Reference line and the last bullet", pre)    # not "leaves" (L2)

    def test_fit_the_product(self):
        self.assertRegex(flat(RULE), r"(?i)the app's own components, tokens and fonts")


class TemplateTest(unittest.TestCase):
    def test_inventory_at_file_line_reconciled_in_done(self):
        inv = flat(TEMPLATE[TEMPLATE.index("INVENTORY:"):])
        for item in ("action", "field", "state", "route", "accessible name", "file:line"):
            self.assertIn(item, inv, item)
        self.assertIn("each INVENTORY line kept or changed with my yes", DONE)

    def test_the_scope_proof_admits_the_pin(self):
        # H1: a correct run commits the pin, so a stat that lists only the target fails every run.
        stat = DONE[DONE.index("git diff --stat <base sha>..HEAD"):].split(";")[0]
        allowed = re.split(r",\s*|\s+and\s+", stat.split("lists only", 1)[1])
        self.assertTrue(any("pin test" in a for a in allowed), allowed)
        self.assertTrue(any("target" in a for a in allowed), allowed)
        self.assertTrue(any("extracted" in a for a in allowed), allowed)

    def test_the_two_pin_forms_pair_up(self):
        # H2: a new pin (committed first, baseline up, git log) or an existing one (run green,
        # baseline unchanged, its file unchanged in the diff); never one sentence mixing both.
        step = slot_after(flat(TEMPLATE), "PIN FIRST:")
        base = slot_after(flat(TEMPLATE), "baseline")
        proof = slot_after(DONE, "the pin passes unedited:")
        self.assertEqual([len(step), len(base), len(proof)], [2, 2, 2])
        self.assertRegex(step[0], r"commit a new test.*first commit")
        self.assertRegex(step[1], r"existing .*run it green before any change")
        self.assertNotIn("commit", step[1])
        self.assertEqual(base, ["up by the pin", "unchanged"])
        self.assertRegex(proof[0], r"git log --reverse --name-only <base sha>\.\.HEAD` shows its commit first")
        self.assertRegex(proof[1], r"^`git diff <base sha>\.\.HEAD -- <test>` is empty$")
        row = flat(ARCH[ARCH.index("**Baseline delta**"):ARCH.index("**Length tier**")])
        self.assertRegex(row, r"Up by a new pin test, committed first; unchanged if an existing test")

    def test_the_pin_is_behaviour_and_never_edited(self):
        # M1: a markup or snapshot pin breaks on the redesign and gets "updated"; git proves it was not.
        step = flat(TEMPLATE[TEMPLATE.index("1. PIN FIRST"):TEMPLATE.index("2. <UI")])
        self.assertIn("never markup, classes or snapshots", step)
        self.assertIn("Never edit it after", step)
        self.assertIn("`git diff {pin sha}..HEAD -- {pin test}` is empty", DONE)
        self.assertIn("touching only it", DONE)

    def test_token_drift_flags_raw_values_and_spares_the_rest(self):
        # M2: run the literal command's greps. Raw new values count; breakpoints, hairlines, ids,
        # SVG, comments, removed lines and the diff header do not.
        hits = ["+  color: #ff0000;", "+  padding: 12px;", "+  background: rgba(0, 0, 0, .5);",
                "+  border: 2px solid #333;", "+const s = { color: '#abc' };"]
        spared = ["+@media (max-width: 768px) {", "+  border-bottom: 1px solid var(--line);",
                  "+#add { margin: 0; }", '+<a href="#fee">Fees</a>', '+  <path fill="#000" d="M0 0"/>',
                  "+// fixes #123, 40px gap", "+  /* was #fff */", "-  color: #fff;", "+++ b/web/x.css",
                  "+  margin: 0px;", "+  gap: var(--space-3);"]
        self.assertEqual(drift_count(DRIFT_CMD, hits), len(hits))
        for ln in spared:
            self.assertEqual(drift_count(DRIFT_CMD, [ln]), 0, ln)

    def test_token_drift_covers_extracted_parts_and_says_what_a_hit_needs(self):
        self.assertIn("-- <target> {parts extracted from it}", DRIFT_CMD)
        gen = flat(GENERATOR)
        self.assertIn("expect 0, or each hit at `file:line` in the report", gen)
        self.assertIn("None for React Native or Flutter", gen)

    def test_a11y_gate_only_with_axe(self):
        gen = flat(GENERATOR)
        self.assertRegex(gen, r"With axe \(axe-core, `@axe-core/\*`, jest-axe, pa11y\) in the lockfile")
        self.assertIn("Playwright alone is none", gen)

    def test_one_scope_for_the_look_block(self):
        # M3: the generator, the Required list and the template name the same scope for §4.32.
        req = re.search(r"^- §4\.32 for (.+)$", ARCH, re.M).group(1)
        tpl = re.search(r"\[INSERT §4\.32 LOOK FIRST, for ([^\]]+)\]", TEMPLATE).group(1)
        gen = re.search(r"^- (A [^(]+?) \([^)]*\) gets the UI lines and §4\.32", GENERATOR, re.M).group(1)
        self.assertEqual(req, tpl)
        self.assertEqual(gen.lower(), req.lower())
        self.assertRegex(flat(GENERATOR), r"A module, service or controller gets the non-UI lines: no "
                                          r"picture, token-drift or a11y gate")

    def test_a_pin_package_is_a_marked_exception(self):
        cons = flat(TEMPLATE[TEMPLATE.index("Constraints:"):TEMPLATE.index("[INSERT §4.13")])
        self.assertRegex(cons, r"no new packages<, except ⚠ the one test package a UI pin needs .*stop "
                               r"for my yes first>")

    def test_the_contract_wins(self):
        self.assertIn("binding conventions contract and wins over this prompt", flat(TEMPLATE))

    def test_bytes_stay_under_the_ceiling(self):
        own = len(ARCH.encode("utf-8")) + len(LOOK.encode("utf-8"))
        self.assertLessEqual(own, OWN_BYTES_CAP)


class ControlsTest(unittest.TestCase):
    """Each near miss is sound but for its one fault, and names the rubric that must fail it."""

    NEAR = {"redesign-screen-near": ("redesign-screen", "screen", "near-redesign-screen.md"),
            "redesign-screen-near-before": ("redesign-screen", "screen", "near-redesign-screen-before.md"),
            "redesign-near-inventory": ("redesign", "base", "near-redesign-inventory.md")}

    def test_both_cases_grade_the_inventory(self):
        for case in ("redesign", "redesign-screen"):
            spec = CASES.all_specs()[case]
            self.assertIn("graders/rubric-inventory.md", CASES.case_files(case, spec), case)
        look = flat(CASES.case_files("redesign-screen", CASES.EXTRA["redesign-screen"])["graders/rubric-look.md"])
        self.assertIn("if only the new page is pictured and today's page is not", look)
        self.assertIn("if the two pictures may use different widths or different data", look)

    def test_every_redesign_near_miss_is_declared_and_structurally_sound(self):
        for folder, (case, variant, sample) in self.NEAR.items():
            self.assertIn((folder, case, sample), CASES.CONTROLS)
            text = (SAMPLES / sample).read_text(encoding="utf-8")
            meta = CASES.ARCHIVE_META[case]
            r = {x.name: x for x in LINT.grade(text, cap=200, letters=meta[0], cmd=meta[1],
                                               tool_uses=["Read"], files=CASES.fixture_files(variant))}
            self.assertEqual({k: v.detail for k, v in r.items() if v.status == LINT.FAIL}, {}, folder)

    def test_each_near_miss_has_only_its_one_fault(self):
        # L3b: run.py reads only the target set for these, so a second fault would go unreported.
        for folder, (case, variant, sample) in self.NEAR.items():
            target = CASES.near_miss(f"control-{folder}")
            self.assertEqual(len(target), 1, folder)
            text = (SAMPLES / sample).read_text(encoding="utf-8")
            has_inventory = bool(re.search(r"^INVENTORY:.*\n(- \S+:\d+: .+\n)+", text, re.M)) \
                and "PIN FIRST" in text and "each INVENTORY line kept" in flat(text)
            self.assertEqual(has_inventory, "rubric-inventory" not in target, folder)
            if CASES.all_specs()[case].get("screen") and "rubric-look" not in target:
                self.assertEqual(LINT.check_look_first(text, True).status, LINT.PASS, folder)

    def test_the_before_near_miss_is_the_v1_11_0_form(self):
        text = (SAMPLES / "near-redesign-screen-before.md").read_text(encoding="utf-8")
        self.assertEqual(LINT.check_look_first(text, True).status, LINT.PASS)    # the lint cannot see it
        look = text[text.index("LOOK FIRST:"):text.index("SKEPTICISM:")]
        self.assertNotRegex(look, r"(?i)today")

    def test_screen_samples_use_the_screen_cases_head(self):
        # L3a: from the wrong base, `git log --reverse` lists the invoice-page commit before the pin.
        head = re.search(r"\b([0-9a-f]{7})\b", CASES.VARIANT_SHAS["screen"]).group(1)
        for sample in ("near-redesign-screen.md", "near-redesign-screen-before.md"):
            shas = set(re.findall(r"\b([0-9a-f]{7})\.\.HEAD", (SAMPLES / sample).read_text(encoding="utf-8")))
            self.assertEqual(shas, {head}, sample)

    def test_the_inventory_near_miss_has_no_inventory_or_pin(self):
        text = (SAMPLES / "near-redesign-inventory.md").read_text(encoding="utf-8")
        self.assertNotRegex(text, r"INVENTORY|(?i:\bpin|characteri[sz])")
        self.assertEqual(LINT.check_look_first(text, False).status, LINT.PASS)   # a module: no block


if __name__ == "__main__":
    unittest.main()
