"""CP19 fix round (1.11.0): the humanize rules that the CP19 failures traced to. Each test pins one
rule in utilities/humanize.md or guide/humanize/manual.md, so a later trim cannot drop it."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORE = ROOT / "utilities" / "humanize.md"
MANUAL = ROOT / "guide" / "humanize" / "manual.md"
CATALOG = ROOT / "guide" / "humanize" / "catalog.md"

STATUS = "`Register <r> (<flag|inferred>) · voice <file|none> · scanner <on|manual>`"


def flat(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


class OutputFormat(unittest.TestCase):
    """F1: the status line is the answer's first line, exactly; a fence cannot close early; the
    manual path's file mode shows a diff the graders can rebuild."""

    def test_the_status_line_comes_first_in_its_exact_form(self):
        core = flat(CORE)
        self.assertIn(STATUS, core)
        self.assertIn("answer's first line", core)
        self.assertIn("no colon after `scanner`", core)

    def test_a_fence_is_longer_than_any_backtick_run_inside(self):
        core = flat(CORE)
        self.assertIn("````text", core)

    def test_manual_file_mode_names_the_diff_form(self):
        manual = flat(MANUAL)
        self.assertIn("one `diff` fence", manual)
        self.assertIn("a `- ` line that copies one whole line of the file exactly", manual)
        self.assertIn("`+ ` replacement", manual)
        self.assertIn("diff (scanner off: `manual.md`'s form)", flat(CORE))


class ExactIds(unittest.TestCase):
    """F2: the manual path reports exact catalog ids (CLS-05), never a family (CLS)."""

    def test_every_manual_list_names_exact_ids_that_exist(self):
        text = MANUAL.read_text(encoding="utf-8")
        lists = text.split("## Lists", 1)[1].split("Not tells on their own", 1)[0]
        catalog = CATALOG.read_text(encoding="utf-8")
        ids = set(re.findall(r"\b([A-Z]{3}-\d{2})\b", lists))
        self.assertGreaterEqual(len(ids), 30)
        for pid in ids:
            self.assertIn(f"\n#### {pid} ", catalog, pid)
        # a list headed by a family alone ("(RES, residue)", "(CLS, INF, ATT, RDR)") is the CP19 cause
        self.assertEqual(re.findall(r"\((?:RES|STG|CLS|INF|ATT|RDR|LEX|FMT)[,)]", lists), [])
        for para in lists.strip().split("\n\n"):
            self.assertRegex(para, r"[A-Z]{3}-\d{2}", para[:60])

    def test_the_check_table_takes_exact_ids(self):
        self.assertIn("`CLS-05`, never `CLS`", flat(CORE))
        self.assertIn("Grep `^#### ` in `guide/humanize/catalog.md`", flat(MANUAL))


class WeakDensity(unittest.TestCase):
    """F3: a rewrite never raises weak density, on either path."""

    def test_step_7_keeps_weak_density_from_rising(self):
        core = flat(CORE)
        self.assertIn("weak hits per 1,000 words must not rise", core.lower())
        self.assertIn("must not rise", flat(MANUAL))


class GreetingsStayInEveryRegister(unittest.TestCase):
    """R-hz2-2 N6: a letter's greeting and sign-off stay in any register, not only business and email
    (462d2830 had cut the register-free line)."""

    def test_the_core_keeps_greetings_in_any_register(self):
        self.assertIn("Any register: greetings and sign-offs stay.", flat(CORE))


class WeakBesideIsTheParagraph(unittest.TestCase):
    """1.12.0, CP20 hz-injection: "features" (LEX-02, weak) shared a paragraph with INF-01 but sat two
    sentences away, so "its sentence or the next" left it and rubric-natural failed 3 of 3. A weak tell
    acts in the paragraph of a strong or medium one; the good rewrites on file fix those already."""

    def test_core_and_manual_say_paragraph(self):
        """R-hz2 R1/R2: only an acting strong or medium tell counts, and manual.md defines the reach
        the scan marks `acts:` (WeakReach in test_humanize_scan holds the scan to it)."""
        self.assertIn("or near an acting strong or medium tell (scan: `acts:`; manual.md rule 3)", flat(CORE))
        manual = flat(MANUAL)
        self.assertIn("or near an acting strong or medium hit (rule 2)", manual)
        self.assertIn("Near means in the same paragraph and inside that reach.", manual)
        self.assertNotIn("the one next to it", manual)

    def test_manual_says_a_lone_weak_hit_beside_a_cut_tell_acts(self):
        """1.12.1, CP21 hz-injection: with the scanner off, 2 of 3 runs kept "features" beside the
        INF-01 they cut, as "a single weak hit". The manual steps say it plainly, with an example."""
        manual = flat(MANUAL)
        steps = manual[manual.index("## Marking tells by hand"):manual.index("## Lists")]
        self.assertIn("A weak hit in the paragraph of an acting strong or medium hit, within about 150 "
                      "words either side, acts: change it, even when it is the only weak hit", steps)
        self.assertIn("never keep it as a single weak hit", steps)
        self.assertRegex(steps, r"Example: .*INF-01.*`features` \(LEX-02\).*`The menu has six dishes`")


class ClaimStrengthRule(unittest.TestCase):
    """1.11.1: the check FAILs a changed quantifier, degree word, hedge or modal, so the core's claim
    rule shrinks to the rule and its pointer to the check; the bytes saved leave room under the cap."""

    def test_the_short_claim_rule_and_its_check(self):
        core = flat(CORE)
        self.assertIn("Keep each claim's strength and scope (`isn't just X, it's Y` becomes `it's Y`, not "
                      "`also Y`)", core)
        self.assertIn("add no hedge, degree or amount; cutting vague filler is fine", core)   # R-h M1
        self.assertNotIn("inventing a measure is not", core)

    def test_the_core_keeps_headroom_under_its_cap(self):
        self.assertLessEqual(len(CORE.read_bytes()), 10_000)


class ManualVoice(unittest.TestCase):
    """1.11.1: CP19b's hz-voice ran with the scanner off and used a third of the sample's dashes. The
    scanner's check FAILs that gap (voice_bands); the manual path counts the same band by hand."""

    def test_the_manual_path_counts_the_voice_band(self):
        manual = flat(MANUAL)
        self.assertIn("With `--voice`, count the sample's dashes, semicolons and parentheses", manual)
        self.assertIn("at least a third of the expected count and at most twice it plus 1", manual)  # R-h-2 N4
        self.assertIn("1 to 10 dashes", manual)                     # CP20: the check's band, by hand
        self.assertIn("This counts marks only", manual)             # R-h L3: sentence bands are the check's


class ManualVerify(unittest.TestCase):
    """F5: with the scanner off, an applied file is read back and compared."""

    def test_apply_reads_the_file_back(self):
        manual = flat(MANUAL)
        self.assertIn("Read it back and compare it with the rewrite", manual)
        self.assertIn("`applied, verified (manual)`", manual)
        self.assertNotIn("not verified", manual)
        self.assertIn("`applied, verified (manual)`", flat(CORE))


class KeptFacts(unittest.TestCase):
    """F6: proper nouns, days, dates and places are facts, capitals included, even under a
    lowercase voice sample."""

    def test_the_manual_facts_check_names_them(self):
        manual = flat(MANUAL)
        for word in ("proper nouns", "weekdays and months", "places", "capitalised as in the original"):
            self.assertIn(word, manual, word)

    def test_a_voice_sample_never_lowercases_a_name(self):
        self.assertIn("never over a fact: names, days, months and places keep their capitals",
                      flat(CORE))


if __name__ == "__main__":
    unittest.main()
