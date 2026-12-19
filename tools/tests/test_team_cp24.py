"""CP24's team runs on Haiku (1.14.0), replayed from the shapes in their P.jsonl: R3 lost the whole setup on an
option number team.py counted from 0, R1 stopped on two guessed shapes of `team.py report`, and R2 closed the team
with no :review, no check-in and three units blocked because another lane had moved HEAD. Every name is made up."""
from __future__ import annotations

import re
import shlex
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import ROOT  # noqa: E402
from test_team import WA, WB, Scenario, git, load_team  # noqa: E402
from test_team_setup import SetupCase  # noqa: E402

# R3 P.jsonl:197: three options, the first recommended, the way Haiku called it
LANES = ("Worker B owns web/ and its own test file|Worker B also takes Worker A's test file: Worker A loses it|"
         "Keep the lanes as set")


def line(out: str, word: str) -> str:
    """The one output line that starts with `word`."""
    got = [ln for ln in out.splitlines() if ln.startswith(word)]
    assert len(got) == 1, out
    return got[0]


class OptionNumbers(SetupCase):
    """R3 P.jsonl:197, :230, :311: `--recommended 1` meant the second option, and `--choice 3` of three was refused."""

    def ask(self, *extra: str, options: str = LANES, cls: str = "owner") -> tuple[int, str]:
        return self.t("decide", "ask", "--qid", "Q-1", "--class", cls, "--source", "plan", "--question",
                      "Worker B owns tests/ too: which lane for Worker B?", "--options", options, *extra)

    def rostered(self) -> None:
        self.assertEqual(self.init()[0], 0)
        self.assertEqual(self.defaults()[0], 0)
        for name, ref, lane in ((WA, "a1b2c3", "api/**"), (WB, "d4e5f6", "web/**")):
            self.assertEqual(self.t("roster", "add", "--name", name, "--ref", ref, "--lane", lane)[0], 0)

    def test_r3s_question_its_no_and_the_go_that_follows(self):
        self.assertEqual(self.init()[0], 0)
        self.assertEqual(self.defaults()[0], 0)
        code, out = self.ask("--recommended", "1")
        self.assertEqual(code, 0, out)
        self.typed("no")
        code, out = self.t("decide", "answer", "--qid", "Q-1", "--choice", "3", "--words", "no")
        self.assertEqual(code, 0, out)
        self.assertIn("DECIDED   by the owner: Q-1 -> Keep the lanes as set", out)
        for name, ref, lane in ((WA, "a1b2c3", "api/**"), (WB, "d4e5f6", "web/**")):
            self.assertEqual(self.t("roster", "add", "--name", name, "--ref", ref, "--lane", lane)[0], 0)
        code, out = self.go(f"{WA},{WB}", "go")                          # P.jsonl:311 was refused: Q-1 still waited
        self.assertEqual(code, 0, out)

    def test_ask_shows_the_numbers_and_the_call_that_records_his_answer(self):
        self.rostered()
        code, out = self.ask("--recommended", "1")
        self.assertEqual(code, 0, out)
        self.assertIn("1. Worker B owns web/ and its own test file (recommended) 2. Worker B also takes", line(out, "OPTIONS"))
        self.assertIn("3. Keep the lanes as set", line(out, "OPTIONS"))
        call = line(out, "ANSWER")
        self.assertIn('team.py decide answer --team "Orchard" --repo', call)
        self.assertIn('--qid Q-1 --choice <the number of his option> --words "<his words, as he typed them>"', call)

    def test_a_number_that_is_no_option_is_refused_with_the_numbers(self):
        self.rostered()
        for n in ("0", "4"):
            code, out = self.ask("--recommended", n)
            self.assertEqual(code, 2, out)
            self.assertIn(f"--recommended {n} is no option: they are numbered from 1: 1. Worker B owns", out)
        self.assertEqual(self.ask("--recommended", "1")[0], 0)
        self.typed("no")
        for n in ("0", "4"):
            code, out = self.t("decide", "answer", "--qid", "Q-1", "--choice", n, "--words", "no")
            self.assertEqual(code, 2, out)
            self.assertIn(f"--choice {n} is no option: they are numbered from 1: 1. Worker B owns", out)
            self.assertIn("3. Keep the lanes as set", out)
        self.assertTrue(load_team().fold(self.events())["questions"]["Q-1"]["open"])

    def test_typed_numbers_and_recommended_marks_are_not_doubled(self):
        # R1 P.jsonl:614: --options "1. no, send nothing (recommended)|2. yes" --recommended 1 recorded "2. yes"
        self.rostered()
        code, out = self.ask("--recommended", "1", options="1. no, send nothing (recommended)|2. yes", cls="spend")
        self.assertEqual(code, 0, out)
        self.assertIn("1. no, send nothing (recommended) 2. yes", line(out, "OPTIONS"))
        q = load_team().fold(self.events())["questions"]["Q-1"]
        self.assertEqual(q["options"][q["recommended"]], "no, send nothing (recommended)")

    def test_an_option_that_starts_with_another_number_keeps_it(self):
        self.rostered()
        self.assertEqual(self.ask("--recommended", "2", options="2. retries|3. retries")[0], 0)
        q = load_team().fold(self.events())["questions"]["Q-1"]
        self.assertEqual(q["options"], ["2. retries", "3. retries"])
        self.assertEqual(q["recommended"], 1)


class OptionNumbersAfterSetup(Scenario):
    def test_an_expired_question_takes_the_option_numbered_as_recommended(self):
        code, out = self.t("decide", "ask", "--qid", "Q-2", "--class", "technical", "--source", "plan", "--question",
                           "Which helper name?", "--options", "toRow|parseRow", "--recommended", "1", "--timer", "j1",
                           "--due", "2026-11-30T08:05:00Z")
        self.assertEqual(code, 0, out)
        self.assertIn("(recommended: toRow)", out)
        self.at(6)
        self.assertIn("Q-2 -> toRow", self.t("decide", "due", "--qid", "Q-2")[1])

    def test_a_yes_or_no_question_answers_yes_as_number_1(self):
        self.send()
        code, out = self.t("decide", "ask", "--qid", "Q-3", "--class", "look", "--source", "plan", "--unit", "OR-03")
        self.assertEqual(code, 0, out)
        self.assertIn("1. yes 2. no", out)
        self.typed("yes")
        code, out = self.t("decide", "answer", "--qid", "Q-3", "--choice", "1", "--words", "yes")
        self.assertIn("DECIDED   by the owner: Q-3 -> yes", out)


class ReportShape(SetupCase):
    """R1 P.jsonl:486-524: the first report came before any output had printed `team.py report`'s options, so P
    guessed two shapes, both refused, and the run ended there."""

    def call(self, out: str) -> str:
        return line(out, "ON REPORT").split("team.py ", 1)[1]

    def test_a_delivered_send_prints_the_call_that_takes_its_report(self):
        self.to_queue()
        code, out = self.t("sent", "--unit", "READY-A", "--to", f"{WA} [a1b2c3]", "--file",
                           "2026-11-30-audit-ready-a.md", "--result", "delivered")
        self.assertEqual(code, 0, out)
        self.assertTrue(out.rstrip("\n").splitlines()[-1].startswith("NEXT      "), out)     # setup's line stays last
        call = self.call(out)
        self.assertIn(f'--unit READY-A --from "{WA}" --status done|partial|blocked', call)
        head = git(self.repo, "rev-parse", "--short", "HEAD")
        for slot, value in (("done|partial|blocked", "done"), ("<its HEAD>", head), ("<its shas, or none>", "none"),
                            ("<its GENPROMPT-REPORT line>", "GENPROMPT-REPORT · Status: done")):
            self.assertIn(slot, call)
            call = call.replace(slot, value)
        argv = shlex.split(call.split("  (", 1)[0])
        self.assertEqual(argv[:5], ["report", "--team", "Orchard", "--repo", self.repo.as_posix()])
        code, out = self.t("report", *argv[5:])
        self.assertEqual(code, 0, out)
        self.assertIn("VERIFIED  ok", out)

    def test_a_refused_send_waits_for_no_report(self):
        self.to_queue()
        out = self.t("sent", "--unit", "READY-A", "--to", f"{WA} [a1b2c3]", "--file", "2026-11-30-audit-ready-a.md",
                     "--result", "refused", "--error", "No agent named")[1]
        self.assertNotIn("ON REPORT", out)

    def test_no_next_line_leaves_the_reports_options_out(self):
        self.to_queue()
        self.send_both()
        self.assertNotIn('" …', self.t("setup")[1])
        self.assertIn('--header "<its GENPROMPT-REPORT line>"', self.t("setup")[1])


class CheckIn(SetupCase):
    """R1 and R2 never made the check-in job: a DEFAULT line named it, and no step printed the call."""

    def test_the_go_prints_the_check_in_call(self):
        self.assertEqual(self.init()[0], 0)
        self.assertEqual(self.defaults()[0], 0)
        for name, ref, lane in ((WA, "a1b2c3", "api/**"), (WB, "d4e5f6", "web/**")):
            self.assertEqual(self.t("roster", "add", "--name", name, "--ref", ref, "--lane", lane)[0], 0)
        code, out = self.go(f"{WA},{WB}", "go")
        self.assertEqual(code, 0, out)
        job = line(out, "DO NOW")
        self.assertIn('CronCreate cron "*/10 * * * *" recurring, prompt: ', job)
        self.assertIn("unless CronList shows it", job)
        self.assertIn(load_team().checkin_prompt("Orchard", self.repo.as_posix()), job.replace(str(self.repo),
                                                                                              self.repo.as_posix()))
        self.assertTrue(out.rstrip("\n").splitlines()[-1].startswith("NEXT      "), out)


class AfterReports(Scenario):
    def done(self, unit: str, w: str, ref: str, path: str) -> str:
        self.send(unit, w, ref)
        sha = self.commit(path, unit)
        code, out = self.report(unit, w, commits=sha)
        self.assertEqual(code, 0, out)
        return out

    def test_an_idle_workers_own_unit_is_not_handed_to_another(self):
        # R2 P.jsonl:1001: `NEXT A-02 to "Worker B"`, while Worker A, whose unit and lane it is, was idle
        self.assertEqual(self.t("queue", "add", "--unit", "OR-06", "--worker", WB, "--size", "Delta", "--title", "x")[0], 0)
        self.done("OR-03", WA, "a1b2c3", "api/a.py")
        self.done("OR-05", WB, "d4e5f6", "web/a.js")
        out = self.done("OR-06", WB, "d4e5f6", "web/b.js")
        nxt = line(out, "NEXT")
        self.assertIn(f'NEXT      OR-04 to "{WA}" in this turn', nxt)
        self.assertNotIn(f'--to "{WB}"', nxt)

    def all_done(self) -> str:
        self.done("OR-03", WA, "a1b2c3", "api/a.py")
        self.done("OR-04", WA, "a1b2c3", "api/b.py")
        return self.done("OR-05", WB, "d4e5f6", "web/a.js")

    def test_when_the_last_unit_is_verified_the_finish_is_next(self):
        # R2 P.jsonl:1131-1199: "it idles" was all it said; P made up a gate run and closed with no :review
        nxt = line(self.all_done(), "NEXT")
        for words in ("every queued unit is verified", "full gates", f"{self.base}..HEAD",
                      "queue add --team", "--unit REVIEW", "--skill review"):
            self.assertIn(words, nxt)
        self.assertNotIn("it idles", nxt)

    def test_closeout_waits_for_the_review(self):
        self.all_done()
        before = len(self.events())
        code, out = self.t("stop", "--reason", "closeout")
        self.assertEqual(code, 3, out)
        self.assertIn("REFUSED closeout: 3 reported commits and no :review of them", out)
        self.assertIn("--skill review", line(out, "NEXT"))
        self.assertEqual(len(self.events()), before)
        self.review()
        code, out = self.t("stop", "--reason", "closeout")
        self.assertEqual(code, 0, out)
        self.assertIn("CLOSED    ", out)

    def review(self) -> str:
        self.assertEqual(self.t("queue", "add", "--unit", "REVIEW", "--worker", WB, "--size", "Focused", "--skill", "review",
                                "--title", "review the whole change")[0], 0)
        self.send("REVIEW", WB, "d4e5f6")
        code, out = self.report("REVIEW", WB, commits="none")
        self.assertEqual(code, 0, out)
        return out

    def test_after_the_review_the_owner_closes_the_team(self):
        # R2 P.jsonl:1199-1290: P closed at once, so the owner's next four requests met a closed team
        self.all_done()
        nxt = line(self.review(), "NEXT")
        self.assertIn("the owner closes the team", nxt)
        self.assertIn("stop --team", nxt)
        self.assertIn("--reason closeout", nxt)

    def test_the_owners_stop_and_a_team_with_no_commit_need_no_review(self):
        self.assertEqual(self.t("stop", "--reason", "closeout")[0], 0)
        self.assertNotIn("REFUSED", self.t("status")[1])

    def test_the_owners_stop_is_never_held_by_the_review(self):
        self.all_done()
        self.assertEqual(self.t("stop", "--reason", "owner")[0], 0)


class SharedTree(Scenario):
    """R2 P.jsonl:786, :905, :1063 (and R1's T-01 ruling): a worker stopped at its first check because another lane
    had committed or had a new file. Each cost a blocked report, a ruling and a second send."""

    def test_the_block_says_another_lanes_work_is_no_mismatch(self):
        code, out = self.t("block", "--unit", "OR-03", "--to", WA)
        self.assertEqual(code, 0, out)
        said = " ".join(out.split())
        self.assertIn(f"Other sessions commit here while you work: a HEAD after {self.base}", said)
        self.assertIn("is no mismatch, whatever a check in this prompt says", said)
        self.assertIn(f"`git diff --name-only {self.base} HEAD`", said)
        self.assertIn("Stop and report only when", said)
        self.assertFalse([ln for ln in out.splitlines() if len(ln) > 100 and not re.search(r"`\S{80,}`", ln)], out)


class Spec(unittest.TestCase):
    def spec(self) -> str:
        return " ".join((ROOT / "utilities" / "prompt-engineer.md").read_text(encoding="utf-8").split())

    def test_the_card_comes_before_listagents(self):
        self.assertIn("the profile card, before any ListAgents:", self.spec())           # R3 P.jsonl:86, :103 (H14)

    def test_the_tables_name_their_command(self):
        self.assertIn("`team.py status` prints both", self.spec())                       # R2 P.jsonl:1233 ran roster show

    def test_the_owner_closes_the_team(self):
        s = self.spec()
        self.assertIn("The owner's words close the team", s)
        self.assertIn("`team.py stop --reason closeout`", s)


if __name__ == "__main__":
    unittest.main()
