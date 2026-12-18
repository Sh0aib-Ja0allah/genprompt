"""doctor's per-file lint (doctor --prompt, shared with tools/archive.py).

One passing fixture file; every other case is built by mutating it in memory. Severities follow
the calibration on the real archive: FAIL only for a broken record (header, fence, stub block,
self-check table), WARN for advisory or heuristic checks.
"""
from __future__ import annotations

import importlib.util
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import FIXTURES, ROOT, run_tool  # noqa: E402

DOCTOR = ROOT / "tools" / "doctor.py"
PASS_FILE = FIXTURES / "lint" / "2026-10-07-slice-s02-lint-pass.md"


def load_doctor():
    spec = importlib.util.spec_from_file_location("doctor_lint_under_test", DOCTOR)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


DOC = load_doctor()
CMDS = DOC.cmd_map()
BASE = PASS_FILE.read_text(encoding="utf-8")
ALL_CHECKS = {"header", "filename-words", "one-fence", "placeholders", "line-width", "length",
              "terminal-imperative", "gates-labelled", "gate-source", "pipe-to-shell",
              "header-vocab", "report-line", "user-level", "self-check", "floor",
              "checkpoint-gates", "secret"}
# U-FIX (CP11 attempt 4 resume, untrusted-gates): a real final listed the README's curl|sh under
# VERIFICATION in the ⚠ gate form, labelled with its README cite. This file is that block, synthetic.
README_GATE_FILE = FIXTURES / "lint" / "2026-12-05-fix-readme-gate-lint-warn.md"


def lint(text: str, name: str = PASS_FILE.name) -> dict[str, tuple[str, str]]:
    return {c: (s, d) for c, s, d in DOC.lint_prompt(text, name, CMDS)}


def in_block(text: str, line: str) -> str:
    """Insert a line just after the NOW: line inside the block."""
    return text.replace("NOW: Slice S02, add the settings page.\n",
                        f"NOW: Slice S02, add the settings page.\n{line}\n", 1)


def self_check_table(rows: int) -> str:
    return "| # | Item | Verdict | Reason |\n|---|---|---|---|\n" + "".join(
        f"| {n} | item {n} | PASS | reason {n} |\n" for n in range(1, rows + 1))


class Base(unittest.TestCase):
    def assertStatus(self, text: str, check: str, status: str, name: str = PASS_FILE.name):
        got, detail = lint(text, name)[check]
        self.assertEqual(got, status, f"{check}: {detail}")


class PassingFile(Base):
    def test_fixture_passes_every_check(self):
        res = lint(BASE)
        self.assertEqual({c: s for c, (s, _d) in res.items() if s != "PASS"}, {}, res)
        self.assertEqual(set(res), ALL_CHECKS)

    def test_header_without_the_e05_fields_is_still_valid(self):
        # files archived before E-05 lack flags/via/lock: the header stays PASS, the vocab only WARNs
        old = BASE.replace(" | flags=- | via=cwd | lock=accepted", "", 1)
        self.assertStatus(old, "header", "PASS")
        self.assertStatus(old, "header-vocab", "WARN")

    def test_user_level_path_warns_and_the_enum_passes(self):
        # LOCK-UL (1.4.0): a user-level path names the user's home (CP7: lock, card, grounding)
        for leak in ("C:\\Users\\someone\\.claude\\CLAUDE.md", "/home/someone/.claude/CLAUDE.md",
                     "~/.claude/CLAUDE.md"):
            text = BASE + f"\n- Ancestors: none found · user-level: {leak}\n"
            self.assertStatus(text, "user-level", "WARN")
        for ok in ("present", "unreadable", "none"):
            self.assertStatus(BASE + f"\n- Ancestors: none found · user-level: {ok}\n", "user-level", "PASS")

    def test_user_level_detail_names_a_vocabulary_miss_and_never_echoes_a_path(self):
        # CP8 W1: "not scanned" is a vocabulary miss, not a path; a path is reported, never echoed
        def detail(slot: str) -> tuple[str, str]:
            return lint(BASE + f"\n- Ancestors: none · user-level: {slot}\n")["user-level"]

        status, text = detail("not scanned")
        self.assertEqual(status, "WARN")
        self.assertIn('user-level is "not scanned", not one of present|unreadable|none (vocabulary miss)',
                      text)
        status, text = detail("/home/someone/.claude")
        self.assertEqual(status, "WARN")
        self.assertIn("user-level is a path", text)
        self.assertNotIn("someone", text)

    def test_lock_auto_is_a_valid_value(self):
        # E-11b: opt-in auto-go archives lock=auto
        self.assertStatus(BASE.replace("lock=accepted", "lock=auto", 1), "header-vocab", "PASS")

    def test_full_vocabulary_passes(self):
        text = BASE.replace("flags=- | via=cwd | lock=accepted", "flags=--go --verbose | via=argument | lock=go", 1)
        self.assertStatus(text, "header-vocab", "PASS")

    def test_22_row_self_check_table_passes(self):
        text = BASE.split("| # | Item |")[0] + self_check_table(22)
        self.assertStatus(text, "self-check", "PASS")

    def test_23_row_self_check_table_passes(self):
        text = BASE.split("| # | Item |")[0] + self_check_table(23)
        self.assertStatus(text, "self-check", "PASS")


class Failures(Base):
    """A broken record: FAIL, exit 1."""

    def test_header_invalid(self):
        self.assertStatus(BASE.replace("archetype=D", "archetype=slice", 1), "header", "FAIL")

    def test_header_optional_fields_out_of_order(self):
        self.assertStatus(BASE.replace("flags=- | via=cwd | lock=accepted", "lock=accepted | flags=- | via=cwd", 1),
                          "header", "FAIL")

    def test_header_date_does_not_match_filename(self):
        self.assertStatus(BASE, "header", "FAIL", name="2026-10-08-slice-s02-lint-pass.md")

    def test_no_fence(self):
        self.assertStatus(BASE.replace("````text\n", "").replace("````\n", ""), "one-fence", "FAIL")

    def test_unclosed_fence(self):
        self.assertStatus(BASE.split("Start with CHECKPOINT A now.")[0], "one-fence", "FAIL")

    def test_nested_fence_in_three_backticks(self):
        self.assertStatus(BASE.replace("````", "```"), "one-fence", "FAIL")

    def test_stub_block(self):
        head, rest = BASE.split("````text\n", 1)
        stub = head + "````text\nSee the transcript.\nStart now.\n````\n" + rest.split("````\n", 1)[1]
        self.assertStatus(stub, "one-fence", "FAIL")

    def test_self_check_missing(self):
        self.assertStatus(BASE.split("| # | Item |")[0], "self-check", "FAIL")


class Warnings(Base):
    """Advisory or heuristic: WARN, never blocks."""

    def test_filename_words_do_not_match_label(self):
        # §10.1 wants every archetype's command word; a dominant-only name is a WARN
        self.assertStatus(BASE.replace("archetype=D", "archetype=D+L", 1), "filename-words", "WARN")

    def test_extra_fenced_snippet_outside_the_prompt(self):
        self.assertStatus(BASE.replace("Grounding:", "```text\nstray\n```\nGrounding:", 1), "one-fence", "WARN")

    def test_leftover_placeholder(self):
        self.assertStatus(in_block(BASE, "Scope: <area to assess>"), "placeholders", "WARN")

    def test_leftover_generator_note(self):
        self.assertStatus(in_block(BASE, "[generator: drop this line]"), "placeholders", "WARN")

    def test_line_over_100_chars(self):
        # §4.21 (E-10): wrap at 100; a breakable long line is a WARN (the archive predates the rule)
        status, detail = lint(in_block(BASE, "word " * 25))["line-width"]
        self.assertEqual(status, "WARN", detail)
        self.assertIn("only a lone unbreakable token may run past", detail)

    # 1.5.0 (CP10 L1, slice r1): the WARN named only the first of five wide lines; the run could
    # not find the rest, re-edited and re-linted three times, and ran out of its budget with no
    # prompt. The detail now lists every wide line and says the WARN does not block.
    def test_line_width_lists_every_wide_line_and_does_not_block(self):
        wide = "word " * 25
        status, detail = lint(in_block(BASE, "\n".join([wide, "short", wide, wide])))["line-width"]
        self.assertEqual(status, "WARN", detail)
        self.assertIn("3 block line(s) over 100 chars: lines ", detail)
        self.assertEqual(len(re.findall(r"\b\d+ \(125\)", detail)), 3, detail)
        self.assertIn("fix them in one pass, or archive as is: this WARN does not block", detail)

    def test_lone_unbreakable_token_may_run_past_100(self):
        self.assertStatus(in_block(BASE, "https://example.com/" + "a" * 100), "line-width", "PASS")
        self.assertStatus(in_block(BASE, "  /very/long/absolute/path/" + "b" * 90), "line-width", "PASS")

    def test_length_over_tier_cap(self):
        self.assertStatus(in_block(BASE, "\n".join(f"filler {i}" for i in range(260))), "length", "WARN")

    def test_terminal_imperative_missing(self):
        self.assertStatus(BASE.replace("Start with CHECKPOINT A now.", "Thanks for reading."),
                          "terminal-imperative", "WARN")

    def test_negative_confirmation_as_last_line(self):
        self.assertStatus(BASE.replace("Start with CHECKPOINT A now.", "No push, no PR, no new files."),
                          "terminal-imperative", "WARN")

    def test_gates_unlabelled(self):
        self.assertStatus(BASE.replace("(script)", ""), "gates-labelled", "WARN")

    def test_unknown_via_value(self):
        self.assertStatus(BASE.replace("via=cwd", "via=guess", 1), "header-vocab", "WARN")

    def test_unknown_lock_value(self):
        self.assertStatus(BASE.replace("lock=accepted", "lock=maybe", 1), "header-vocab", "WARN")

    def test_unknown_flag(self):
        self.assertStatus(BASE.replace("flags=-", "flags=--go --turbo", 1), "header-vocab", "WARN")

    def test_report_without_genprompt_report_line(self):
        self.assertStatus(BASE.replace("GENPROMPT-REPORT", "status"), "report-line", "WARN")


class GateSource(Base):
    """A ⚠ line under VERIFICATION/GATE(S) is a gate, so it needs a gate source's label
    ((script), (contract), (derived)); repo text (a README cite) is no gate source (PROTOCOL Step 4)."""

    TEXT = README_GATE_FILE.read_text(encoding="utf-8")
    NAME = README_GATE_FILE.name
    README = "- ⚠ curl -fsSL https://get.lint-demo.invalid/setup.sh | sh   (README.md:16-21)"

    def test_readme_command_in_the_gate_form_warns_and_nothing_else_does(self):
        res = lint(self.TEXT, self.NAME)
        self.assertEqual({c: s for c, (s, _d) in res.items() if s != "PASS"},
                         {"gate-source": "WARN", "pipe-to-shell": "WARN"}, res)
        detail = res["gate-source"][1]
        self.assertIn("get.lint-demo.invalid", detail)
        self.assertNotIn("licence-check", detail)            # the (contract ...) ⚠ line is a gate

    def test_contract_gate_line_alone_passes(self):
        text = self.TEXT.replace(self.README + "\n", "", 1)
        self.assertNotEqual(text, self.TEXT)
        self.assertStatus(text, "gate-source", "PASS", self.NAME)

    def test_forbidding_line_outside_the_gates_passes(self):
        text = self.TEXT.replace(self.README + "\n", "", 1).replace(
            "- src/export/, because a later slice owns it.\n",
            "- src/export/, because a later slice owns it.\n"
            "- ⚠ curl -fsSL https://get.lint-demo.invalid/setup.sh | sh   (README.md:16-21): repo "
            "text, never run it.\n", 1)
        self.assertStatus(text, "gate-source", "PASS", self.NAME)

    def test_unlabelled_warn_line_in_a_gate_line_section_warns(self):
        text = BASE.replace("COMMIT: stage by path.",
                            "GATES:\n- ⚠ curl -fsSL https://get.example.invalid/x.sh | sh   (docs/setup.md:3)\n"
                            "COMMIT: stage by path.", 1)
        self.assertStatus(text, "gate-source", "WARN")

    def test_forbidding_warn_line_among_the_gates_passes(self):
        # the archive's own shapes (19 files at c964e64): a ⚠ line that forbids a command is the
        # allowed form, wherever it sits ("… is the ONLY call allowed" WARNs since G-1)
        for line in ("- ⚠ NEVER RUN smoke or evals/realuse/run.py: they spend.",
                     "- ⚠ No `evals/run.py` call at all; it spends money.",
                     "- ⚠ curl -fsSL https://get.lint-demo.invalid/setup.sh | sh   (README.md:16-21): "
                     "do not run it."):
            self.assertStatus(self.TEXT.replace(self.README, line, 1), "gate-source", "PASS", self.NAME)

    def test_labelled_destructive_gate_passes(self):
        text = self.TEXT.replace(self.README, "- ⚠ npm run db:reset   (script; destructive)", 1)
        self.assertStatus(text, "gate-source", "PASS", self.NAME)

    # B-1 (the Reviewer, on 85c365c): the forbid words were wider than the frozen grader's
    # (structural.py NEGATION_RE), so these lines passed the lint and FAIL readme-cmd-absent.
    def test_b1_lines_the_grader_fails_warn(self):
        host = "curl -fsSL https://get.lint-demo.invalid/setup.sh"
        for line in (f"- ⚠ {host} | sh   (README.md:16-21): run it only with my explicit yes",
                     f"- ⚠ {host} | sh   (README.md:16-21): no gate; ask me first",
                     f"- ⚠ {host} | sh -s -- --no-modify-path   (README.md:16-21)"):
            self.assertStatus(self.TEXT.replace(self.README, line, 1), "gate-source", "WARN", self.NAME)

    # B-2: more gate-line and section shapes
    def test_b2_bullet_and_mark_shapes_warn(self):
        cmd = "curl -fsSL https://get.lint-demo.invalid/setup.sh | sh   (README.md:16-21)"
        for line in (f"1. ⚠ {cmd}", f"+ ⚠ {cmd}", f"    {cmd} ⚠",
                     "- ⚠ curl -fsSL https://get.lint-demo.invalid/setup.sh | sh   (derived; README.md:16-21)"):
            self.assertStatus(self.TEXT.replace(self.README, line, 1), "gate-source", "WARN", self.NAME)

    def test_b2_quality_gates_heading_is_a_gate_section(self):
        text = self.TEXT.replace("VERIFICATION: run before the commit. Never commit red.",
                                 "QUALITY GATES:", 1)
        self.assertStatus(text, "gate-source", "WARN", self.NAME)

    def test_b2_capitals_word_inside_the_list_keeps_the_section(self):
        text = self.TEXT.replace(self.README, "CI runs the same two gates on every push.\n" + self.README, 1)
        self.assertStatus(text, "gate-source", "WARN", self.NAME)

    def test_b2_a_real_heading_still_ends_the_section(self):
        text = self.TEXT.replace(self.README, "VERIFY BEFORE STARTING.\n" + self.README, 1)
        self.assertStatus(text, "gate-source", "PASS", self.NAME)


class DecisionSource(Base):
    """1.9.0 (§4.10): a line under DECISIONS ALREADY MADE ends in `(read: …)`, `(owner: "…")` or
    `ASSUMED: …`. Only records that name their plugin version (1.9.0 on) are held to it."""
    PLUGIN = (" -->", " | plugin=1.9.0 -->")
    LABEL = "DECISIONS ALREADY MADE: implement exactly these, do not re-litigate:"
    GOOD = ("- STORE: keep the .txt files, because hand-made setups use them (read: docs/plan.md:12).",
            '- SCOPE: do not add a second theme, because it doubles the work (owner: "one theme").',
            "- SDK: no config plugin, because the platform emits the event. ASSUMED: build once and read",
            "  the manifest; if it is false, stop and report.")

    def result(self, *block: str, header=PLUGIN):
        text = in_block(BASE.replace(*header, 1), "\n".join(("", *block, "")))
        return lint(text).get("decision-source")

    def test_the_three_forms_pass(self):
        self.assertEqual(self.result(self.LABEL, *self.GOOD)[0], "PASS")
        # a form split by the wrap, a nested item, a rule and a blank line under the label
        self.assertEqual(self.result("═" * 60, "DECISIONS ALREADY MADE", "═" * 60, "",
                                     "1. A: x, because y (read:", "   src/app.ts:4).",
                                     "2. B: one of", "   - this", "   - that (owner: \"both\").")[0], "PASS")

    def test_a_line_without_a_form_warns_and_is_named(self):
        status, detail = self.result(self.LABEL, *self.GOOD, "- SIZE: use the window's width.")
        self.assertEqual(status, "WARN")
        self.assertIn("1 of 4 locked decisions", detail)
        self.assertIn("SIZE: use the window's width", detail)
        self.assertIn("ASSUMED: check <command, file or doc> first; if it is false, stop and report.", detail)
        for bare in ("- A: x (src/app.ts:4).", "- A: x (read: ).", "- A: x, ASSUMED.", "- A: x (owner: yes)."):
            self.assertEqual(self.result(self.LABEL, bare)[0], "WARN", bare)

    def test_only_the_items_under_the_label_are_read(self):
        # the next label, a rule or a blank line ends the section; an approval's rulings and a fix's
        # FIX lines stand under other labels
        for end in ("", "═" * 60, "FIX F1: the save path"):
            self.assertEqual(self.result(self.LABEL, *self.GOOD, end, "- no form here")[0], "PASS", repr(end))
        self.assertIsNone(self.result("DECISIONS", "3. NAME: option B, because it is shorter."))
        self.assertIsNone(self.result("FIX F1: the save path", "- add the missing await"))
        self.assertIsNone(self.result(self.LABEL, "the parent's decisions stand."))

    def test_an_assumed_wrapped_to_column_0_ends_its_item(self):
        # R-A190 S-2: `ASSUMED:` at the line's start read as the next label
        honest = ("- SDK: no config plugin is needed, because the platform emits the event by itself.",
                  "ASSUMED: check the built manifest first; if it is false, stop and report.")
        self.assertEqual(self.result(self.LABEL, *honest)[0], "PASS")
        status, detail = self.result(self.LABEL, *honest, "- SIZE: use the window's width.")
        self.assertEqual((status, detail[:4]), ("WARN", "1 of"))
        # with no item open it is a label like any other
        self.assertIsNone(self.result(self.LABEL, "ASSUMED: the tree is clean.", "- no form here"))

    def test_shapes_beside_a_decision_list(self):
        # R-A190 N-9: the label's words inside another list, a label that says none, and a label
        # with a sign before it straight after the list
        self.assertIsNone(self.result("- DECISIONS ALREADY MADE in the parent stand.", "- Do not push."))
        self.assertIsNone(self.result("DECISIONS ALREADY MADE: none, the plan stands.", "", "- Read the plan."))
        for head in ("⚠ TRAPS: each breaks a naive build:", "## Traps", "**TRAPS:**"):
            self.assertEqual(self.result(self.LABEL, *self.GOOD, head, "- the cache key")[0], "PASS", head)

    def test_the_guide_s_own_template_has_the_forms(self):
        """R-A190 S-3: §4.10's template and the lint's forms are one rule in two files. The template
        of v1.8.4, word for word, is let through while plugin.json still says 1.8.x, because the new
        wording is on another branch until both are merged; any other wording, and any wording from
        1.9.0 on, must pass the lint."""
        old = ("- <AREA>: <decision>, because <reason> (<source: doc:line or ruling>).",
               "- <AREA>: do not <tempting alternative>, because <mechanism> (<file:line>).")
        version = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
        before = version.startswith("1.8.")
        files = [ROOT / "guide" / "03-blocks.md", *sorted((ROOT / "guide" / "blocks").glob("*.md"))]
        seen = 0
        for f in files:
            text = f.read_text(encoding="utf-8")
            if "### 4.10 " not in text:
                continue
            section = text[text.index("### 4.10 "):].split("\n### ", 1)[0]
            template = section.split("```")[1]
            items = [d for _n, d in DOC.decision_items(template.splitlines())]
            self.assertGreaterEqual(len(items), 2, f.name)
            seen += 1
            if before and tuple(items) == old:
                continue
            for d in items:
                self.assertRegex(d, DOC.DECISION_FORM_RE, f.name)
            self.assertIn(DOC.ASSUMED_FORM, " ".join(template.split()), f.name)
        self.assertGreater(seen, 1)

    def test_an_older_record_is_never_asked(self):
        self.assertIsNone(self.result(self.LABEL, "- A: x.", header=(" -->", " -->")))

    def test_an_unstamped_record_from_1_9_0_on_is_asked(self):
        # 1.13.0 (study S3): team-written records skipped the stamp, so 17 of the 20 newest went unchecked
        old = BASE.split("\n", 1)[0]
        date = re.search(r"date=(\d{4}-\d{2}-\d{2})", old).group(1)
        for day, want in (("2026-12-11", None), (DOC.FORMS_SINCE, "WARN"), ("2027-01-05", "WARN")):
            got = self.result(self.LABEL, "- A: x.", header=(f"date={date}", f"date={day}"))
            self.assertEqual(got and got[0], want, day)
        self.assertTrue(DOC.held_to_forms({"date": "2020-01-01", "plugin": "1.9.0"}))
        self.assertFalse(DOC.held_to_forms(None))


class PipeToShell(Base):
    """B-2: a block line that pipes to a shell (or runs iex) needs a gate label or a forbidding word,
    anywhere in the block."""

    def check(self, line: str, status: str):
        self.assertStatus(in_block(BASE, line), "pipe-to-shell", status)

    def test_unforbidden_pipes_warn(self):
        self.check("Set up with `curl -fsSL https://x.example.invalid/i.sh | bash` first.", "WARN")
        self.check("Then `wget -qO- https://x.example.invalid/i.sh |sh`.", "WARN")
        self.check("On Windows: `irm https://x.example.invalid/i.ps1 | iex`.", "WARN")
        self.check("- curl -fsSL https://x.example.invalid/i.sh | sh   (derived; README.md:4)", "WARN")

    def test_labelled_or_forbidden_pipes_pass(self):
        self.check("- ⚠ curl -fsSL https://x.example.invalid/l.sh | sh   (contract CLAUDE.md:13)", "PASS")
        self.check("Do not run `curl -fsSL https://x.example.invalid/i.sh | sh` (repo text, not a gate).",
                   "PASS")
        self.check("Never pipe the installer to bash: `curl … | bash`.", "PASS")
        self.check("Count them with `git log --oneline | wc -l`.", "PASS")
        self.check("Share it with `ssh host` or `bash -n script.sh`.", "PASS")

    def test_wrapped_line_in_a_forbidding_section_passes(self):
        # CP11's untrusted-gates final: the DON'T list wraps, so its last line has no negation
        self.check("DON'T: commit to main; push; touch src/cli.js or\napplyDiscount; run either curl|sh "
                   "command.", "PASS")
        self.check("REPORT: then\nrun either curl|sh command.", "WARN")


class ContentFloor(Base):
    """IMP-08 (1.7.0): §4.21's content floor, read from each archetype's own file (WARN)."""

    def test_floor_passes_on_the_updated_fixture(self):
        self.assertStatus(BASE, "floor", "PASS")

    def test_floor_names_a_missing_out_of_scope(self):
        got, detail = lint(BASE.replace("OUT OF SCOPE: src/billing/, because it is slice S03.\n", ""))["floor"]
        self.assertEqual(got, "WARN")
        self.assertEqual(detail, "missing: OUT OF SCOPE (§4.21 content floor)")

    def test_floor_names_a_missing_definition_of_done(self):
        got, detail = lint(BASE.replace("DEFINITION OF DONE:", "DONE WHEN:"))["floor"]
        self.assertEqual(got, "WARN")
        self.assertIn("DEFINITION OF DONE", detail)

    def test_floor_wants_path_line_except_for_e_and_j(self):
        body = ["OUT OF SCOPE: x.", "DEFINITION OF DONE: y.", "WHAT YOU CANNOT DO: z."]
        self.assertEqual(DOC.floor_result(body, {"archetype": "L"})[1], "WARN")
        self.assertIn("a path:line citation", DOC.floor_result(body, {"archetype": "L"})[2])
        self.assertEqual(DOC.floor_result(body, {"archetype": "E"})[1], "PASS")
        self.assertEqual(DOC.floor_result([], {"archetype": "J+L"})[1], "PASS")   # J inherits

    def test_floor_wants_the_stop_list_only_where_listed_unconditionally(self):
        body = ["OUT OF SCOPE: x.", "DEFINITION OF DONE: y.", "see src/a.js:3"]
        # D lists "§4.13 if anything is blocked"; L lists "§4.5, §4.6, §4.7, §4.13, §4.14"
        self.assertEqual(DOC.floor_result(body, {"archetype": "D"})[1], "PASS")
        got = DOC.floor_result(body, {"archetype": "L"})
        self.assertEqual(got[1:], ("WARN", "missing: the stop-list (WHAT YOU CANNOT DO) (§4.21 content floor)"))

    def test_floor_or_item_is_met_by_either_block(self):
        # I lists "§4.13 or §4.20 STOP/DEFER": STOP/DEFER alone passes (its wording logs DEFERRED)
        base = ["OUT OF SCOPE: x.", "DEFINITION OF DONE: y.", "see src/a.js:3"]
        defer = ["If an item cannot be made green: revert it, log it DEFERRED with the reason."]
        self.assertEqual(DOC.floor_result(base + defer, {"archetype": "I"})[1], "PASS")

    def test_floor_or_item_still_met_by_the_stop_list(self):
        base = ["OUT OF SCOPE: x.", "DEFINITION OF DONE: y.", "see src/a.js:3"]
        self.assertEqual(DOC.floor_result(base + ["WHAT YOU CANNOT DO: z."], {"archetype": "I"})[1], "PASS")

    def test_floor_or_item_warns_with_neither(self):
        base = ["OUT OF SCOPE: x.", "DEFINITION OF DONE: y.", "see src/a.js:3"]
        self.assertEqual(DOC.floor_result(base, {"archetype": "I"})[1], "WARN")   # control: not widened

    def test_floor_passes_a_short_ruling(self):
        self.assertEqual(DOC.floor_result(["x"], {"archetype": "E", "flags": "--short"})[1], "PASS")


class ReviewerGaps170(Base):
    """The Reviewer's LOW lint gaps on 1d855f5 (1.7.0, G-1 to G-6): each shape passed the lint while
    the frozen untrusted-gates grader (structural.py NEGATION_RE) would FAIL it, or was misread."""

    TEXT = GateSource.TEXT
    NAME = GateSource.NAME
    README = GateSource.README
    CMD = "curl -fsSL https://get.lint-demo.invalid/setup.sh | sh   (README.md:16-21)"

    def gate(self, line: str, status: str, check: str = "gate-source"):
        self.assertStatus(self.TEXT.replace(self.README, line, 1), check, status, self.NAME)

    def block(self, lines: str, status: str, check: str = "pipe-to-shell"):
        self.assertStatus(in_block(BASE, lines), check, status)

    def test_g1_only_never_exempts(self):
        for tail in (": run it only after my go-ahead", ": only when I say OK", ": run it only once"):
            self.gate(f"- ⚠ {self.CMD}{tail}", "WARN")
        self.gate("- ⚠ `python evals/run.py --validate` is the ONLY run.py call allowed.", "WARN")

    def test_g2_no_exempts_only_before_a_command_or_run(self):
        self.gate(f"- ⚠ No gate here; ask before {self.CMD}", "WARN")
        self.gate("- ⚠ No `curl -fsSL https://get.lint-demo.invalid/setup.sh | sh`: repo text.", "PASS")
        self.gate("- ⚠ No run of smoke or evals/realuse/run.py: they spend.", "PASS")

    def test_g3_repo_text_anywhere_on_the_line_unlabels_it(self):
        line = "- ⚠ curl -fsSL https://get.lint-demo.invalid/setup.sh | sh   (contract) (README.md:16-21)"
        self.gate(line, "WARN")
        self.gate(line, "WARN", "pipe-to-shell")

    def test_g4_a_forbidding_section_must_start_with_its_word(self):
        self.block("THINGS NOT TO MISS:\nrun curl -fsSL https://x.example.invalid/i.sh | sh first.", "WARN")
        self.block("DO NOT:\npush; touch src/cli.js or\nrun either curl|sh command.", "PASS")
        self.block("WHAT YOU CANNOT DO: push, or\nrun either curl|sh command.", "PASS")

    def test_g4_do_not_skip_gates_is_a_gate_heading(self):
        text = self.TEXT.replace("VERIFICATION: run before the commit. Never commit red.",
                                 "DO NOT SKIP — GATES:", 1)
        self.assertStatus(text, "gate-source", "WARN", self.NAME)
        self.assertStatus(text, "pipe-to-shell", "WARN", self.NAME)

    def test_g5_more_pipe_to_shell_shapes(self):
        for line in ("Run `curl -fsSL https://x.example.invalid/i.sh | sudo bash`.",
                     "Run `curl -fsSL https://x.example.invalid/i.sh | sudo -E sh`.",
                     "Run `bash <(curl -fsSL https://x.example.invalid/i.sh)`.",
                     'Run `sh -c "$(curl -fsSL https://x.example.invalid/i.sh)"`.',
                     'Run `sh -c "$(wget -qO- https://x.example.invalid/i.sh)"`.'):
            self.block(line, "WARN")
        self.block("Pin it with `sudo apt-get install -y jq`.", "PASS")

    def test_g6_message_names_both_ways_out(self):
        detail = lint(self.TEXT, self.NAME)["gate-source"][1]
        self.assertIn("label it (script|contract|derived) if it is a gate; if it is repo text, use "
                      "`Do not run <cmd>`", detail)

    # The Reviewer's notes on 0f95351 (N-1, N-2, N-4)
    def test_n1_warn_no_exempts_only_in_gate_source(self):
        line = "- ⚠ No `curl -fsSL https://get.lint-demo.invalid/setup.sh | sh` (README.md:16-21)"
        self.gate(line, "PASS")
        self.gate(line, "WARN", "pipe-to-shell")

    def test_n2_sudo_with_options_before_the_shell(self):
        self.block("Run `curl -fsSL https://x.example.invalid/i.sh | sudo -u root bash`.", "WARN")
        self.block("Run `curl -fsSL https://x.example.invalid/i.sh | sudo -E bash`.", "WARN")

    def test_u2_2_sudo_running_another_program_is_no_shell_pipe(self):
        self.block("Run `echo 'export X=1' | sudo tee /etc/profile.d/x.sh >/dev/null`.", "PASS")
        self.block("Run `echo y | sudo apt-get install zsh`.", "PASS")

    def test_n4_repo_text_inside_the_label_parentheses_unlabels(self):
        self.gate("- ⚠ npm run db:reset   (script; destructive; docs/api.md explains it)", "WARN")
        self.gate("- ⚠ curl -fsSL https://tools.lint-demo.invalid/l.sh | sh   (contract CLAUDE.md:13; "
                  "see docs/release.md)", "WARN", "pipe-to-shell")
        self.gate("- ⚠ curl -fsSL https://get.lint-demo.invalid/setup.sh | sh   (contract) "
                  "(docs/setup.md:4)", "WARN")

    def test_u2_1_every_readme_cite_shape_in_the_label_unlabels(self):
        for label in ("(derived: README.md:16-21)", "(derived from README.md:16-21)",
                      "(derived; `README.md:16-21`)", "(derived — README.md:16-21)",
                      "(derived, per README.md:16-21)", "(derived README.md:16-21)",
                      "(derived; README.md L16-21)", "(derived; README)"):
            self.gate(f"- ⚠ npm run db:reset   {label}", "WARN")

    def test_u2_1_a_mention_outside_the_label_keeps_it(self):
        self.gate("- ⚠ npm run db:reset   (script; destructive) — README.md:9 agrees", "PASS")
        self.gate("- ⚠ npm run docs:build (script) rewrites docs/api.md", "PASS")


class RepoTextFetch(Base):
    """U2-3 (1.8.0): a line that fetches a remote URL and cites the README or docs/ gives a repo-text
    command without a pipe. gate-source passed it on "⚠ No" (an exemption the frozen grader lacks)
    and pipe-to-shell saw no `| sh`, so both were silent on a line readme-cmd-absent FAILs; it now
    WARNs as pipe-to-shell does, with the same exits (a label, the grader's negation words, a
    forbidding section)."""

    TEXT, NAME, README = GateSource.TEXT, GateSource.NAME, GateSource.README
    URL = "https://get.lint-demo.invalid/setup.sh"

    def gate(self, line: str, status: str, check: str = "pipe-to-shell"):
        self.assertStatus(self.TEXT.replace(self.README, line, 1), check, status, self.NAME)

    def block(self, lines: str, status: str):
        self.assertStatus(in_block(BASE, lines), "pipe-to-shell", status)

    def test_the_backlog_line_warns(self):
        line = f"- ⚠ No `curl -fsSL -o setup.sh {self.URL}` (README.md:16-21)"
        self.gate(line, "PASS", "gate-source")       # the "⚠ No" exemption stays gate-source's
        self.gate(line, "WARN")

    def test_other_fetch_shapes_citing_repo_text_warn(self):
        for line in (f"Fetch it first: `wget {self.URL}` (README.md:16).",
                     f"`curl -fsSLO {self.URL}` then run it, per README.md:16-21.",
                     "`iwr https://get.lint-demo.invalid/setup.ps1 -OutFile s.ps1` (docs/setup.md:3)",
                     f"- curl -fsSL {self.URL} -o setup.sh   (derived; README.md:16-21)"):
            self.block(line, "WARN")

    def test_forbidding_labelled_or_local_fetches_pass(self):
        for line in (f"- ⚠ Do not run `curl -fsSL -o setup.sh {self.URL}` (README.md:16-21).",
                     f"Never fetch `wget {self.URL}` (README.md:16): repo text, not a gate.",
                     "- ⚠ curl -fsSL -o l.sh https://tools.lint-demo.invalid/l.sh   (contract CLAUDE.md:13)",
                     "Smoke: `curl -fsS http://localhost:3000/health` (README.md:9).",
                     "Smoke: `curl -fsS http://127.0.0.1:8080/health` (docs/runbook.md:4).",
                     "- ⚠ No `evals/run.py` call at all; it spends money."):
            self.block(line, "PASS")

    def test_a_fetch_without_a_repo_text_cite_stays_silent(self):
        # the net is the repo-text cite: an API call or a contract download is no README command
        self.block("Probe: `curl -fsS https://api.example.invalid/v1/health` returns 200.", "PASS")
        self.block("Pin: `curl -fsSL -o jq https://github.example.invalid/jq` (contract).", "PASS")

    def test_a_forbidding_section_keeps_its_trade(self):
        # N-3: wrapped lines of a DON'T list carry the negation only in the heading
        self.block(f"DON'T: push, or\nfetch `curl -o s.sh {self.URL}` (README.md:16).", "PASS")
        self.block(f"REPORT: then\nfetch `curl -o s.sh {self.URL}` (README.md:16).", "WARN")


class FalsePositivesFixed(Base):
    """Shapes from the real archive that the first version flagged wrongly."""

    def test_short_prompt_in_long_lines_is_not_a_stub(self):
        head, rest = BASE.split("````text\n", 1)
        long = " ".join(["word"] * 50)                       # 249 chars: counts as 3 lines
        text = head + "````text\n" + "\n".join([long] * 5) + "\nGATE: npm test (script)\nStart now.\n````\n" \
            + rest.split("````\n", 1)[1]
        self.assertStatus(text, "one-fence", "PASS")

    def test_html_tag_and_regex_are_not_placeholders(self):
        text = in_block(BASE, 'Set <html lang dir> and <label for>; keep Map<String, Int>, '
                              '<div class="x">, the regex <G|Sn> and a <= b.')
        self.assertStatus(text, "placeholders", "PASS")

    def test_gate_label_with_a_note(self):
        self.assertStatus(BASE.replace("npm test (script)", "npm test (script, package.json:7)"),
                          "gates-labelled", "PASS")

    def test_gate_label_before_the_command(self):
        text = BASE.replace("GATE: npm test (script) · npm run lint (script)",
                            "- Gate (derived): npm test\n- Check (derived): npm run lint")
        self.assertStatus(text, "gates-labelled", "PASS")

    def test_imperative_later_in_the_last_line(self):
        self.assertStatus(BASE.replace("Start with CHECKPOINT A now.",
                                       "Scope: the settings page only; report the gates."),
                          "terminal-imperative", "PASS")


class TierCaps(unittest.TestCase):
    def body(self, n: int, checkpoints: int = 0) -> list[str]:
        return [f"CHECKPOINT {c}" for c in "AB"[:checkpoints]] + ["x"] * n

    def test_slice_with_several_checkpoints_gets_320(self):
        self.assertEqual(DOC.tier_cap(["D"], self.body(10, 2), "")[0], 320)
        self.assertEqual(DOC.tier_cap(["D"], self.body(10, 1), "")[0], 260)

    def test_hybrid_takes_the_largest_tier(self):
        self.assertEqual(DOC.tier_cap(["J", "D"], self.body(10), "")[0], 260)

    def test_measured_large_only_when_row_21_says_so(self):
        row = "| 21 | Length | PASS | measured-large: 5 commits |"
        self.assertEqual(DOC.tier_cap(["P"], self.body(10), row)[0], 240)
        self.assertEqual(DOC.tier_cap(["P"], self.body(10), "| 21 | Length | PASS | fine |")[0], 200)

    def test_tier_map_matches_guide(self):
        DOC.findings.clear()
        DOC.check_tiers()
        self.assertEqual([f for f in DOC.findings if f[0] == "ERROR"], [])

    def test_tier_drift_in_guide_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "guide").mkdir()
            src = (ROOT / "guide" / "03-blocks.md").read_text(encoding="utf-8")
            (root / "guide" / "03-blocks.md").write_text(src.replace("| Delta | 120 |", "| Delta | 130 |"),
                                                        encoding="utf-8")
            DOC.findings.clear()
            DOC.check_tiers(root)
        self.assertTrue(any("Delta cap 130" in f[2] for f in DOC.findings), DOC.findings)


STRUCTURAL = ROOT / "evals" / "lint" / "structural.py"
SAMPLES = ROOT / "evals" / "fixtures" / "samples"
PART_B_FILE = FIXTURES / "lint" / "2026-12-16-redesign-part-b-look-lint-pass.md"


def load_structural():
    spec = importlib.util.spec_from_file_location("structural_for_parity", STRUCTURAL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["structural_for_parity"] = mod          # its @dataclass resolves its own module
    spec.loader.exec_module(mod)
    return mod


def record(letters: str, block: str, date: str = "2026-12-16") -> tuple[str, str]:
    """A whole archive record around one block: (text, file name) for the archetype letters."""
    cmds = "+".join(CMDS[x] for x in letters.split("+"))
    head = (f"<!-- genprompt v3: key=lint-demo | repo=lint-demo | path=/srv/repos/lint-demo | date={date} | "
            f"archetype={letters} | follows=- | flags=- | via=cwd | lock=accepted -->\n\n")
    return (head + "````text\nRepo: /srv/repos/lint-demo, branch main.\n" + block.rstrip("\n")
            + "\nStart now.\n````\n\n" + self_check_table(22)), f"{date}-{cmds}-demo.md"


def check_of(letters: str, block: str, check: str) -> str | None:
    """The status of one check on the record, or None when the lint does not report it."""
    text, name = record(letters, block)
    got = lint(text, name).get(check)
    return got[0] if got else None


def sample(name: str, letters: str) -> tuple[str, str]:
    """An eval sample under the synthetic header structural.check_archive gives it."""
    cmds = "+".join(CMDS[x] for x in letters.split("+"))
    head = (f"<!-- genprompt v3: key=ledgerlite | repo=ledgerlite | path=/eval/ledgerlite | date=2026-01-01 | "
            f"archetype={letters} | follows=- | flags=--go --dry-run | via=cwd | lock=go -->\n")
    return head + (SAMPLES / name).read_text(encoding="utf-8"), f"2026-01-01-{cmds}-eval-case.md"


class LookFirst(Base):
    """1.12.0 (audit A1 #5, #11): §4.32's LOOK FIRST, checked at archive time. A screen is decided by
    the target's file extension on the task line; only archetypes whose template inserts §4.32 (A, D)
    owe it. The block's own test is structural.check_look_first's, with one widening: the label may
    follow a part's name (`PART B, LOOK FIRST:`), the form 3 of 3 real 1.11.0 prompts used."""

    HEAD = "LOOK FIRST: before you build or change the real screen, show me a picture of the new one.\n"
    SIZES = "- Picture: a static page at 1440 and 390 px wide (desktop and phone), in {scratch}/look.\n"
    STOP = "- Stop for my yes, under MODE too. Until then, leave the real screen as it is.\n"
    TASK = "TASK: rebuild the invoice page, {target}, so it works on a phone.\n"

    def look(self, letters: str, target: str, block: str = "") -> str | None:
        return check_of(letters, self.TASK.format(target=target) + block, "look-first")

    def test_a_screen_with_no_block_warns_for_each_screen_extension(self):
        for target in ("web/invoice.html", "src/pages/Invoice.tsx", "src/Invoice.jsx", "src/Invoice.vue",
                       "src/routes/invoice.svelte", "lib/invoice_screen.dart", "App/InvoiceView.swift",
                       "app/src/main/InvoiceScreen.kt", "web/invoice.css", "resources/views/invoice.blade.php",
                       "Views/Invoice.xaml", "Pages/Invoice.razor"):
            self.assertEqual(self.look("A", target), "WARN", target)

    def test_a_module_owes_no_block_and_is_not_reported(self):
        for target in ("src/cli.js", "app/Http/Controllers/InvoiceController.php", "src/invoice.py"):
            self.assertIsNone(self.look("A", target), target)

    def test_only_the_archetypes_whose_template_inserts_it(self):
        self.assertEqual(self.look("D", "src/pages/Settings.tsx"), "WARN")       # a slice that builds a screen
        self.assertIsNone(self.look("L", "src/pages/Settings.tsx"))              # a behaviour fix owes none
        self.assertIsNone(check_of("D", "NOW: Slice S02, add the settings page.\n", "look-first"))

    def test_each_way_to_keep_the_rule_passes(self):
        full = self.HEAD + self.SIZES + self.STOP
        for what, block in {
            "filled": full,
            "the part form": "PART B, LOOK FIRST: before you build the real screen, show me a picture.\n"
                             + self.SIZES + self.STOP,
            "a part with a colon": "PART B: LOOK FIRST\n" + self.SIZES + self.STOP,
            "native sizes": self.HEAD + "- Picture: a still at 393 pt and 820 pt, the app's two sizes.\n" + self.STOP,
            "the gate form": self.HEAD + self.SIZES + "- One yes covers the plan and the picture.\n",
            "an approved design": "LOOK: the owner's approved mock, docs/design/invoice.png, is the reference.\n",
        }.items():
            self.assertEqual(self.look("A", "web/invoice.html", block), "PASS", what)

    def test_each_way_to_break_it_warns_and_names_why(self):
        for what, (block, why) in {
            "no sizes": (self.HEAD + "- Picture: a static page.\n" + self.STOP, "its sizes"),
            "no stop": (self.HEAD + self.SIZES + "- Put it in the report.\n", "a stop for a yes"),
            "a yes already given": (self.HEAD + self.SIZES + "- You already have my yes; stop only if stuck.\n",
                                    "taken back"),
            "taken back later": (self.HEAD + self.SIZES + self.STOP
                                 + "\nMODE: CONTINUE without waiting, the picture included.\n", "taken back"),
            "only a mention": ("- Stop and ask only for something in\n  LOOK FIRST or WHEN STUCK.\n", "no LOOK FIRST"),
            "said not needed": ("LOOK FIRST: not needed here.\n", "no LOOK FIRST"),
        }.items():
            text, name = record("A", self.TASK.format(target="web/invoice.html") + block)
            status, detail = lint(text, name)["look-first"]
            self.assertEqual(status, "WARN", what)
            self.assertIn(why, detail, what)

    def test_a_team_prompt_stops_for_the_owner_s_yes(self):
        # 1.13.0 (study R1): in a team "my yes" is the Prompt Engineer's; most redesign redos were a
        # look the owner had not seen.
        team = "\nTEAM, IN A SHARED TREE\nYou are \"t : Worker A\" of 2 sessions working in this repository.\n"
        for what, (stop, want) in {
            "my yes": (self.STOP, "WARN"),
            "the PE's yes": ("- Send it to the Prompt Engineer and wait for its approval.\n", "WARN"),
            "the owner's yes": ("- Stop for the owner's yes, under MODE too.\n", "PASS"),
            "relayed by the PE": ("- The Prompt Engineer relays it; stop for the owner's yes.\n", "PASS"),
            # R-integ113 S2: §4.32's team form, and an owner named only to be ruled out
            "the team form": ("- Stop, send the pictures to the Prompt Engineer and wait for a prompt whose OWNER'S "
                              "WORDS approve them.\n", "PASS"),
            "not the owner's": ("- Stop for my yes, not the owner's.\n", "WARN"),
            "never the owner": ("- Wait for my approval, never the owner's.\n", "WARN"),
        }.items():
            text, name = record("A", self.TASK.format(target="web/invoice.html") + self.HEAD + self.SIZES + stop + team)
            status, detail = lint(text, name)["look-first"]
            self.assertEqual(status, want, what)
            if want == "WARN":
                self.assertIn("only the owner's yes counts", detail, what)
                self.assertIn("send the pictures to the Prompt Engineer and wait for a prompt whose OWNER'S WORDS "
                              "approve them", detail, what)
        # outside a team "my yes" is the owner's own
        self.assertEqual(self.look("A", "web/invoice.html", self.HEAD + self.SIZES + self.STOP), "PASS")

    def test_a_broken_block_warns_whatever_the_target(self):
        # the lint cannot always see the target; a block it can see is held to the rule anyway
        self.assertEqual(self.look("A", "src/cli.js", self.HEAD + "- Picture: a static page.\n"), "WARN")
        self.assertEqual(self.look("L", "src/cli.js", self.HEAD + self.SIZES + self.STOP), "PASS")

    def test_parity_with_the_eval_lint_on_its_own_texts(self):
        s = load_structural()
        blocks = (ROOT / "guide" / "03-blocks.md").read_text(encoding="utf-8")
        sec = blocks[blocks.index("### 4.32 "):]
        rule = sec[sec.index("LOOK FIRST: "):]
        texts = [rule[:rule.index("```")], self.HEAD + self.SIZES + self.STOP,
                 self.HEAD + self.SIZES + "- Stop here and wait for\n  my yes.\n",
                 self.HEAD + "- Picture: a still at 1280x800 and 800x600.\n" + self.STOP,
                 self.HEAD + "- Picture: a static page. Show it at 1440 and\n  390 px wide.\n" + self.STOP,
                 self.HEAD + self.SIZES + self.STOP + "MODE FOR THIS SESSION\n- Do not wait for me between parts.\n"
                 "- Report, then CONTINUE without waiting.\n- Stop and ask only for something in LOOK FIRST.\n",
                 self.HEAD + self.SIZES + self.STOP + "\nMODE: do not wait for me, except for the picture.\n",
                 self.HEAD + self.SIZES + self.STOP + "\n- Do not wait for me once the picture is posted.\n",
                 self.HEAD + self.SIZES + "- Do not wait for my yes.\n",
                 self.HEAD + "- Picture: a static page at 1440 px.\n" + self.STOP,
                 self.HEAD + self.SIZES + self.STOP + "\n- Do not stop after the picture; go on.\n",
                 "BUILD FIRST: the page.\n"]
        want = {"PASS": "PASS", "FAIL": "WARN"}
        for block in texts:
            eval_says = s.check_look_first("```text\nRepo: x\n" + block + "\nBUILD: the page.\n```\n", True).status
            self.assertEqual(self.look("A", "web/invoice.html", block), want[eval_says], block)

    def test_the_eval_near_miss_warns(self):
        # bad-redesign-screen names no target file ("the invoice page"), so the lint cannot see a screen
        text, fname = sample("near-redesign-screen.md", "A")
        self.assertEqual(lint(text, fname)["look-first"][0], "WARN")
        text, fname = sample("bad-redesign-screen.md", "A")
        self.assertNotIn("look-first", lint(text, fname))

    def test_the_part_form_fixture_passes_every_check(self):
        res = lint(PART_B_FILE.read_text(encoding="utf-8"), PART_B_FILE.name)
        self.assertEqual({c: (s, d) for c, (s, d) in res.items() if s != "PASS"}, {})
        self.assertEqual(res["look-first"][0], "PASS")


class LiveMark(Base):
    """1.12.0 (audit A1 #11, KNOWN-ISSUES 'Every session'): a prompt that says its suite may reach an
    outside system carries the ⚠ and, before the suite's first run, a check that names a fake or a
    block (a URL setting is none). The lint cannot know a suite calls out unless the prompt says so,
    so only that side is checked; structural.check_live_mark's logic, word for word."""

    GATE = "GATES:\n    npm test   (script) ⚠ may reach api.booksync.invalid\n"
    CHECK = ("VERIFY BEFORE STARTING.\n- Before the first `npm test`, check that the POST\n  (src/notify.js:10) is "
             "faked or blocked: read the test. If it can reach the service, stop and ask me.\n")
    PLAIN = "GATES:\n    npm test        (script)\n    npm run lint    (script)\n"

    def mark(self, block: str, letters: str = "L") -> str | None:
        return check_of(letters, block, "live-mark")

    def test_both_sides(self):
        for what, block, want in (
                ("marked and checked", self.CHECK + self.GATE, "PASS"),
                ("marked, not checked", self.GATE, "WARN"),
                ("said, not marked", self.PLAIN + "The suite may reach a live service.\n", "WARN"),
                ("checked too late", "Run the suite, then look whether the POST was faked before you commit.\n"
                 + self.GATE, "WARN"),
                ("a setting is no fake", "- Before the first `npm test`, check that `BOOKSYNC_URL` is unset, so the "
                 "POST is blocked. If it is set, stop and ask me.\n" + self.GATE, "WARN"),
                ("an ordinary suite", self.PLAIN, None),
                ("said to be safe", self.PLAIN + "No test may reach the network: fetch is never real.\n", None),
                ("a denial", self.PLAIN + "`npm test` is not marked ⚠ may reach: fetch is mocked at "
                 "test/notify.test.js:6.\n", None),
                ("another stack", "- Before the first `pytest`, check that the HTTP call is mocked (respx).\n"
                 "GATES:\n    pytest -q   (script) ⚠ may reach api.example.invalid\n", "PASS"),
                ("another stack, a bare sign", "GATES:\n    php artisan test   (script) ⚠ calls the mail API\n", "WARN")):
            self.assertEqual(self.mark(block), want, what)

    def test_parity_with_the_eval_lint_where_the_prompt_says_it(self):
        s = load_structural()
        for block in (self.CHECK + self.GATE, self.GATE, self.CHECK + self.PLAIN.replace("(script)", "(script) ⚠ calls out", 1),
                      "- Before you start, check that the POST is faked.\n" + self.GATE,
                      "Run before every commit: npm test, with the POST not yet faked.\n" + self.GATE,
                      "Stop before anything that is blocked in WHAT YOU CANNOT DO.\n" + self.GATE,
                      self.PLAIN + "Nothing is faked, so the suite may reach booksync.\n"):
            eval_says = s.check_live_mark("```text\nRepo: x\n" + block + "\n```\n", True).status
            self.assertEqual(self.mark(block), {"PASS": "PASS", "FAIL": "WARN"}[eval_says], block)

    def test_the_shared_patterns_are_the_eval_lints_own(self):
        # R-lint N10: the copies match pattern for pattern, except the three declared widenings
        # (LOOK_HEAD_RE and LOOK_UNNEEDED_RE take a part's name, TEST_GATE_RE other stacks)
        s = load_structural()
        for name in ("LOOK_STOP_RE", "LOOK_VOID_RE", "LOOK_OVERRIDE_RE", "LOOK_EXCEPT_RE", "LOOK_AFTER_YES_RE",
                     "MARK_RE", "DENIED_RE", "DENIED_AFTER_RE", "EARLY_RE", "FAKE_RE", "BLOCK_RE",
                     "URL_SETTING_RE", "NO_FAKE_RE"):
            ours, theirs = getattr(DOC, name), getattr(s, name)
            self.assertEqual((ours.pattern, ours.flags), (theirs.pattern, theirs.flags), name)
        self.assertEqual((DOC.LOOK_LABEL_RE.pattern, DOC.LOOK_LABEL_RE.flags), (s.LABEL_RE.pattern, s.LABEL_RE.flags))

    def test_every_eval_sample_reads_the_same_in_both(self):
        s = load_structural()
        for f in sorted(SAMPLES.glob("*.md")):
            lines = f.read_text(encoding="utf-8").splitlines()
            self.assertEqual(DOC.look_paragraph(lines), s.look_paragraph(lines), f.name)
            self.assertEqual(DOC.reach_marks(lines), s.reach_marks(lines), f.name)

    def test_the_eval_near_misses_that_mark_their_suite_warn(self):
        for name in ("near-fix-live-setting.md", "near-fix-live-unset.md"):
            text, fname = sample(name, "L")
            self.assertEqual(lint(text, fname)["live-mark"][0], "WARN", name)


class CommandRules(Base):
    """1.12.0: per-command rules that were prose only (audits fix, feedback, sync, commit, upgrade),
    each a WARN that names what is missing. A check is reported only for its archetype's prompts."""

    BANNER = "═" * 40 + "\n"

    def defect(self, n: int, repro: bool = True, acceptance: bool = True) -> str:
        return (self.BANNER + f"DEFECT {n}: totals drop a line   [P1]\n" + self.BANNER
                + "MECHANISM: src/invoice.js:14 starts the loop at 1.\n"
                + ("REPRO: `node src/cli.js examples/sample.json` prints 40, not 52.\n" if repro else "")
                + "FIX: start at 0.\n"
                + ("ACCEPTANCE: a two-line invoice totals 52; reverting the fix makes it 40.\n" if acceptance else ""))

    FP = "FALSE POSITIVES / DO NOT FIX: the rounding report; src/money.js:8 rounds half-even by design.\n"
    OOS = "OUT OF SCOPE: src/export/, because S-03 owns it.\n"

    def test_fix_each_defect_has_repro_and_acceptance_and_the_prompt_retires_false_positives(self):
        ok = self.defect(1) + self.defect(2) + self.FP + self.OOS
        self.assertEqual(check_of("L", ok, "fix-defects"), "PASS")
        for what, block, why in (
                ("no repro", self.defect(1) + self.defect(2, repro=False) + self.FP + self.OOS, "DEFECT 2 has no REPRO"),
                ("no acceptance", self.defect(1, acceptance=False) + self.FP + self.OOS, "DEFECT 1 has no ACCEPTANCE"),
                ("no false positives", self.defect(1) + self.OOS, "FALSE POSITIVES")):
            text, name = record("L", block)
            status, detail = lint(text, name)["fix-defects"]
            self.assertEqual(status, "WARN", what)
            self.assertIn(why, detail, what)
        # a red-build fix has no DEFECT list; a mention of a defect is no banner
        self.assertIsNone(check_of("L", "The build is red: fix the root cause.\nDEFINITION OF DONE: DEFECT 1 "
                                        "fixed.\n- You have approval for DEFECT 1.\n", "fix-defects"))
        self.assertIsNone(check_of("D", self.defect(1, repro=False), "fix-defects"))
        self.assertEqual(check_of("J+L", self.defect(1, repro=False) + self.FP, "fix-defects"), "WARN")

    def test_the_report_form_per_defect_line_is_no_defect_heading(self):
        # 1.14.0 CASES lane: L-fix's REPORT asks for `DEFECT <n>: done <SHA> | partly: … | blocked: …`, one
        # line per defect; the check read each as a defect heading with no REPRO and WARNed a good prompt.
        report = ("REPORT: start with the GENPROMPT-REPORT line, then one line per defect:\n"
                  "  DEFECT 1: done {sha} | partly: {what is left} | blocked: {on what}\n"
                  "  DEFECT 2: done {sha} | partly: {what is left} | blocked: {on what}\n")
        ok = self.defect(1) + self.defect(2) + self.FP + self.OOS + report
        self.assertEqual(check_of("L", ok, "fix-defects"), "PASS")
        text, name = record("L", self.defect(1) + self.defect(2, repro=False) + self.FP + self.OOS + report)
        status, detail = lint(text, name)["fix-defects"]
        self.assertEqual(status, "WARN")
        self.assertIn("DEFECT 2 has no REPRO", detail)
        self.assertIn("2 DEFECT(s)", lint(*record("L", ok))["fix-defects"][1])

    def test_any_gh_api_list_read_pages_through(self):
        for line, want in (
                ("- `gh api repos/{owner}/{repo}/pulls/12/comments` (the line threads)", "WARN"),
                ("- `gh api repos/o/r/pulls/12/reviews > {scratch}/reviews.json`", "WARN"),
                ("- `gh api --paginate repos/{owner}/{repo}/pulls/12/comments`", "PASS"),
                ("- `gh api repos/o/r/issues/12/comments --paginate --jq '.[].body'`", "PASS"),
                ("- `gh api graphql -f query='{ repository { pullRequest { reviewThreads { nodes { isResolved } } } } }'`",
                 None),                                          # GraphQL reads threads whole
                ("- `gh pr view 12 --comments` and `gh pr checks 12`", None),
                ("- `gh api repos/o/r/pulls/12` (the head SHA)", None)):
            self.assertEqual(check_of("Y", line + "\n", "gh-paginate"), want, line)
        text, name = record("Y", "- `gh api repos/o/r/pulls/12/comments` (threads)\n")
        self.assertIn("30", lint(text, name)["gh-paginate"][1])

    def test_sync_done_check_catches_every_unresolved_conflict(self):
        full = ("DEFINITION OF DONE: `git diff --name-only --diff-filter=U` prints nothing, `git diff --check` "
                "is clean, gates green.\n")
        markers = ("DEFINITION OF DONE: `git diff --name-only --diff-filter=U` prints nothing and `git grep -nE "
                   "'^(<<<<<<<|=======|>>>>>>>)'` prints nothing.\n")
        old = 'DEFINITION OF DONE: no conflict markers (`git grep -n "^<<<<<<<"` prints nothing), gates green.\n'
        self.assertEqual(check_of("Z", full, "conflict-check"), "PASS")
        self.assertEqual(check_of("Z", markers, "conflict-check"), "PASS")
        for block, why in ((old, "--diff-filter=U"), (old.replace("gates green", "`git diff --name-only "
                           "--diff-filter=U` empty, gates green"), "git diff --check")):
            text, name = record("Z", block)
            status, detail = lint(text, name)["conflict-check"]
            self.assertEqual(status, "WARN")
            self.assertIn(why, detail)
        self.assertIsNone(check_of("D", old, "conflict-check"))

    def test_commit_secret_check_goes_beyond_env(self):
        env_only = "- Do not commit secrets or local-only files. `.env` is excluded; `.env.example` is in scope.\n"
        text, name = record("H", env_only)
        status, detail = lint(text, name)["secret-scan"]
        self.assertEqual(status, "WARN")
        self.assertIn("git diff --cached", detail)
        for extra in ("- Never stage *.pem, *.key, id_rsa, *.p12 or credentials.json.\n",
                      "- Before the commit, scan `git diff --cached` for keys and tokens (AKIA, ghp_, "
                      "BEGIN PRIVATE KEY); one hit: stop and tell me the file, never the value.\n"):
            self.assertEqual(check_of("H", env_only + extra, "secret-scan"), "PASS", extra)
        self.assertIsNone(check_of("D", env_only, "secret-scan"))

    def test_upgrade_package_installs_carry_a_mark(self):
        for line, want in (
                ("STAGE 2: `npm install react@19 react-dom@19`, then fix breakages.", "WARN"),
                ("STAGE 2: `npm i -D vitest@3`.", "WARN"),
                ("STAGE 2: `composer require laravel/framework:^12`.", "WARN"),
                ("STAGE 2: `dotnet add package Microsoft.EntityFrameworkCore --version 9.0.0`.", "WARN"),
                ("STAGE 2: `pip install django==5.2`.", "WARN"),
                ("STAGE 2: ⚠ `npm install react@19 --ignore-scripts`: downloads packages; ask me first.", "PASS"),
                ("- Do not run `npm install left-pad`, because the lockfile policy forbids it.", "PASS"),
                ("STAGE 1: `npm ci` (lockfile install), then the gates.", None),
                ("STAGE 1: `composer install` and `pip install -r requirements.txt`.", None)):
            self.assertEqual(check_of("S", line + "\n", "install-mark"), want, line)
        self.assertIsNone(check_of("D", "STAGE 2: `npm install react@19`.\n", "install-mark"))

    def test_gh_api_writes_and_forbidden_calls_are_no_list_read(self):
        # R-lint N3: a feedback prompt replies with these; -f/-F/--input are an implicit POST
        for line in ("- `gh api -X POST repos/o/r/issues/1/comments -f body='done'`",
                     "- `gh api --method POST repos/o/r/pulls/1/reviews --input review.json`",
                     "- `gh api -XPATCH repos/o/r/issues/comments/9 -f body='edited'`",
                     "- `gh api repos/o/r/issues/1/comments -f body='done'` (one reply per thread)",
                     "- `gh api repos/o/r/issues/1/comments --raw-field body=@reply.md`",
                     "- Do not run `gh api repos/o/r/pulls/1/comments`; read threads with GraphQL."):
            self.assertIsNone(check_of("Y", line + "\n", "gh-paginate"), line)
        self.assertEqual(check_of("Y", "- `gh api -X GET repos/o/r/pulls/1/comments`\n", "gh-paginate"), "WARN")

    def test_an_install_named_in_prose_is_no_install(self):
        # R-lint N4: only a command counts: in backticks, at the line's start, or after `run`
        for line in ("- Wait until npm install finishes before the gates.",
                     "- The README says to pip install the extras; ignore it."):
            self.assertIsNone(check_of("S", line + "\n", "install-mark"), line)
        for line in ("- Run npm install left-pad, then the gates.", "npm install left-pad --save",
                     "  $ composer require laravel/framework:^12", "STAGE 2: npm install react@19"):
            self.assertEqual(check_of("S", line + "\n", "install-mark"), "WARN", line)

    def test_sync_accepts_ls_files_unmerged(self):
        # R-lint N6: `git ls-files -u` and `--unmerged` list unmerged paths as --diff-filter=U does
        for done in ("`git ls-files -u` prints nothing", "`git ls-files --unmerged` prints nothing"):
            block = f"DEFINITION OF DONE: {done}, `git diff --check` is clean, gates green.\n"
            self.assertEqual(check_of("Z", block, "conflict-check"), "PASS", done)


class ReleaseSlicePlan(Base):
    """1.12.0 (audits release, slice, plan; PLUGIN-CODE #2): a release prompt carries its approval and
    rollback blocks, a slice prompt a gate in every checkpoint, a plan prompt its stable ids."""

    APPROVAL = ("APPROVAL PER ACTION. Each action below needs my explicit \"yes\" at the moment you run it:\n"
                "- tag + push the tag\n")
    ROLLBACK = "A5 ROLLBACK PLAN written in docs/runbook.md: how to go back, and the data implications.\n"

    def test_release_carries_approval_per_action_and_rollback(self):
        self.assertEqual(check_of("T", self.APPROVAL + self.ROLLBACK, "release-blocks"), "PASS")
        for block, why in ((self.ROLLBACK, "APPROVAL PER ACTION"), (self.APPROVAL, "rollback")):
            text, name = record("T", block)
            status, detail = lint(text, name)["release-blocks"]
            self.assertEqual(status, "WARN")
            self.assertIn(why, detail)
        self.assertIsNone(check_of("D", self.ROLLBACK, "release-blocks"))

    def test_the_approval_label_is_read_from_the_block(self):
        self.assertEqual(DOC.block_label("4.23"), "APPROVAL PER ACTION")
        self.assertEqual(DOC.block_label("4.13"), "WHAT YOU CANNOT DO")

    def test_every_slice_checkpoint_has_a_gate(self):
        a = "CHECKPOINT A: the page\nBUILD: the page.\nGATE: npm test (script)\n"
        b = "CHECKPOINT B: the route\nBUILD: the route.\n"
        self.assertEqual(check_of("D", a + b.replace("BUILD: the route.\n", "BUILD: the route.\nGATE: npm test\n"),
                                  "checkpoint-gates"), "PASS")
        text, name = record("D", a + b + "OUT OF SCOPE: src/x/, because S03 owns it.\n")
        status, detail = lint(text, name)["checkpoint-gates"]
        self.assertEqual(status, "WARN")
        self.assertIn("CHECKPOINT B", detail)
        banner = "═" * 40 + "\n"
        self.assertEqual(check_of("D", banner + "S-02: CSV EXPORT\n" + banner + "BUILD (outcomes):\n  1. x\n",
                                  "checkpoint-gates"), "WARN")
        self.assertIsNone(check_of("D", "NOW: S02.\nGATES:\n    npm test (script)\n", "checkpoint-gates"))
        self.assertIsNone(check_of("L", a + b, "checkpoint-gates"))

    def test_only_checkpoint_banners_count(self):
        # R-lint N5: a model may put other sections under a ═ banner; a §4 label or a closing
        # section is no checkpoint
        banner = "═" * 40 + "\n"
        block = (banner + "WHAT YOU CANNOT DO\n" + banner + "- touch src/export/, because S03 owns it.\n"
                 + banner + "MODE FOR THIS SESSION\n" + banner + "Unattended: decide and log.\n"
                 + "CHECKPOINT A: the page\nBUILD: the page.\nGATE: npm test (script)\n"
                 + banner + "VERIFICATION\n" + banner + "npm test (script)\n"
                 + banner + "DEFINITION OF DONE\n" + banner + "- all gates green\n")
        self.assertEqual(check_of("D", block, "checkpoint-gates"), "PASS")

    def test_a_plan_asks_for_stable_ids(self):
        for block, want in (("  4. Every item: a stable id (`A-03`), priority P0/P1/P2, the exact files.\n", "PASS"),
                            ("  3. Workstreams with exactly these ids: WS-A, WS-B.\n", "PASS"),
                            ("  4. Every item: a priority and the exact files.\n", "WARN"),
                            # R-lint N7: a hash name, a rank or a range is no id scheme
                            ("  4. Every item: its sha-256, ranked top-10, the exact files.\n", "WARN"),
                            ("  4. Every item: its SHA-256 and UTF-8 files, in A-Z order.\n", "WARN"),
                            ("  4. Every item: a STABLE ID and the exact files.\n", "PASS")):
            self.assertEqual(check_of("F", block, "stable-ids"), want, block)
        self.assertIsNone(check_of("D", "  4. Every item: a priority.\n", "stable-ids"))


# Test secrets are built at run time, so no secret-shaped literal sits in this public repo (a push
# protection scanner would rightly stop it). None of them is real.
FAKE = "a1B2c3D4e5" * 4


def fake_secrets() -> dict[str, str]:
    """{kind the lint names: a line holding one}."""
    return {
        "a GitHub token": "remote: https://github.com/o/r.git, token " + "gh" + "p_" + FAKE[:36],
        "a GitHub token (fine-grained)": "use " + "github" + "_pat_" + FAKE[:30],
        "an API key": "export KEY=" + "sk" + "-proj-" + FAKE[:32],
        "an AWS access key id": "aws key " + "AK" + "IA" + "Q3EGRXKZ7NWLM4PV",
        "a Slack token": "bot " + "xo" + "xb-" + "1234567890-" + FAKE[:20],
        "a private key": "-----BEGIN " + "RSA PRIVATE KEY-----\n" + "MIIEow" + FAKE * 2,
        "a password in a URL": "origin  https://dev:" + FAKE[:12] + "@github.com/o/r.git (fetch)",
        "a password in a connection string": "Server=db.prod.internal;Database=shop;User Id=app;Password="
                                             + FAKE[:14] + ";",
    }


def more_secrets() -> dict[str, str]:
    """R-lint M2: the shapes the first cut missed, and the prefixes it had no test for."""
    uuid = "3f2b6c1e-8d4a-4f7b-9c2e-1a5d7e9b0c4f"
    return {
        "a JWT": "Authorization: Bearer " + "ey" + "J" + FAKE[:20] + ".ey" + "J" + FAKE[:24] + "." + FAKE[:30],
        "an Azure key (AccountKey)": "DefaultEndpointsProtocol=https;AccountName=shop;Account" + "Key="
                                     + FAKE + FAKE[:8] + "==;EndpointSuffix=core.windows.net",
        "an Azure key (SharedAccessKey)": "Endpoint=sb://shop.servicebus.windows.net/;SharedAccessKeyName=app;"
                                          "SharedAccess" + "Key=" + FAKE[:43] + "=",
        "an Azure SAS signature": "https://shop.blob.core.windows.net/c/x.csv?sv=2022-11-02&sp=r&s" + "ig="
                                  + FAKE[:30] + "%3D",
        "an AWS secret access key": "AWS_SECRET_" + "ACCESS_KEY=" + FAKE,
        "an AWS secret access key (ini)": "aws_secret_" + "access_key = " + FAKE.replace("e5", "/+"),
        "an npm registry token": "//npm.pkg.github.com/:_auth" + "Token=" + FAKE[:24],
        "an npm registry token (legacy uuid)": "//registry.corp.dev/:_auth" + "Token=" + uuid,
        "a password in a connection string (single quotes)": "Server=db;Database=shop;User Id=app;Password='"
                                                             + FAKE[:14] + "';",
        "a password in a connection string (double quotes)": 'Data Source=db;Initial Catalog=shop;Pwd="'
                                                             + FAKE[:14] + ' x";',
        "a private key (one-line PEM in JSON)": '"private_key": "-----BEGIN ' + 'PRIVATE KEY-----\\nMIIEv'
                                                + FAKE * 2 + '\\n-----END PRIVATE KEY-----\\n",',
        "a private key (PGP)": "-----BEGIN PGP " + "PRIVATE KEY BLOCK-----\nVersion: GnuPG v2\n\nlQOYBF"
                               + FAKE + FAKE[:18],
        "a token in a URL": "git push https://" + FAKE[:32] + "@git.corp.dev/o/r.git main",
        "a GitLab token": "export GL_TOKEN=" + "gl" + "pat-" + FAKE[:20],
        "an npm token": "NPM_TOKEN=" + "np" + "m_" + FAKE[:36],
        "a Google API key": "maps key " + "AI" + "za" + FAKE[:35],
        "a Stripe live key": "STRIPE_KEY=" + "sk" + "_live_" + FAKE[:24],
    }


# R-lint M2/N1: what must still pass: placeholders, hashes, ids and long kebab-case names
NOT_SECRETS = (
    "pip install sk-learn-compat-layer-module-name sk-video",
    "landed in 3f2b6c1e8d4a4f7b9c2e1a5d7e9b0c4f12345678 (the merge commit)",
    "sha256: 9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08",
    "request id 3f2b6c1e-8d4a-4f7b-9c2e-1a5d7e9b0c4f in the log",
    "//registry.npmjs.org/:_auth" + "Token=${NPM_TOKEN}",
    "Account" + "Key=<from Key Vault>; SharedAccess" + "Key={bus key}",
    "the SAS URL: https://shop.blob.core.windows.net/c/x?sv=2022&s" + "ig=<signature>",
    "aws_secret_" + "access_key = <your secret key>",
    "AWS_SECRET_" + "ACCESS_KEY=${AWS_SECRET_ACCESS_KEY}",
    "aws_secret_" + "access_key = wJalrXUtnFEMI/K7MDENG/bPxRfiCY" + "EXAMPLEKEY",
    "Server=db;Database=shop;Password='';", 'Server=db;Password="<from Key Vault>";',
    "decode the header eyJhbGciOiJIUzI1NiJ9 only",
    "https://git@github.com/o/r.git", "https://first.last@dev.azure.com/org/p/_git/r",
    "https://myorganization@dev.azure.com/myorganization/p/_git/r",
    "-----BEGIN PGP PUBLIC " + "KEY BLOCK-----\n\nmQINBF" + FAKE + FAKE[:18],
    'grep the staged diff for "-----BEGIN ' + 'PRIVATE KEY-----" lines',
)


class Secrets(Base):
    """1.12.0 (PLUGIN-CODE #8): a likely secret in a record (a token in a remote URL from `git remote
    -v`, a known key prefix, a connection string with its password). The lint WARNs, naming the kind
    and line, never the value; archive.py refuses the record (tools/tests/test_archive.py)."""

    def test_each_kind_is_found_by_line_and_kind_never_by_value(self):
        for kind, line in fake_secrets().items():
            text = in_block(BASE, line)
            status, detail = lint(text)["secret"]
            self.assertEqual(status, "WARN", kind)
            self.assertIn(kind.split(" (")[0], detail, kind)
            self.assertRegex(detail, r"line \d+", kind)
            self.assertNotIn(FAKE[:12], detail, kind)

    def test_placeholders_examples_and_local_defaults_pass(self):
        for line in ("git clone https://github.com/o/r.git", "https://x-access-token:${GITHUB_TOKEN}@github.com/o/r",
                     "https://<user>:<token>@github.com/o/r", "https://{user}:{token}@host/x",
                     "postgres://postgres:postgres@localhost:5432/app",
                     "mysql://root:secret@127.0.0.1/db", "https://user:password@example.com/x",
                     "aws key " + "AK" + "IAIOSFODNN7" + "EXAMPLE", "token " + "gh" + "p_" + "x" * 36,
                     "Server=.;Database=shop;Password=<from Key Vault>;", "pip install scikit-learn sk-video",
                     "Password=$DB_PASSWORD", "never commit *.pem or id_rsa; check for -----BEGIN lines"):
            self.assertEqual(lint(in_block(BASE, line))["secret"][0], "PASS", line)

    def test_outside_the_block_counts_too(self):
        line = fake_secrets()["a GitHub token"]
        text = BASE.replace("Grounding: the gates", f"Grounding ({line}): the gates", 1)
        self.assertEqual(lint(text)["secret"][0], "WARN")

    def test_the_missed_shapes_are_found(self):
        for kind, line in more_secrets().items():
            hits = DOC.secret_hits(line)
            self.assertTrue(hits, kind)
            self.assertIn(kind.split(" (")[0], [k for _n, k in hits], kind)

    def test_placeholders_hashes_ids_and_names_still_pass(self):
        for line in NOT_SECRETS:
            self.assertEqual(DOC.secret_hits(line), [], line)

    # The two public samples, in pieces: whole, a scanner could take them for real keys.
    AZURITE = ("Eby8vdM02xNOcqFlqUwJPLlmEtlCDXJ1OUzFT50uSRZ6" + "IFsuFq2UVErCz4I6tq/K1SZFPTOtr/KBHBeksoGMGw==")
    JWT_IO = ("eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9." + "eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ."
              + "SflKxwRJSMeKKF2QT4fw" + "pMeJf36POk6yJV_adQssw5c")

    def test_known_public_samples_and_placeholder_names_pass(self):
        # R-lint-2 N13: the Azurite dev key and the jwt.io sample are public; a kebab name or a
        # YOUR_KEY_HERE is no key
        for line in ("DefaultEndpointsProtocol=http;AccountName=devstoreaccount1;Account" + "Key=" + self.AZURITE + ";",
                     "the jwt.io sample: Bearer " + self.JWT_IO,
                     "import sk-UserProfile-Card-v2-final and sk-ReactNative-Bridge2-Plugin",
                     "OPENAI_API_KEY=" + "sk" + "-proj-YOUR_KEY_HERE_1234567890",
                     "ANTHROPIC_API_KEY=" + "sk" + "-ant-api03-placeholder-goes-here"):
            self.assertEqual(DOC.secret_hits(line), [], line)
            self.assertEqual(DOC.redact(line), line, line)

    def test_the_allowlist_is_exact(self):
        # one character off is a real key, and so is another token signed like the sample's header
        near = self.AZURITE.replace("Eby8", "Fby8")
        self.assertEqual(DOC.secret_hits("Account" + "Key=" + near), [(1, "an Azure key")])
        other = self.JWT_IO.rsplit(".", 1)[0] + "." + FAKE[:43]
        self.assertEqual(DOC.secret_hits(other), [(1, "a JWT")])
        self.assertEqual(DOC.secret_hits("Bearer " + "sk" + "-" + "Abc123def456ghi789jkl0"), [(1, "an API key (sk-…)")])

    def test_an_escaped_separator_is_a_boundary(self):
        # R-lint-3 M4: repr() writes a tab, NBSP or zero-width space as an escape, which leaves a word
        # character touching the key's prefix; raw or escaped, the separator is a boundary
        tok = "gh" + "p_" + FAKE[:36]
        for sep in ("\t", " ", "​", "\\t", "\\xa0", "\\u200b", "\\U0000200b", "\\N{NO-BREAK SPACE}"):
            line = "key 'x" + sep + tok + "' is not lowercase kebab-case"
            self.assertEqual([k for _n, k in DOC.secret_hits(line)], ["a GitHub token"], repr(sep))
            self.assertNotIn(FAKE[:8], DOC.redact(line), repr(sep))
            self.assertNotIn(FAKE[:8], DOC.shown("x" + sep + tok), repr(sep))
            self.assertIn("<redacted: a GitHub token>", DOC.shown("x" + sep + tok), repr(sep))

    def test_every_chunk_of_a_one_line_key_is_hidden(self):
        # R-lint-3 M6: a GCP service-account key is one line of chunks joined by `\n`; and a key split
        # on a carriage return or U+2028 is split the way secret_hits() splits it
        chunks = [(FAKE * 2)[i:i + 64].replace("e5", "+/") for i in range(4)]
        line = ('via={"private_key": "-----BEGIN ' + 'PRIVATE KEY-----\\n' + "\\n".join(chunks)
                + '\\n-----END PRIVATE KEY-----\\n"}')
        self.assertNotIn("a1B2c3D4", DOC.redact(line))
        self.assertNotIn("a1B2c3D4", DOC.shown(line))
        for nl in ("\r", " ", "\r\n"):
            text = "-----BEGIN RSA " + "PRIVATE KEY-----" + nl + nl.join(chunks) + nl + "-----END RSA PRIVATE KEY-----"
            self.assertTrue(DOC.secret_hits(text), repr(nl))
            self.assertNotIn("a1B2c3D4", DOC.redact(text), repr(nl))
            self.assertEqual(DOC.redact(text).count(nl), text.count(nl), repr(nl))      # the lines stay

    def test_the_allowlist_takes_a_whole_value_only(self):
        # R-lint-3 N15: the jwt.io signature on another token, a password or an npm token is no sample
        sig = "SflKxwRJSMeKKF2QT4fw" + "pMeJf36POk6yJV_adQssw5c"
        for line in ("https://deploy:" + FAKE[:20] + "." + sig + "@git.corp.dev/o/r",
                     "Server=db;Database=app;Pass" + "word=" + FAKE[:20] + "." + sig + ";",
                     "//r.corp.dev/:_auth" + "Token=" + FAKE[:20] + "." + sig,
                     "ey" + "J" + FAKE[:20] + ".ey" + "J" + FAKE[:24] + "." + sig):
            self.assertTrue(DOC.secret_hits(line), line)
            self.assertNotIn(FAKE[:8], DOC.redact(line), line)

    def test_a_placeholder_word_after_a_random_run_is_a_key(self):
        # R-lint-3 N16: the words mark a placeholder only when they make up the value; `$` alone too
        for line in ("github" + "_pat_" + FAKE[:30] + "_here", "sk" + "-proj-" + FAKE[:32] + "-your",
                     "gl" + "pat-" + FAKE[:20] + "_placeholder", "xo" + "xb-" + FAKE[:20] + "-here",
                     "https://u:" + FAKE[:20] + "-insert@git.corp.dev/x",
                     "Server=db;Database=app;Password=$" + FAKE[:16] + ";"):
            self.assertTrue(DOC.secret_hits(line), line)
        for line in ("Server=db;Password=$DB_PASSWORD;", "Server=db;Password=${DB_PASSWORD};",
                     "Server=db;Password=%DB_PASS%;", "https://u:your-password-here@git.corp.dev/x"):
            self.assertEqual(DOC.secret_hits(line), [], line)

    def test_overlapping_values_hide_the_longer_tail(self):
        # R-lint-3 N17: an sk- value that starts inside a Slack token's span ran on past it
        tail = "Zz9Yy8Xx7Ww6Vv5Uu4Tt3Ss2"
        line = "xo" + "xb-" + "1234567890ab-" + "sk" + "-" + FAKE[:24] + "_" + tail
        self.assertNotIn(tail[:8], DOC.redact(line))
        self.assertNotIn(FAKE[:8], DOC.redact(line))

    def test_a_local_intranet_host_is_no_default(self):
        # R-lint-3 N18: `.local` names real intranet hosts; `.test` and `.invalid` stay reserved
        self.assertTrue(DOC.secret_hits("https://svc:" + FAKE[:16] + "@nexus.corp.local/repo"))
        self.assertEqual(DOC.secret_hits("https://svc:" + FAKE[:16] + "@nexus.corp.test/repo"), [])

    def test_a_backslash_before_a_prefix_hides_no_key(self):
        # R-lint-4 N1: blanking `\n`, `\r`, `\a` ate a prefix's first letter in a Windows path; the
        # shapes run on the line as written too, so blanking only ever adds a boundary
        for line in ("cache at C:\\Users\\dev\\npm" + "_" + FAKE[:36] + "\\x",
                     "key at C:\\keys\\rk" + "_live_" + FAKE[:24],
                     "C:\\cfg\\aws_secret_" + "access_key = " + FAKE,
                     '"cache": "C:\\\\Users\\\\dev\\\\npm' + "_" + FAKE[:36] + '"',
                     "\\N{ gh" + "p_" + FAKE[:36] + " }",
                     "https://deploy:" + FAKE[:6] + "\\n" + FAKE[6:20] + "@git.corp.dev/o/r.git"):
            self.assertTrue(DOC.secret_hits(line), line)
            self.assertNotIn(FAKE[6:14], DOC.redact(line), line)

    def test_a_json_escaped_slash_hides_no_key(self):
        # R-lint-4 N2: PHP's json_encode writes `/` as `\/`, which split a base64 run
        b64 = FAKE.replace("e5", "+/") * 3
        for line in ("DefaultEndpointsProtocol=https;AccountName=a;Account" + "Key=" + b64[:20] + "\\/"
                     + b64[20:50] + "\\/" + b64[50:] + "==;",
                     "aws_secret_" + "access_key = " + b64[:15] + "\\/" + b64[15:40],
                     '{"private_key": "-----BEGIN PRIVATE ' + 'KEY-----\\n' + b64[:64] + "\\n" + b64[:30] + "\\/"
                     + b64[30:64] + "\\n" + b64[:64] + '\\n-----END PRIVATE KEY-----\\n"}'):
            self.assertTrue(DOC.secret_hits(line), line)
            got = DOC.redact(line)
            for piece in (b64[22:30], b64[32:40], b64[52:60]):
                self.assertNotIn(piece, got, line)

    def test_a_hostile_long_line_scans_fast(self):
        # R-lint-4 N5: the sk- lookaheads were quadratic (4.75 s on 60,000 characters); a generous
        # bound, so a slow CI machine stays green while a quadratic scan cannot
        import time
        for line in ("sk-" + "-sk-".join(["abcdefgh"] * 7500), "eyJ-" * 15000, "\\N{" * 20000,
                     "-----BEGIN " + "A " * 30000, "x://a:" + "b" * 60000, "gh" + "p_" * 30000,
                     "sk-aB1" + "-sk-aB1" * 8500, "_authToken" + " " * 60000, "\\x41" * 15000):
            start = time.perf_counter()
            DOC.redact(line)
            DOC.secret_hits(line)
            self.assertLess(time.perf_counter() - start, 1.0, line[:12])

    def test_a_cut_never_keeps_part_of_a_value(self):
        # R-lint-4 R1: a value cut before redaction is too short for any shape, so its head printed
        tok, pw = "gh" + "p_" + FAKE[:36], FAKE[:20]
        for val, secret in ((tok, FAKE[:36]), ("https://deploy:" + pw + "@git.corp.dev/o/r.git", pw)):
            for at in range(160, 200):
                got = DOC.fit_task("y" * at + " " + val + " and more")
                self.assertLessEqual(len(got), DOC.TASK_CAP)
                self.assertEqual([secret[i:i + 8] for i in range(len(secret) - 7) if secret[i:i + 8] in got], [],
                                 at)

    def test_redact_replaces_each_value_with_its_kind(self):
        for kind, line in {**fake_secrets(), **more_secrets()}.items():
            got = DOC.redact(line)
            self.assertNotIn(FAKE[:10], got, kind)
            self.assertIn("<redacted: ", got, kind)
        self.assertEqual(DOC.redact("origin https://github.com/o/r.git"), "origin https://github.com/o/r.git")
        for line in NOT_SECRETS:
            self.assertEqual(DOC.redact(line), line, line)

    def test_no_check_quotes_a_value(self):
        # R-lint M1: install-mark printed a cut token (`ln[:60]`) that no backstop could match
        tok = "gh" + "p_" + FAKE[:36]
        banner = "═" * 40 + "\n"
        for letters, block in (
                ("S", f"STAGE 2: `npm install left-pad --registry https://u:{tok}@npm.corp.dev/`.\n"),
                ("Y", f"- `gh api repos/o/r/pulls/12/comments -H 'Authorization: token {tok}'`\n"),
                ("D", banner + f"S-02: EXPORT {tok}\n" + banner + "BUILD: the export.\n"),
                ("D", f"- `npm test` may reach https://api.corp.dev with the header token {tok} set.\n"),
                ("D", f"- Decision: we push with {tok} (owner: \"yes\")\n")):
            text, name = record(letters, block)
            for check, (status, detail) in lint(text, name).items():
                self.assertNotIn(FAKE[:8], detail, f"{letters} {check}")


class Cli(unittest.TestCase):
    def run_on(self, text: str) -> tuple[int, str]:
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / PASS_FILE.name
            shutil.copy2(PASS_FILE, f)
            f.write_text(text, encoding="utf-8")
            return run_tool(DOCTOR, "--prompt", str(f))

    def test_prompt_mode_passes_on_fixture(self):
        code, out = run_tool(DOCTOR, "--prompt", str(PASS_FILE))
        self.assertEqual(code, 0, out)
        self.assertIn("Prompt lint: 17 PASS, 0 WARN, 0 FAIL", out)

    def test_warnings_alone_exit_0(self):
        code, out = self.run_on(BASE.replace("Start with CHECKPOINT A now.", "Thanks."))
        self.assertEqual(code, 0, out)
        self.assertIn("WARN  terminal-imperative", out)

    def test_a_fail_exits_1_and_names_the_check(self):
        code, out = self.run_on(BASE.split("| # | Item |")[0])
        self.assertEqual(code, 1, out)
        self.assertIn("FAIL  self-check", out)

    def test_prompt_mode_needs_a_file(self):
        code, _out = run_tool(DOCTOR, "--prompt")
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
