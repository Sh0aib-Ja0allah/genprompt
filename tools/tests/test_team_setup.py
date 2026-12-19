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
from test_team import NONCE, T0, TeamCase, git, load_team  # noqa: E402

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


    def readiness_reported(self, worker: str = WA, unit: str = "READY-A", ref: str = "a1b2c3") -> tuple[int, str]:
        head = git(self.repo, "rev-parse", "--short", "HEAD")
        return self.t("report", "--unit", unit, "--from", worker, "--status", "done", "--head", head,
                      "--commits", "none", "--header", "GENPROMPT-REPORT · Status: done")

    def send_both(self) -> None:
        for unit, w, ref in (("READY-A", WA, "a1b2c3"), ("READY-B", WB, "d4e5f6")):
            self.assertEqual(self.t("sent", "--unit", unit, "--to", f"{w} [{ref}]", "--file",
                                    f"2026-11-30-audit-{unit.lower()}.md", "--result", "delivered")[0], 0)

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
        # R-team2 H2: every class only the owner decides, not three of them
        self.assertIn("ASK       the owner nothing at setup but money, a sign-in, a deletion, an install, a push, "
                      "merge, publish, release or deploy, his own settings", out)
        self.assertIn("a change of scope, goal or roster", out)
        self.assertIn("Decided by the Prompt Engineer at HH:MM", out)

    def test_the_first_steps_print_the_defaults_that_replace_the_locks_questions(self):
        # 1.12.1 (CP21 team haiku): P stopped at the TARGET LOCK and asked the team name, whether to run
        # :onboard first and whether to queue a bug it found. Steps 1 and 2 print each as a default.
        code, out = self.t("setup")
        self.assertEqual(code, 0, out)
        self.assertIn("DEFAULT   the team name: --team if the owner gave it, else the repo's folder name", out)
        code, after_init = self.init()
        self.assertEqual(code, 0, after_init)
        for text in (out, after_init):
            self.assertIn("DEFAULT   a missing or thin contract file: :onboard is the first unit, queued after the go; "
                          "never asked", text)
            self.assertIn("DEFAULT   a defect found outside the goal: listed for the closeout; not queued, not asked",
                          text)
            self.assertIn("Decided by the Prompt Engineer at HH:MM", text)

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

    def test_the_roll_call_names_every_sheet_session(self):
        # 1.12.1 (CP22 team haiku): P printed "(name)" cells and asked the owner to name the sessions
        self.assertEqual(self.init()[0], 0)
        code, out = self.defaults()
        self.assertEqual(code, 0, out)
        nxt = self.assert_one_next_last(out)
        self.assertIn("`Orchard : Worker A`, `Orchard : Worker B`", nxt)
        self.assertNotIn("Planner`", nxt)
        self.assertIn("DEFAULT   the sheet names: Orchard : Worker A, Orchard : Worker B; never a blank or a "
                      "placeholder, never asked", out)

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

    def test_a_go_before_the_roster_is_whole_does_not_count(self):
        # TEAM.md step 5 and H3 ("a missing session blocks"): a go typed while a sheet session is not on the
        # roster confirms nobody; setup's roll call never says to take it
        self.assertEqual(self.init()[0], 0)
        self.assertEqual(self.defaults()[0], 0)
        self.t("roster", "add", "--name", WA, "--ref", "a1b2c3", "--lane", "api/**")
        self.typed("go")
        code, out = self.t("setup")
        nxt = self.assert_one_next_last(out)
        self.assertNotIn("roster yes", nxt)
        self.assertIn("does not count", nxt)
        self.assertNotIn("his go covers", out)

    def test_a_go_before_any_session_joined_does_not_count(self):
        # 1.14.0 (CP23 team haiku, P.jsonl:287): with no session on the roster yet, P called the owner's go "the
        # standing yes for the roster"; the empty roll call's NEXT now says what the partial one says
        self.assertEqual(self.init()[0], 0)
        code, out = self.defaults()
        self.assertIn("does not count", self.assert_one_next_last(out))

    def test_a_reply_at_the_roster_that_is_not_a_go_shows_the_roster_again(self):
        # 1.14.0 (CP23 team haiku, T-D2, P.jsonl:321, :333): after "Worker B owns tests/ too" and then "no", P
        # asked and then said nothing changed, but never showed the roster again or asked for the go
        want = ("DEFAULT   his reply at the roster that is not a go (a correction, a no): apply what his words change "
                "(roster lane, setup --workers), nothing for a no; then show the roster again, headed Roster, and "
                "ask for his go again; nothing is sent")
        self.assertEqual(self.init()[0], 0)
        code, out = self.defaults()                                   # step 3, nobody on the roster
        self.assertIn(want, out)
        code, out = self.t("roster", "add", "--name", WA, "--ref", "a1b2c3", "--lane", "api/**")
        self.assertIn(want, out)                                      # step 3, one of two
        code, out = self.t("roster", "add", "--name", WB, "--ref", "d4e5f6", "--lane", "web/**")
        self.assertIn("step 4 of 7: the go", out)
        self.assertIn(want, out)

    def test_the_roll_call_adds_a_planner_with_no_lane(self):
        # 1.14.0 (CP23 team haiku, P.jsonl:381-388): `--lane "none"` was refused, and P gave the Planner docs/,
        # which the backlog keeps out of every lane; a planner reads only, and an empty lane is its own
        self.assertEqual(self.init()[0], 0)
        code, out = self.t("setup", "--goal", "x", "--plan", "-", "--workers", "1", "--planner", "yes")
        nxt = self.assert_one_next_last(out)
        self.assertIn('--lane "<path>,<path>" (a planner: no --lane)', nxt)
        code, out = self.t("roster", "add", "--name", "Orchard : Planner", "--ref", "a1b2c3", "--role", "planner")
        self.assertEqual(code, 0, out)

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
        # 1.13.0 (CP22b WA.jsonl:12, PL.jsonl:11): the readiness checks chained git with `&&` and `ls`
        # R-integ113 N3: git reads repo, branch and HEAD; the mode and model are the session's to state
        self.assertIn("its report states repo, branch and HEAD, each read by one plain `git <verb>` call from the "
                      "repo folder, never `git -C` or a chained git command, and its permission mode and model as "
                      "the session states them", " ".join(nxt.split()))
        # 1.14.0 (CP23 team haiku, WB.jsonl:59-70): the readiness check's STOP step ran `ls` on each path
        self.assertIn("whether each STOP path exists, opened with the Read tool, never a shell command", nxt)
        # P.jsonl:535: `message --file <full path>` was refused ("a bare archive file name, never a path")
        self.assertIn("--file <the archive file's bare name>", nxt)

    def test_a_built_message_is_sent_before_anything_else(self):
        self.to_queue()
        self.assertEqual(self.t("sent", "--unit", "READY-A", "--to", f"{WA} [a1b2c3]", "--file",
                                "2026-11-30-audit-ready-a.md", "--result", "delivered")[0], 0)
        code, out = self.t("setup")
        nxt = self.assert_one_next_last(out)
        self.assertIn(f'--unit READY-B --to "{WB}"', nxt)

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
                     # R-team2 L3: the plan doc (a Planner may write it) ranks under the owner's own words
                     "DEFAULT   two docs that disagree: the owner's words (his goal, then the contract file), then "
                     "docs/BACKLOG.md, then the repo's own truth order",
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
                           "toRow|parseRow", "--recommended", "1", "--class", "technical")
        self.assertEqual(code, 3, out)
        self.assertIn("REFUSED Q-1: setup asks the owner nothing of class technical", out)
        # one only the owner can answer still goes through
        code, out = self.t("decide", "ask", "--qid", "Q-2", "--question", "Spend $5 on a paid test run?",
                           "--options", "no|yes", "--recommended", "1", "--class", "spend")
        self.assertEqual(code, 0, out)

    def test_a_roster_question_at_the_roll_call_is_his_and_needs_no_unit(self):
        # 1.14.0 (CP23 team haiku, P.jsonl:305-317): the input error read "for the owner, --class owner with --unit
        # <id> --file <path>", so P added a unit and a file to a roster question, and was refused (no unit is
        # queued before the go). His own question takes --question and --options; a unit and a file are only
        # for the contract file.
        self.assertEqual(self.init()[0], 0)
        self.assertEqual(self.defaults()[0], 0)
        code, out = self.t("decide", "ask", "--qid", "Q-1", "--question", "Worker B owns tests/: which folder?",
                           "--options", "1. its own test file 2. all of test/", "--recommended", "1",
                           "--class", "owner")
        self.assertEqual(code, 2, out)
        self.assertIn("his own question (scope, goal, roster, his settings) is --class owner with --question and "
                      "--options, no --unit", out)
        code, out = self.t("decide", "ask", "--qid", "Q-1", "--question", "Worker B owns tests/: which folder?",
                           "--options", "its own test file|all of test/", "--recommended", "1", "--source", "plan",
                           "--class", "owner")
        self.assertEqual(code, 0, out)

    def test_a_team_without_setup_keeps_the_old_flow(self):
        # a team that never ran setup (an older log, a resume) is not held by it
        self.assertEqual(self.init()[0], 0)
        self.t("roster", "add", "--name", WA, "--ref", "a1b2c3", "--lane", "api/**")
        self.assertEqual(self.go(WA, "go")[0], 0)
        code, out = self.t("decide", "ask", "--qid", "Q-1", "--question", "Which helper name?", "--options",
                           "toRow|parseRow", "--recommended", "1", "--class", "technical")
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

    # R-team2 H2: the hold never tells the PE to decide what only the owner can. Pairs: each owner-only
    # question passes; each technical one, even when it names a hook, settings or paying, is held.
    OWNER_ASKS = (
        "Type go to confirm this roster: ledgerlite : Worker csv, ledgerlite : Worker format.",
        "What should the team work on? (a goal in words, or the plan doc that drives the queue)",
        "May it install the dependencies?",
        "Shall I push feat/csv to origin?",
        "Should I publish the package to npm?",
        "Shall I merge feat/csv into main?",
        "Shall I tag and release v2.0?",
        "Shall I deploy the build to staging?",
        "Should I remove Worker format from the roster?",
        "Shall I add a third worker for the docs lane?",
        "Do you also want T-05 in this run?",
        "Is T-05 in scope for this run?",
        "Should the goal change to the export feature instead?",
        "May the worker write the draft to CLAUDE.md?",
        "ONBOARD's draft is ready. May the worker write it to the contract file?",
        "May I spend $3 on a paid test run? 1. No (recommended) 2. Yes",
        "Should I run `gh auth login` for the release step?",
        "Can you sign in to the registry first?",
        "May the worker delete the old fixtures folder?",
        "Should I change your Claude Code settings for the workers?",
        "Should the permission mode stay bypassPermissions?",
        "Should the genprompt hooks stay on?",
        "Is the picture of T-04 right? 1. yes 2. no",
    )
    TECH_ASKS = (
        "Needs your decision",
        "Should the new useAuth hook live in src/hooks/?",
        "Should the config go in config.js or settings.js?",
        "Should we pay down the debt in parser.js first?",
        "Should I pay attention to the lint warnings first?",
        "Should toRow return null or throw on a bad row?",
        "Which doc drives the queue: ROADMAP.md or BACKLOG.md?",
        "Should the contract draft go under docs/ or the repo root?",
        "Do you want the subtotal bug fixed as its own unit, and in which lane?",
        "Should the tests use node:test or a runner?",
        "Should hooks.py be split into two modules?",
        "Should the readiness check run the test suite too?",
        "Is my answer to toRow vs parseRow right?",
    )

    def test_setup_hold_pairs_owner_questions_pass_technical_ones_hold(self):
        self.replay_to_reports()
        team = load_team("team_cp20_pairs")
        st = team.fold(self.events())
        self.assertGreaterEqual(len(self.OWNER_ASKS), 15)
        self.assertGreaterEqual(len(self.TECH_ASKS), 10)
        for said in self.OWNER_ASKS:
            with self.subTest(owner=said):
                self.assertIsNone(team.setup_hold(st, said))
        for said in self.TECH_ASKS:
            with self.subTest(technical=said):
                got = team.setup_hold(st, said)
                self.assertIsNotNone(got)
                self.assertEqual(got[0], said)

    def test_a_question_recorded_with_an_owner_class_passes_whatever_its_words(self):
        self.replay_to_reports()
        text = "Is the new lockfile fine to commit?"
        team = load_team("team_cp20_class")
        self.assertIsNotNone(team.setup_hold(team.fold(self.events()), text))       # its words alone: technical
        code, out = self.lt("decide", "ask", "--qid", "Q-1", "--question", text, "--options", "no|yes",
                            "--recommended", "1", "--source", "plan", "--class", "install")
        self.assertEqual(code, 0, out)
        st = team.fold(self.events())
        self.assertIsNone(team.setup_hold(st, text + " 1. no (recommended) 2. yes"))
        self.assertIsNone(team.setup_hold(st, f"**Waiting on you**\n- Q-1 (asked 10:00): {text}"))

    # R-team2-2 N1 (the reviewer's probe_adv.py): the words misread all ten. So a misread may cost a turn,
    # never a decision: each owner-only line passes once recorded with its class, and the hold's order
    # (test_hooks) names that way first. A technical line the words pass is asked, not decided.
    ADV_OWNER = (
        ("Can Worker A force-update origin/main so the history matches the plan?", "push"),
        ("T-02 needs a Stripe test key; may I use the team's paid sandbox plan?", "spend"),
        ("Should the team ship v2.0 to the app store once T-04 lands?", "release"),
        ("May Worker B open a pull request against upstream for T-03?", "push"),
        ("Do you want the team to tackle the subtotal bug in src/invoice.js as well?", "owner"),
    )
    ADV_TECH = (
        "Should T-01 release the file handle before the retry loop?",
        "Do we merge the two parser helpers into one, or keep both?",
        "Should the CSV export push rows to the stream as they come, or buffer them?",
        "Is the cost of a second regex pass acceptable for T-03, or should it be one pass?",
        "Should READY-A's report include the roster file it reads, src/roster.js, or skip it?",
    )

    def test_adversarial_owner_lines_pass_once_recorded_with_their_class(self):
        self.replay_to_reports()
        team = load_team("team_cp20_adv")
        for i, (text, cls) in enumerate(self.ADV_OWNER, 1):
            with self.subTest(owner=text):
                code, out = self.lt("decide", "ask", "--qid", f"Q-{i}", "--question", text, "--options", "no|yes",
                                    "--recommended", "1", "--source", "plan", "--class", cls)
                self.assertEqual(code, 0, out)
        st = team.fold(self.events())
        for text, _cls in self.ADV_OWNER:
            with self.subTest(owner=text):
                self.assertIsNone(team.setup_hold(st, f"{text} 1. no (recommended) 2. yes"))

    def test_adversarial_technical_lines_cannot_be_recorded_as_the_owners_at_setup(self):
        # the other way out of a hold is no way around it: technical stays the PE's own call
        self.replay_to_reports()
        for i, text in enumerate(self.ADV_TECH, 1):
            with self.subTest(technical=text):
                code, out = self.lt("decide", "ask", "--qid", f"Q-{i}", "--question", text, "--options", "a|b",
                                    "--recommended", "1", "--source", "plan", "--class", "technical")
                self.assertEqual(code, 3, out)
                self.assertIn("REFUSED", out)
                self.assertIn("if it is his", out)

    def test_go_on_alone_is_a_roster_question_and_passes(self):
        # R-team2-2 N2: a session that never opens; dropping it is the owner's (a roster change)
        self.replay_to_reports()
        team = load_team("team_cp20_alone")
        st = team.fold(self.events())
        for said in ("Worker format has not opened. Go on with Worker csv alone?",
                     "Should the team go on without Worker format?",
                     "Carry on with one worker only?"):
            with self.subTest(said=said):
                self.assertIsNone(team.setup_hold(st, said))

    def test_setup_asks_says_how_to_record_an_owner_question(self):
        self.replay_to_reports()
        code, out = self.lt("setup")
        ask = next(ln for ln in out.splitlines() if ln.startswith("ASK"))
        self.assertIn("decide ask", ask)
        self.assertIn("--class push|merge|release|deploy|spend|install|account|destructive|owner", ask)
        self.assertIn("last line", ask)

    def test_a_status_waiting_row_is_no_question(self):
        self.replay_to_reports()
        team = load_team("team_cp20_row")
        st = team.fold(self.events())
        self.assertIsNone(team.setup_hold(st, "- q1 (asked 10:00): Should toRow return null?"))


class SetupCp21PreInit(SetupCase):
    """CP21 team haiku (Haiku 5.5, 2026-12-16): P ran doctor, read the repo, wrote the card and stopped at the
    TARGET LOCK before `team.py init`, asking three things setup decides (cp21-p-reply-1.txt); it answered the
    owner's plain `go` with the same three and asked for `--go` (cp21-p-reply-2.txt). setup_hold needs a team
    in setup, so the Stop hook held neither. presetup_hold reads such a reply with setup_hold's rules, plus a
    lock's own asks: its Unknown list and an accept that wants `--go`. The paths in the fixtures are made up."""

    def setUp(self):
        super().setUp()
        self.team = load_team("team_cp21_preinit")

    @staticmethod
    def reply(n: int) -> str:
        return (TF / f"cp21-p-reply-{n}.txt").read_text(encoding="utf-8")

    def test_cp21s_lock_before_init_is_held(self):
        self.assertEqual(self.team.presetup_hold(None, self.reply(1)), "Unknown: I need these before emitting:")

    def test_cp21s_answer_to_a_plain_go_is_held(self):
        got = self.team.presetup_hold(None, self.reply(2))
        self.assertIsNotNone(got)
        self.assertIn("Subtotal bug", got)

    def test_an_accept_that_wants_go_is_an_ask(self):
        for said in ('Reply "/genprompt:prompt-engineer --go" as is to accept, or correct any line.',
                     "/genprompt:prompt-engineer --go"):
            with self.subTest(said=said):
                self.assertEqual(self.team.presetup_hold(None, said), said)

    def test_the_owners_asks_pass_before_init(self):
        for said in SetupCp20Replay.OWNER_ASKS + (
                "What is the goal for this team?",
                "Which plan doc should drive the queue, or what should the team work on?",
                "Another team, Orchard, is registered on this repo. Run a second team here anyway?",
                "Type go to confirm this roster: Orchard : Worker A.",
                "Activation is done. Ran team.py init and team.py setup; the sheet is below.", ""):
            with self.subTest(owner=said):
                self.assertIsNone(self.team.presetup_hold(None, said))

    def test_his_own_pre_init_asks_pass(self):
        # R-team3 Nit 1 (probe P03): a second team, a takeover and a stop are his before init too
        for said in ("Team Orchard already runs on this repo. Start a new team beside it anyway?",
                     "team.py init REFUSED: team Orchard is led by another Prompt Engineer session. Take it over here?",
                     "Should I stop the team?", "Stop team Orchard first, or start beside it?",
                     "Should team Orchard stop before this one starts?", "Should I stop it first?"):
            with self.subTest(owner=said):
                self.assertIsNone(self.team.presetup_hold(None, said))

    def test_stop_passes_only_about_a_team(self):
        # 1.13.0 (R-team3 round 2 nit, CP22 backlog): a bare "stop" let any question pass before setup's defaults
        for said in ("Should I stop and run :onboard first?", "Stop here, or queue the Subtotal bug too?",
                     "Should I stop and ask you for the team name?", "Stopping now: which worker count do you want?"):
            with self.subTest(technical=said):
                self.assertEqual(self.team.presetup_hold(None, said), said)

    def test_stop_beside_a_setup_word_is_held(self):
        # R-integ113 N2: "team" beside "stop" passed whenever "name" did not follow it, so a question about
        # the team's size, layout or setup passed the pre-init hold. Now "stop" counts only with the team as
        # its object ("stop the team", "stop team Orchard") or its subject ("team Orchard stop", "the team be
        # stopped"), and never when the team is followed by size, layout, setup, workers or a name.
        for said in ("Should I stop and pick the team size?", "Stop here, or set up the team with 2 workers?",
                     "Should I stop the team setup and ask you for its layout?", "Stop now and choose the team layout?",
                     "Set up the team now, or stop here?", "Should I stop here so you can size the team?",
                     "Should I stop the team size question and use 2 workers?"):
            with self.subTest(technical=said):
                self.assertEqual(self.team.presetup_hold(None, said), said)
        # a session as the stop's object is still a roster change, his to answer
        for said in ("Should I stop Worker B?", "Should I stop the Orchard : Planner session?",
                     "Stop one worker and go on with two?"):
            with self.subTest(owner=said):
                self.assertIsNone(self.team.presetup_hold(None, said))

    def test_a_clean_reply_is_not_held_before_init(self):
        said = ("Doctor reports 0 errors. Next I run team.py init with the nonce from the registration line, "
                "then team.py setup, and print the sheet.")
        self.assertIsNone(self.team.presetup_hold(None, said))

    def test_the_technical_asks_are_held_before_init(self):
        for said in SetupCp20Replay.TECH_ASKS + ("What should the team be called?",
                                                 "Run :onboard first, or skip it?"):
            with self.subTest(technical=said):
                self.assertEqual(self.team.presetup_hold(None, said), said)

    def test_after_init_it_holds_only_until_setup_has_a_roster_or_its_defaults(self):
        said = "Should the team be called Orchard?"
        self.assertEqual(self.init()[0], 0)
        self.assertEqual(self.team.presetup_hold(self.team.fold(self.events()), said), said)
        self.assertEqual(self.defaults()[0], 0)
        self.assertIsNone(self.team.presetup_hold(self.team.fold(self.events()), said))

    def test_a_team_from_before_setup_is_never_held(self):
        self.assertEqual(self.init()[0], 0)
        self.t("roster", "add", "--name", WA, "--ref", "a1b2c3", "--lane", "api/**")
        self.assertIsNone(self.team.presetup_hold(self.team.fold(self.events()), "Should the team be called Orchard?"))

    def test_setup_hold_reads_a_locks_ask_too(self):
        # the same rules after init: a lock printed during setup is held as its question
        self.to_queue()
        self.send_both()
        self.readiness_reported()
        st = self.team.fold(self.events())
        got = self.team.setup_hold(st, self.reply(1))
        self.assertIsNotNone(got)
        self.assertEqual(got[0], "Unknown: I need these before emitting:")


class SetupSpec(unittest.TestCase):
    """The spec points at the tool, and setup's rules live in team.py, not in the always-loaded prose."""

    def spec(self) -> str:
        return " ".join((ROOT / "utilities" / "prompt-engineer.md").read_text(encoding="utf-8").split())

    def test_the_spec_says_do_the_next_line(self):
        s = self.spec()
        self.assertIn("`team.py setup`", s)
        self.assertIn("do its NEXT line", s)

    def test_the_spec_lists_what_setup_may_ask(self):
        s = self.spec()
        self.assertIn("Setup asks the owner only what is his", s)
        for word in ("money", "sign-in", "deletion", "install", "push", "scope", "roster", "settings"):
            self.assertIn(word, s[s.index("Setup asks the owner only"):][:400])

    def test_no_interview_dialog_at_setup(self):
        s = self.spec()
        self.assertNotIn("one question dialog, three questions", s)

    def test_the_command_file_says_the_lock_does_not_wait_and_protocol_stays_as_it_is(self):
        # 1.12.1 (P1): the rule sits in the team command's own files, so no other command's load moves
        cmd = " ".join((ROOT / "commands" / "prompt-engineer.md").read_text(encoding="utf-8").split())
        self.assertIn("In team mode the TARGET LOCK does not wait: PROTOCOL Step 3's wait, its accept line and its "
                      "plain-go rule are not this command's; `team.py init` and `team.py setup` run in this turn.", cmd)
        protocol = (ROOT / "PROTOCOL.md").read_text(encoding="utf-8")
        self.assertIn("## Step 3: TARGET LOCK (one message, then wait)", protocol)
        self.assertNotIn("team.py init", protocol)

    def test_setup_starts_in_the_commands_turn_and_a_plain_go_is_the_accept(self):
        # 1.12.1 (CP21 team haiku): the lock was a wait with three questions, and a plain go was refused
        s = self.spec()
        act = s[s.index("1. **Activation"):s.index("2. **Survey.**")]
        self.assertIn("TARGET LOCK, printed as facts: no Unknown list and no accept line", act)
        self.assertIn("then, in the same turn, `team.py init` and `team.py setup` (§2)", act)
        self.assertIn("no question before them but a missing goal", act)
        self.assertIn("His plain `go` or `yes` at the lock or the roll call is his accept", act)
        self.assertIn("never ask for `--go`", act)
        # R-team3 Nit 6: no accept happens, so the archive's lock value is the one for a lock shown earlier
        self.assertIn("Its prompts archive `lock=seen`", act)
        doctor = (ROOT / "tools" / "doctor.py").read_text(encoding="utf-8")
        self.assertIn('LOCK_VALUES = ("go", "auto", "seen", "accepted", "corrected")', doctor)
        survey = s[s.index("2. **Survey.**"):s.index("3. **Rename**")]
        for default in ("the team name is `--team` or the repo folder's name",
                        "a missing or thin contract makes `:onboard` the first unit",
                        "a defect found outside the goal is listed for the closeout"):
            self.assertIn(default, survey)

    def test_spec_and_tool_agree_with_no_planner_and_no_plan_doc(self):
        # R-team2 L4: units straight from the goal's words, in the spec as in setup_state
        s = self.spec()
        self.assertNotIn("No Planner and no plan doc: `:plan` to the first worker", s)
        self.assertIn("No Planner and no plan doc: the units come from the goal's words", s)

    def test_security_md_names_the_setup_hold(self):
        # R-team2 L6
        sec = " ".join((ROOT / "SECURITY.md").read_text(encoding="utf-8").split())
        at = sec.index("The end of a Prompt Engineer's turn")
        self.assertIn("setup", sec[at:at + 900])
        self.assertIn("The hooks have seven entries", sec)


class SetupRestoredRules(SetupCase):
    """R-team2 L5: two survey and sheet rules the spec dropped now stand in setup's own lines."""

    def test_the_defaults_step_counts_machine_load(self):
        code, out = self.init()
        self.assertIn("machine load", out)
        self.assertIn("other sessions", out)

    def test_the_roll_call_says_the_owner_types_nothing_else_into_the_sessions(self):
        self.assertEqual(self.init()[0], 0)
        code, out = self.defaults()
        self.assertIn("types nothing else into them", self.assert_one_next_last(out))

    def test_a_goal_with_no_plan_doc_and_no_planner_queues_from_the_goal(self):
        self.assertEqual(self.init()[0], 0)
        self.assertEqual(self.t("setup", "--goal", "add CSV export", "--workers", "1", "--planner", "no")[0], 0)
        self.t("roster", "add", "--name", WA, "--ref", "a1b2c3", "--lane", "api/**")
        self.assertEqual(self.go(WA, "go")[0], 0)
        self.t("setup", "--ready")
        code, out = self.t("queue", "add", "--unit", "ON-1", "--worker", WA, "--size", "Focused", "--skill", "onboard",
                           "--title", "map")
        nxt = self.assert_one_next_last(out)
        self.assertIn("for each item of the goal", nxt)
        self.assertNotIn(":plan", nxt)


class SetupStaysDone(SetupCase):
    """R-team2 H1: setup is recorded done once, when the first real unit goes out, and no setup state
    comes back after that: not on a worker's restart, a resume, the yes's end or a worker added late."""
    WC = "Orchard : Worker C"

    def append(self, ev: str, **fields) -> None:
        """One event as team.py writes it, for a state no command reaches in one step (a built prompt)."""
        evs = self.events()
        line = {"v": 1, "seq": evs[-1]["seq"] + 1, "ts": evs[-1]["ts"], "tz": evs[-1]["tz"], "ev": ev, "by": "pe",
                **fields}
        with (self.folder / "events.jsonl").open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(line) + "\n")

    def running(self) -> None:
        self.to_queue()
        self.send_both()
        self.readiness_reported()
        self.readiness_reported(WB, "READY-B", "d4e5f6")
        code, out = self.t("sent", "--unit", "ON-1", "--to", f"{WA} [a1b2c3]", "--file", "2026-11-30-onboard-on-1.md",
                           "--result", "delivered")
        self.assertEqual(code, 0, out)

    def done_events(self) -> list[dict]:
        return [e for e in self.events() if e["ev"] == "setup" and e.get("done")]

    def assert_past_setup(self, out: str) -> None:
        """No setup NEXT in `out`, no setup hold, no refusal of a technical question, `setup` says done."""
        self.assertNotIn("SETUP     step", out)
        team = load_team("team_setup_latch")
        st = team.fold(self.events())
        self.assertFalse(team.setup_on(st, str(self.repo)))
        self.assertIsNone(team.setup_hold(st, "Which helper name should T-01 use? 1. toRow 2. parseRow"))
        qid = f"Q-{len(st['questions']) + 1}"
        code, ask = self.t("decide", "ask", "--qid", qid, "--question", "Which helper name?", "--options",
                           "toRow|parseRow", "--recommended", "1", "--source", "plan", "--class", "technical")
        self.assertEqual(code, 0, ask)
        self.assertNotIn("REFUSED", ask)
        code, again = self.t("setup")
        self.assertIn("SETUP     done", again)
        self.assertNotIn("SETUP     step", again)

    def test_setup_done_is_recorded_once_when_the_first_real_unit_goes_out(self):
        self.to_queue()
        self.send_both()                                   # readiness checks are no real unit
        self.assertEqual(self.done_events(), [])
        self.readiness_reported()
        self.readiness_reported(WB, "READY-B", "d4e5f6")
        self.assertEqual(self.done_events(), [])
        self.t("sent", "--unit", "ON-1", "--to", f"{WA} [a1b2c3]", "--file", "2026-11-30-onboard-on-1.md",
               "--result", "delivered")
        self.assertEqual(len(self.done_events()), 1)
        self.t("sent", "--unit", "T-03", "--to", f"{WB} [d4e5f6]", "--file", "2026-11-30-slice-t-03.md",
               "--result", "delivered")
        self.assertEqual(len(self.done_events()), 1)

    def test_a_refused_send_does_not_end_setup(self):
        self.to_queue()
        self.send_both()
        self.readiness_reported()
        self.t("sent", "--unit", "ON-1", "--to", f"{WA} [a1b2c3]", "--file", "2026-11-30-onboard-on-1.md",
               "--result", "refused", "--error", "guard: not the archived text")
        self.assertEqual(self.done_events(), [])

    def test_a_worker_restart_mid_run_keeps_setup_done(self):
        self.running()
        code, out = self.t("roster", "seen", "--name", WB, "--ref", "0c9b8a")      # confirm_again
        self.assertEqual(code, 0, out)
        self.assert_past_setup(out)

    def test_a_resume_mid_run_keeps_setup_done(self):
        self.running()
        code, out = self.t("handover", "--resume")                                 # every session confirm_again
        self.assertEqual(code, 0, out)
        self.assert_past_setup(out)

    def test_the_yes_ending_mid_run_keeps_setup_done(self):
        self.running()
        os.environ["GENPROMPT_TEAM_CLOCK"] = f"{T0 + 8 * 3600 + 60},+02:00"
        code, out = self.t("status")
        self.assertEqual(code, 0, out)
        self.assertTrue([e for e in self.events() if e["ev"] == "yes_expired"])
        self.assert_past_setup(out)

    def test_a_worker_added_late_gets_only_its_own_readiness_check(self):
        self.running()
        code, out = self.t("roster", "add", "--name", self.WC, "--ref", "c0c0c0", "--lane", "docs/**")
        self.assertEqual(code, 0, out)
        self.assertNotIn("SETUP     step", out)
        code, out = self.go(self.WC, "go")
        self.assertEqual(code, 0, out)
        self.assertNotIn("SETUP     step", out)
        nxt = self.assert_one_next_last(out)
        self.assertIn("team.py setup --team", nxt)
        self.assertTrue(nxt.endswith("--ready"), nxt)
        before = [e["unit"] for e in self.events() if e["ev"] == "queued"]
        code, out = self.t("setup", "--ready")
        self.assertEqual(code, 0, out)
        after = [e["unit"] for e in self.events() if e["ev"] == "queued"]
        self.assertEqual(after[len(before):], ["READY-C"])
        self.assertIn(f'--unit READY-C --to "{self.WC}"', self.assert_one_next_last(out))
        self.assert_past_setup(out)

    def test_verify_after_setup_names_the_workers_next_unit_during_a_restart(self):
        self.running()
        self.t("roster", "seen", "--name", WB, "--ref", "0c9b8a")
        head = git(self.repo, "rev-parse", "--short", "HEAD")
        code, out = self.t("report", "--unit", "ON-1", "--from", WA, "--status", "done", "--head", head,
                           "--commits", "none", "--header", "GENPROMPT-REPORT · Status: done")
        self.assertEqual(code, 0, out)
        self.assertNotIn("SETUP", out)
        self.assertIn(f'T-01 to "{WA}" in this turn', self.assert_one_next_last(out))

    def test_a_built_unsent_next_unit_is_sent_not_built_again(self):
        # R-team2 L7: next_after outside setup checks the prompts built and not sent first
        self.running()
        self.append("built", unit="T-01", to=f"{WA} [a1b2c3]", file="2026-11-30-slice-t-01.md")
        head = git(self.repo, "rev-parse", "--short", "HEAD")
        code, out = self.t("report", "--unit", "ON-1", "--from", WA, "--status", "done", "--head", head,
                           "--commits", "none", "--header", "GENPROMPT-REPORT · Status: done")
        nxt = self.assert_one_next_last(out)
        self.assertIn(f'SendMessage to "{WA} [a1b2c3]"', nxt)
        self.assertIn("--unit T-01", nxt)
        self.assertNotIn("team.py block", nxt)

    def test_a_built_send_is_recorded_delivered_only_from_its_result(self):
        # R-team2 M2 (lane S's rule): a send counts only when its tool result shows it delivered
        self.to_queue()
        self.append("built", unit="READY-A", to=f"{WA} [a1b2c3]", file="2026-11-30-audit-ready-a.md")
        nxt = self.assert_one_next_last(self.t("setup")[1])
        self.assertIn('SendMessage to "Orchard : Worker A [a1b2c3]"', nxt)
        at = nxt.index("--result delivered")
        self.assertIn("when its result shows it delivered", nxt[:at])
        self.assertIn('--result refused --error "<the first line of that result>"', nxt)

    def test_the_goal_is_not_rewritten_after_setup(self):
        # R-team2 L2: a goal change mid-run is the owner's, not a setup call's
        self.running()
        code, out = self.t("setup", "--goal", "something else")
        self.assertEqual(code, 3, out)
        self.assertIn("REFUSED", out)
        self.assertEqual(load_team("team_setup_goal").fold(self.events())["setup"]["goal"], "the BACKLOG queue")

    def test_queue_add_refuses_the_readiness_skill(self):
        # R-team2 L1: only `setup --ready` makes a readiness unit, so it cannot jump :onboard-first
        self.to_go()
        code, out = self.t("queue", "add", "--unit", "T-01", "--worker", WA, "--size", "Focused", "--skill",
                           "readiness", "--title", "real work")
        self.assertEqual(code, 3, out)
        self.assertIn("setup --ready", out)
        self.assertNotIn("T-01", [e.get("unit") for e in self.events() if e["ev"] == "queued"])


class SetupMigrates(SetupCase):
    """R-team2 M1: a team from before setup (v1.11.1: no setup record, units in flight) is marked
    migrated and done; setup queues nothing ahead of its work."""

    def old_team(self) -> None:
        self.assertEqual(self.init()[0], 0)
        self.t("roster", "add", "--name", WA, "--ref", "a1b2c3", "--lane", "api/**")
        self.assertEqual(self.go(WA, "go")[0], 0)
        for unit, skill in (("ON-1", "onboard"), ("T-01", "")):
            code, out = self.t("queue", "add", "--unit", unit, "--worker", WA, "--size", "Focused", "--title", unit,
                               "--skill", skill)
            self.assertEqual(code, 0, out)
        self.t("sent", "--unit", "ON-1", "--to", f"{WA} [a1b2c3]", "--file", "2026-11-30-onboard-on-1.md",
               "--result", "delivered")

    def test_setup_on_an_old_team_marks_it_migrated_and_done(self):
        self.old_team()
        code, out = self.t("setup")
        self.assertEqual(code, 0, out)
        self.assertIn("SETUP     done (team predates setup)", out)
        ev = [e for e in self.events() if e["ev"] == "setup"]
        self.assertEqual(len(ev), 1)
        self.assertTrue(ev[0].get("migrated"))
        self.assertTrue(ev[0].get("done"))

    def test_ready_queues_nothing_ahead_of_work_in_flight(self):
        self.old_team()
        code, out = self.t("setup", "--ready")
        self.assertEqual(code, 0, out)
        st = load_team("team_setup_migrate").fold(self.events())
        self.assertEqual(st["order"], ["ON-1", "T-01"])
        self.assertFalse([u for u in st["units"] if u.startswith("READY")])

    def test_defaults_are_not_recorded_on_an_old_team(self):
        self.old_team()
        code, out = self.t("setup", "--goal", "x", "--workers", "2", "--planner", "no")
        self.assertEqual(code, 0, out)
        ev = [e for e in self.events() if e["ev"] == "setup"]
        self.assertEqual(len(ev), 1)
        self.assertEqual(ev[0]["goal"], "-")
        team = load_team("team_setup_migrate2")
        self.assertIsNone(team.setup_hold(team.fold(self.events()), "Which helper name? 1. a 2. b"))


class SetupEarlyGo(SetupCase):
    """R-team2-2 N2: the go covers the whole sheet. A go typed before every sheet session is on the roster
    confirms nobody, and only the owner's typed words make the sheet smaller."""

    def roll_call_of_one(self) -> None:
        self.assertEqual(self.init()[0], 0)
        self.assertEqual(self.defaults()[0], 0)                       # 2 workers, no Planner
        code, out = self.t("roster", "add", "--name", WA, "--ref", "a1b2c3", "--lane", "api/**")
        self.assertEqual(code, 0, out)

    def yes_events(self) -> list[dict]:
        return [e for e in self.events() if e["ev"] == "yes"]

    def test_a_go_before_the_roster_is_whole_is_refused(self):
        self.roll_call_of_one()
        code, out = self.go(WA, "go")
        self.assertEqual(code, 3, out)
        self.assertIn("REFUSED", out)
        self.assertIn("1 of 2", out)
        self.assertEqual(self.yes_events(), [])

    def test_a_go_naming_part_of_a_whole_roster_is_refused(self):
        self.roll_call_of_one()
        self.assertEqual(self.t("roster", "add", "--name", WB, "--ref", "d4e5f6", "--lane", "web/**")[0], 0)
        code, out = self.go(WA, "go")
        self.assertEqual(code, 3, out)
        self.assertIn(WB, out)
        self.assertEqual(self.yes_events(), [])
        self.assertEqual(self.go(f"{WA},{WB}", "go A and B")[0], 0)

    def test_after_setup_a_go_may_name_one_session(self):
        # a restarted worker's own yes is not setup's go
        SetupStaysDone.running(self)
        self.assertEqual(self.t("roster", "seen", "--name", WB, "--ref", "0c9b8a")[0], 0)
        code, out = self.go(WB, "go B")
        self.assertEqual(code, 0, out)

    def test_a_smaller_sheet_needs_the_owners_typed_words(self):
        self.roll_call_of_one()
        code, out = self.t("setup", "--workers", "1")
        self.assertEqual(code, 3, out)
        self.assertIn("REFUSED", out)
        self.assertIn("--words", out)
        code, out = self.t("setup", "--workers", "1", "--words", "drop Worker B")     # never typed
        self.assertEqual(code, 3, out)
        self.assertIn("REFUSED", out)
        self.assertEqual([e["workers"] for e in self.events() if e["ev"] == "setup"], [2])
        self.typed("drop Worker B, go on with A alone")
        code, out = self.t("setup", "--workers", "1", "--words", "drop Worker B, go on with A alone")
        self.assertEqual(code, 0, out)
        self.assertIn(f"Type go to confirm this roster: {WA}.", self.assert_one_next_last(out))
        self.assertEqual(self.go(WA, "go")[0], 0)

    def test_dropping_the_planner_needs_the_owners_typed_words(self):
        self.assertEqual(self.init()[0], 0)
        self.assertEqual(self.t("setup", "--goal", "add CSV export", "--workers", "1", "--planner", "yes")[0], 0)
        self.assertEqual(self.t("roster", "add", "--name", WA, "--ref", "a1b2c3", "--lane", "api/**")[0], 0)
        code, out = self.t("setup", "--planner", "no")
        self.assertEqual(code, 3, out)
        self.typed("no planner")
        self.assertEqual(self.t("setup", "--planner", "no", "--words", "no planner")[0], 0)

    def test_a_larger_sheet_or_the_same_needs_no_words(self):
        self.roll_call_of_one()
        self.assertEqual(self.t("setup", "--workers", "3")[0], 0)
        self.assertEqual(self.t("setup", "--goal", "the BACKLOG queue, T-01 first")[0], 0)

    def test_one_typed_line_drops_a_session_once(self):
        self.roll_call_of_one()
        self.typed("drop Worker B")
        self.assertEqual(self.t("setup", "--workers", "1", "--words", "drop Worker B")[0], 0)
        self.assertEqual(self.t("setup", "--workers", "2")[0], 0)
        code, out = self.t("setup", "--workers", "1", "--words", "drop Worker B")
        self.assertEqual(code, 3, out)

    def test_the_roll_call_names_both_ways_out(self):
        self.roll_call_of_one()
        code, out = self.t("setup")
        nxt = self.assert_one_next_last(out)
        self.assertIn("does not count", nxt)
        self.assertIn("opens it", nxt)
        self.assertIn("types the words that drop it", nxt)
        self.assertIn('setup --workers <n> --planner yes|no --words "<his words, as he typed them>"', out)
        self.assertNotIn("roster yes", nxt)


class SetupLatchFromTheLog(SetupCase):
    """R-team2-2: the done latch also stands in the log's sends, so a hand-deleted done event does not
    reopen setup."""
    running = SetupStaysDone.running
    done_events = SetupStaysDone.done_events

    def test_a_deleted_done_event_does_not_reopen_setup(self):
        self.running()
        log = self.folder / "events.jsonl"
        keep = [ln for ln in log.read_text(encoding="utf-8").splitlines()
                if ln.strip() and not (json.loads(ln)["ev"] == "setup" and json.loads(ln).get("done"))]
        log.write_text("\n".join(keep) + "\n", encoding="utf-8", newline="\n")
        self.assertEqual(self.done_events(), [])
        team = load_team("team_setup_latch_log")
        st = team.fold(self.events())
        self.assertTrue(st["setup"].get("done"))
        self.assertFalse(team.setup_on(st, str(self.repo)))
        self.assertIsNone(team.setup_hold(st, "Which helper name should T-01 use? 1. toRow 2. parseRow"))
        code, out = self.t("setup")
        self.assertIn("SETUP     done", out)
        self.assertNotIn("SETUP     step", out)

    def test_readiness_sends_alone_do_not_latch(self):
        self.to_queue()
        self.send_both()
        st = load_team("team_setup_latch_ready").fold(self.events())
        self.assertFalse(st["setup"].get("done"))


if __name__ == "__main__":
    unittest.main()
