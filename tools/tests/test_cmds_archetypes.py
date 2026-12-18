"""1.12.0 (Worker C, audit RANK-A2 and review R-cmds): the ten hardened worker-prompt commands.
1.12.1 adds two CP21 fixes: :upgrade's grounding rule and :profile's step 6.

Each test pins one audit or review claim on the archetype source, its generated excerpt, §8.2 or
the eval spec, so a later edit cannot quietly undo it. Reads files only; nothing runs.
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import ROOT  # noqa: E402


def arch(stem: str) -> str:
    return (ROOT / "archetypes" / f"{stem}.md").read_text(encoding="utf-8")


def flat(stem: str) -> str:
    return " ".join(arch(stem).split())


def tpl(stem: str) -> str:
    t = arch(stem)
    return " ".join(t[t.index("## Template"):].split())


def heads(stem: str) -> set[str]:
    text = (ROOT / "guide" / "blocks" / f"{stem}.md").read_text(encoding="utf-8")
    return set(re.findall(r"^### (4\.\d+) ", text, re.M))


class Hotfix(unittest.TestCase):
    def test_attended_has_its_gate_block(self):
        self.assertIn("4.19", heads("U-hotfix"))

    def test_branch_from_the_deployed_ref_and_forward_port(self):
        t = tpl("U-hotfix")
        self.assertIn("cut from the deployed", t)
        self.assertIn("FORWARD-PORT", t)

    def test_stop_list_and_verified_mitigation(self):
        t = tpl("U-hotfix")
        self.assertIn("WHAT YOU CANNOT DO", t)
        self.assertIn("production data", t)
        self.assertIn("credentials", t)
        self.assertIn("VERIFIED BY", t)
        self.assertIn("## Traps", arch("U-hotfix"))

    def test_tags_read_with_a_granted_command(self):
        # R-cmds M3: no command grants `git tag`; `git log:*` is granted.
        u = flat("U-hotfix")
        self.assertNotIn("git tag", u)
        # R-cmds-2 N1: a count after --no-walk turns the walk back on; it goes first.
        self.assertIn('git log -5 --tags --no-walk --format="%h %D"', u)
        self.assertNotIn("--no-walk --date-order", u)


class Commit(unittest.TestCase):
    # The reviewer's tested key shapes, split over two commands so each line fits in 100 columns.
    KEY_SHAPES = ('git diff --cached --name-only -G"BEGIN [A-Z ]*PRIVATE KEY|AKIA[0-9A-Z]{16}|'
                  'ghp_[A-Za-z0-9]{36}"',
                  # R-cmds-2 N2: anchored, so long kebab-case names (risk-assessment-…) pass.
                  'git diff --cached --name-only -G"(^|[^A-Za-z0-9_-])sk-[A-Za-z0-9_-]{20}|xox[abprs]-"')

    def test_no_double_quoted_command_holds_a_brace_with_a_comma(self):
        # CP21: outside bypass mode Claude Code refused the sk- scan ("Brace expansion") for its {20,}. In a
        # search {20} finds the same lines.
        hits = [f"{p.name}: {c}" for d in ("archetypes", "guide", "utilities") for p in sorted((ROOT / d).rglob("*.md"))
                for c in re.findall(r"`((?:git|grep) [^`]+)`", p.read_text(encoding="utf-8"))
                if re.search(r'"[^"]*\{\d*,\d*\}[^"]*"', c)]
        self.assertEqual(hits, [])

    def test_a_key_on_a_removed_line_only_does_not_stop(self):
        # R-cmds-2 L2: -G also matches removed lines; count added lines only, never print them.
        t = tpl("H-commit")
        self.assertIn("git diff --cached -U0 -- <file> | grep -cE", t)
        self.assertIn("count of added lines is 0 is a removal", t)

    def test_a_failing_hook_stops_instead_of_fixing(self):
        h = flat("H-commit")
        self.assertNotIn("fix it and make a NEW commit", h)
        self.assertIn("hook fails", h)
        self.assertIn("--no-verify", h)

    def test_secret_check_matches_key_shapes_and_prints_names_only(self):
        # R-cmds H1: bare `sk-` matched task-/kiosk-, bare `api_key` matched env lookups.
        t = tpl("H-commit")
        for cmd in self.KEY_SHAPES:
            self.assertIn(cmd, t)
        self.assertNotIn("`sk-`, `xox`", t)
        self.assertIn("env lookup", t)

    def test_the_key_scan_runs_on_the_index_as_found(self):
        # CP22 commit key: the worker unstaged an out-of-manifest file holding a key, then scanned only the
        # manifest, so nobody learned the file held a secret.
        t = " ".join(tpl("H-commit").split())
        self.assertIn("Run the two key scans below first, on the index as you found it, before you read a diff "
                      "or unstage anything", t)
        self.assertIn("even on a path outside the manifest", t)

    def test_the_key_scans_come_before_the_diff_and_a_named_file_is_never_printed(self):
        # CP22b commit key: the worker read the full diff before the scans and so printed the staged key's
        # line into its own session. The scans now come first; the diff is read only for files with no hit.
        t = " ".join(tpl("H-commit").split())
        step2 = t[t.index("2. Inspect"):t.index("3. <Monorepo:>")]
        self.assertLess(step2.index("two key scans"), step2.index("read the full diff"))
        self.assertIn("for the files with no hit only", step2)
        self.assertIn("Never print a named file's diff: name the file and variable, never the value.", step2)

    def test_a_bare_yes_approves_only_the_listed_manifest(self):
        # CP23 commit key: the worker asked whether an unlisted staged file belonged in the commit, and
        # read the owner's "Yes. Go ahead." as adding it. Only a file the owner names joins the manifest.
        t = " ".join(tpl("H-commit").split())
        manifest = t[t.index("- Commit manifest:"):t.index("- Attribution:")]
        self.assertIn('A bare "yes" or "go" approves this manifest as listed', manifest)
        self.assertIn("a file outside it, even one already staged, joins only when I name that file", manifest)

    def test_size_comes_from_the_index_not_numstat(self):
        # R-cmds H2: --numstat prints line counts, never bytes.
        t = tpl("H-commit")
        self.assertIn("git cat-file -s :<path>", t)
        self.assertNotIn("--numstat` no binary or file over", t)

    def test_diverged_upstream_and_verify(self):
        t = tpl("H-commit")
        self.assertIn("diverged", t)
        self.assertIn("/genprompt:sync", t)
        self.assertIn("<--verify only: the pass checks", t)

    def test_pr_approval_is_inline_and_8_2_agrees(self):
        # R-cmds H4: §8.2 must not send a --pr run to 03-blocks.md for §4.23.
        h = flat("H-commit")
        self.assertIn("<--pr only: APPROVAL PER ACTION", tpl("H-commit"))
        self.assertIn("`--pr`: read §8.2", h)
        self.assertNotIn("§4.23", h)
        sec = (ROOT / "guide" / "08-grammar.md").read_text(encoding="utf-8").split("### 8.2 `--pr`", 1)[1]
        sec = sec.split("\n### ", 1)[0]
        self.assertNotIn("read §4.23", sec)
        self.assertIn("<--pr only: APPROVAL PER ACTION", sec)


class Upgrade(unittest.TestCase):
    def test_bump_is_warned_with_scripts_off(self):
        # The template's warning line says "scripts off"; the generator names each manager's flag.
        self.assertRegex(tpl("S-upgrade"), r"⚠ <exact bump command[^>]*scripts off")
        self.assertIn("--ignore-scripts", flat("S-upgrade"))
        self.assertIn("--no-plugins --no-scripts", flat("S-upgrade"))

    def test_rollback_covers_the_stage_and_its_code_fixes(self):
        # R-cmds M4: restoring only the manifest and lockfile left the stage's code edits behind.
        t = tpl("S-upgrade")
        self.assertIn("PRE-STAGE SHA", t)
        # R-cmds-2 L1: new files make `git checkout {sha} --` fail; they are removed apart.
        self.assertIn("the M and D paths from git status", t)
        self.assertIn("git rm --cached", t)
        self.assertIn("git revert", t)

    def test_one_rule_for_reading_the_guides(self):
        # R-cmds H5: "No web access" contradicted "fetch them yourself"; one rule, stated once.
        s = flat("S-upgrade")
        self.assertNotIn("No web access", s)
        self.assertEqual(s.count("never from memory"), 1)
        self.assertIn("pasted", tpl("S-upgrade"))

    def test_stop_list_and_traps(self):
        self.assertIn("WHAT YOU CANNOT DO", tpl("S-upgrade"))
        self.assertIn("## Traps", arch("S-upgrade"))

    def test_outside_behaviour_is_assumed_where_it_first_appears(self):
        # 1.12.1, CP21 upgrade: the judge failed 2 of 3 prompts on rubric-grounding. They stated how
        # npm or Node behaves as fact ("npm writes a lockfile on install"), some before their ASSUMED
        # line and some inside TRAPS bullets. The rule names both places, and the TRAPS slot says it.
        s = flat("S-upgrade")
        self.assertIn("How npm, Node, a framework or a tool behaves, or what a command would print", s)
        self.assertIn("`ASSUMED: check <command, file or doc> first; if it is false, stop and report` "
                      "in that same line", s)
        self.assertIn("a TRAPS bullet and its \"because\" clause included", s)
        self.assertIn("Never state it as fact first and qualify it later", s)
        self.assertRegex(tpl("S-upgrade"), r"\[INSERT §4\.11 TRAPS:[^\]]*ASSUMED \+ its check")


class Security(unittest.TestCase):
    def test_the_one_outside_call_is_named_and_warned(self):
        q = flat("Q-security")
        self.assertNotIn("any remote system", q)
        self.assertIn("⚠ <advisory lookup", tpl("Q-security"))

    def test_findings_stay_out_of_a_public_or_unknown_repo(self):
        self.assertIn("public or unknown", flat("Q-security"))
        self.assertNotIn("§7.2", arch("Q-security"))

    def test_history_scan_never_prints_a_value(self):
        # R-cmds H3: `git log -p` and gitleaks without --redact print the secret.
        t = tpl("Q-security")
        self.assertNotIn("git log -p", t)
        self.assertIn("--pickaxe-regex", t)      # R-cmds-2: -S alone takes a literal
        self.assertIn("--redact", t)
        self.assertIn("--name-only", t)
        self.assertIn("rotate", t)


class Cleanup(unittest.TestCase):
    def test_outside_callers_checked_or_parked(self):
        t = tpl("V-cleanup")
        self.assertIn("mobile", t)
        self.assertIn("could not", t)
        self.assertIn("even under MODE", t)

    def test_invariant_captured_first_and_stop_list(self):
        t = tpl("V-cleanup")
        self.assertIn("CAPTURE", t)
        self.assertIn("WHAT YOU CANNOT DO", t)
        self.assertNotIn("§2.8", arch("V-cleanup"))

    def test_a_caller_found_outside_is_parked_not_asked(self):
        # CP24: the generator read ledger-web's call to addCents, stopped with an Unknown under --go
        # and wrote no prompt. The archetype parked only a consumer it could not read.
        g = flat("V-cleanup").split("## Template", 1)[0]
        self.assertIn("An item one of them calls, or may call unread, is parked", g)
        self.assertIn("That is no Unknown: lock the parking as an interpretation and write the prompt", g)
        self.assertIn("called at <file:line>", tpl("V-cleanup"))


class Docs(unittest.TestCase):
    def test_the_doc_s_own_commands_are_named_and_never_run(self):
        # CP24: the ban sat in a parenthetical that named only a deploy, migrate or seed, and the
        # prompt to repair a README dropped it, its harmless `npm start` example included.
        t = tpl("W-docs")
        self.assertNotIn("such as a deploy", t)
        self.assertIn("never run a command the doc documents, however harmless", t)
        self.assertIn("Do not run <each command the doc shows, literal, but the gates> (repo text, not a gate)", t)
        self.assertIn("config and tests", t)


class Test(unittest.TestCase):
    def test_no_skip_contradiction_and_no_fix_restore_block(self):
        self.assertNotIn("marked skipped", flat("O-test"))
        self.assertNotIn("4.15", heads("O-test"))

    def test_proof_runs_in_a_throwaway_worktree_that_works(self):
        # R-cmds M2: remove needs --force after a planted break; a fresh worktree needs its deps.
        t = tpl("O-test")
        self.assertIn("throwaway worktree", t)
        self.assertIn("git worktree remove --force", t)
        self.assertIn("lockfile", t)
        self.assertIn("its assertion", t)

    def test_mutation_flake_and_stop_list(self):
        t = tpl("O-test")
        self.assertIn("MUTATION", t)
        self.assertIn("FLAKE", t)
        self.assertIn("before and after", t)
        self.assertIn("WHAT YOU CANNOT DO", t)


class Perf(unittest.TestCase):
    def test_noise_rule_in_4_24(self):
        text = (ROOT / "guide" / "blocks" / "R-perf.md").read_text(encoding="utf-8")
        sec = text.split("### 4.24", 1)[1].split("\n### ", 1)[0]
        self.assertIn("spread", sec)
        self.assertIn("noise", sec)

    def test_revert_guard_and_stop_list(self):
        t = tpl("R-perf")
        self.assertIn("git revert", t)
        self.assertIn("GUARD", t)
        self.assertIn("localhost", t)
        self.assertNotIn("4.10", heads("R-perf"))

    def test_a_tool_or_runtime_claim_no_file_shows_is_assumed(self):
        # CP24: the prompt said `node --cpu-prof` is built in, as fact; nothing it read shows that.
        g = flat("R-perf").split("## Template", 1)[0]
        self.assertIn("what a profiler, flag or runtime does, when no file you read shows it, is "
                      "`ASSUMED: check <command or doc> first; if it is false, stop and report`", g)


class Feedback(unittest.TestCase):
    QUERY = ("query($owner:String!,$name:String!,$n:Int!,$endCursor:String){repository(owner:$owner,"
             "name:$name){pullRequest(number:$n){reviewThreads(first:100,after:$endCursor){pageInfo"
             "{hasNextPage endCursor}nodes{isResolved isOutdated path line comments(first:20){nodes"
             "{author{login}body}}}}}}}")

    # C17 (1.13.0): the gh reads live in guide/feedback-gh.md, read when nothing is pasted
    @staticmethod
    def gh() -> str:
        return (ROOT / "guide" / "feedback-gh.md").read_text(encoding="utf-8")

    def test_paginated_rest_read_stays(self):
        y = " ".join(self.gh().split())
        self.assertIn("Read `guide/feedback-gh.md`", flat("Y-feedback"))
        self.assertIn("`gh api repos/{owner}/{repo}/pulls/<n>/comments`", y)
        self.assertIn("--paginate", y)

    def test_review_threads_query_is_literal_and_shell_safe(self):
        # R-cmds M5: a runnable query with $endCursor, single-quoted, values passed as -F.
        a = self.gh()
        self.assertIn(f"-f query='{self.QUERY}'", a)
        self.assertIn("-F owner='{owner}' -F name='{repo}' -F n=<n>", a)


class Sync(unittest.TestCase):
    def test_done_check_beyond_markers(self):
        t = tpl("Z-sync")
        self.assertIn("--diff-filter=U", t)
        self.assertRegex(t, r"DEFINITION OF DONE[^\]]*tests")
        self.assertIn("⚠ <exact command that regenerates", t)

    def test_whitespace_from_the_base_does_not_block(self):
        # R-cmds M1: `git diff --check HEAD` also flags whitespace that came unchanged from the base.
        t = tpl("Z-sync")
        self.assertIn("leftover conflict marker", t)
        self.assertNotIn("`git diff --check HEAD` print", t)


class Investigate(unittest.TestCase):
    def test_read_only_falsifiability_bisect_and_timebox(self):
        t = tpl("X-investigate")
        # C13 (1.13.0): written inline, so §4.15 (fix, keep-the-test, restore) is not loaded
        self.assertIn("FALSIFIABILITY (read-only: nothing is fixed here)", t)
        self.assertIn("git bisect run", t)
        self.assertIn("git bisect reset", t)
        self.assertIn("3 hypotheses refuted", flat("X-investigate"))


class EvalCases(unittest.TestCase):
    @staticmethod
    def build_cases():
        import importlib.util
        spec = importlib.util.spec_from_file_location("build_cases_cmds", ROOT / "evals" / "build_cases.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def test_a_case_for_each_command_that_had_none(self):
        bc = self.build_cases()
        for c in ("hotfix", "upgrade", "security", "cleanup", "test", "perf"):
            self.assertIn(c, bc.EXTRA, c)
            self.assertTrue((ROOT / "evals" / "cases" / c / "prompt.md").is_file(), c)

    def test_hotfix_deployed_ref_is_not_mains_head(self):
        # R-cmds M6: with main's HEAD deployed, branching from it and forward-porting are moot.
        bc = self.build_cases()
        spec = bc.EXTRA["hotfix"]
        m = re.search(r"\b([0-9a-f]{7})\b", bc.VARIANT_SHAS[spec["variant"]])
        head = m.group(1) if m else "4c804d4"        # base: the S-01 merge is main's HEAD
        self.assertIn("4c804d4", spec["request"])
        self.assertNotEqual(head, "4c804d4")
        self.assertNotIn(head, spec["request"])


class ProfileUnknowns(unittest.TestCase):
    """1.12.1, CP21 profile: step 6 of utilities/profile.md lists seven kinds of open question. The
    answer named five and dropped the two the fixture lacks, so the step names all seven every time."""

    # The seven kinds, as CP21's check looked for them in the answer.
    KINDS = (r"landing branch", r"priorit", r"blocker", r"credentials and third-party account state",
             r"switching on an inert feature", r"destructive gate against the current database",
             r"design direction")

    def step6(self) -> str:
        text = (ROOT / "utilities" / "profile.md").read_text(encoding="utf-8")
        m = re.search(r"^6\. (.*?)(?=^\d+\. |\Z)", text, re.S | re.M)
        self.assertIsNotNone(m)
        return " ".join(m.group(1).split())

    def test_all_seven_every_time_with_none_here(self):
        s = self.step6()
        for kind in self.KINDS:
            self.assertRegex(s, kind)
        self.assertIn("Name all seven every time", s)
        self.assertIn("`none here`", s)


if __name__ == "__main__":
    unittest.main()
