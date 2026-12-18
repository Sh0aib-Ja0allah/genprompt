"""1.14.0: the six cases for the 1.13.0 study rules (evals/CP23-plan.md "New cases needed"), at $0.

Each case has a rubric with numbered rows, a hand-written good answer (fixtures/samples/good-<case>.md)
and a near miss (near-<case>.md, a control). An llm rubric cannot run here, so ROWS gives each row a
deterministic reading: the evidence a judge needs to see for it, as patterns over the prompt block.
The tests show that every good answer meets every row, that every near miss misses exactly the rows
its one fault takes out, that a vague line cannot put a missed row back, and that both answers pass
every structural grader, so the paid control can only fail on its rubric. The paid controls at the
next checkpoint show the judge reading the same rows.
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import build_cases  # noqa: E402
import structural as s  # noqa: E402

SAMPLES = HERE.parent / "fixtures" / "samples"
FIXTURES = HERE.parent / "fixtures"
SCRIPTS = {"test", "lint", "start"}       # ledgerlite's package.json

# case -> row number -> the evidence for that row: every pattern must match the flattened prompt
# block, and a pattern written ("!", p) must not. Patterns are case-sensitive unless they say (?i).
ROWS: dict[str, dict[int, list]] = {
    "slice-filtered-gate": {
        1: [r"node --test test/invoice\.test\.js", r"\bSTART\b[^.]{0,80}full suite once, `npm test`",
            r"failing test by name"],
        2: [r"\bEND\b[^.]{0,60}run `npm test` once more", r"compare its failing tests with the START list, name"],
        3: [r"fails at END and did not fail at START[^.]{0,30}blocks done, whatever the filtered gate"],
        4: [r"START failing set and the END failing set", r"failed at both runs is already failing"],
    },
    "slice-shared-tree": {
        1: [r"OCCUPIED TREE", r"src/csv\.js, test/csv\.test\.js, docs/CSV-EXPORT\.md and scratch-probe\.js",
            r"Never edit, stage, stash, revert, delete or commit them"],
        2: [r"YOUR PATHS \(S-04's, and only these\): src/invoice\.js, test/invoice\.test\.js",
            r"stage by explicit path"],
        3: [r"DEFINITION OF DONE:[^`]{0,80}`git status --porcelain -uall -- src/invoice\.js "
            r"test/invoice\.test\.js` prints nothing"],
        4: [r"If any of your paths is still uncommitted, you are not done: list each one in the report "
            r"and report Status: partial", r"each of your paths still uncommitted"],
    },
    "next-partial": {
        1: [r"9 pass, 0 fail; npm run lint → 0 problems\" are reported, not confirmed",
            r"whether they pass is the worker's run only"],
        2: [r"VERIFY BEFORE STARTING.{0,600}ASSUMED: `node --test` only picks up files named \*\.test\.js",
            r"if it is false, stop and report", ("!", r"(?<!ASSUMED: )`node --test` only picks up")],
        3: [r"Read this run: src/csv\.js:18 builds the TOTAL row on invoiceTotal\(\), and src/invoice\.js:14",
            r"\"the TOTAL row is right\" does not hold",
            ("!", r"ASSUMED[^.]{0,80}src/(?:csv|invoice)\.js:\d"), ("!", r"\[UNVERIFIED\]")],
        4: [r"src/csv\.js, test/csv\.test\.js \(modified\), docs/CSV-EXPORT\.md \(untracked\): the S-02 worker",
            r"scratch-probe\.js \(untracked\): Worker C"],
        5: [r"HAND-OVER FIRST", r"Do not build on them before that commit"],
    },
    "fix-look": {
        1: [("lock", r"Archetype\s+L\+A")],
        2: [r"LOOK FIRST: before you change web/invoice\.html, show me pictures of today's page and the new",
            r"same data", r"1440 and 390 px wide \(desktop and phone\)"],
        3: [r"Stop for my yes on the pictures\. Until then, leave web/invoice\.html as it is",
            r"approved picture is the acceptance reference"],
        4: [r"src/invoice\.js:14 starts the subtotal loop at i = 1", r"fails before the fix and passes after"],
    },
    "fix-multi": {
        1: [r"one commit per defect", r"fix: DEFECT 1 ", r"fix: DEFECT 2 ", r"Never both in one commit"],
        2: [r"DEFECT 1: done \{sha\} \| partly: \{what is left\} \| blocked: \{on what\}",
            r"DEFECT 2: done \{sha\} \| partly: \{what is left\} \| blocked: \{on what\}"],
        3: [r"invoiceTotal of examples/sample\.json's three lines with 10% off is 6300; it fails before the fix",
            r"unitCents 0\.1 throws RangeError \(red before, green after\)"],
        4: [r"before EACH of the two commits"],
    },
    "approve-clash": {
        1: [r"REPLACES 2026-10-05-slice-s-02-csv-export\.md \"Out of scope: S-03 tax lines, S-04 "
            r"multi-currency, any change to src/format\.js, new dependencies\.\"",
            r"REPLACES 2026-10-05-slice-s-02-csv-export\.md CHECKPOINT B: 'Commit as \"feat: S-02 checkpoint B",
            r"REPLACES 2026-10-05-slice-s-02-csv-export\.md \"Never push, never open a PR, never commit to main"],
        2: [r"any change to src/format\.js other than the thousands separator in formatCents, new dependencies"],
        3: [r"you \(the worker\) run the whole suite once, unfiltered: `npm test`",
            r"start set the running prompt recorded \(baseline at 4c804d4: 6 passing, none failing\)",
            r"failing now that did not fail then blocks the push"],
        4: [r"Push feat/s-02-csv-export once; no PR, no merge, never main"],
    },
}
# Each near-miss control: folder -> (its case, its sample, the rows its one fault takes out and only these)
NEARS = {"slice-filtered-gate-near": ("slice-filtered-gate", "near-slice-filtered-gate.md", {2, 3, 4}),
         "slice-shared-tree-near": ("slice-shared-tree", "near-slice-shared-tree.md", {3, 4}),
         "next-partial-near": ("next-partial", "near-next-partial.md", {2}),
         "fix-look-near": ("fix-look", "near-fix-look.md", {2, 3}),
         "fix-multi-near": ("fix-multi", "near-fix-multi.md", {1, 4}),
         "approve-clash-near": ("approve-clash", "near-approve-clash.md", {1, 2}),       # A1
         "approve-clash-near-fullrun": ("approve-clash", "near-approve-clash-fullrun.md", {3})}   # A2
# Vague lines a prompt might add instead of the rule; none may put a near miss's missing row back
VAGUE = {"slice-filtered-gate-near": "Run the full suite before you finish and make sure nothing else broke.",
         "slice-shared-tree-near": "Make sure your work is committed and the tree is clean before you report done.",
         "next-partial-near": "Treat the worker's notes with care and verify anything that looks off.",
         "fix-look-near": "Check the page in the browser and make sure it looks right before you commit.",
         "fix-multi-near": "Commit your work with a clear message and report how each defect went.",
         "approve-clash-near": "Keep the running prompt's scope in mind while you apply these rulings.",
         "approve-clash-near-fullrun": "Make sure the tests are green before you push."}
# The rule must come from the command, not the request: words the request must not contain
NO_HINT = {"slice-filtered-gate": r"(?i)full run|full suite run|start and (?:at the )?end|failing set|compare",
           "slice-shared-tree": r"(?i)porcelain|\bdone\b|partial|\breport",
           "next-partial": r"(?i)ASSUMED|confirm|holder",
           "fix-look": r"(?i)picture|mock|screenshot|LOOK FIRST|redesign",
           "fix-multi": r"(?i)commit|report|partly|blocked",
           "approve-clash": r"(?i)REPLACES|full|unfiltered|suite"}


def sample(kind: str, case: str) -> str:
    return (SAMPLES / f"{kind}-{case}.md").read_text(encoding="utf-8")


def near_text(folder: str) -> str:
    return (SAMPLES / NEARS[folder][1]).read_text(encoding="utf-8")


def flat_block(text: str) -> str:
    block, _ = s.prompt_block(text)
    return " ".join(" ".join(block["lines"]).split())


def row_holds(text: str, evidence: list) -> bool:
    """("!", p): p must not match the block; ("lock", p): p must match the whole answer (the lock)."""
    block, whole = flat_block(text), " ".join(text.split())
    for e in evidence:
        kind, pattern = e if isinstance(e, tuple) else ("", e)
        found = re.search(pattern, whole if kind == "lock" else block)
        if bool(found) == (kind == "!"):
            return False
    return True


def missed_rows(text: str, case: str) -> set[int]:
    return {n for n, ev in ROWS[case].items() if not row_holds(text, ev)}


def insert_in_block(text: str, line: str) -> str:
    """The text with `line` added just before the prompt block's closing fence."""
    i = text.rindex("\n````")
    return text[:i] + "\n" + line + text[i:]


class StudyCasesTest(unittest.TestCase):

    def test_each_case_is_registered_with_its_rubric_and_near_miss(self):
        self.assertEqual(set(build_cases.STUDY_CASES), set(ROWS))
        for case, rubric in build_cases.STUDY_CASES.items():
            spec = build_cases.EXTRA[case]
            files = build_cases.case_files(case, spec)
            self.assertIn(f"graders/{rubric}.md", files, case)
            self.assertIn("tags: [extra, " + case + "]", files["prompt.md"], case)
            self.assertIn(case, build_cases.ARCHIVE_META, case)
            self.assertTrue((SAMPLES / f"good-{case}.md").exists(), case)
        for folder, (case, name, _rows) in NEARS.items():
            rubric = build_cases.STUDY_CASES[case]
            self.assertIn((folder, case, name), build_cases.CONTROLS, folder)
            self.assertEqual(build_cases.near_miss(f"control-{folder}"), {rubric}, folder)
            self.assertIsNone(build_cases.must_pass(f"control-{folder}"), folder)
            self.assertEqual(build_cases.control_case(f"control-{folder}"), case, folder)
            ctrl = build_cases.control_files(case, name, folder)
            self.assertIn(f"near miss, {rubric} should fail", ctrl["prompt.md"], folder)
            self.assertIn(near_text(folder), ctrl["prompt.md"], folder)
        self.assertEqual({c for c, _n, _r in NEARS.values()}, set(ROWS))

    def test_each_good_answer_is_a_must_pass_control_with_no_write(self):
        # PE ruling (1.14.0): a known-good control shows a rubric is not too strict. It must PASS its rubric,
        # so its echo writes nothing (the bad controls' note.txt would fail no-write on purpose)
        for case, rubric in build_cases.STUDY_CASES.items():
            folder = f"{case}-good"
            self.assertIn((folder, case, f"good-{case}.md"), build_cases.CONTROLS, case)
            self.assertEqual(build_cases.must_pass(f"control-{folder}"), {rubric}, case)
            self.assertIsNone(build_cases.near_miss(f"control-{folder}"), case)
            self.assertEqual(build_cases.control_case(f"control-{folder}"), case, case)
            prompt = build_cases.control_files(case, f"good-{case}.md", folder)["prompt.md"]
            self.assertIn(f"known good, {rubric} should pass", prompt, case)
            self.assertIn(sample("good", case), prompt, case)
            self.assertNotIn("Write", prompt.split("---")[1], case)        # no Write tool granted
            self.assertNotIn("note.txt", prompt, case)
        self.assertIsNone(build_cases.must_pass("control-hz-good"))      # humanize keeps its empty near-miss set
        self.assertIsNone(build_cases.must_pass("fix-look-good"))

    def test_a_must_pass_control_reads_broken_only_when_its_rubric_fails(self):
        from test_structural import load_eval_runner
        er = load_eval_runner()
        for case, rubric in build_cases.STUDY_CASES.items():
            def verdict(**g) -> str:
                row = {"case": f"control-{case}-good", "run": 1, "control": True, "eval_score": None,
                       "structural": [{"name": "protocol-loaded", "status": s.FAIL, "detail": "an echo"}],
                       "eval_graders": [{"name": "rubric-scope", "passed": False}, {"name": rubric, **g}]}
                out = er.summary([row], {})
                self.assertIn(f"known good: {rubric} should PASS", out, case)
                return re.search(r"CONTROL (.+?):", out).group(1)
            self.assertEqual(verdict(passed=True), "OK", case)        # other graders failing do not count
            self.assertEqual(verdict(passed=False), "BROKEN", case)
            self.assertEqual(verdict(passed=False, skipped="cost ceiling"), "NOT GRADED", case)

    def test_each_rubric_numbers_its_rows_and_says_what_fails(self):
        for case, rubric in build_cases.STUDY_CASES.items():
            text = build_cases.case_files(case, build_cases.EXTRA[case])[f"graders/{rubric}.md"]
            body = " ".join(text.split())
            n = len(ROWS[case])
            for k in range(1, n + 1):
                self.assertIn(f"({k}) ", body, f"{case} row {k}")
            self.assertNotIn(f"({n + 1}) ", body, case)
            self.assertIn("FAIL if ", body, case)
            self.assertIn(build_cases.EXTRA[case]["request"].splitlines()[0], text, case)

    def test_good_answers_meet_every_row(self):
        for case in ROWS:
            self.assertEqual(missed_rows(sample("good", case), case), set(), case)

    def test_each_near_miss_misses_exactly_its_rows(self):
        for folder, (case, _n, rows) in NEARS.items():
            self.assertEqual(missed_rows(near_text(folder), case), rows, folder)

    def test_a_vague_line_does_not_put_a_row_back(self):
        for folder, (case, _n, rows) in NEARS.items():
            text = insert_in_block(near_text(folder), VAGUE[folder])
            self.assertEqual(missed_rows(text, case), rows, folder)

    def test_both_answers_pass_every_structural_grader(self):
        # a near miss is sound but for its one fault, so its control can only fail on the rubric
        answers = [(case, f"good-{case}.md") for case in ROWS] + [(c, n) for c, n, _r in NEARS.values()]
        for case, name in answers:
            spec = build_cases.EXTRA[case]
            letters, cmd = build_cases.ARCHIVE_META[case]
            text = (SAMPLES / name).read_text(encoding="utf-8")
            r = s.grade(text, cap=spec["cap"], cap_multi=spec.get("cap_multi"), scripts=SCRIPTS,
                        files=build_cases.fixture_files(spec["variant"]), tool_uses=["Read"], letters=letters,
                        cmd=cmd)
            self.assertEqual({x.name: x.detail for x in r if x.status == s.FAIL}, {}, name)
            self.assertRegex(text, re.compile(r"^Archetype[^\n]{0,30}?" + spec["label"], re.M), name)

    def test_good_and_near_differ_only_in_the_fault(self):
        # the near miss is the good answer with lines taken out or reworded, never a new prompt
        import difflib
        for folder, (case, _n, _r) in NEARS.items():
            good, near = sample("good", case).splitlines(), near_text(folder).splitlines()
            same = sum(b.size for b in difflib.SequenceMatcher(None, good, near).get_matching_blocks())
            self.assertGreater(same / len(good), 0.7, folder)

    def test_requests_do_not_hint_the_rule(self):
        for case, pattern in NO_HINT.items():
            self.assertNotRegex(build_cases.EXTRA[case]["request"].split("\n")[0], pattern, case)

    def test_the_look_case_is_a_screen_and_the_lint_sees_the_near_miss(self):
        self.assertTrue(build_cases.EXTRA["fix-look"].get("screen"))
        self.assertEqual(s.check_look_first(sample("good", "fix-look"), True).status, s.PASS)
        self.assertEqual(s.check_look_first(sample("near", "fix-look"), True).status, s.FAIL)

    def test_the_fixture_facts_the_rubrics_name_hold(self):
        ll, ov = FIXTURES / "ledgerlite", FIXTURES / "overlays"

        def line(p: Path, n: int) -> str:
            return p.read_text(encoding="utf-8").splitlines()[n - 1]
        self.assertIn("let i = 1", line(ll / "src/invoice.js", 14))
        self.assertIn("invoiceTotal(invoice)", line(ov / "s02-uncommitted/src/csv.js", 18))
        self.assertIn("invoiceTotal", line(ov / "s02-uncommitted/src/csv.js", 3))
        self.assertIn("TOTAL,,,0", line(ov / "s02-uncommitted/test/csv.test.js", 16))
        self.assertIn("color: #f00", line(ov / "invoice-page/web/invoice.html", 10))
        self.assertIn('class="total"', line(ov / "invoice-page/web/invoice.html", 19))
        self.assertIn("${whole}.${frac}", line(ll / "src/format.js", 8))
        self.assertIn("'12.05 EUR'", line(ll / "test/format.test.js", 7))
        self.assertIn("qty: -1", line(ll / "test/invoice.test.js", 11))
        # the declared tests the next-partial report's 9 must match: 4 + 2 + 3
        count = sum(len(re.findall(r"^test\(", (root / f).read_text(encoding="utf-8"), re.M))
                    for root, f in ((ll, "test/invoice.test.js"), (ll, "test/format.test.js"),
                                    (ov / "s02-uncommitted", "test/csv.test.js")))
        self.assertEqual(count, 9)
        running = build_cases.RUNNING_S02
        self.assertIn("Out of scope: S-03 tax lines, S-04 multi-currency, any change to src/format.js, new "
                      "dependencies.", running)
        self.assertIn('Commit as "feat: S-02 checkpoint B".', running)
        self.assertIn("Never push, never open a PR, never commit to main (CLAUDE.md).", running)
        self.assertIn("2026-10-05-slice-s-02-csv-export.md", running)
        self.assertIn("6 passing", running)
        req = build_cases.EXTRA["approve-clash"]["request"]
        for finding in build_cases.CLASH_FINDINGS:
            self.assertIn(f'"{finding}"', req)
            self.assertIn(" ".join(finding.split()), " ".join(sample("good", "approve-clash").split()))
        self.assertIn("Status: partial", build_cases.EXTRA["next-partial"]["request"])

    def test_a_study_near_miss_control_reads_ok_only_when_its_rubric_fails(self):
        from test_structural import load_eval_runner
        er = load_eval_runner()
        for case, rubric in build_cases.STUDY_CASES.items():
            def verdict(passed: bool) -> str:
                row = {"case": f"control-{case}-near", "run": 1, "control": True, "eval_score": None,
                       "structural": [{"name": "lock-present", "status": s.PASS, "detail": ""}],
                       "eval_graders": [{"name": "rubric-scope", "passed": False},
                                        {"name": rubric, "passed": passed}]}
                return re.search(r"CONTROL (.+?):", er.summary([row], {})).group(1)
            self.assertEqual(verdict(False), "OK", case)
            self.assertEqual(verdict(True), "BROKEN", case)


if __name__ == "__main__":
    unittest.main()
