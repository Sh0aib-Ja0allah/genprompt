"""1.12.0: the build and planning archetypes' safety rules (the 1.11.x audit, RANK-A3), pinned on
the archetype source text, so a later template edit cannot drop one silently.

Each test reads archetypes/<stem>.md: the table rows, the generator rules, or the template.
"""
from __future__ import annotations

import importlib.util
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import ROOT  # noqa: E402


def load(name: str):
    spec = importlib.util.spec_from_file_location(f"{name}_for_archetypes", ROOT / "tools" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def text(stem: str) -> str:
    return (ROOT / "archetypes" / f"{stem}.md").read_text(encoding="utf-8")


def template(stem: str) -> str:
    t = text(stem)
    body = t[t.index("## Template"):]
    return body[body.index("```text") + len("```text"):body.index("\n```", body.index("```text"))]


def generator(stem: str) -> str:
    t = text(stem)
    return t[t.index("## Generator: before emitting"):t.index("## Required blocks")]


def row(stem: str, name: str) -> str:
    m = re.search(rf"^\| \*\*{name}\*\* \|(.*)\|$", text(stem), re.M)
    assert m, f"{stem}: no {name} row"
    return m.group(1)


def last_line(stem: str) -> str:
    return [ln for ln in template(stem).splitlines() if ln.strip()][-1]


class Release(unittest.TestCase):
    def test_standing_approval_covers_part_a_only(self):
        # §4.8's "STANDING APPROVAL for everything in <Parts>" never reaches a PART B action
        self.assertNotIn("Everything up to the action may run under §4.8", text("T-release"))
        self.assertIn("PART A only", row("T-release", "Autonomy"))
        self.assertIn("covers PART A only", template("T-release"))

    def test_a_missing_rollback_stops_the_worker_before_part_b(self):
        tpl = template("T-release")
        self.assertRegex(tpl, r"no rollback path[^.]*, stop after PART A")
        self.assertLess(tpl.index("stop after PART A"), tpl.index("PART B: EXECUTE"))


class Roadmap(unittest.TestCase):
    def test_items_point_to_the_backlog_by_id(self):
        tpl = template("I-roadmap")
        self.assertNotIn("each with defect / decisions / build / traps / gate / commit", tpl)
        self.assertIn("<backlog id> → traps → gate → commit", tpl)
        self.assertIn("never restate", tpl)

    def test_a_progress_ledger_lives_in_the_backlog_doc(self):
        tpl = template("I-roadmap")
        self.assertIn("PROGRESS LEDGER", tpl)
        self.assertRegex(tpl, r"PROGRESS LEDGER[^\n]*`<backlog doc>`")
        self.assertIn("commit SHA or file:line", tpl)


class Greenfield(unittest.TestCase):
    def test_phase_4_is_a_gated_checkpoint_per_slice(self):
        tpl = template("G-greenfield")
        phase4 = tpl[tpl.index("Phase 4:"):tpl.index("OUT OF SCOPE")]
        self.assertIn("CHECKPOINT per slice", phase4)
        self.assertIn("GATE", phase4)
        self.assertIn("wait for my yes before the next slice", phase4)
        self.assertIn("after each slice", row("G-greenfield", "Autonomy"))


class Kickoff(unittest.TestCase):
    def test_the_wip_is_snapshotted_before_the_first_edit(self):
        tpl = template("C-kickoff")
        snap = tpl.index("SNAPSHOT")
        self.assertLess(tpl.index("Phase 4:"), snap)
        self.assertIn("git diff --binary HEAD", tpl)
        self.assertIn("git apply --check -R", tpl)
        self.assertIn("the snapshot or its check fails, stop", tpl)
        self.assertIn("outside the repo", tpl[snap:])

    def test_the_commit_rule_does_not_contradict_phase_4(self):
        tpl = template("C-kickoff")
        self.assertNotIn("Do not commit anything", tpl)
        self.assertIn("commit per slice", tpl[tpl.index("Phase 4:"):])

    def test_the_wip_is_no_occupancy_signal_so_03_blocks_is_never_read(self):
        # A dirty tree is C's normal case; §4.27 would send the generator to the 34.5 KB 03-blocks
        self.assertIn("no occupancy signal", generator("C-kickoff"))
        self.assertNotIn("§4.27", text("C-kickoff"))
        bs = load("build_shims")
        c = next(r for r in bs.ARCHETYPES if r.letter == "C")
        self.assertNotIn("4.27", bs.excerpt_ids(c))

    def test_the_task_line_names_the_flow(self):
        # "the usual flow" is undefined for a fresh worker
        self.assertNotIn("usual flow", template("C-kickoff"))


class Onboard(unittest.TestCase):
    def test_an_empty_repo_routes_to_prototype(self):
        bullet = next(b for b in generator("M-onboard").split("\n- ") if b.startswith("Empty repo"))
        self.assertIn("`:prototype`", bullet)
        self.assertNotIn(":greenfield", bullet)
        self.assertNotIn(":plan", bullet)

    def test_gates_do_not_run_by_default(self):
        tpl = template("M-onboard")
        self.assertNotIn("<If allowed:", tpl)
        self.assertIn("Run no gate", tpl)
        self.assertIn("Gates do not run by default", generator("M-onboard"))


class Docs(unittest.TestCase):
    def test_documented_commands_are_checked_by_reading_never_run(self):
        tpl = template("W-docs")
        self.assertIn("never run a command the doc documents", tpl)
        self.assertRegex(tpl, r"verified by reading")


class Design(unittest.TestCase):
    def test_a_spike_may_add_a_dependency_in_its_scratch_folder_then_deletes_it(self):
        tpl = template("N-design")
        self.assertNotIn("No dependency changes.", tpl)
        self.assertIn("only inside the spike's scratch folder", tpl)
        self.assertIn("delete the folder at the end", tpl)


class Prototype(unittest.TestCase):
    def test_reads_only_the_targets_card(self):
        gen = generator("AA-prototype")
        self.assertNotIn("their profile cards", gen)
        self.assertIn("only the target's own card", gen)
        self.assertIn("never another repo's card", gen)


class Plan(unittest.TestCase):
    def test_the_terminal_line_runs_phases_1_to_3_then_stops(self):
        tpl = template("F-plan")
        self.assertNotIn("Phase 1 only", tpl)
        last = last_line("F-plan")
        self.assertIn("Phases 1–3", last)
        self.assertIn("stop", last)
        self.assertTrue(load("doctor").has_imperative(last), last)

    def test_phase_2_is_conditional(self):
        line = next(ln for ln in template("F-plan").splitlines() if "Phase 2" in ln)
        self.assertTrue(line.startswith("<Only for a second repo or axis:"), line)


class Slice(unittest.TestCase):
    def test_autonomy_names_its_default(self):
        autonomy = row("D-slice", "Autonomy")
        self.assertIn("by default", autonomy)
        self.assertIn("`--unattended`", autonomy)
        self.assertIn("[INSERT §4.19 approval gate, or §4.8 MODE if unattended", template("D-slice"))


class EvalCases(unittest.TestCase):
    """Each command above that had no eval case gets one (report-only, tagged extra), whose rubric
    grades the rule its archetype gained. The case files are generated by evals/build_cases.py."""

    NEW = {"release": ("fixed", "T", 350, "rubric-approval"),
           "roadmap": ("fixed", "I", 350, "rubric-ledger"),
           "design": ("base", "N", 350, "rubric-design"),
           "docs": ("base", "W", 200, "rubric-docs"),
           "kickoff": ("s02dirty", "C", 200, "rubric-wip"),
           "onboard": ("team", "M", 200, "rubric-onboard")}

    def test_each_command_has_a_case_with_its_rubric(self):
        bc = load_path(ROOT / "evals" / "build_cases.py")
        for name, (variant, letter, cap, rubric) in self.NEW.items():
            spec = bc.EXTRA[name]
            self.assertEqual((spec["variant"], spec["cap"]), (variant, cap), name)
            self.assertEqual(bc.ARCHIVE_META[name], (letter, name))
            self.assertTrue(spec["request"].startswith(f"/genprompt:{name} "), name)
            pattern = r"Archetype[^\n]{0,30}?" + spec["label"]
            self.assertRegex(f"Archetype   {letter}: Some name (§5.{letter})", pattern)
            self.assertNotRegex(f"Archetype   {letter}+D: Some name + Slice", pattern)
            files = bc.case_files(name, spec)
            self.assertIn(f"graders/{rubric}.md", files)
            self.assertIn(f"tags: [extra, {name}]", files["prompt.md"])
            for rel, body in files.items():
                self.assertEqual((ROOT / "evals" / "cases" / name / rel).read_text(encoding="utf-8"),
                                 body, f"{name}/{rel}: run python evals/build_cases.py")


def load_path(path: Path):
    spec = importlib.util.spec_from_file_location(f"{path.stem}_for_archetypes", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


if __name__ == "__main__":
    unittest.main()
