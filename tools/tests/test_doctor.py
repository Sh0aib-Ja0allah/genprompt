"""doctor.py against fixture archives: it must pass the good case and FAIL on each known-bad case.

The fixtures live in tools/tests/fixtures/ and are reached through GENPROMPT_HOME, so the tests
never read the real ~/.genprompt archive.
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import FIXTURES, ROOT, error_lines, run_tool  # noqa: E402

DOCTOR = ROOT / "tools" / "doctor.py"
GOOD = FIXTURES / "good"
BAD = FIXTURES / "bad"


class GoodArchive(unittest.TestCase):
    def test_good_archive_passes(self):
        code, out = run_tool(DOCTOR, "--archive", home=GOOD)
        self.assertEqual(error_lines(out), [], out)
        self.assertIn("Summary: 0 ERROR, 0 WARN", out)
        self.assertEqual(code, 0, out)

    def test_short_prompt_in_long_lines_is_not_a_stub(self):
        # 6 physical block lines but ~15 width-counted lines: the old physical-line rule called
        # this "the full prompt is missing"; the width-aware rule (shared with lint_prompt) does not
        _code, out = run_tool(DOCTOR, "--archive", home=GOOD)
        self.assertNotIn("f01-long-lines", out)
        self.assertIn("Measured (flags/via/lock in the header): 0 file(s); 2 older file(s) predate the fields", out)

    def test_missing_archive_is_not_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out = run_tool(DOCTOR, "--archive", home=Path(tmp))
        self.assertEqual(code, 0, out)
        self.assertIn("no archive yet", out)


class BadArchive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.code, cls.out = run_tool(DOCTOR, "--archive", "--verbose", home=BAD)
        cls.errors = error_lines(cls.out)

    def errors_for(self, name: str) -> list[str]:
        return [ln for ln in self.errors if name in ln]

    def test_bad_archive_exits_1(self):
        self.assertEqual(self.code, 1, self.out)

    def test_legacy_rows_are_info_not_error(self):
        self.assertEqual(self.errors_for("beta"), [], self.out)
        self.assertIn("INFO   [archive] em-dash or middle dot in row: beta.tsv:4", self.out)

    def test_tab_separated_row_parses(self):
        self.assertEqual(self.errors_for("gamma"), [], self.out)

    def test_shifted_columns_are_flagged(self):
        errs = self.errors_for("delta")
        self.assertTrue(any("archetype label 's01-shifted-row'" in e for e in errs), self.out)
        self.assertTrue(any("slug 'D' is not lowercase kebab-case" in e for e in errs), self.out)

    def test_tab_shard_with_stray_pipe_keeps_its_fields(self):
        errs = self.errors_for("zeta.tsv")
        self.assertEqual(errs, ["ERROR  [archive] zeta.tsv:5: '|' inside the task text"], self.out)

    def test_truncated_prompt_is_flagged(self):
        errs = self.errors_for("epsilon/2026-10-05-slice-s01-truncated.md")
        self.assertTrue(any("the full prompt is missing" in e for e in errs), self.out)
        self.assertTrue(any("no self-check table" in e for e in errs), self.out)


class ProfileFreshness(unittest.TestCase):
    """§2.9: freshness is the file@sha stamps; doctor (which cannot run git in the repo) only
    enforces the 90-day ceiling, so a 30-day-old card that used to WARN at 14 days is now valid."""

    def run_with_cards(self, ages: dict[str, int], body: str = "stack: x\n",
                       stamp: str = "package.json@abc1234 ; CLAUDE.md@def5678") -> str:
        import datetime as _dt
        with tempfile.TemporaryDirectory() as tmp:
            shards = Path(tmp) / "generated-prompts" / "by-repo"
            shards.mkdir(parents=True)
            for key, age in ages.items():
                (shards / f"{key}.tsv").write_text(
                    f"# genprompt shard: {key}  (path: /srv/{key})\n# Fields: date | archetype | slug | file | task\n"
                    "# schema: v3\n", encoding="utf-8")
                derived = (_dt.date.today() - _dt.timedelta(days=age)).isoformat()
                (shards / f"{key}.profile.md").write_text(
                    f"---\nrepo: {key}\npath: /srv/{key}\nkey: {key}\nderived: {derived}\n"
                    f"stamp: {stamp}\n---\n{body}", encoding="utf-8")
            _code, out = run_tool(DOCTOR, "--archive", home=Path(tmp))
        return out

    # card-by-tool (1.4.1), CP9 L4: archive.py --card writes this exact stamp with no git; doctor
    # accepts it (and @untracked / @missing) without an ERROR or WARN, and still flags junk.
    def test_card_with_the_honest_no_git_stamp_is_valid(self):
        out = self.run_with_cards({"nogit": 3}, stamp="package.json@unverified (git unavailable) ; "
                                                     "CLAUDE.md@unverified (git unavailable)")
        self.assertEqual(error_lines(out), [], out)
        self.assertNotIn("WARN ", out.split("Summary:")[0], out)
        self.assertIn("Summary: 0 ERROR, 0 WARN", out)
        out = self.run_with_cards({"newfile": 3}, stamp="package.json@untracked ; CLAUDE.md@missing")
        self.assertIn("Summary: 0 ERROR, 0 WARN", out)
        out = self.run_with_cards({"junk": 3}, stamp="package.json@unknown")
        self.assertIn("profile junk.profile.md: stamp is not <file>@<sha>", out)

    def test_card_within_the_ceiling_is_valid(self):
        out = self.run_with_cards({"thirty": 30, "eightynine": 89})
        self.assertNotIn("days old", out, out)
        self.assertIn("Summary: 0 ERROR, 0 WARN", out)

    def test_card_past_the_ceiling_warns(self):
        out = self.run_with_cards({"old": 100})
        self.assertIn("profile old.profile.md is 100 days old, past the 90-day ceiling", out)
        self.assertNotIn("ERROR  [archive] profile", out)

    def test_card_user_level_path_warns(self):
        # LOCK-UL (1.4.0): the card slot is present / unreadable / none, never the user's home path
        out = self.run_with_cards({"leak": 5}, "ancestors:   none found · user-level: /home/someone/.claude/CLAUDE.md\n")
        self.assertIn("profile leak.profile.md: user-level is a path", out)
        self.assertNotIn("/home/someone", out)              # the path is never echoed
        out = self.run_with_cards({"clean": 5}, "ancestors:   none found · user-level: present\n")
        self.assertNotIn("user-level is a path", out)
        self.assertIn("Summary: 0 ERROR, 0 WARN", out)

    def test_card_user_level_vocabulary_miss_has_its_own_message(self):
        # CP8 W1: three cards said `user-level: not scanned`. That is a word off the vocabulary, not a
        # path, so doctor says so and names the fix.
        out = self.run_with_cards({"miss": 5}, "ancestors:   none found · user-level: not scanned\n")
        self.assertIn('profile miss.profile.md: user-level is "not scanned", not one of '
                      'present|unreadable|none (vocabulary miss): run /genprompt:profile', out)
        self.assertNotIn("is a path", out)
        self.assertIn("Summary: 0 ERROR, 1 WARN", out)


def load_doctor():
    spec = importlib.util.spec_from_file_location("doctor_under_test", DOCTOR)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class LocalNotes(unittest.TestCase):
    # BU-00: the top-level docs/ folder holds local, gitignored notes; doctor's text scans skip it,
    # while the same file inside a shipped folder is still scanned.
    def test_top_level_docs_is_not_scanned_but_guide_is(self):
        doc = load_doctor()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for rel in ("docs/x.md", "guide/x.md", "guide/docs/x.md"):
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_text("See §99.9 for the rule.\n", encoding="utf-8")
            doc.HOME = root
            scanned = {p.relative_to(root).as_posix() for p in doc.runtime_md()}
        self.assertNotIn("docs/x.md", scanned)
        self.assertIn("guide/x.md", scanned)
        self.assertIn("guide/docs/x.md", scanned)          # top level only: a nested docs/ is scanned


class Separator(unittest.TestCase):
    def test_separator_is_chosen_per_shard(self):
        doc = load_doctor()
        tab = ["# schema: v3", "2026-10-01\tD\ta\tf.md\tx", "2026-10-02\tD\tb\tf.md\ty | z"]
        pipe = ["# schema: v3", "2026-10-01 | D | a | f.md | x"]
        self.assertEqual(doc.shard_separator(tab), "\t")
        self.assertEqual(doc.shard_separator(pipe), "|")
        self.assertEqual(doc.shard_separator(["# only comments"]), "|")
        self.assertEqual(len(doc.split_row(tab[2], "\t")), 5)


class SplitFlag(unittest.TestCase):
    # E-13: an archived --split sibling's flags field is known vocabulary, not a WARN.
    def test_split_is_a_known_flag(self):
        doc = load_doctor()
        self.assertIn("--split", doc.known_flags())
        meta = {"flags": "--split --go", "via": "argument", "lock": "go"}
        self.assertEqual(doc.vocab_problems(meta), [])

    def test_lock_seen_is_a_known_value_and_wait_a_known_flag(self):
        # IMP-07 (1.6.0): a lock accepted earlier in the chat archives lock=seen; --wait forces it.
        doc = load_doctor()
        self.assertIn("--wait", doc.known_flags())
        self.assertEqual(doc.vocab_problems({"flags": "--wait", "via": "cwd", "lock": "accepted"}), [])
        self.assertEqual(doc.vocab_problems({"flags": "-", "via": "cwd", "lock": "seen"}), [])
        self.assertTrue(doc.vocab_problems({"flags": "-", "via": "cwd", "lock": "remembered"}))

    def test_archived_brief_flag_is_legacy_not_unknown(self):
        # IMP-08 (1.7.0): --brief left every hint, but archived headers carry it forever (Q-6)
        doc = load_doctor()
        self.assertIn("--brief", doc.LEGACY_FLAGS)
        self.assertEqual(doc.vocab_problems({"flags": "--go --brief", "via": "cwd", "lock": "go"}), [])

    def test_brief_not_in_any_command_hint(self):
        for p in sorted((ROOT / "commands").glob("*.md")):
            hint = re.search(r"^argument-hint: (.*)$", p.read_text(encoding="utf-8"), re.M)
            if hint:
                self.assertNotIn("--brief", hint.group(1), p.name)

    def test_no_model_name_in_generated_files(self):
        # IMP-20 (1.7.0): tiers by the work (fast, standard, strongest), never a model's name
        files = [*(ROOT / "commands").glob("*.md"), *(ROOT / "guide" / "blocks").glob("*.md")]
        for p in files:
            text = p.read_text(encoding="utf-8")
            for name in ("Opus", "Sonnet", "Haiku", "Fable"):
                self.assertNotIn(name, text, (p.name, name))

    def test_landed_is_an_optional_header_key_after_lock(self):
        # IMP-09 (1.6.0): the lock's landed: word for the followed prompt, in line 1, after lock
        doc = load_doctor()
        base = ("<!-- genprompt v3: key=k | repo=r | path=/srv/r | date=2026-12-01 | archetype=L | "
                "follows=2026-11-30-slice-x.md | flags=- | via=cwd | lock=seen")
        meta, problems = doc.parse_header(base + " | landed=partial -->")
        self.assertEqual((meta["landed"], problems), ("partial", []))
        _meta, problems = doc.parse_header(base + " -->")                    # older files: no key
        self.assertEqual(problems, [])
        _meta, problems = doc.parse_header(base.replace(" | lock=seen", " | landed=yes | lock=seen") + " -->")
        self.assertTrue(problems)                                           # order is fixed

    def test_plugin_is_the_last_optional_header_key(self):
        # 1.9.0: the plugin version that wrote the record, after `sent`; older files lack it
        doc = load_doctor()
        base = ("<!-- genprompt v3: key=k | repo=r | path=/srv/r | date=2026-12-11 | archetype=L | "
                "follows=- | flags=--send | via=cwd | lock=seen | landed=-")
        for tail in (" | sent=copy | plugin=1.9.0 -->", " | plugin=1.9.0 -->", " | sent=copy -->", " -->"):
            self.assertEqual(doc.parse_header(base + tail)[1], [], tail)
        self.assertTrue(doc.parse_header(base + " | plugin=1.9.0 | sent=copy -->")[1])

    def test_a_newer_plugin_s_trailing_fields_warn_and_never_fail(self):
        # 1.9.0 (R-A190 S-7): 1.8.4 refused a record with `plugin`, so a rollback could not send it
        doc = load_doctor()
        base = ("<!-- genprompt v3: key=k | repo=r | path=/srv/r | date=2026-12-11 | archetype=L | "
                "follows=- | flags=- | via=cwd | lock=seen")
        for tail in (" | plugin=2.0.0 | tier=fast -->", " | tier=fast | later=x -->"):
            meta, problems = doc.parse_header(base + tail)
            self.assertEqual((meta["tier"], problems), ("fast", []), tail)
            self.assertIn("unknown field(s) tier", doc.vocab_problems(meta)[0])
        # a known field out of its place, or twice, is still a broken line
        for tail in (" | tier=fast | plugin=2.0.0 -->", " | flags=-- -->", " | key=z -->", " | tier=x | landed=- -->"):
            self.assertTrue(doc.parse_header(base + tail)[1], tail)

    def test_versions_are_counted_oldest_first_and_odd_ones_apart(self):
        doc = load_doctor()
        stats = {k: Counter() for k in ("via", "lock", "flags", "landed", "plugin", "sent")}
        stats.update(measured=0, unmeasured=0)
        for v in ("1.10.0", "1.9.0", "1.10.0", "2.0.0-rc.1", "9" * 5000, "\u0661.\u0662.\u0663", "x"):
            doc.measure_header(stats, f"key=k | flags=- | via=cwd | lock=go | plugin={v}")
        doc.measure_header(stats, "key=k | flags=- | via=cwd | lock=go")
        self.assertIn("    plugin: 1.9.0 1, 1.10.0 2, 2.0.0-rc.1 1, other 3; 1 without the field",
                      doc.measure_lines(stats))
        # the tool writes `plugin` itself, so alone it does not make a record a measured one
        doc.measure_header(stats, "key=k | plugin=1.9.0")
        self.assertEqual((stats["measured"], stats["unmeasured"]), (8, 1))

    def test_landed_vocabulary_warns_on_other_values(self):
        doc = load_doctor()
        ok = {"flags": "-", "via": "cwd", "lock": "accepted"}
        for word in ("yes", "partial", "no", "-"):
            self.assertEqual(doc.vocab_problems(dict(ok, landed=word)), [], word)
        self.assertEqual(doc.vocab_problems(dict(ok, landed="mostly")), ["landed=mostly is not yes|partial|no|-"])


class ReleaseSync(unittest.TestCase):
    """check_release against a temporary copy of the manifests and CHANGELOG."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        shutil.copytree(ROOT / ".claude-plugin", self.root / ".claude-plugin")
        shutil.copy2(ROOT / "CHANGELOG.md", self.root / "CHANGELOG.md")
        self.doc = load_doctor()
        self.count = len(self.doc.load_build_shims().ARCHETYPES)

    def tearDown(self):
        self._tmp.cleanup()

    def errors(self) -> list[str]:
        self.doc.findings.clear()
        self.doc.check_release(self.root, self.count)
        return [msg for sev, _area, msg in self.doc.findings if sev == "ERROR"]

    def edit_json(self, name: str, fn) -> None:
        path = self.root / ".claude-plugin" / name
        data = json.loads(path.read_text(encoding="utf-8"))
        fn(data)
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def test_repo_versions_agree(self):
        self.assertEqual(self.errors(), [])

    def test_unreleased_heading_is_skipped(self):
        log = self.root / "CHANGELOG.md"
        text = log.read_text(encoding="utf-8")
        if "## Unreleased" not in text:
            text = text.replace("\n## ", "\n## Unreleased\n\n- a pending change\n\n## ", 1)
            log.write_text(text, encoding="utf-8")
        self.assertEqual(self.errors(), [])

    def test_plugin_version_mismatch_is_an_error(self):
        self.edit_json("plugin.json", lambda d: d.update(version="9.9.9"))
        errs = self.errors()
        self.assertTrue(errs and all("version mismatch" in e for e in errs), errs)
        self.assertTrue(any("marketplace.json metadata.version" in e for e in errs), errs)

    def test_marketplace_entry_mismatch_names_both_places(self):
        self.edit_json("marketplace.json", lambda d: d["plugins"][0].update(version="0.0.1"))
        errs = self.errors()
        self.assertEqual(len(errs), 1, errs)
        self.assertIn(".claude-plugin/plugin.json version", errs[0])
        self.assertIn("plugins[0].version is 0.0.1", errs[0])

    def test_changelog_mismatch_is_an_error(self):
        log = self.root / "CHANGELOG.md"
        # bump the top released heading, whatever the current release is
        log.write_text(re.sub(r"^## \d+\.\d+\.\d+", "## 9.9.9", log.read_text(encoding="utf-8"), count=1,
                              flags=re.M), encoding="utf-8")
        errs = self.errors()
        self.assertTrue(any("CHANGELOG.md top released heading is 9.9.9" in e for e in errs), errs)

    def test_archetype_count_claim_must_match_table(self):
        self.edit_json("plugin.json",
                       lambda d: d.update(description=d["description"].replace(
                           f"{self.count} archetypes", f"{self.count + 1} archetypes")))
        errs = self.errors()
        self.assertEqual(len(errs), 1, errs)
        self.assertIn(f"says {self.count + 1} archetypes", errs[0])


class Budgets(unittest.TestCase):
    """R5: each command's static load (file + @${CLAUDE_PLUGIN_ROOT}/ includes) has a budget (ERROR
    over it) and WARNs past +5% over the previous release's floor."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "commands").mkdir()
        (self.root / "inc.md").write_bytes(b"y" * 900)
        self.cmd = self.root / "commands" / "demo.md"
        self.cmd.write_bytes(b"x" * 80 + b"\n@${CLAUDE_PLUGIN_ROOT}/inc.md\n")   # 111 + 900 = 1011
        self.doc = load_doctor()

    def tearDown(self):
        self._tmp.cleanup()

    def run_check(self, budget: int | None, base: int | None) -> list[tuple[str, str]]:
        self.doc.findings.clear()
        self.doc.check_budgets(self.root, {} if budget is None else {"demo": budget},
                               {} if base is None else {"demo": base})
        return [(sev, msg) for sev, _area, msg in self.doc.findings]

    def test_static_bytes_count_the_file_and_its_includes(self):
        self.assertEqual(self.doc.static_bytes(self.cmd, self.root), (1011, []))

    def test_at_the_budget_and_within_growth_is_quiet(self):
        self.assertEqual(self.run_check(1011, 963), [])          # 1011 / 963 = +4.98%

    def test_over_the_budget_is_an_error(self):
        out = self.run_check(1010, 1011)
        self.assertEqual([s for s, _m in out], ["ERROR"], out)
        self.assertIn("over its 1010 B budget", out[0][1])

    def test_growth_over_five_percent_warns(self):
        out = self.run_check(2000, 950)                          # +6.4%
        self.assertEqual([s for s, _m in out], ["WARN"], out)
        self.assertIn("6.4%", out[0][1])

    def test_a_command_without_a_budget_or_a_missing_include_is_an_error(self):
        self.assertEqual([s for s, _m in self.run_check(None, None)], ["ERROR"])
        (self.root / "inc.md").unlink()
        out = self.run_check(5000, None)
        self.assertEqual([s for s, _m in out], ["ERROR"], out)
        self.assertIn("does not exist", out[0][1])

    def test_the_tables_cover_exactly_the_shipped_commands(self):
        names = {p.stem for p in (ROOT / "commands").glob("*.md")}
        self.assertEqual(set(self.doc.COMMAND_BUDGETS), names)
        # A command added after FLOOR_BASE_REF has no floor until the next tag (BU-07, assumed):
        # only its budget guards it until then. At v1.5.0 every shipped command has one (BU6-10).
        # At v1.8.4 again every one has (1.9.0).
        added_after_floor: set[str] = set()
        self.assertEqual(set(self.doc.FLOOR_BASE), names - added_after_floor)

    def test_the_floors_are_the_loads_at_the_floor_tag(self):
        # BU-01b (1.5.0): FLOOR_BASE was first measured on the release candidate, not the tagged
        # commit. Each floor must be static_bytes on a `git archive` of FLOOR_BASE_REF itself.
        ref = self.doc.FLOOR_BASE_REF
        tar = subprocess.run(["git", "-C", str(ROOT), "-c", "core.autocrlf=false", "archive",
                              "--format=tar", ref], capture_output=True, check=False)
        if tar.returncode != 0:
            # N-2 (1.6.0): CI checks out with fetch-depth: 0, so the tag is there; a miss in CI
            # is a failure, or the floor guard would never run there. Elsewhere a shallow or
            # tagless clone may lack it, so the test skips.
            if os.environ.get("CI") == "true":
                self.fail(f"{ref} is not in this clone; CI's checkout needs fetch-depth: 0")
            self.skipTest(f"{ref} is not in this clone")
        with tempfile.TemporaryDirectory() as d:
            with tarfile.open(fileobj=io.BytesIO(tar.stdout)) as tf:
                tf.extractall(d, filter="data")
            at_tag = {p.stem: self.doc.static_bytes(p, Path(d))
                      for p in sorted((Path(d) / "commands").glob("*.md"))}
        self.assertEqual({k: missing for k, (_n, missing) in at_tag.items() if missing}, {})
        self.assertEqual(self.doc.FLOOR_BASE, {k: n for k, (n, _m) in at_tag.items()})

    def test_this_repo_is_within_every_budget(self):
        self.doc.findings.clear()
        self.doc.check_budgets()
        self.assertEqual([f for f in self.doc.findings if f[1] == "budget"], [])


class Suite(unittest.TestCase):
    def test_suite_passes_on_this_repo(self):
        code, out = run_tool(DOCTOR, "--suite")
        self.assertEqual(error_lines(out), [], out)
        self.assertEqual(code, 0, out)

    def test_suite_has_no_warning_and_the_protocol_check_is_retired(self):
        # 1.4.1: PROTOCOL_MAX_BYTES and its WARN are retired; the R5 budgets and the +5% growth
        # WARN against the release floors (re-pinned at v1.8.4 for 1.9.0) govern
        # every command's load, PROTOCOL.md included.
        doc = load_doctor()
        self.assertFalse(hasattr(doc, "PROTOCOL_MAX_BYTES"))
        self.assertFalse(hasattr(doc, "check_protocol_size"))
        self.assertEqual(doc.FLOOR_BASE_REF, "v1.8.4")
        _code, out = run_tool(DOCTOR, "--suite")
        self.assertIn("Summary: 0 ERROR, 0 WARN", out)

    def test_unknown_argument_exits_2(self):
        code, _out = run_tool(DOCTOR, "--nope")
        self.assertEqual(code, 2)


class TeamKind(unittest.TestCase):
    """BU-07: doctor's checks for the team kind, on temp copies of commands/ where they edit."""

    def setUp(self):
        self.doc = load_doctor()
        self._tmp = tempfile.TemporaryDirectory()
        self.cmds = Path(self._tmp.name) / "commands"
        shutil.copytree(ROOT / "commands", self.cmds)

    def tearDown(self):
        self._tmp.cleanup()

    def errors(self) -> list[str]:
        self.doc.findings.clear()
        self.doc.check_write_grants([], commands=self.cmds)
        return [m for sev, _a, m in self.doc.findings if sev == "ERROR"]

    def edit(self, cmd: str, old: str, new: str) -> None:
        p = self.cmds / f"{cmd}.md"
        text = p.read_text(encoding="utf-8")
        self.assertIn(old, text)
        p.write_text(text.replace(old, new, 1), encoding="utf-8")

    def test_team_budget_row_present(self):
        load, missing = self.doc.static_bytes(ROOT / "commands" / "prompt-engineer.md", ROOT)
        self.assertEqual(missing, [])
        budget = self.doc.COMMAND_BUDGETS["prompt-engineer"]
        self.assertLessEqual(load, budget)
        # The R5 formula on the load the row was derived from, pinned like FLOOR_BASE, so later
        # growth under the budget does not trip it. R8-01 (1.8.0) re-bases every row on its floor
        # at the 1.7.0 release commit, and the 1.9.0 re-pin of the floors leaves the budgets there.
        derived_at = 40214
        self.assertEqual(budget, -(-(derived_at + 2000) // 500) * 500)
        self.assertIn("prompt-engineer", self.doc.FLOOR_BASE)

    def test_team_command_counts_as_emitter(self):
        # The team kind gets the emitters' write boundary and ListAgents even when the caller's
        # emitter list leaves it out; drop its archive grant and doctor says so.
        self.assertEqual([e for e in self.errors() if "prompt-engineer" in e], [])
        self.edit("prompt-engineer", "Edit(~/.genprompt/tmp/**), ", "")
        self.edit("prompt-engineer", ", ListAgents", "")
        errs = self.errors()
        self.assertTrue(any("write grant Edit(~/.genprompt/tmp/**) is missing for :prompt-engineer" in e
                            for e in errs), errs)
        self.assertTrue(any("dispatch grant ListAgents is missing for :prompt-engineer" in e for e in errs), errs)

    def test_team_py_grant_only_on_team_command(self):
        grant = "Bash(python3 ${CLAUDE_PLUGIN_ROOT}/tools/team.py:*), "
        self.edit("prompt-engineer", grant, "")
        self.edit("prompt-engineer", grant.replace("python3 ", "python "), "")
        self.edit("prompt-engineer", grant.replace("python3 ${CLAUDE_PLUGIN_ROOT}/tools/team.py",
                                                   'python3 "${CLAUDE_PLUGIN_ROOT}/tools/team.py"'), "")
        self.edit("prompt-engineer", grant.replace("python3 ${CLAUDE_PLUGIN_ROOT}/tools/team.py",
                                                   'python "${CLAUDE_PLUGIN_ROOT}/tools/team.py"'), "")
        self.edit("slice", ", ListAgents", ", " + grant + "ListAgents")
        errs = self.errors()
        self.assertTrue(any("tools/team.py grant is missing for the team command :prompt-engineer" in e
                            for e in errs), errs)
        self.assertTrue(any(":slice is not a team command, so it must not carry the tools/team.py grant" in e
                            for e in errs), errs)
        self.edit("slice", "ListAgents", "ListAgents, CronCreate")
        self.assertTrue(any("CronCreate must never be pre-approved" in e for e in self.errors()))

    def test_sent_accepts_several_recipients(self):
        names = ", ".join(f"shop : Worker {c}" for c in "ABCDE")         # 5 names, 94 characters
        meta = {"flags": "--send --team", "via": "argument", "lock": "go", "sent": names}
        self.assertEqual(self.doc.vocab_problems(meta), [])
        long_names = ", ".join(f"shop-api-service : Worker {c} of the night shift" for c in "ABC")
        self.assertGreater(len(long_names), 100)
        self.assertEqual(self.doc.vocab_problems(dict(meta, sent=long_names)), [])
        for bad in ("shop : Worker A [a1b2c3], shop : Worker B", "shop : Worker A, "):
            self.assertTrue(self.doc.vocab_problems(dict(meta, sent=bad)), bad)

    def test_hooks_folder_is_scanned_for_personal_paths(self):
        # T-18: hooks/ holds code, which runtime_md() never reads; a user's home in it is an ERROR.
        root = Path(self._tmp.name) / "plugin"
        (root / "hooks").mkdir(parents=True)
        made_up = "C:" + "/Users/" + "someone-else/project"
        (root / "hooks" / "gp_hook.py").write_text(f'HOME = "{made_up}"\n', encoding="utf-8")
        (root / "hooks" / "run.sh").write_text('exec python3 "$HOME/x"\n', encoding="utf-8")
        self.doc.HOME = root
        self.doc.findings.clear()
        self.doc.check_hooks()
        errs = [m for sev, _a, m in self.doc.findings if sev == "ERROR"]
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("hooks/gp_hook.py:1: banned string (a user-specific absolute path", errs[0])

    def test_doctor_scans_the_launcher_for_personal_paths(self):
        # IMP-05 (1.6.0): tools/genprompt-archive ships code that runtime_md() never reads.
        root = Path(self._tmp.name) / "plugin"
        (root / "tools").mkdir(parents=True)
        made_up = "C:" + "/Users/" + "someone-else/python.exe"
        (root / "tools" / "genprompt-archive").write_text(f'#!/bin/sh\nexec "{made_up}" "$@"\n',
                                                          encoding="utf-8")
        self.doc.HOME = root
        self.doc.findings.clear()
        self.doc.check_hooks()
        errs = [m for sev, _a, m in self.doc.findings if sev == "ERROR"]
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("tools/genprompt-archive:2: banned string (a user-specific absolute path", errs[0])


# U4 (1.10.0): `--archive --outcomes`, signals per dominant archetype x plugin version, read from a
# synthetic archive in a scratch GENPROMPT_HOME. Two repos whose names must never be printed unless
# --repo asks for one.
OUT_T0 = 1_793_793_600.0                     # 2026-11-04 12:00 UTC: the mtimes the copy check reads
CMD = {"A": "redesign", "D": "slice", "E": "approve", "J": "next", "L": "fix"}
GROUND_1 = ("**Grounded by:** read-only pass over the cart module, its routes file, the cart view and "
            "the git log of the last week (fixture).")


def outcome_record(key: str, date: str, letters: str, slug: str, *, follows: str = "-",
                   landed: str | None = None, plugin: str | None = None, chain: tuple = (),
                   block: tuple = (), ground: str | None = None, reason: str | None = None) -> tuple[str, str]:
    """(file name, text) of one archived prompt, shaped as archive.py writes it. `chain` holds
    (label, value) rows of the §4.1 table, such as ("Amends", "<file>: insert before Part 2")."""
    name = f"{date}-{'+'.join(CMD[x] for x in letters.split('+'))}-{slug}.md"
    head = (f"<!-- genprompt v3: key={key} | repo={key.replace('-', ' ').title()} | path=/srv/{key} | "
            f"date={date} | archetype={letters} | follows={follows} | flags=- | via=cwd | lock=go"
            + (f" | landed={landed}" if landed else "") + (f" | plugin={plugin}" if plugin else "") + " -->")
    table = "| Field | Value |\n|---|---|\n| Repo | fixture |\n" + "".join(f"| {k} | {v} |\n" for k, v in chain)
    ground = ground or f"**Grounded by:** the {slug} files read for this prompt alone, nothing reused (fixture)."
    body = ["Repo: /srv/fixture, branch main.", "NOW: the unit.", *block,
            *[f"Step {n}: do part {n} of the unit." for n in range(1, 9)], "Start now."]
    rows = "".join(f"| {n} | Item {n} | PASS | {(reason or f'row {{n}} is met at {slug} line {{n}}').format(n=n)} |\n"
                   for n in range(1, 24))
    text = (f"{head}\n\n{table}\n{ground}\n\n````text\n" + "\n".join(body) + "\n````\n\n"
            "| # | Item | Verdict | Reason |\n|---|---|---|---|\n" + rows)
    return name, text


def outcome_home(root: Path) -> None:
    """acme-portal: a redesign amended once, a slice re-issued, followed, judged and copied from;
    beta-shop: a redesign before 2026-11-01, its redo after (the older `| Follows | Amends` row), and
    a shard row whose file is gone and one that does not split into fields."""
    acme = [
        (outcome_record("acme-portal", "2026-11-01", "A", "home-hero", block=(
            "- ASSUMED: check docs/brand.md first; if it is false, stop and report.",
            "The grid is ASSUMED stable, and the hero copy is [UNVERIFIED] and the size [UNVERIFIED].")), -48),
        (outcome_record("acme-portal", "2026-11-02", "E", "home-hero-amend",
                        follows="acme-portal/2026-11-01-redesign-home-hero.md", landed="partial",
                        chain=(("Amends", "2026-11-01-redesign-home-hero.md: insert before Part 2"),)), -24),
        (outcome_record("acme-portal", "2026-11-03", "D", "cart", plugin="1.9.0", ground=GROUND_1, block=(
            "| Amends | 2026-11-03-slice-cart.md |",          # inside the block: not the §4.1 table
            "DECISIONS ALREADY MADE:", "- The cart keeps its route.", "")), 0),
        (outcome_record("acme-portal", "2026-11-04", "L", "cart-total", plugin="1.9.0",
                        follows="2026-11-03-slice-cart.md", landed="no",
                        chain=(("Re-issues", "2026-11-03-slice-cart.md"),)), 0.5),
        (outcome_record("acme-portal", "2026-11-05", "J", "cart-after", plugin="1.9.0",
                        follows="2026-11-03-slice-cart.md", landed="-", ground=GROUND_1, reason="met",
                        chain=(("Reviews", "2026-11-03-slice-cart.md"),)), 3),
        (outcome_record("acme-portal", "2026-11-06", "D", "cart-v2", plugin="1.9.0",
                        follows="2026-11-03-slice-cart.md", landed="yes", ground=GROUND_1,
                        chain=(("Depends on", "2026-11-03-slice-cart.md"),)), 5),
    ]
    beta = [
        (outcome_record("beta-shop", "2026-10-20", "A", "signin"), -400),
        (outcome_record("beta-shop", "2026-11-02", "A", "signin-centred", plugin="1.9.0",
                        follows="beta-shop/2026-10-20-redesign-signin.md", landed="no",
                        chain=(("Follows", "Amends beta-shop/2026-10-20-redesign-signin.md (sent 09:00)"),)), -20),
    ]
    shards = root / "generated-prompts" / "by-repo"
    shards.mkdir(parents=True)
    for key, recs in (("acme-portal", acme), ("beta-shop", beta)):
        folder = root / "generated-prompts" / key
        folder.mkdir()
        rows = ["# schema: v3"]
        for (name, text), hours in recs:
            (folder / name).write_text(text, encoding="utf-8")
            os.utime(folder / name, (OUT_T0 + hours * 3600, OUT_T0 + hours * 3600))
            date, rest = name[:10], name[11:-3]
            letters = text.split("archetype=")[1].split(" ")[0]
            slug = rest.split("-", 1)[1]
            rows.append(f"{date} | {letters} | {slug} | {name} | fixture task for {slug}")
        if key == "beta-shop":
            rows.append("2026-11-03 | A | gone | 2026-11-03-redesign-gone.md | fixture task whose file is gone")
            rows.append("2026-11-04 A torn row with no separators")     # a broken row: it does not split
        (shards / f"{key}.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")


def outcome_rows(out: str) -> dict[tuple[str, str], list[str]]:
    """{(archetype cell, plugin cell): [the other cells]} of the report's table."""
    rows = {}
    for ln in out.splitlines():
        cells = re.split(r"\s{2,}", ln.strip())
        if re.match(rf"^{LETTER_RE} [a-z]+$", cells[0]) and len(cells) == 8:
            rows[(cells[0], cells[1])] = cells[2:]
    return rows


LETTER_RE = r"[A-Z]{1,2}"


def outcomes_in_process(home: Path, **patches) -> tuple[object, str]:
    """(the doctor module, what --outcomes printed) for a run in this process, so a test can
    patch doctor's own functions."""
    doc = load_doctor()
    doc.ARCHIVE = home / "generated-prompts"
    doc.SHARDS = doc.ARCHIVE / "by-repo"
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), mock.patch.multiple(doc, **patches) if patches else contextlib.nullcontext():
        doc.outcomes_report()
    return doc, buf.getvalue()


class Outcomes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.home = Path(cls._tmp.name)
        outcome_home(cls.home)
        cls.code, cls.out = run_tool(DOCTOR, "--archive", "--outcomes", home=cls.home)
        cls.rows = outcome_rows(cls.out)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_one_row_per_dominant_archetype_and_version(self):
        self.assertEqual(self.code, 0, self.out)
        self.assertEqual(list(self.rows), [("A redesign", "-"), ("A redesign", "1.9.0"), ("D slice", "1.9.0"),
                                           ("E approve", "-"), ("J next", "1.9.0"), ("L fix", "1.9.0")], self.out)
        self.assertEqual([r[0] for r in self.rows.values()], ["2", "1", "2", "1", "1", "1"])
        self.assertIn("8 prompt(s)", self.out)

    def test_landed_no_or_partial_counts_against_the_parent(self):
        # a2 (partial) and b2 (no) judge the two A prompts; a4 (no) and a6 (yes) judge the slice,
        # a5's `landed=-` judges nothing
        self.assertEqual(self.rows[("A redesign", "-")][1], "2 of 2", self.out)
        self.assertEqual(self.rows[("D slice", "1.9.0")][1], "1 of 2", self.out)
        self.assertEqual(self.rows[("A redesign", "1.9.0")][1], "-", self.out)
        self.assertIn("landed no includes a parent still running when it was followed", self.out)

    def test_amended_per_100_counts_against_the_prompt_named(self):
        # a2's `| Amends |` row and b2's older `| Follows | Amends` row name the two A prompts;
        # a4's `| Re-issues |` row names the slice. `| Reviews |`, `| Depends on |` and a chain row
        # inside a prompt block do not count.
        self.assertEqual(self.rows[("A redesign", "-")][2], ">=100.0", self.out)
        self.assertEqual(self.rows[("D slice", "1.9.0")][2], ">=50.0", self.out)
        self.assertEqual(self.rows[("E approve", "-")][2], ">=0.0", self.out)
        self.assertIn("amended/100", self.out)
        self.assertIn("so this is not a repair rate", self.out)

    def test_record_warnings_per_100_and_by_kind(self):
        # a3: a decision with no source; a5: landed left open, one reason, grounding copied from a3
        # 3 h before; a6: grounding copied from a5 2 h before. Records without `plugin` are not asked.
        self.assertEqual(self.rows[("D slice", "1.9.0")][3], "100.0", self.out)
        self.assertEqual(self.rows[("J next", "1.9.0")][3], "300.0", self.out)
        self.assertEqual(self.rows[("L fix", "1.9.0")][3], "0.0", self.out)
        self.assertEqual(self.rows[("A redesign", "-")][3], "-", self.out)
        self.assertIn("decision-source 1, landed 1, one-reason 1, copied 2", self.out)

    def test_assumed_form_and_unverified_per_100(self):
        # the `ASSUMED:` form counts, the bare word does not
        self.assertEqual(self.rows[("A redesign", "-")][4:], ["50.0", "100.0"], self.out)
        self.assertEqual(self.rows[("D slice", "1.9.0")][4:], ["0.0", "0.0"], self.out)

    def test_only_the_amended_column_is_a_floor(self):
        self.assertIn("Lower bound: fixes typed into a worker chat never reach the archive", self.out)
        for key, cells in self.rows.items():
            self.assertTrue(cells[2].startswith(">="), (key, cells[2]))
            for cell in cells[:2] + cells[3:]:
                self.assertFalse(cell.startswith(">="), (key, cell))

    def test_skipped_rows_are_counted_by_cause(self):
        self.assertIn("skipped: 1 broken row(s), 1 row(s) whose file is missing or unreadable", self.out)

    def test_a_record_check_that_fails_skips_that_record_only(self):
        _doc, out = outcomes_in_process(self.home, lint_prompt=mock.Mock(side_effect=RecursionError("x")))
        self.assertIn("3 prompt(s)", out)                 # the 5 records with plugin= could not be read
        self.assertIn("skipped: 1 broken row(s), 1 row(s) whose file is missing or unreadable, "
                      "5 record(s) whose checks failed", out)
        self.assertNotIn("Traceback", out)

    def test_build_shims_loads_once_per_report(self):
        real = importlib.util.spec_from_file_location
        loads = []

        def spy(name, *a, **k):
            if name == "build_shims":
                loads.append(name)
            return real(name, *a, **k)
        with mock.patch.object(importlib.util, "spec_from_file_location", side_effect=spy):
            _doc, out = outcomes_in_process(self.home)
        self.assertIn("8 prompt(s)", out)
        self.assertEqual(len(loads), 1, out)

    def test_no_repo_or_file_name_without_repo(self):
        for word in ("acme", "beta", "portal", "shop", "cart", "signin", "hero", "gone"):
            self.assertNotIn(word, self.out.lower(), word)
        self.assertIn("--repo <name>", self.out)

    def test_repo_shows_that_repo_only(self):
        for name in ("beta-shop", "Beta Shop"):
            code, out = run_tool(DOCTOR, "--archive", "--outcomes", "--repo", name, home=self.home)
            self.assertEqual(code, 0, out)
            rows = outcome_rows(out)
            self.assertEqual(list(rows), [("A redesign", "-"), ("A redesign", "1.9.0")], out)
            self.assertEqual(rows[("A redesign", "-")][1:3], ["1 of 1", ">=100.0"], out)
            self.assertIn(f"repo {name}", out)
            self.assertNotIn("acme", out.lower())
            # matched by key or by its display name, the repo's skipped rows are counted all the same
            self.assertIn("skipped: 1 broken row(s), 1 row(s) whose file is missing or unreadable", out)
        code, out = run_tool(DOCTOR, "--outcomes", "--repo", "nowhere", home=self.home)
        self.assertEqual(code, 0, out)
        self.assertIn("0 prompt(s)", out)
        self.assertNotIn("skipped", out)

    def test_since_drops_older_prompts(self):
        code, out = run_tool(DOCTOR, "--archive", "--outcomes", "--since", "2026-11-01", home=self.home)
        self.assertEqual(code, 0, out)
        rows = outcome_rows(out)
        self.assertEqual(rows[("A redesign", "-")][:3], ["1", "1 of 1", ">=100.0"], out)   # b1, b2's word on it gone
        self.assertEqual(rows[("A redesign", "-")][4:], ["100.0", "200.0"], out)
        self.assertIn("7 prompt(s)", out)
        self.assertIn("since 2026-11-01", out)

    def test_bad_arguments_are_a_usage_error(self):
        for args in (("--since", "yesterday"), ("--since",), ("--repo",), ("--since", "2026-11-01", "--suite"),
                     ("--prompt", "x")):
            code, out = run_tool(DOCTOR, "--outcomes", *args, home=self.home)
            self.assertEqual(code, 2, (args, out))
            self.assertIn("--outcomes [--since <YYYY-MM-DD>] [--repo <name>]", out)

    def test_writes_nothing(self):
        def snapshot():
            return {p: (p.stat().st_mtime, p.read_bytes()) for p in self.home.rglob("*") if p.is_file()}
        before = snapshot()
        run_tool(DOCTOR, "--outcomes", home=self.home)
        self.assertEqual(snapshot(), before)

    def test_no_archive_yet(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out = run_tool(DOCTOR, "--archive", "--outcomes", home=Path(tmp))
        self.assertEqual(code, 0, out)
        self.assertIn("no archive yet", out)


if __name__ == "__main__":
    unittest.main()
