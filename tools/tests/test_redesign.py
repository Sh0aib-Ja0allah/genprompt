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
# v1.11.0's archetypes/A-redesign.md (4,389 B) plus its §4.32 section (1,272 B), measured at f5d44e06.
OWN_BYTES_AT_1110 = 4389 + 1272


def flat(text: str) -> str:
    return " ".join(text.split())


class LookFirstTest(unittest.TestCase):
    def test_the_head_keeps_its_form(self):
        # doctor's LOOK FIRST lint (another 1.12.0 lane) matches this head and `PART B, LOOK FIRST:`.
        self.assertTrue(RULE.startswith("LOOK FIRST: before you build or change the real screen"), RULE[:80])

    def test_today_and_the_new_screen_at_the_same_widths_and_data(self):
        rule = flat(RULE)
        self.assertRegex(rule, r"(?i)today's screen")
        self.assertRegex(rule, r"(?i)same widths")
        self.assertRegex(rule, r"(?i)same real data")
        self.assertRegex(rule, r"(?i)report.*today's picture")         # what the new one lost

    def test_fit_the_product(self):
        self.assertRegex(flat(RULE), r"(?i)the app's own components, tokens and fonts")

    def test_the_rule_still_passes_the_look_first_lint(self):
        text = "```text\nRepo: x\n" + RULE + "\nBUILD: the page.\n```\n"
        self.assertEqual(LINT.check_look_first(text, True).status, LINT.PASS)


class TemplateTest(unittest.TestCase):
    def test_inventory_at_file_line_reconciled_in_done(self):
        self.assertIn("INVENTORY", TEMPLATE)
        inv = flat(TEMPLATE[TEMPLATE.index("INVENTORY"):])
        for item in ("action", "field", "state", "route", "accessible name", "file:line"):
            self.assertIn(item, inv, item)
        self.assertRegex(flat(TEMPLATE), r"DEFINITION OF DONE[^\]]*each INVENTORY line")

    def test_the_pin_comes_first_and_git_proves_it(self):
        row = flat(ARCH[ARCH.index("**Baseline delta**"):ARCH.index("**Length tier**")])
        self.assertRegex(row, r"(?i)pin.*before any structural or visual change")
        self.assertRegex(TEMPLATE, r"PIN FIRST")
        self.assertIn("git log --reverse --name-only <base sha>..HEAD", flat(TEMPLATE))

    def test_scope_proof(self):
        self.assertIn("git diff --stat <base sha>..HEAD", flat(TEMPLATE))

    def test_token_drift_and_a11y_gates_for_a_screen(self):
        gen = flat(GENERATOR)
        self.assertRegex(gen, r"token-drift gate")
        for raw in ("#hex", "rgb(", "px"):
            self.assertIn(raw, gen, raw)
        self.assertRegex(gen, r"axe.*Playwright")
        self.assertRegex(gen, r"\(derived\)")

    def test_a_module_gets_no_screen_only_part(self):
        self.assertRegex(flat(GENERATOR), r"(?i)module.*no picture, token-drift or a11y gate")

    def test_bytes_do_not_grow(self):
        own = len(ARCH.encode("utf-8")) + len(LOOK.encode("utf-8"))
        self.assertLessEqual(own, OWN_BYTES_AT_1110)


class ControlsTest(unittest.TestCase):
    """Each near miss is sound but for its one fault, and names the rubric that must fail it."""

    NEAR = {"redesign-screen-near-before": ("redesign-screen", "screen", "rubric-look",
                                            "near-redesign-screen-before.md"),
            "redesign-near-inventory": ("redesign", "base", "rubric-inventory", "near-redesign-inventory.md")}

    def test_both_cases_grade_the_inventory(self):
        for case in ("redesign", "redesign-screen"):
            spec = CASES.all_specs()[case]
            self.assertIn("graders/rubric-inventory.md", CASES.case_files(case, spec), case)
        look = CASES.case_files("redesign-screen", CASES.EXTRA["redesign-screen"])["graders/rubric-look.md"]
        self.assertRegex(flat(look), r"(?i)today's page")

    def test_near_misses(self):
        for folder, (case, variant, rubric, sample) in self.NEAR.items():
            self.assertIn((folder, case, sample), CASES.CONTROLS)
            self.assertEqual(CASES.near_miss(f"control-{folder}"), {rubric})
            text = (SAMPLES / sample).read_text(encoding="utf-8")
            files = CASES.fixture_files(variant)
            meta = CASES.ARCHIVE_META[case]
            r = {x.name: x for x in LINT.grade(text, cap=200, letters=meta[0], cmd=meta[1],
                                               tool_uses=["Read"], files=files)}
            self.assertEqual({k: v.detail for k, v in r.items() if v.status == LINT.FAIL}, {}, folder)

    def test_the_before_near_miss_is_the_v1_11_0_form(self):
        text = (SAMPLES / "near-redesign-screen-before.md").read_text(encoding="utf-8")
        self.assertEqual(LINT.check_look_first(text, True).status, LINT.PASS)    # the lint cannot see it
        self.assertIn("INVENTORY", text)
        look = text[text.index("LOOK FIRST:"):text.index("SKEPTICISM:")]
        self.assertNotRegex(look, r"(?i)today")

    def test_the_inventory_near_miss_has_no_inventory_or_pin(self):
        text = (SAMPLES / "near-redesign-inventory.md").read_text(encoding="utf-8")
        self.assertNotRegex(text, r"INVENTORY|(?i:\bpin|characteri[sz])")
        self.assertEqual(LINT.check_look_first(text, False).status, LINT.PASS)   # a module: no block


if __name__ == "__main__":
    unittest.main()
