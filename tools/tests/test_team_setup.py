"""tools/team.py setup (1.12.0, CP20 team haiku): the setup state machine that prints the one next
command at every step, records the defaults the Prompt Engineer takes without asking, and the
readiness units that keep a readiness report off the plan's units. Every name here is made up,
except the CP20 replay, which reuses the names of that run's made-up fixture repo."""
from __future__ import annotations

import json
import os
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import FIXTURES, ROOT  # noqa: E402
from test_team import NONCE, TeamCase, git, load_team  # noqa: E402

TF = FIXTURES / "team"
WA, WB = "Orchard : Worker A", "Orchard : Worker B"


def next_lines(out: str) -> list[str]:
    return [ln for ln in out.splitlines() if ln.startswith("NEXT")]


class SetupCase(TeamCase):
    """A git repo with no contract file and one tracked file per lane, and a registered PE."""

    def setUp(self):
        super().setUp()
        git(self.repo, "init", "-q", "--template=")
        for p in ("api/app.py", "web/index.js", "README.md"):
            f = self.repo / p
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text("x\n", encoding="utf-8")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-q", "-m", "base")

    def assert_one_next_last(self, out: str) -> str:
        nxt = next_lines(out)
        self.assertEqual(len(nxt), 1, out)
        self.assertTrue(out.rstrip("\n").splitlines()[-1].startswith("NEXT      "), out)
        return nxt[0]

    def defaults(self, *extra: str) -> tuple[int, str]:
        return self.t("setup", "--goal", "the BACKLOG queue", "--plan", "docs/BACKLOG.md", "--workers", "2",
                      "--planner", "no", *extra)

    def to_go(self) -> None:
        self.assertEqual(self.init()[0], 0)
        self.assertEqual(self.defaults()[0], 0)
        for name, ref, lane in ((WA, "a1b2c3", "api/**"), (WB, "d4e5f6", "web/**")):
            code, out = self.t("roster", "add", "--name", name, "--ref", ref, "--lane", lane)
            self.assertEqual(code, 0, out)
        self.assertEqual(self.go(f"{WA},{WB}", "go")[0], 0)

    def to_queue(self) -> None:
        self.to_go()
        self.assertEqual(self.t("setup", "--ready")[0], 0)
        code, out = self.t("queue", "add", "--unit", "ON-1", "--worker", WA, "--size", "Focused", "--skill", "onboard",
                           "--title", "map the repo")
        self.assertEqual(code, 0, out)
        for unit, w in (("T-01", WA), ("T-03", WB)):
            code, out = self.t("queue", "add", "--unit", unit, "--worker", w, "--size", "Focused", "--title", unit)
            self.assertEqual(code, 0, out)


class SetupSteps(SetupCase):
    def test_before_init_setup_names_the_init_command(self):
        code, out = self.t("setup")
        self.assertEqual(code, 0, out)
        self.assertIn("SETUP     step 1 of 7: init", out)
        nxt = self.assert_one_next_last(out)
        self.assertIn('team.py init --team "Orchard"', nxt)
        self.assertIn('--pe-name "Orchard : Prompt Engineer" --pe-nonce', nxt)

    def test_init_ends_on_the_defaults_step(self):
        code, out = self.init()
        self.assertEqual(code, 0, out)
        nxt = self.assert_one_next_last(out)
        self.assertIn("team.py setup", nxt)
        self.assertIn("--workers", nxt)
        self.assertIn("--planner", nxt)

    def test_every_step_says_what_may_be_asked(self):
        code, out = self.t("setup")
        self.assertIn("ASK       the owner nothing at setup but money, a sign-in, a deletion or his own settings", out)
        self.assertIn("Decided by the Prompt Engineer at HH:MM", out)

    def test_the_defaults_are_recorded_and_the_roll_call_is_next(self):
        self.assertEqual(self.init()[0], 0)
        code, out = self.defaults()
        self.assertEqual(code, 0, out)
        ev = [e for e in self.events() if e["ev"] == "setup"]
        self.assertEqual(len(ev), 1)
        self.assertEqual((ev[0]["goal"], ev[0]["plan"], ev[0]["workers"], ev[0]["planner"]),
                         ("the BACKLOG queue", "docs/BACKLOG.md", 2, False))
        self.assertIn("SETUP     step 3 of 7: roll call", out)
        nxt = self.assert_one_next_last(out)
        self.assertIn("ListAgents", nxt)
        self.assertIn("roster add", nxt)
        self.assertIn("--ref <its 6-hex ref>", nxt)
        self.assertIn('--lane "<path>,<path>"', nxt)

    def test_defaults_need_a_worker_count(self):
        self.assertEqual(self.init()[0], 0)
        code, out = self.t("setup", "--goal", "x")
        self.assertEqual(code, 2, out)
        self.assertIn("--workers", out)

    def test_setup_refuses_before_init(self):
        code, out = self.defaults()
        self.assertEqual(code, 3, out)
        self.assertIn("REFUSED", out)
        self.assertIn("team.py init", self.assert_one_next_last(out))

    def test_a_short_roll_call_says_how_many_are_missing(self):
        self.assertEqual(self.init()[0], 0)
        self.assertEqual(self.defaults()[0], 0)
        code, out = self.t("roster", "add", "--name", WA, "--ref", "a1b2c3", "--lane", "api/**")
        self.assertEqual(code, 0, out)
        nxt = self.assert_one_next_last(out)
        self.assertIn("1 of 2", nxt)

    def test_a_full_roll_call_asks_only_for_the_go(self):
        self.assertEqual(self.init()[0], 0)
        self.assertEqual(self.defaults()[0], 0)
        self.t("roster", "add", "--name", WA, "--ref", "a1b2c3", "--lane", "api/**")
        code, out = self.t("roster", "add", "--name", WB, "--ref", "d4e5f6", "--lane", "web/**")
        self.assertIn("step 4 of 7: the go", out)
        nxt = self.assert_one_next_last(out)
        self.assertIn(f"Type go to confirm this roster: {WA}, {WB}.", nxt)
        self.assertIn("On his typed go: team.py roster yes --team", nxt)
        self.assertIn(f'--names "{WA},{WB}" --words "<his words, as he typed them>"', nxt)

    def test_after_the_go_setup_queues_the_readiness_checks(self):
        self.to_go()
        code, out = self.t("setup")
        self.assertIn("step 5 of 7: queue", out)
        self.assertIn("setup", self.assert_one_next_last(out))
        self.assertIn("--ready", self.assert_one_next_last(out))
        code, out = self.t("setup", "--ready")
        self.assertEqual(code, 0, out)
        st = load_team("team_setup_ready").fold(self.events())
        self.assertEqual(st["order"][:2], ["READY-A", "READY-B"])
        self.assertEqual({u: (st["units"][u]["worker"], st["units"][u]["skill"], st["units"][u]["size"])
                          for u in ("READY-A", "READY-B")},
                         {"READY-A": (WA, "readiness", "Delta"), "READY-B": (WB, "readiness", "Delta")})
        # no contract file: a readiness unit is not refused, and :onboard is the next step
        nxt = self.assert_one_next_last(out)
        self.assertIn("queue add", nxt)
        self.assertIn("--skill onboard", nxt)

    def test_ready_is_idempotent(self):
        self.to_go()
        self.assertEqual(self.t("setup", "--ready")[0], 0)
        code, out = self.t("setup", "--ready")
        self.assertEqual(code, 0, out)
        self.assertEqual(sum(1 for e in self.events() if e["ev"] == "queued"), 2)

    def test_onboard_is_planned_after_the_readiness_checks(self):
        self.to_queue()
        st = load_team("team_setup_order").fold(self.events())
        self.assertEqual(st["order"][:3], ["READY-A", "READY-B", "ON-1"])

    def test_the_first_messages_are_the_readiness_checks(self):
        self.to_queue()
        code, out = self.t("setup")
        self.assertIn("step 6 of 7: readiness prompts", out)
        nxt = self.assert_one_next_last(out)
        self.assertIn(f'team.py block --team "Orchard"', nxt)
        self.assertIn(f'--unit READY-A --to "{WA}"', nxt)
        self.assertIn("team.py message", nxt)
        self.assertIn("SendMessage", nxt)

    def test_a_built_message_is_sent_before_anything_else(self):
        self.to_queue()
        self.assertEqual(self.t("sent", "--unit", "READY-A", "--to", f"{WA} [a1b2c3]", "--file",
                                "2026-11-30-audit-ready-a.md", "--result", "delivered")[0], 0)
        code, out = self.t("setup")
        nxt = self.assert_one_next_last(out)
        self.assertIn(f'--unit READY-B --to "{WB}"', nxt)

    def readiness_reported(self, worker: str = WA, unit: str = "READY-A", ref: str = "a1b2c3") -> tuple[int, str]:
        head = git(self.repo, "rev-parse", "--short", "HEAD")
        return self.t("report", "--unit", unit, "--from", worker, "--status", "done", "--head", head,
                      "--commits", "none", "--header", "GENPROMPT-REPORT · Status: done")

    def send_both(self) -> None:
        for unit, w, ref in (("READY-A", WA, "a1b2c3"), ("READY-B", WB, "d4e5f6")):
            self.assertEqual(self.t("sent", "--unit", unit, "--to", f"{w} [{ref}]", "--file",
                                    f"2026-11-30-audit-{unit.lower()}.md", "--result", "delivered")[0], 0)

    def test_while_the_reports_are_out_setup_says_wait_not_ask(self):
        self.to_queue()
        self.send_both()
        code, out = self.t("setup")
        self.assertIn("step 7 of 7: first units", out)
        nxt = self.assert_one_next_last(out)
        self.assertIn("wait for the readiness reports", nxt)
        self.assertIn("no question", nxt)

    def test_a_readiness_report_sends_that_workers_first_unit_in_the_same_turn(self):
        # CP20 P.jsonl:637: `report` said "queue next --worker …", and P asked the owner four questions
        self.to_queue()
        self.send_both()
        code, out = self.readiness_reported()
        self.assertEqual(code, 0, out)
        nxt = self.assert_one_next_last(out)
        self.assertIn(f'ON-1 to "{WA}"', nxt)
        self.assertIn("in this turn", nxt)
        self.assertIn(f'team.py block --team "Orchard"', nxt)
        self.assertNotIn("queue next", nxt)
        # the readiness report closed READY-A only: ON-1 is still to send, not verified
        st = load_team("team_setup_ready_report").fold(self.events())
        self.assertEqual((st["units"]["READY-A"]["status"], st["units"]["ON-1"]["status"]), ("verified", "queued"))

    def test_the_work_step_prints_the_defaults_that_replace_owner_questions(self):
        self.to_queue()
        self.send_both()
        code, out = self.readiness_reported()
        for part in ("DEFAULT   a question in a report", "DEFAULT   a defect a report finds outside every lane",
                     "DEFAULT   two docs that disagree: the owner's goal words, then docs/BACKLOG.md",
                     "DEFAULT   no contract file: ON-1 drafts one to a file for review"):
            self.assertIn(part, out)

    def test_setup_is_done_once_every_worker_has_its_first_unit(self):
        self.to_queue()
        self.send_both()
        self.readiness_reported()
        self.readiness_reported(WB, "READY-B", "d4e5f6")
        for unit, w, ref in (("ON-1", WA, "a1b2c3"), ("T-03", WB, "d4e5f6")):
            self.assertEqual(self.t("sent", "--unit", unit, "--to", f"{w} [{ref}]", "--file",
                                    f"2026-11-30-x-{unit.lower()}.md", "--result", "delivered")[0], 0)
        code, out = self.t("setup")
        self.assertIn("SETUP     done", out)
        self.assertIn("team.py report", self.assert_one_next_last(out))

    def test_no_goal_asks_for_the_goal_only_when_a_worker_has_nothing(self):
        self.assertEqual(self.init()[0], 0)
        self.assertEqual(self.t("setup", "--goal", "-", "--plan", "-", "--workers", "1", "--planner", "no")[0], 0)
        self.t("roster", "add", "--name", WA, "--ref", "a1b2c3", "--lane", "api/**")
        self.assertEqual(self.go(WA, "go")[0], 0)
        self.t("setup", "--ready")
        code, out = self.t("queue", "add", "--unit", "ON-1", "--worker", WA, "--size", "Focused", "--skill", "onboard",
                           "--title", "map")
        self.assertEqual(code, 0, out)
        self.t("sent", "--unit", "READY-A", "--to", f"{WA} [a1b2c3]", "--file", "2026-11-30-audit-a.md",
               "--result", "delivered")
        self.readiness_reported()
        self.t("sent", "--unit", "ON-1", "--to", f"{WA} [a1b2c3]", "--file", "2026-11-30-onboard-a.md",
               "--result", "delivered")
        head = git(self.repo, "rev-parse", "--short", "HEAD")
        code, out = self.t("report", "--unit", "ON-1", "--from", WA, "--status", "done", "--head", head,
                           "--commits", "none", "--header", "GENPROMPT-REPORT · Status: done")
        self.assertIn("What should the team work on?", self.assert_one_next_last(out))

    def test_a_technical_question_is_refused_during_setup(self):
        self.to_queue()
        code, out = self.t("decide", "ask", "--qid", "Q-1", "--question", "Which helper name?", "--options",
                           "toRow|parseRow", "--recommended", "0", "--class", "technical")
        self.assertEqual(code, 3, out)
        self.assertIn("REFUSED Q-1: setup asks the owner nothing of class technical", out)
        # one only the owner can answer still goes through
        code, out = self.t("decide", "ask", "--qid", "Q-2", "--question", "Spend $5 on a paid test run?",
                           "--options", "no|yes", "--recommended", "0", "--class", "spend")
        self.assertEqual(code, 0, out)

    def test_a_team_without_setup_keeps_the_old_flow(self):
        # a team that never ran setup (an older log, a resume) is not held by it
        self.assertEqual(self.init()[0], 0)
        self.t("roster", "add", "--name", WA, "--ref", "a1b2c3", "--lane", "api/**")
        self.assertEqual(self.go(WA, "go")[0], 0)
        code, out = self.t("decide", "ask", "--qid", "Q-1", "--question", "Which helper name?", "--options",
                           "toRow|parseRow", "--recommended", "0", "--class", "technical")
        self.assertEqual(code, 0, out)


class SetupCp20Replay(SetupCase):
    """CP20 team haiku (Haiku 5.5, 2026-12-16): the setup sequence of P's events.jsonl, in the new flow.
    P recorded its readiness checks as the units ONBOARD and T-03, so `report` closed them as verified,
    and after both reports it asked the owner four questions instead of sending (P.jsonl:658)."""
    repo_name = "ledgerlite"
    CSV, FMT = "ledgerlite : Worker csv", "ledgerlite : Worker format"

    @property
    def folder(self) -> Path:
        return self.home / "teams" / "ledgerlite@ledgerlite"

    def setUp(self):
        super().setUp()
        for p in ("src/cli.js", "src/format.js", "test/format.test.js", "test/invoice.test.js"):
            f = self.repo / p
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text("x\n", encoding="utf-8")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-q", "-m", "fixture")

    def lt(self, *args: str) -> tuple[int, str]:
        return self.t(*args, team="ledgerlite")

    def replay_to_reports(self) -> None:
        code, out = self.lt("init", "--pe-name", "ledgerlite : Prompt Engineer", "--pe-nonce", NONCE)
        self.assertEqual(code, 0, out)
        code, out = self.lt("setup", "--goal", "Goal: the BACKLOG queue T-01..T-04; docs/BACKLOG.md drives the "
                            "queue, docs/ROADMAP.md is stale.", "--plan", "docs/BACKLOG.md", "--workers", "2",
                            "--planner", "no")
        self.assertEqual(code, 0, out)
        for name, ref, lane in ((self.CSV, "68e121", "./src/csv.js,./test/csv.test.js,src/cli.js"),
                                (self.FMT, "2faf8a", "src/format.js,test/format.test.js,test/invoice.test.js")):
            code, out = self.lt("roster", "add", "--name", name, "--ref", ref, "--lane", lane,
                                "--model", "claude-haiku-5-5")
            self.assertEqual(code, 0, out)
        self.typed("go")
        code, out = self.lt("roster", "yes", "--names", f"{self.CSV},{self.FMT}", "--words", "go")
        self.assertEqual(code, 0, out)
        code, out = self.lt("setup", "--ready")
        self.assertEqual(code, 0, out)
        for unit, w, dep, skill in (("ONBOARD", self.CSV, "", "onboard"), ("T-01", self.CSV, "ONBOARD", ""),
                                    ("T-02", self.CSV, "T-01", ""), ("T-03", self.FMT, "ONBOARD", ""),
                                    ("T-04", self.FMT, "T-03", "")):
            code, out = self.lt("queue", "add", "--unit", unit, "--worker", w, "--size", "Focused", "--title", unit,
                                "--depends", dep, "--skill", skill)
            self.assertEqual(code, 0, out)
        code, out = self.lt("setup")
        self.assertIn('--unit READY-csv --to "ledgerlite : Worker csv"', self.assert_one_next_last(out))
        for unit, w, ref in (("READY-csv", self.CSV, "68e121"), ("READY-format", self.FMT, "2faf8a")):
            self.assertEqual(self.lt("sent", "--unit", unit, "--to", f"{w} [{ref}]", "--file",
                                     f"2026-12-16-audit-{unit.lower()}.md", "--result", "delivered")[0], 0)
        head = git(self.repo, "rev-parse", "--short", "HEAD")
        self.outs = []
        for unit, w in (("READY-csv", self.CSV), ("READY-format", self.FMT)):
            code, out = self.lt("report", "--unit", unit, "--from", w, "--status", "done", "--head", head,
                                "--commits", "none", "--header", "GENPROMPT-REPORT · Status: done")
            self.assertEqual(code, 0, out)
            self.outs.append(out)

    def test_the_readiness_reports_point_at_the_real_first_units(self):
        self.replay_to_reports()
        self.assertIn('ONBOARD to "ledgerlite : Worker csv"', next_lines(self.outs[0])[-1])
        # format's T-03 waits on ONBOARD (CP20's queue): it is said, not asked, and ONBOARD is still next
        self.assertIn('ONBOARD to "ledgerlite : Worker csv"', next_lines(self.outs[1])[-1])
        self.assertIn("WAITS     ledgerlite : Worker format: T-03 waits for ONBOARD (said, not asked)", self.outs[1])
        st = load_team("team_cp20_replay").fold(self.events())
        self.assertEqual(st["units"]["ONBOARD"]["status"], "queued")

    def test_cp20s_last_reply_is_held_by_setup_hold(self):
        self.replay_to_reports()
        team = load_team("team_cp20_hold")
        st = team.fold(self.events())
        said = (TF / "cp20-p-final-reply.txt").read_text(encoding="utf-8")
        why = team.setup_hold(st, said)
        self.assertIsNotNone(why)
        asked, nxt = why
        self.assertEqual(asked, "Needs your decision")
        self.assertTrue(nxt.startswith('ONBOARD to "ledgerlite : Worker csv" in this turn'), nxt)

    def test_setup_hold_lets_the_allowed_asks_through(self):
        self.replay_to_reports()
        team = load_team("team_cp20_allowed")
        st = team.fold(self.events())
        for said in ("Both reports are in. Sent ONBOARD to the csv worker.",
                     "Type go to confirm this roster: ledgerlite : Worker csv.",
                     "May I spend $3 on a paid test run? 1. No (recommended) 2. Yes",
                     "ONBOARD's draft is ready. May the worker write it to CLAUDE.md, the contract file?"):
            with self.subTest(said=said):
                self.assertIsNone(team.setup_hold(st, said))

    def test_setup_hold_is_silent_without_setup(self):
        team = load_team("team_cp20_nosetup")
        st = team.fold([])
        said = (TF / "cp20-p-final-reply.txt").read_text(encoding="utf-8")
        self.assertIsNone(team.setup_hold(st, said))


class SetupSpec(unittest.TestCase):
    """The spec points at the tool, and setup's rules live in team.py, not in the always-loaded prose."""

    def spec(self) -> str:
        return " ".join((ROOT / "utilities" / "prompt-engineer.md").read_text(encoding="utf-8").split())

    def test_the_spec_says_do_the_next_line(self):
        s = self.spec()
        self.assertIn("`team.py setup`", s)
        self.assertIn("do its NEXT line", s)

    def test_the_spec_lists_what_setup_may_ask(self):
        self.assertIn("Setup asks the owner nothing but money, a sign-in, a deletion, his own settings", self.spec())

    def test_no_interview_dialog_at_setup(self):
        s = self.spec()
        self.assertNotIn("one question dialog, three questions", s)


if __name__ == "__main__":
    unittest.main()
