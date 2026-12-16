"""evals/run.py J-method (1.3.1, option D): judge-model pass-through, the debug log, the
escalation rule (a gated FAIL gets 2 more generations, majority of 3) and --explain targets.
No model spend: subprocess and the eval runs are stubbed.

    python -m unittest discover -s evals/lint
"""
from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

EVALS = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("evals_run", EVALS / "run.py")
er = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(er)  # a distinct name: realuse/run.py is imported as `run` elsewhere


def args(**kw):
    base = dict(case="fix", runs=1, model="claude-opus-5-5", max_cost_usd=0.77, validate=False,
                judge_model="claude-opus-5-5", no_debug=False, keep=False, escalate=True,
                escalate_max_cost_usd=1.5, tag="baseline")
    base.update(kw)
    return argparse.Namespace(**base)


def row(case="fix", run=1, fail=(), cost=0.45):
    """A post_grade row; the graders named in `fail` FAIL, every other gated grader PASSES."""
    ev = [{"name": g, "passed": g not in fail, "explanation": ""}
          for g in ("rubric-scope", "rubric-grounding", "rubric-skepticism")]
    st = [{"name": g, "status": "FAIL" if g in fail else "PASS", "detail": ""}
          for g in ("cites-real", "gates-exist", "line-length")]
    return {"case": case, "run": run, "control": False, "eval_score": 1,
            "eval_cost_usd": cost, "judge_cost_usd": 0.05, "error": None,
            "eval_graders": ev, "structural": st}


class EvalCmdTest(unittest.TestCase):
    def test_judge_model_and_debug_file(self):
        with mock.patch.object(er, "claude", return_value="claude"):
            out = Path("C:/r")
            cmd = er.eval_cmd(args(), out, "baseline")
        self.assertEqual(cmd[:3], ["claude", "--debug-file", str(out / "eval-debug.log")])
        self.assertEqual(cmd[3:5], ["plugin", "eval"])   # the global flag precedes the subcommand
        i = cmd.index("--judge-model")
        self.assertEqual(cmd[i + 1], "claude-opus-5-5")
        self.assertIn("--verbose", cmd)

    def test_validate_and_no_debug_skip_the_log(self):
        with mock.patch.object(er, "claude", return_value="claude"):
            for a in (args(validate=True), args(no_debug=True)):
                cmd = er.eval_cmd(a, Path("C:/r"), "baseline")
                self.assertNotIn("--debug-file", cmd)
                self.assertNotIn("--verbose", cmd)

    def test_claude_starts_the_exe_behind_the_npm_shim(self):
        """CP20 ruling 2: cmd.exe stops an npm .cmd shim's line at 8,191 characters; the claude.exe
        the shim starts takes the same argv with no such limit."""
        with tempfile.TemporaryDirectory() as d:
            shim = Path(d) / "claude.cmd"
            shim.write_text('"%dp0%\\node_modules\\@anthropic-ai\\claude-code\\bin\\claude.exe"   %*\r\n',
                            encoding="utf-8")
            exe = Path(d) / "node_modules" / "@anthropic-ai" / "claude-code" / "bin" / "claude.exe"
            exe.parent.mkdir(parents=True)
            exe.write_bytes(b"")
            with mock.patch.object(er.claude_cli.shutil, "which", return_value=str(shim)):
                self.assertEqual(er.claude(), str(exe))

    def test_a_case_name_finds_its_case_under_any_tag(self):
        """BU-13: `--case team-dry-run` alone must find an extra case: no --tag then."""
        self.assertIsNone(er.run_tag(args(case="team-dry-run", tag=None, controls=False)))
        self.assertEqual(er.run_tag(args(case=None, tag=None, controls=False)), "baseline")
        self.assertEqual(er.run_tag(args(case="approve", tag="extra", controls=False)), "extra")
        self.assertEqual(er.run_tag(args(case=None, tag=None, controls=True)), "control")
        with mock.patch.object(er, "claude", return_value="claude"):
            self.assertNotIn("--tag", er.eval_cmd(args(validate=True), Path("C:/r"), None))
            cmd = er.eval_cmd(args(validate=True), Path("C:/r"), "extra")
        self.assertEqual(cmd[cmd.index("--tag") + 1], "extra")

    def test_default_judge_is_not_passed(self):
        with mock.patch.object(er, "claude", return_value="claude"):
            cmd = er.eval_cmd(args(judge_model=None), Path("C:/r"), "baseline")
        self.assertNotIn("--judge-model", cmd)


class MajorityTest(unittest.TestCase):
    def test_all_pass_needs_no_escalation(self):
        self.assertFalse(er.needs_escalation([row()]))

    def test_any_gated_fail_escalates_ungated_does_not(self):
        for g in er.GATED:
            self.assertTrue(er.needs_escalation([row(fail=(g,))]), g)
        self.assertFalse(er.needs_escalation([row(fail=("rubric-skepticism", "line-length"))]))

    def test_missing_gated_grader_counts_as_fail(self):
        r = row()
        r["structural"] = [g for g in r["structural"] if g["name"] != "gates-exist"]
        self.assertTrue(er.needs_escalation([r]))

    def test_majority_of_three(self):
        m = er.majority([row(fail=("rubric-grounding",)), row(), row()])
        self.assertEqual(m["rubric-grounding"], {"runs": ["FAIL", "PASS", "PASS"],
                                                 "verdict": "PASS"})
        m = er.majority([row(fail=("rubric-scope",)), row(fail=("rubric-scope",)), row()])
        self.assertEqual(m["rubric-scope"]["verdict"], "FAIL")
        self.assertEqual(m["cites-real"]["verdict"], "PASS")

    def test_single_run_majority_is_its_verdict(self):
        self.assertEqual(er.majority([row(fail=("gates-exist",))])["gates-exist"]["verdict"],
                         "FAIL")

    # R8-07 (the PE's ruling): a SKIPPED gated grader (gates-exist with no manifest, the empty
    # variant) leaves the majority instead of counting as FAIL, and never buys an escalation.
    @staticmethod
    def skipped(r, g="gates-exist"):
        for s in r["structural"]:
            if s["name"] == g:
                s["status"] = "SKIPPED"
        return r

    def test_a_skipped_gated_grader_neither_escalates_nor_votes(self):
        self.assertFalse(er.needs_escalation([self.skipped(row())]))
        m = er.majority([self.skipped(row())])
        self.assertEqual(m["gates-exist"], {"runs": ["SKIPPED"], "verdict": "SKIPPED"})
        self.assertEqual(m["cites-real"]["verdict"], "PASS")
        m = er.majority([self.skipped(row()), row(), row(fail=("gates-exist",))])
        self.assertEqual(m["gates-exist"], {"runs": ["SKIPPED", "PASS", "FAIL"], "verdict": "FAIL"})
        m = er.majority([self.skipped(row()), row()])
        self.assertEqual(m["gates-exist"]["verdict"], "PASS")

    def test_an_errored_run_still_counts_as_fail(self):
        # run.py's errored-run row is one "all" SKIPPED line: every gated grader is missing
        r = row()
        r["eval_graders"] = []
        r["structural"] = [{"name": "all", "status": "SKIPPED", "detail": "no trace"}]
        self.assertTrue(er.needs_escalation([r]))
        self.assertEqual(er.majority([r])["gates-exist"]["verdict"], "FAIL")


class RegradeGuardTest(unittest.TestCase):
    def test_regrade_survives_a_fixture_with_no_package_json(self):
        # R8-07: regrade read the fixture's package.json unguarded and crashed on `empty`
        with tempfile.TemporaryDirectory() as d, mock.patch("builtins.print"):
            d = Path(d)
            (d / "aggregate.json").write_text("{}", encoding="utf-8")
            rows = [dict(row(case=c), structural=[]) for c in ("prototype", "fix")]
            (d / "structural.json").write_text(json.dumps(rows), encoding="utf-8")
            for c in ("prototype", "fix"):
                (d / c / "run1").mkdir(parents=True)
                (d / c / "run1" / "final.txt").write_text("TARGET LOCK\n\n````text\nRun `npm test`.\n"
                                                          "Start now.\n````\n", encoding="utf-8")
                (d / c / "run1" / "trace.jsonl").write_text("", encoding="utf-8")
            self.assertEqual(er.regrade(d), 0)
            graded = {r["case"]: {s["name"]: s["status"] for s in r["structural"]}
                      for r in json.loads((d / "structural.json").read_text(encoding="utf-8"))}
        self.assertEqual(graded["prototype"]["gates-exist"], "SKIPPED")
        self.assertNotEqual(graded["fix"]["gates-exist"], "SKIPPED")


class EscalateTest(unittest.TestCase):
    def run_escalate(self, first, more, a=None):
        a = a or args()
        with tempfile.TemporaryDirectory() as d, \
                mock.patch.object(er, "run_once", return_value=(more, {})) as ro, \
                mock.patch.object(er, "claude", return_value="claude"):
            er.escalate(a, Path(d), "baseline", first, {})
            rep = json.loads((Path(d) / "escalation.json").read_text(encoding="utf-8"))
        return rep, ro

    def test_pass_is_not_escalated(self):
        rep, ro = self.run_escalate([row()], [])
        ro.assert_not_called()
        self.assertFalse(rep["cases"]["fix"]["escalated"])
        self.assertEqual(rep["cases"]["fix"]["flipped_to_pass"], [])

    def test_fail_escalates_with_two_runs_its_own_cap_and_records_flips(self):
        rep, ro = self.run_escalate([row(fail=("rubric-grounding",))],
                                    [row(run=1), row(run=2)])
        sargs = ro.call_args.args[2]
        self.assertEqual((sargs.case, sargs.runs, sargs.max_cost_usd), ("fix", 2, 1.5))
        e = rep["cases"]["fix"]
        self.assertTrue(e["escalated"])
        self.assertEqual(e["runs"]["rubric-grounding"], ["FAIL", "PASS", "PASS"])
        self.assertEqual(e["final"]["rubric-grounding"], "PASS")
        self.assertEqual(e["flipped_to_pass"], ["rubric-grounding"])   # O1: counted, reported
        self.assertAlmostEqual(rep["escalation_cost_usd"], 0.9)

    def test_x2_pass_to_fail_flip_is_recorded(self):
        # run 1 fails grounding (so it escalates) but passes scope; runs 2-3 fail scope
        rep, _ = self.run_escalate([row(fail=("rubric-grounding",))],
                                   [row(fail=("rubric-scope",)), row(fail=("rubric-scope",))])
        e = rep["cases"]["fix"]
        self.assertEqual(e["flipped_to_fail"], ["rubric-scope"])
        self.assertEqual(e["flipped_to_pass"], ["rubric-grounding"])

    def test_fail_that_holds_stays_fail(self):
        rep, _ = self.run_escalate([row(fail=("rubric-scope",))],
                                   [row(fail=("rubric-scope",)), row()])
        self.assertEqual(rep["cases"]["fix"]["final"]["rubric-scope"], "FAIL")
        self.assertEqual(rep["cases"]["fix"]["flipped_to_pass"], [])

    def test_incomplete_escalation_is_flagged(self):
        rep, _ = self.run_escalate([row(fail=("cites-real",))], [row()])
        self.assertIn("incomplete", rep["cases"]["fix"]["error"])

    def test_no_budget_left_does_not_run(self):
        rep, ro = self.run_escalate([row(fail=("cites-real",))], [],
                                    args(escalate_max_cost_usd=0))
        ro.assert_not_called()
        self.assertIn("no --escalate-max-cost-usd", rep["cases"]["fix"]["error"])
        self.assertEqual(rep["cases"]["fix"]["final"]["cites-real"], "FAIL")


class ExplainTest(unittest.TestCase):
    AGG = {"cases": [{"name": "redesign",
                      "graders": [{"name": "rubric-grounding", "graderMarkdown": "R-G"},
                                  {"name": "rubric-scope", "graderMarkdown": "R-S"},
                                  {"name": "rubric-skepticism", "graderMarkdown": "R-K"}],
                      "arms": {"with": [{"graders": [
                          {"name": "rubric-grounding", "passed": False,
                           "judgeVotes": [False, False, True]},
                          {"name": "rubric-scope", "passed": True,
                           "judgeVotes": [True, False, True]},
                          {"name": "rubric-skepticism", "passed": False,
                           "judgeVotes": [False, False, False]}]}]}}]}

    def test_targets_are_gated_llm_fails_and_splits_only(self):
        t = er.explain_targets(self.AGG)
        self.assertEqual([(c, r, g) for c, r, g, _ in t],
                         [("redesign", 1, "rubric-grounding"), ("redesign", 1, "rubric-scope")])
        self.assertEqual(t[0][3], "R-G")

    def test_unanimous_pass_is_not_explained(self):
        agg = json.loads(json.dumps(self.AGG))
        for g in agg["cases"][0]["arms"]["with"][0]["graders"]:
            g["passed"], g["judgeVotes"] = True, [True, True, True]
        self.assertEqual(er.explain_targets(agg), [])

    def test_prompt_and_command(self):
        p = er.explain_prompt("RUBRIC TEXT", "THE RESPONSE")
        self.assertIn("RUBRIC TEXT", p)
        self.assertIn("THE RESPONSE", p)
        self.assertIn('"verdict"', p)
        with mock.patch.object(er, "claude", return_value="claude"):
            cmd = er.explain_cmd("claude-opus-5-5", 0.3)
        self.assertEqual(cmd[cmd.index("--model") + 1], "claude-opus-5-5")
        self.assertEqual(cmd[cmd.index("--max-budget-usd") + 1], "0.30")
        for t in ("Read", "Bash", "Write"):
            self.assertIn(t, cmd[cmd.index("--disallowedTools"):])
        # BU-32: the multi-value tool list ends the argv; the prompt is not in it (it goes on stdin)
        self.assertEqual(cmd[cmd.index("--disallowedTools") + 1:], er.EXPLAIN_TOOLS_OFF)

    def test_the_prompt_goes_on_stdin_whole_not_in_argv(self):
        """BU-32: on Windows `claude` is an npm .cmd shim; cmd.exe cuts an argv prompt at its first
        newline and reads its `<` as a redirect, so the multi-line explain prompt must go on stdin."""
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "aggregate.json").write_text(json.dumps(self.AGG), encoding="utf-8")
            (d / "redesign" / "run1").mkdir(parents=True)
            (d / "redesign" / "run1" / "final.txt").write_text("line one\nline two <b>",
                                                                 encoding="utf-8")
            fake = mock.Mock(stdout=json.dumps({"result": "{}", "total_cost_usd": 0.01}))
            with mock.patch.object(er.subprocess, "run", return_value=fake) as sp, \
                    mock.patch.object(er, "claude", return_value="claude"):
                er.explain_notes(d, "claude-opus-5-5", 0.3, 0.3)
        args, kw = sp.call_args
        self.assertFalse([a for a in args[0] if "\n" in a or "line two" in a], args[0])
        self.assertTrue(kw["input"].endswith("=== RESPONSE ===\nline one\nline two <b>\n"),
                        kw["input"][-80:])

    def test_explain_respects_the_total_cap_and_writes_json(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "aggregate.json").write_text(json.dumps(self.AGG), encoding="utf-8")
            (d / "redesign" / "run1").mkdir(parents=True)
            (d / "redesign" / "run1" / "final.txt").write_text("out", encoding="utf-8")
            fake = mock.Mock(stdout=json.dumps({"result": '{"verdict":"FAIL"}',
                                                "total_cost_usd": 0.2}))
            with mock.patch.object(er.subprocess, "run", return_value=fake) as sp, \
                    mock.patch.object(er, "claude", return_value="claude"):
                er.explain(d, "claude-opus-5-5", 0.3, 0.45)
            notes = json.loads((d / "explain.json").read_text(encoding="utf-8"))
        self.assertEqual(sp.call_count, 1)              # 0.2 spent + 0.3 cap > 0.45: stop
        self.assertEqual(notes[0]["answer"], '{"verdict":"FAIL"}')
        self.assertIn("skipped", notes[1]["error"])


    def test_a_judge_line_the_host_cannot_start_is_a_note_not_a_call(self):
        """CP20 ruling 2: a command line past the launcher's limit is refused before any call."""
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "aggregate.json").write_text(json.dumps(self.AGG), encoding="utf-8")
            (d / "redesign" / "run1").mkdir(parents=True)
            (d / "redesign" / "run1" / "final.txt").write_text("out", encoding="utf-8")
            with mock.patch.object(er.subprocess, "run") as sp, \
                    mock.patch.object(er, "claude", return_value="C:/npm/claude.cmd"), \
                    mock.patch.object(er, "EXPLAIN_TOOLS_OFF", ["x" * 99] * 90), \
                    mock.patch.object(er.claude_cli, "WINDOWS", True):
                notes, spent = er.explain_notes(d, "claude-opus-5-5", 0.3, 0.3)
        sp.assert_not_called()
        self.assertIn("refused before any claude call", notes[0]["error"])
        self.assertEqual(spent, 0)

class AutoExplainTest(unittest.TestCase):
    """1.4.0 item 5 (5): explain runs by itself after a run, only on gated FAILs or splits,
    under one total cap across the run dir and its escalation dirs, and never edits a verdict."""
    AGG = ExplainTest.AGG

    def _dir(self, d: Path, agg: dict, case: str = "redesign", runs: int = 1):
        d.mkdir(parents=True, exist_ok=True)
        (d / "aggregate.json").write_text(json.dumps(agg), encoding="utf-8")
        for r in range(1, runs + 1):
            (d / case / f"run{r}").mkdir(parents=True, exist_ok=True)
            (d / case / f"run{r}" / "final.txt").write_text("out", encoding="utf-8")

    def _fake(self, cost=0.1):
        return mock.Mock(stdout=json.dumps({"result": '{"verdict":"FAIL","reason":"x"}',
                                            "total_cost_usd": cost}))

    def test_nothing_to_explain_makes_no_call(self):
        agg = json.loads(json.dumps(self.AGG))
        for g in agg["cases"][0]["arms"]["with"][0]["graders"]:
            g["passed"], g["judgeVotes"] = True, [True, True, True]
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self._dir(d, agg)
            with mock.patch.object(er.subprocess, "run") as sp:
                s = er.auto_explain(d, "claude-opus-5-5", 0.3, 1.0)
            self.assertFalse((d / "explain.json").exists())
        sp.assert_not_called()
        self.assertEqual((s["targets"], s["cost_usd"]), (0, 0.0))

    def test_explains_run_and_escalation_dirs_under_one_cap(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self._dir(d, self.AGG)                       # 2 targets
            self._dir(d / "escalation-redesign", self.AGG)  # 2 more
            esc = {"cases": {"redesign": {"final": {"rubric-grounding": "FAIL"}}},
                   "first_pass_cost_usd": 0.5, "escalation_cost_usd": 1.0}
            (d / "escalation.json").write_text(json.dumps(esc), encoding="utf-8")
            agg_before = (d / "aggregate.json").read_text(encoding="utf-8")
            with mock.patch.object(er.subprocess, "run", return_value=self._fake(0.1)) as sp, \
                    mock.patch.object(er, "claude", return_value="claude"):
                s = er.auto_explain(d, "claude-opus-5-5", 0.3, 0.65)
            # $0.1 per call; a call starts only while spent + 0.3 <= 0.65 (spent 0, .1, .2, .3): all 4
            self.assertEqual(sp.call_count, 4)
            self.assertEqual((s["explained"], s["skipped"]), (4, 0))
            self.assertAlmostEqual(s["cost_usd"], 0.4)
            self.assertTrue((d / "explain.json").exists())
            self.assertTrue((d / "escalation-redesign" / "explain.json").exists())
            rep = json.loads((d / "escalation.json").read_text(encoding="utf-8"))
            self.assertAlmostEqual(rep["explain_cost_usd"], 0.4)
            # verdicts untouched
            self.assertEqual(rep["cases"], esc["cases"])
            self.assertEqual(rep["escalation_cost_usd"], 1.0)
            self.assertEqual((d / "aggregate.json").read_text(encoding="utf-8"), agg_before)

    def test_total_cap_is_shared_across_dirs(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self._dir(d, self.AGG)
            self._dir(d / "escalation-redesign", self.AGG)
            with mock.patch.object(er.subprocess, "run", return_value=self._fake(0.1)) as sp, \
                    mock.patch.object(er, "claude", return_value="claude"):
                s = er.auto_explain(d, "claude-opus-5-5", 0.3, 0.55)
            notes = json.loads((d / "escalation-redesign" / "explain.json").read_text(encoding="utf-8"))
        self.assertEqual(sp.call_count, 3)               # 0.3 spent + 0.3 > 0.55: the 4th skips
        self.assertEqual((s["explained"], s["skipped"]), (3, 1))
        self.assertIn("skipped", notes[-1]["error"])

    def _main(self, argv, agg):
        """Drive main() with the eval run stubbed: run_once returns rows; auto-explain is spied."""
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(er, "EVALS", Path(tmp)), \
                mock.patch.object(er.subprocess, "run", return_value=mock.Mock(returncode=0)), \
                mock.patch.object(er, "run_once", return_value=([row()], agg)), \
                mock.patch.object(er.stage, "stage", return_value=(Path(tmp) / "staged", 0)), \
                mock.patch.object(er, "auto_explain") as ax, \
                mock.patch.object(er, "claude", return_value="claude"), \
                mock.patch.object(er.sys, "argv", ["run.py", *argv]):
            self.assertEqual(er.main(), 0)
        return ax

    def test_main_runs_auto_explain_by_default_with_the_judge_model(self):
        ax = self._main(["--case", "fix", "--judge-model", "claude-opus-5-5"], self.AGG)
        ax.assert_called_once()
        _, model, budget, total = ax.call_args.args
        self.assertEqual((model, budget, total), ("claude-opus-5-5", 0.30, 1.00))

    def test_z3_api_failure_is_logged_and_verdicts_stay(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self._dir(d, self.AGG)
            esc = {"cases": {"redesign": {"final": {"rubric-grounding": "FAIL"}}}}
            (d / "escalation.json").write_text(json.dumps(esc), encoding="utf-8")
            with mock.patch.object(er.subprocess, "run", side_effect=OSError("api down")), \
                    mock.patch.object(er, "claude", return_value="claude"):
                s = er.auto_explain(d, "claude-opus-5-5", 0.3, 0.6)
            notes = json.loads((d / "explain.json").read_text(encoding="utf-8"))
            rep = json.loads((d / "escalation.json").read_text(encoding="utf-8"))
        self.assertTrue(all("explain unavailable" in n["error"] for n in notes))
        self.assertEqual((s["explained"], s["skipped"], s["cost_usd"]), (0, 2, 0.0))
        self.assertEqual(rep["cases"], esc["cases"])

    def test_z3_main_survives_an_auto_explain_exception(self):
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(er, "EVALS", Path(tmp)), \
                mock.patch.object(er.subprocess, "run", return_value=mock.Mock(returncode=0)), \
                mock.patch.object(er, "run_once", return_value=([row()], self.AGG)), \
                mock.patch.object(er.stage, "stage", return_value=(Path(tmp) / "staged", 0)), \
                mock.patch.object(er, "auto_explain", side_effect=RuntimeError("boom")), \
                mock.patch.object(er, "claude", return_value="claude"), \
                mock.patch.object(er.sys, "argv", ["run.py", "--case", "fix"]):
            self.assertEqual(er.main(), 0)

    def test_main_opt_out_and_controls_skip_it(self):
        self._main(["--case", "fix", "--no-auto-explain"], self.AGG).assert_not_called()
        self._main(["--case", "fix", "--controls"], self.AGG).assert_not_called()
        ax = self._main(["--case", "fix"], self.AGG)   # no --judge-model: the eval's default judge
        self.assertEqual(ax.call_args.args[1], "haiku")


class ExplainHardCapTest(unittest.TestCase):
    """1.11.1 (CP19b finding 2): --explain-budget was a soft cap. It went only to the CLI's
    --max-budget-usd, which is checked after a response, so a one-turn explain call ran to its end:
    $0.2491 against 0.10. Now a call starts only when its worst case fits the cap: the prompt's
    UTF-8 bytes (a token is at least one byte) plus an overhead allowance, at twice the input
    price (a 1-hour cache write), plus an output cap the call carries (CLAUDE_CODE_MAX_OUTPUT_TOKENS),
    at the output price. A call that still costs more halts every later call. No model call: stubs."""
    AGG = ExplainTest.AGG

    def _dir(self, d: Path, text: str = "out"):
        AutoExplainTest()._dir(d, self.AGG)
        (d / "redesign" / "run1" / "final.txt").write_text(text, encoding="utf-8")

    def _fake(self, cost):
        return mock.Mock(stdout=json.dumps({"result": '{"verdict":"FAIL","reason":"x"}',
                                            "total_cost_usd": cost}))

    def test_a_call_whose_worst_case_exceeds_the_cap_never_starts(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self._dir(d, "x" * 40000)                  # 40 KB: at least $0.40 of input on Opus
            with mock.patch.object(er.subprocess, "run") as sp, \
                    mock.patch.object(er, "claude", return_value="claude"):
                notes, spent = er.explain_notes(d, "claude-opus-5-5", 0.10, 1.0)
        sp.assert_not_called()
        self.assertEqual(spent, 0.0)
        self.assertTrue(all(n["error"].startswith("skipped: worst case $") for n in notes), notes)
        self.assertIn("per-call cap $0.10", notes[0]["error"])

    def test_every_started_call_carries_an_output_cap_that_fits_the_budget(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self._dir(d, "a short response\n" * 20)
            with mock.patch.object(er.subprocess, "run", return_value=self._fake(0.01)) as sp, \
                    mock.patch.object(er, "claude", return_value="claude"):
                er.explain_notes(d, "claude-opus-5-5", 0.10, 1.0)
        self.assertEqual(sp.call_count, 2)
        for call in sp.call_args_list:
            env, prompt = call.kwargs["env"], call.kwargs["input"]
            out = int(env["CLAUDE_CODE_MAX_OUTPUT_TOKENS"])
            self.assertEqual(env["CLAUDE_CODE_MAX_RETRIES"], "0")    # one billed attempt, no retry
            inp, outp = er.explain_price("claude-opus-5-5")
            worst = ((len(prompt.encode()) + len(er.EXPLAIN_SYSTEM.encode()) + er.EXPLAIN_OVERHEAD_TOKENS)
                     * 2 * inp + out * outp) / 1e6
            self.assertLessEqual(worst, 0.10)
            self.assertGreaterEqual(out, er.EXPLAIN_MIN_OUT)
            self.assertAlmostEqual(er.explain_worst_case("claude-opus-5-5", prompt, out), worst)

    def test_cp19b_the_call_that_cost_0_2491_could_not_start_at_0_10(self):
        # CP19b hz-technical run1: one call, $0.2491, --explain-budget 0.10. The cap is what a call
        # may cost: any started call's worst case is at most 0.10, whatever the response's size.
        for size in (2000, 6000, 9000, 30000):
            with self.subTest(size=size), tempfile.TemporaryDirectory() as d:
                d = Path(d)
                self._dir(d, "y" * size)
                with mock.patch.object(er.subprocess, "run", return_value=self._fake(0.05)) as sp, \
                        mock.patch.object(er, "claude", return_value="claude"):
                    er.explain_notes(d, "claude-opus-5-5", 0.10, 1.0)
                for call in sp.call_args_list:
                    out = int(call.kwargs["env"]["CLAUDE_CODE_MAX_OUTPUT_TOKENS"])
                    self.assertLessEqual(er.explain_worst_case("claude-opus-5-5", call.kwargs["input"], out),
                                         0.10)

    def test_a_model_with_no_known_price_is_never_run(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self._dir(d)
            with mock.patch.object(er.subprocess, "run") as sp, \
                    mock.patch.object(er, "claude", return_value="claude"):
                notes, _ = er.explain_notes(d, "some-new-model", 0.30, 1.0)
        sp.assert_not_called()
        self.assertIn("no price for model some-new-model", notes[0]["error"])

    def test_prices_never_under_count(self):
        # A listed id has its own price (per MTok, claude-api skill table, 2026-11-03; Haiku 5.5 at
        # its beyond-100K rate). Anything else of a family, an alias or a dated or older id, has the
        # family's dearest known price (R-g: Opus 4 and 4.1 were $15/$75); no family: never run.
        self.assertEqual(er.explain_price("claude-opus-5-5"), (4.0, 20.0))
        self.assertEqual(er.explain_price("claude-sonnet-4-6"), (3.0, 15.0))
        self.assertEqual(er.explain_price("claude-haiku-5-5"), (0.5, 2.5))
        self.assertEqual(er.explain_price("claude-fable-5-2"), (8.0, 40.0))
        for model in ("opus", "Opus", "claude-opus-4-1", "claude-3-opus-20240229", "claude-opus-5-5[1m]",
                      "claude-opus-5-5-20260401"):
            with self.subTest(model=model):
                self.assertEqual(er.explain_price(model), (15.0, 75.0))
        self.assertEqual(er.explain_price("sonnet"), (3.0, 15.0))
        self.assertEqual(er.explain_price("haiku"), (1.0, 5.0))
        self.assertEqual(er.explain_price("fable"), (10.0, 50.0))
        for model in ("gpt-5", "", "claude-next"):
            with self.subTest(model=model):
                self.assertIsNone(er.explain_price(model))

    def test_a_call_over_its_cap_halts_every_later_call_in_every_dir(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self._dir(d)
            self._dir(d / "escalation-redesign")
            with mock.patch.object(er.subprocess, "run", return_value=self._fake(0.2491)) as sp, \
                    mock.patch.object(er, "claude", return_value="claude"):
                s = er.auto_explain(d, "claude-opus-5-5", 0.10, 1.0)
            first = json.loads((d / "explain.json").read_text(encoding="utf-8"))
            esc = json.loads((d / "escalation-redesign" / "explain.json").read_text(encoding="utf-8"))
        self.assertEqual(sp.call_count, 1)
        self.assertIn("over its per-call cap", first[0]["over_cap"])
        self.assertTrue(first[1]["error"].startswith("halted:"), first[1])
        self.assertTrue(all(n["error"].startswith("halted:") for n in esc), esc)
        self.assertAlmostEqual(s["cost_usd"], 0.2491)
        self.assertEqual((s["explained"], s["skipped"]), (1, 3))

    def test_an_answer_with_no_cost_counts_its_worst_case(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self._dir(d)
            with mock.patch.object(er.subprocess, "run", return_value=mock.Mock(stdout="not json")), \
                    mock.patch.object(er, "claude", return_value="claude"):
                notes, spent = er.explain_notes(d, "claude-opus-5", 0.30, 0.50)   # $5/$25: one worst case > 0.20
        self.assertGreater(spent, 0.0)              # unknown is not free: its worst case is booked
        self.assertLessEqual(spent, 0.30)
        self.assertEqual(sum(1 for n in notes if "answer" in n), 1)   # 2nd: spent + 0.30 > 0.60

    def test_the_call_is_lean_and_runs_outside_any_repo(self):
        with mock.patch.object(er, "claude", return_value="claude"):
            cmd = er.explain_cmd("claude-opus-5-5", 0.3)
        self.assertEqual(cmd[cmd.index("--system-prompt") + 1], er.EXPLAIN_SYSTEM)
        self.assertEqual(cmd[cmd.index("--tools") + 1], "")
        self.assertIn("--disable-slash-commands", cmd)
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self._dir(d)
            with mock.patch.object(er.subprocess, "run", return_value=self._fake(0.01)) as sp, \
                    mock.patch.object(er, "claude", return_value="claude"):
                er.explain_notes(d, "claude-opus-5-5", 0.30, 1.0)
            cwd = Path(sp.call_args.kwargs["cwd"])
        self.assertNotEqual(cwd, d)                 # no project CLAUDE.md above it
        self.assertEqual(sp.call_args.kwargs["env"]["CLAUDE_CODE_DISABLE_CLAUDE_MDS"], "1")

class ValidateWordingTest(unittest.TestCase):
    """1.11.1: --validate's help said "load the suite", but it loads one selection (plain: the
    baseline tag), and CP19's and CP19b's Step 0 counted on it to load five suites. Its OK line did
    not say which selection loaded, nor why the CLI exits 2; a tag with no case (exit 1) read as "a
    case did not load"; and a case file the CLI could not load (`✗ <file>`, `Couldn't load N case
    file(s)`, exit 2) read as OK, since only "failed to load" was looked for."""
    CEILING = {"costUsd": 0, "partial": True, "partialReason": "cost_ceiling", "cases": []}

    def test_selection_names_what_was_loaded(self):
        self.assertEqual(er.validate_selection(args(case=None), "baseline"), "tag baseline")
        self.assertEqual(er.validate_selection(args(case=None), "humanize"), "tag humanize")
        self.assertEqual(er.validate_selection(args(case=None), "control"), "the control cases (tag control)")
        self.assertEqual(er.validate_selection(args(case="hz-*"), None), "case hz-* (any tag)")
        self.assertEqual(er.validate_selection(args(case="fix"), "extra"), "case fix under tag extra")

    def test_ok_names_the_selection_and_why_the_exit_is_2(self):
        ok, msg = er.validate_verdict(2, "Wrote C:/r/aggregate.json\n", self.CEILING, "tag baseline")
        self.assertTrue(ok)
        self.assertEqual(msg, "OK: every case loaded for tag baseline; no run started (exit 2 is the "
                              "$0 cost ceiling stopping each run before it began)")

    def test_a_tag_with_no_case_is_not_a_load_failure(self):
        text = 'No eval cases found matching --tag "nosuchtag" under C:/w.\n'
        ok, msg = er.validate_verdict(1, text, None, "tag nosuchtag")
        self.assertFalse(ok)
        self.assertEqual(msg, "FAIL: no case matches tag nosuchtag, so nothing was loaded")

    def test_a_case_file_that_did_not_load_fails(self):
        text = ("✗ evals/cases/fix.json: missing field prompt\n"
                "✗ evals/cases/plan.json: bad JSON\nCouldn't load 2 case file(s)\n")
        ok, msg = er.validate_verdict(2, text, self.CEILING, "tag baseline")
        self.assertFalse(ok)
        self.assertEqual(msg, "FAIL: 2 case file(s) of tag baseline did not load (the lines above)")
        ok, msg = er.validate_verdict(2, "✗ evals/cases/fix.json: x\n", self.CEILING, "tag baseline")
        self.assertEqual((ok, msg), (False, "FAIL: 1 case file(s) of tag baseline did not load "
                                            "(the lines above)"))

    def test_any_other_exit_or_a_started_run_fails(self):
        ok, msg = er.validate_verdict(3, "", self.CEILING, "tag baseline")
        self.assertEqual((ok, msg), (False, "FAIL: the eval CLI exited 3, which is not a load result"))
        ran = dict(self.CEILING, cases=[{"name": "fix"}], costUsd=0.12)
        ok, msg = er.validate_verdict(2, "", ran, "tag baseline")
        self.assertEqual((ok, msg), (False, "FAIL: a run started for tag baseline ($0.1200 spent)"))
        ok, msg = er.validate_verdict(2, "", None, "tag baseline")
        self.assertEqual((ok, msg), (False, "FAIL: the eval CLI wrote no aggregate.json, so whether a run "
                                            "started is unknown"))

    def test_help_says_one_selection_and_no_spend(self):
        with mock.patch.object(er.sys, "argv", ["run.py", "--help"]), \
                contextlib.redirect_stdout(io.StringIO()) as buf, self.assertRaises(SystemExit):
            er.main()
        text = " ".join(buf.getvalue().split())
        self.assertIn("--validate load the cases the other flags select (plain: the baseline tag) with "
                      "a $0 cost ceiling, so no run starts; once per --tag to check several", text)

    def test_main_reads_the_aggregate_before_it_deletes_the_dir(self):
        def fake_run(cmd, **kw):
            if "plugin" in cmd and "eval" in cmd:
                Path(cmd[cmd.index("--json") + 1]).write_text(json.dumps(self.CEILING), encoding="utf-8")
                return mock.Mock(returncode=2, stdout="Wrote it\n", stderr="")
            return mock.Mock(returncode=0)
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(er, "EVALS", Path(tmp)), \
                mock.patch.object(er.subprocess, "run", side_effect=fake_run), \
                mock.patch.object(er, "claude", return_value="claude"), \
                mock.patch.object(er.sys, "argv", ["run.py", "--validate", "--tag", "humanize"]), \
                mock.patch.object(er, "print", create=True) as said:
            self.assertEqual(er.main(), 0)
            self.assertEqual(list((Path(tmp) / "results").iterdir()), [])     # nothing kept
        lines = [str(c.args[0]) for c in said.call_args_list if c.args]
        self.assertTrue(any(ln.startswith("validate: eval CLI exit 2; OK: every case loaded for tag "
                                          "humanize;") for ln in lines), lines)

class CeilingSkipTest(unittest.TestCase):
    """B3 (1.8.1), CP13's plan ruling: a gated judge the cost ceiling skipped is SKIPPED, never a
    FAIL vote, and its case is INCOMPLETE (no majority was formed). The eval CLI marks it
    {"passed": false, "explanation": "skipped: cost ceiling"} with the run's skippedPaidGraders;
    its "nothing was skipped" notice counts runs, not graders."""

    # plan@6807c38's escalation run 2, as CP13 records it: judge $0, three rubrics skipped
    RUN2 = {"score": 0.0, "costUsd": 1.1039, "judgeCostUsd": 0, "error": None, "skippedPaidGraders": True,
            "graders": [{"name": g, "passed": False, "weight": 1, "explanation": "skipped: cost ceiling"}
                        for g in ("rubric-grounding", "rubric-scope", "rubric-skepticism")]
                       + [{"name": "archetype-label", "passed": True, "weight": 1, "explanation": "ok"}]}

    def plan_row(self):
        agg = {"cases": [{"name": "plan", "arms": {"with": [self.RUN2]}}]}
        with tempfile.TemporaryDirectory() as d:
            (r,) = er.post_grade(agg, Path(d), keep=False)
        r["structural"] = row()["structural"]                  # the structural graders ran
        return r

    def test_the_cli_s_ceiling_mark_is_skipped_not_fail(self):
        r = self.plan_row()
        self.assertTrue(r["skipped_paid_graders"])
        g = {x["name"]: x for x in r["eval_graders"]}
        self.assertEqual(g["rubric-grounding"]["skipped"], "cost ceiling")
        self.assertNotIn("skipped", g["archetype-label"])
        self.assertIsNone(er.gated_verdicts(r)["rubric-grounding"])
        self.assertEqual(er.ceiling_skipped(r), {"rubric-grounding", "rubric-scope"})
        self.assertFalse(er.needs_escalation([r]))              # more runs are not this run's judge
        # the same text without the run's flag stays a FAIL: only the CLI's own mark counts
        plain = dict(self.RUN2, skippedPaidGraders=False)
        agg = {"cases": [{"name": "plan", "arms": {"with": [plain]}}]}
        with tempfile.TemporaryDirectory() as d:
            (r2,) = er.post_grade(agg, Path(d), keep=False)
        self.assertIs(er.gated_verdicts(r2)["rubric-grounding"], False)

    def test_the_case_is_incomplete_not_fail(self):
        # plan: run 1 FAIL (grounding), escalation run 1 PASS, run 2 skipped by the ceiling.
        # Before B3 that counted FAIL, PASS, FAIL = FAIL.
        rows = [row(case="plan", fail=("rubric-grounding",)), row(case="plan", run=2), self.plan_row()]
        m = er.majority(rows)
        self.assertEqual(m["rubric-grounding"], {"runs": ["FAIL", "PASS", "SKIPPED"], "verdict": "INCOMPLETE"})
        self.assertEqual(m["rubric-scope"]["verdict"], "INCOMPLETE")
        self.assertEqual(m["cites-real"]["verdict"], "PASS")
        rep, _ = EscalateTest().run_escalate([rows[0]], rows[1:], args(case="plan"))
        e = rep["cases"]["plan"]
        self.assertEqual(e["final"]["rubric-grounding"], "INCOMPLETE")
        self.assertIn("incomplete: the cost ceiling skipped rubric-scope, rubric-grounding", e["error"])
        self.assertIn("a stop", e["error"])
        self.assertEqual(e["flipped_to_pass"], [])

    def test_the_summary_says_skipped_and_why(self):
        text = er.summary([self.plan_row()], {})
        self.assertIn("| rubric-grounding | eval | SKIPPED |", text)
        self.assertIn("| archetype-label | eval | PASS |", text)
        self.assertIn("SKIPPED by the cost ceiling: rubric-grounding, rubric-scope, rubric-skepticism", text)
        self.assertIn('"nothing was skipped" counts runs', text)
        self.assertNotIn("SKIPPED by the cost ceiling", er.summary([row()], {}))


class ReasonsTest(unittest.TestCase):
    """B3 (1.8.1): the results hold a reason for each explained grader, not only votes."""

    def test_votes_are_kept_and_each_explained_grader_gets_its_reason(self):
        agg = json.loads(json.dumps(ExplainTest.AGG))
        agg["cases"][0]["arms"]["with"][0].update(score=0.5, costUsd=0.4, judgeCostUsd=0.05, error=None)
        answers = iter(['```json\n{"verdict": "FAIL", "reason": "cites archive.py:558, not a repo file"}\n```',
                        "no JSON here"])
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            AutoExplainTest()._dir(d, agg)
            rows = er.post_grade(agg, d, keep=False)
            self.assertEqual({g["name"]: g.get("judgeVotes") for g in rows[0]["eval_graders"]}["rubric-grounding"],
                             [False, False, True])
            (d / "structural.json").write_text(json.dumps(rows), encoding="utf-8")
            agg_before = (d / "aggregate.json").read_text(encoding="utf-8")
            with mock.patch.object(er.subprocess, "run", side_effect=lambda *a, **k: mock.Mock(
                    stdout=json.dumps({"result": next(answers), "total_cost_usd": 0.01}))), \
                    mock.patch.object(er, "claude", return_value="claude"):
                er.auto_explain(d, "haiku", 0.3, 1.0)
            got = {g["name"]: g for g in json.loads((d / "structural.json").read_text(encoding="utf-8"))[0]["eval_graders"]}
            self.assertEqual((d / "aggregate.json").read_text(encoding="utf-8"), agg_before)
        self.assertEqual(got["rubric-grounding"]["reason"]["reason"], "cites archive.py:558, not a repo file")
        self.assertEqual(got["rubric-grounding"]["reason"]["verdict"], "FAIL")
        self.assertIn("explain re-check (haiku)", got["rubric-grounding"]["reason"]["source"])
        self.assertEqual(got["rubric-scope"]["reason"], {"source": got["rubric-scope"]["reason"]["source"],
                                                         "verdict": None, "reason": "no JSON here"})
        self.assertNotIn("reason", got["rubric-skepticism"])     # not a target: no call, no reason
        self.assertEqual(got["rubric-grounding"]["passed"], False)   # the verdict is untouched


class ManifestPinTest(unittest.TestCase):
    def test_c_2_prototype_is_the_only_non_team_spec_with_no_manifest_at_its_gated_path(self):
        # Reviewer C-2 (B3): after 6bea5f8 a SKIPPED gates-exist leaves the majority. Pin which
        # specs can produce it, so a new one with no package.json is a decision, not a surprise.
        bc = er.build_cases
        none = {name for name, spec in {**bc.SPEC, **bc.EXTRA}.items() if not spec.get("team")
                and (Path(spec.get("package", ".")) / "package.json").as_posix()
                not in bc.fixture_files(spec["variant"])}
        self.assertEqual(none, {"prototype"})


if __name__ == "__main__":
    unittest.main()
