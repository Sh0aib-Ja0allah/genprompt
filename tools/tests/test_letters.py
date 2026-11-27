"""R8-03: two-letter archetype letters (A to X, then Y, Z, AA; guide/00-index.md §12) work in every
tool that reads a letter, so a later letter is never refused, skipped or read as another one.
Each test uses a made-up AA archetype, in memory or in a temp folder; nothing in the tree changes."""
from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import ROOT  # noqa: E402


def load(name: str):
    spec = importlib.util.spec_from_file_location(f"{name}_for_letters", ROOT / "tools" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


DOC = load("doctor")
BS = load("build_shims")


class TwoLetterLetters(unittest.TestCase):
    def test_label_takes_two_letters_and_hybrids(self):
        for ok in ("AA", "Y", "J+AA", "AA+D", "none"):
            self.assertTrue(DOC.LABEL_RE.match(ok), ok)
        for bad in ("AAA", "aa", "A+", "+AA"):
            self.assertFalse(DOC.LABEL_RE.match(bad), bad)
        # An archived prompt's line-1 header takes the same letters (doctor's parse_header).
        head = ("<!-- genprompt v3: key=shop-api | repo=shop api | path=/x | date=2026-11-30 | "
                "archetype={} | follows=- -->")
        for ok in ("AA", "J+AA"):
            self.assertFalse([p for p in DOC.parse_header(head.format(ok))[1] if "archetype=" in p], ok)
        self.assertTrue([p for p in DOC.parse_header(head.format("AAA"))[1] if "archetype=" in p])

    def test_section_reference_never_reads_aa_as_a(self):
        self.assertEqual(DOC.SEC_REF_RE.findall("see §5.AA and §5.A, §5.Y."), ["5.AA", "5.A", "5.Y"])
        self.assertEqual(DOC.SEC_REF_RE.findall("§5.AAA, then §10.9"), ["5", "10.9"])  # never 5.AA

    def test_section_ids_read_a_two_letter_heading(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "archetypes").mkdir()
            (root / "guide").mkdir()
            (root / "archetypes" / "AA-prototype.md").write_text("# 5.AA: Prototype\n", encoding="utf-8")
            home, DOC.HOME = DOC.HOME, root
            try:
                ids = DOC.section_ids()
            finally:
                DOC.HOME = home
        self.assertIn("5.AA", ids)

    def test_bundle_row_reads_two_letters(self):
        table = ("| A | `/genprompt:redesign` | x |\n| Z | `/genprompt:sync` | x |\n"
                 "| AA | `/genprompt:prototype` | x |\n| AAA | `/genprompt:nope` | x |\n")
        self.assertEqual(DOC.BUNDLE_ROW_RE.findall(table), ["redesign", "sync", "prototype"])

    def test_tier_letters_read_two_letters_before_the_parenthesis(self):
        self.assertEqual(BS.tier_letters(" F, G, AA "), ["F", "G", "AA"])
        self.assertEqual(BS.tier_letters(" D (320 for a multi-checkpoint slice) "), ["D"])
        self.assertEqual(BS.tier_letters(" E, J (A ruling or Continuation) "), ["E", "J"])
        # doctor's check_tiers reads the §4.21 table with the same helper, so an AA row agrees.
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "guide").mkdir()
            (Path(tmp) / "guide" / "03-blocks.md").write_text(
                "| Delta | 120 | E |\n| Focused | 200 | A |\n| Slice | 260 | D (320 multi) |\n"
                "| Program | 350 | F, AA |\n", encoding="utf-8")
            tier_of = DOC.TIER_OF
            DOC.TIER_OF = {"E": "Delta", "A": "Focused", "D": "Slice", "F": "Program", "AA": "Program"}
            DOC.findings.clear()
            try:
                DOC.check_tiers(Path(tmp))
            finally:
                DOC.TIER_OF = tier_of
        self.assertEqual([m for sev, _a, m in DOC.findings if sev == "ERROR"], [])

    def test_excerpt_keeps_its_own_two_letter_tier_row_only(self):
        src = ("| Tier | Cap | Archetypes |\n| --- | --- | --- |\n| Focused | 200 | A, B |\n"
               "| Program | 350 | F, AA |\n")
        aa = BS.Arch("AA", "prototype", "AA-prototype", "Prototype", "d", "h", BS.BUILD, "t")
        a = BS.Arch("A", "redesign", "A-redesign", "Redesign", "d", "h", BS.BUILD, "t")
        out_aa, out_a = BS.excerpt_section(aa, BS.LENGTH, src), BS.excerpt_section(a, BS.LENGTH, src)
        self.assertIn("| Program | 350 | F, AA |", out_aa)
        self.assertNotIn("| Focused |", out_aa)
        self.assertNotIn("| Program |", out_a)                     # A must not claim AA's row
        self.assertIn("| Focused | 200 | A, B |", out_a)

    def test_doctor_letter_equals_build_shims_letter(self):
        # C-1: build_shims.LETTER is the one name; doctor keeps a copy (it loads build_shims lazily,
        # so it cannot import the name at its top), and this pins the two equal.
        self.assertEqual(DOC.LETTER, BS.LETTER)
        from _util import LETTER
        self.assertEqual(LETTER, BS.LETTER)

    def test_tier_of_keys_are_exactly_the_archetype_letters(self):
        # Passes today; catches the string-split trap ("AA" in a string is two "A") the day AA lands.
        self.assertEqual(set(DOC.TIER_OF), {a.letter for a in BS.ARCHETYPES})
        self.assertTrue(all(len(k) <= 2 and k.isupper() for k in DOC.TIER_OF))

    def test_no_test_walks_archetypes_with_a_fixed_letter_range(self):
        # R8-03 (4y): a walk over archetype files uses archetype_files() or LETTER, never a fixed
        # range, which skips Y, Z and AA; and archetype letters are never read one capital at a
        # time (findall of a single [A-Z] reads AA as A; the addendum, check_stuck_block). A bare
        # [A-Z] stays allowed: not every capital is an archetype letter. Comment lines may name
        # the patterns (the rule in _util.py); they are built here in pieces, so this file does not
        # hit itself.
        banned = ("[A-" + "X]", "[A-" + "Z]-", 'findall(r"' + '[A-Z]"')
        hits = []
        for folder in (ROOT / "tools" / "tests", ROOT / "evals" / "lint"):
            for f in sorted(folder.glob("*.py")):
                for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                    if not line.lstrip().startswith("#") and any(b in line for b in banned):
                        hits.append(f"{f.relative_to(ROOT).as_posix()}:{n}: {line.strip()}")
        self.assertEqual(hits, [])

    def test_archetype_files_include_two_letter_files(self):
        from _util import archetype_files
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("AA-prototype.md", "B-audit.md", "Z-sync.md", "README.md", "AAA-x.md", "a-low.md"):
                (Path(tmp) / name).write_text("x\n", encoding="utf-8")
            got = [p.name for p in archetype_files(tmp)]
        self.assertEqual(got, ["AA-prototype.md", "B-audit.md", "Z-sync.md"])


if __name__ == "__main__":
    unittest.main()
