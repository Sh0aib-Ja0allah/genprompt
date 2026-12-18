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
        # At v1.9.0 every one has (1.10.0).
        # 1.11.0: humanize was new since v1.10.0, the floor tag, so it had a budget and no floor;
        # 1.11.1's re-pin at v1.11.0 gives it one, so every shipped command has a floor again.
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

    def test_the_tight_commands_keep_600_b_of_room(self):
        # 1.12.0 lane P: at 0981b54f these seven sat 80-412 B under the +5% WARN and redesign 184 B
        # under its budget, so any one-line rule fix tripped doctor. The cut gave each 600 B or more.
        # 1.12.1's re-pin at v1.12.0: a floor under 12,000 B has a whole +5% band under 600 B
        # (doctor's is 258 B at 5,165), so such a command keeps its whole band: no growth past the tag.
        room, short = {}, {}
        for cmd in ("doctor", "upgrade", "kickoff", "security", "commit", "cleanup", "hotfix"):
            load, _missing = self.doc.static_bytes(ROOT / "commands" / f"{cmd}.md", ROOT)
            floor = self.doc.FLOOR_BASE[cmd]
            room[cmd] = int(floor * (1 + self.doc.FLOOR_GROWTH_WARN)) - load
            if room[cmd] < min(600, int(floor * (1 + self.doc.FLOOR_GROWTH_WARN)) - floor):
                short[cmd] = room[cmd]
        load, _missing = self.doc.static_bytes(ROOT / "commands" / "redesign.md", ROOT)
        room["redesign (budget)"] = self.doc.COMMAND_BUDGETS["redesign"] - load
        if room["redesign (budget)"] < 600:
            short["redesign (budget)"] = room["redesign (budget)"]
        self.assertEqual(short, {}, room)


class Suite(unittest.TestCase):
    def test_suite_passes_on_this_repo(self):
        code, out = run_tool(DOCTOR, "--suite")
        self.assertEqual(error_lines(out), [], out)
        self.assertEqual(code, 0, out)

    def test_suite_has_no_warning_and_the_protocol_check_is_retired(self):
        # 1.4.1: PROTOCOL_MAX_BYTES and its WARN are retired; the R5 budgets and the +5% growth
        # WARN against the release floors (re-pinned at v1.13.0 for 1.14.0) govern
        # every command's load, PROTOCOL.md included.
        doc = load_doctor()
        self.assertFalse(hasattr(doc, "PROTOCOL_MAX_BYTES"))
        self.assertFalse(hasattr(doc, "check_protocol_size"))
        self.assertEqual(doc.FLOOR_BASE_REF, "v1.13.0")
        _code, out = run_tool(DOCTOR, "--suite")
        self.assertIn("Summary: 0 ERROR, 0 WARN", out)

    def test_unknown_argument_exits_2(self):
        code, _out = run_tool(DOCTOR, "--nope")
        self.assertEqual(code, 2)


class Setup(unittest.TestCase):
    """U6 (1.10.0): first-run diagnostics. doctor prints a Setup block first (Python, git and sh on
    PATH, the home and whether it is writable, hooks, local-rules, the plugin version), one line
    when the machine is ready and one `  fix:` line per problem; `--help` and `-h` print the usage.
    git and sh are found by PATH lookups only (doctor runs no subprocess), so a temp PATH holding
    stand-ins, or none, simulates a machine without them; the home is always a temp folder."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.home = self.tmp / "home"
        self.home.mkdir()
        self.version = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]

    py_flags: tuple = ()

    def bin_with(self, *names: str) -> Path:
        """A PATH folder holding stand-ins for `names` (git.exe/sh.exe on Windows, where PATHEXT
        decides; executable files elsewhere). Doctor only looks them up, never runs them."""
        folder = Path(tempfile.mkdtemp(prefix="bin-", dir=self.tmp))
        for name in names:
            f = folder / (name + ".exe" if os.name == "nt" else name)
            f.write_bytes(b"#!/bin/sh\nexit 0\n")
            f.chmod(0o755)
        return folder

    def doctor(self, *args: str, path: Path, **extra: str) -> tuple[int, list[str]]:
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8",
                   GENPROMPT_HOME=str(self.home), PATH=str(path))
        env.pop("GENPROMPT_HOOKS", None)
        env.pop("CLAUDE_CODE_GIT_BASH_PATH", None)        # Windows: another place doctor finds sh
        env.update(extra)
        proc = subprocess.run([sys.executable, *self.py_flags, str(DOCTOR), *args], cwd=str(ROOT), env=env,
                              capture_output=True, encoding="utf-8", errors="replace", check=False)
        return proc.returncode, (proc.stdout + proc.stderr).splitlines()

    def test_ready_machine_gets_one_setup_line_first(self):
        code, lines = self.doctor("--archive", path=self.bin_with("git", "sh"))
        self.assertEqual(code, 0, lines)
        first = lines[0]
        self.assertTrue(first.startswith(f"Setup: Python {sys.version_info[0]}.{sys.version_info[1]}."), lines)
        # Windows: os.access sees only the read-only flag, so an existing home is not called writable.
        state = "exists" if os.name == "nt" else "writable"
        for part in ("git yes", "sh yes", f"home {load_doctor().shown_home(self.home)} ({state})", "hooks on",
                     "local-rules absent", f"plugin {self.version}"):
            self.assertIn(part, first)
        self.assertEqual([ln for ln in lines if ln.startswith("  fix:")], [], lines)
        self.assertIn("Summary: 0 ERROR, 0 WARN", "\n".join(lines))

    def test_missing_git_or_sh_names_the_fix_and_changes_no_count(self):
        cases = {(): ("git MISSING", "sh MISSING"), ("sh",): ("git MISSING", "sh yes"),
                 ("git",): ("git yes", "sh MISSING")}
        for present, words in cases.items():
            with self.subTest(present=present):
                code, lines = self.doctor("--archive", path=self.bin_with(*present))
                self.assertEqual(code, 0, lines)            # setup is advice: no ERROR, no WARN
                self.assertIn("Summary: 0 ERROR, 0 WARN", "\n".join(lines))
                for w in words:
                    self.assertIn(w, lines[0])
                fixes = [ln for ln in lines if ln.startswith("  fix:")]
                self.assertEqual(len(fixes), sum("MISSING" in w for w in words), lines)
                self.assertEqual(lines[1:1 + len(fixes)], fixes, "fix lines sit under the Setup line")
                if "git" not in present:
                    self.assertTrue(any("git not found on PATH: install Git" in f for f in fixes), fixes)
                if "sh" not in present:
                    self.assertTrue(any("sh not found on PATH" in f and "Git for Windows" in f for f in fixes),
                                    fixes)

    def test_setup_never_prints_the_users_home(self):
        """R-U6 SHOULD-1: bug reports paste doctor's output into public issues, so a home under the
        user's home prints as ~/..., in the Setup line and in the Library line."""
        user = self.tmp / "someone"
        self.home = user / ".genprompt"
        self.home.mkdir(parents=True)
        _code, lines = self.doctor("--archive", path=self.bin_with("git", "sh"), HOME=str(user),
                                   USERPROFILE=str(user))
        self.assertIn("home ~/.genprompt (", lines[0])
        self.assertIn("no archive yet at ~/.genprompt/generated-prompts", "\n".join(lines))
        text = "\n".join(lines).replace("\\", "/")
        self.assertNotIn(user.as_posix(), text)
        self.assertNotIn(user.name + "/", text.replace("~/", ""))

    def test_suggest_fixes_never_prints_the_users_home(self):
        """R-U6 delta: --suggest-fixes, which utilities/doctor.md runs, names the archive and the
        backup folder as ~/..., with no archive and with one."""
        user = self.tmp / "someone"
        self.home = user / ".genprompt"
        self.home.mkdir(parents=True)
        path = self.bin_with("git", "sh")
        _code, lines = self.doctor("--suggest-fixes", path=path, HOME=str(user), USERPROFILE=str(user))
        self.assertIn("No archive at ~/.genprompt/generated-prompts: nothing to fix.", lines)
        shutil.rmtree(self.home)
        shutil.copytree(BAD, self.home)
        code, lines = self.doctor("--suggest-fixes", path=path, HOME=str(user), USERPROFILE=str(user))
        self.assertEqual(code, 0, lines)
        self.assertIn("Archive: ~/.genprompt/generated-prompts", lines)
        backup = next((ln for ln in lines if ln.startswith("BACK UP FIRST")), "")
        self.assertIn("copy the whole ~/.genprompt folder to a dated folder such as ~/.genprompt-backup-", backup)
        text = "\n".join(lines).replace("\\", "/")
        self.assertNotIn(user.as_posix(), text)
        self.assertNotIn(user.name + "/", text.replace("~/", ""))

    def test_an_unreadable_file_is_named_from_the_users_home(self):
        """R-U6 delta NIT: read()'s ERRORs (a broken install, a bad archive file) name the file as
        ~/... when it sits under the user's home, so a pasted report names no user."""
        from unittest import mock
        doc = load_doctor()
        doc.findings.clear()
        with mock.patch.object(doc, "user_home", return_value=self.tmp):
            self.assertIsNone(doc.read(self.tmp / "plugin" / "gone.md", "suite"))
        self.assertEqual(doc.findings, [("ERROR", "suite", "missing file: ~/plugin/gone.md")])

    def test_hooks_off_shows_why_without_naming_the_switch(self):
        path = self.bin_with("git", "sh")
        _code, lines = self.doctor("--archive", path=path, GENPROMPT_HOOKS="off")
        self.assertIn("hooks off (set in the environment)", lines[0])
        (self.home / "hooks-off").write_text("", encoding="utf-8")
        (self.home / "local-rules.md").write_text("- a rule\n", encoding="utf-8")
        _code, lines = self.doctor("--archive", path=path)
        self.assertIn("hooks off (a file in the genprompt home)", lines[0])
        self.assertIn("local-rules present", lines[0])
        self.assertNotIn("GENPROMPT_HOOKS", "\n".join(lines))

    def test_setup_comes_first_in_suite_runs_but_not_in_the_other_modes(self):
        path = self.bin_with("git", "sh")
        _code, lines = self.doctor("--suite", path=path)
        self.assertTrue(lines[0].startswith("Setup: "), lines[:3])
        _code, lines = self.doctor("--prompt", str(self.tmp / "none.md"), path=path)
        self.assertFalse(any(ln.startswith("Setup:") for ln in lines), lines)

    def test_help_prints_usage_and_exits_0(self):
        for flag in ("--help", "-h"):
            with self.subTest(flag=flag):
                code, lines = self.doctor(flag, path=self.bin_with("git", "sh"))
                self.assertEqual(code, 0, lines)
                text = "\n".join(lines)
                self.assertIn("Usage:", text)
                for mode in ("--help", "--suggest-fixes [--verbose] [--apply [--yes]]", "--prompt"):
                    self.assertIn(mode, text)
                self.assertIn("Setup", text)
                self.assertIn("writes nothing, except --suggest-fixes --apply", text)
                self.assertNotIn("never writes anything", text)
                self.assertNotIn("unknown argument", text)

    def test_help_works_without_docstrings(self):
        """R-U6 NIT-4: python -OO strips __doc__; --help still prints a usage line."""
        self.py_flags = ("-OO",)
        code, lines = self.doctor("--help", path=self.bin_with("git", "sh"))
        self.assertEqual(code, 0, lines)
        self.assertTrue(lines and lines[0].startswith("usage: doctor.py"), lines)

    def test_python_older_than_3_9_gets_the_install_line_before_anything_runs(self):
        """R-U6 NIT-1: the floor is 3.9 (archive.py's str.removeprefix). The check sits at the top of
        doctor.py, so a 3.8 run stops there with the fix and no traceback; it runs only as a script."""
        doc = load_doctor()                   # importing never exits, whatever the version
        script = ("import runpy, sys; sys.version_info = (3, 8, 18, 'final', 0); "
                  f"sys.argv = ['doctor.py', '--suite']; runpy.run_path({str(DOCTOR)!r}, run_name='__main__')")
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8",
                   GENPROMPT_HOME=str(self.home))
        proc = subprocess.run([sys.executable, "-c", script], cwd=str(ROOT), env=env, capture_output=True,
                              encoding="utf-8", errors="replace", check=False)
        self.assertEqual(proc.returncode, 1, proc.stderr)
        self.assertEqual(proc.stdout, "")
        self.assertEqual(proc.stderr.strip(),
                         f"genprompt doctor: Python 3.8.18 is older than 3.9: {doc.INSTALL_PYTHON}")

    # In-process, on a monkeypatched shutil.which and os.access (the plan's U6 test 2).

    def test_hooks_word_is_team_guard_off(self):
        """doctor words the hooks switch itself (team.py is too heavy to load per run); this keeps it
        equal to team.guard_off, the reading of hooks/run.sh that every status table uses."""
        from unittest import mock
        doc = load_doctor()
        spec = importlib.util.spec_from_file_location("team_for_setup_test", ROOT / "tools" / "team.py")
        team = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(team)
        for env_off, file_off in ((False, False), (True, False), (False, True), (True, True)):
            with self.subTest(env=env_off, file=file_off):
                marker = self.home / "hooks-off"
                if file_off:
                    marker.write_text("", encoding="utf-8")
                elif marker.exists():
                    marker.unlink()
                env = {"GENPROMPT_HOOKS": "off"} if env_off else {}
                with mock.patch.dict(os.environ, env, clear=False), mock.patch("shutil.which", return_value="/x"):
                    if not env_off:
                        os.environ.pop("GENPROMPT_HOOKS", None)
                    why = team.guard_off(self.home)
                    line = doc.setup_lines(self.home)[0]
                self.assertIn(f"hooks {f'off ({why})' if why else 'on'},", line)

    def test_unwritable_home_names_the_fix(self):
        from unittest import mock
        doc = load_doctor()
        with mock.patch("shutil.which", return_value="/usr/bin/x"), mock.patch("os.access", return_value=False):
            lines = doc.setup_lines(self.home)
        shown = doc.shown_home(self.home)
        self.assertIn(f"home {shown} (NOT writable)", lines[0])
        self.assertEqual(lines[1:], [f"  fix: home {shown} is not writable: make it "
                                     f"writable, or set GENPROMPT_HOME to a folder you own"])

    def test_a_home_probe_that_cannot_stat_is_not_writable_and_no_crash(self):
        """R-U6 NIT-2: Path.exists raises PermissionError under a folder the user cannot search."""
        from unittest import mock
        doc = load_doctor()
        with mock.patch("shutil.which", return_value="/usr/bin/x"), \
                mock.patch.object(Path, "exists", side_effect=PermissionError(13, "denied")), \
                mock.patch.object(Path, "is_file", side_effect=PermissionError(13, "denied")):
            lines = doc.setup_lines(self.home / "x", nt=False)
        self.assertIn("(NOT writable)", lines[0])
        self.assertIn("hooks on", lines[0])
        self.assertIn("local-rules absent", lines[0])

    def test_a_home_not_made_yet_is_fine_when_its_parent_is_writable(self):
        from unittest import mock
        doc = load_doctor()
        new = self.home / "deeper" / ".genprompt"
        with mock.patch("shutil.which", return_value="/usr/bin/x"):
            posix = doc.setup_lines(new, nt=False)
            nt = doc.setup_lines(new, nt=True)
            nt_existing = doc.setup_lines(self.home, nt=True)
        self.assertIn(f"home {doc.shown_home(new)} (not created yet, writable)", posix[0])
        self.assertEqual(posix[1:], [])
        # R-U6 NIT-2: on Windows os.access proves nothing beyond the read-only flag: no "writable".
        self.assertIn("(not created yet)", nt[0])
        self.assertIn("(exists)", nt_existing[0])
        self.assertNotIn("writable", nt[0] + nt_existing[0])

    def test_windows_finds_sh_beside_git_for_windows(self):
        # Git for Windows' default install puts only Git\cmd on PATH; sh.exe sits in Git\bin, where
        # Claude Code's Bash tool (Git Bash) finds it. Not a missing sh, on Windows only.
        from unittest import mock
        doc = load_doctor()
        git = self.tmp / "Git" / "cmd" / "git.exe"
        sh = self.tmp / "Git" / "bin" / "sh.exe"
        for f in (git, sh):
            f.parent.mkdir(parents=True)
            f.write_bytes(b"")
        which = {"git": str(git)}.get
        with mock.patch("shutil.which", side_effect=which):
            on_nt = doc.setup_lines(self.home, nt=True)
            on_posix = doc.setup_lines(self.home, nt=False)
        self.assertIn("sh yes", on_nt[0])
        self.assertEqual(on_nt[1:], [])
        self.assertIn("sh MISSING", on_posix[0])

    def test_windows_finds_sh_in_the_other_git_layouts(self):
        """R-U6 NIT-3: git from Git's mingw64/bin, from Scoop's shims, or only Claude Code's
        CLAUDE_CODE_GIT_BASH_PATH: sh is found in each, on Windows only."""
        from unittest import mock
        doc = load_doctor()

        def make(*parts: str) -> Path:
            f = self.tmp.joinpath(*parts)
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(b"")
            return f
        mingw_git = make("G1", "mingw64", "bin", "git.exe")
        make("G1", "usr", "bin", "sh.exe")
        scoop_git = make("scoop", "shims", "git.exe")
        make("scoop", "apps", "git", "current", "bin", "sh.exe")
        bash = make("G3", "bin", "bash.exe")
        make("G3", "bin", "sh.exe")
        cases = {"mingw64": (str(mingw_git), {}), "scoop": (str(scoop_git), {}),
                 "bash path": (None, {"CLAUDE_CODE_GIT_BASH_PATH": str(bash)})}
        for name, (git, env) in cases.items():
            with self.subTest(layout=name):
                which = {"git": git}.get
                with mock.patch.dict(os.environ, env), mock.patch("shutil.which", side_effect=which):
                    if not env:
                        os.environ.pop("CLAUDE_CODE_GIT_BASH_PATH", None)
                    self.assertIn("sh yes", doc.setup_lines(self.home, nt=True)[0])
                    self.assertIn("sh MISSING", doc.setup_lines(self.home, nt=False)[0])


class DoctorDoc(unittest.TestCase):
    def test_protocol_free_list_names_every_protocol_free_utility(self):
        """utilities/doctor.md's suite list names the protocol-free utilities, which
        build_shims.PROTOCOL_FREE holds and the generator comparison enforces. U5 (1.10.0) added
        history and learn there; the list must name every one, and only real commands."""
        spec = importlib.util.spec_from_file_location("build_shims_for_doctor_doc", ROOT / "tools" / "build_shims.py")
        bs = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bs)
        text = " ".join((ROOT / "utilities" / "doctor.md").read_text(encoding="utf-8").split())
        m = re.search(r"except the protocol-free utilities \(([^)]*)\)", text)
        self.assertIsNotNone(m, "utilities/doctor.md no longer lists the protocol-free utilities")
        named = set(re.findall(r"`([a-z-]+)`", m.group(1)))
        self.assertLessEqual(set(bs.PROTOCOL_FREE), named)
        for name in sorted(named):
            self.assertTrue((ROOT / "commands" / f"{name}.md").is_file(), name)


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

    def test_humanize_launcher_grant_only_on_humanize_in_its_exact_form(self):
        grant = 'Bash(sh "${CLAUDE_PLUGIN_ROOT}/tools/genprompt-humanize":*)'
        self.assertEqual([e for e in self.errors() if "humanize" in e], [])
        self.edit("slice", ", ListAgents", ", " + grant + ", ListAgents")
        self.assertTrue(any("commands/slice.md: only :humanize may run tools/genprompt-humanize" in e
                            for e in self.errors()))
        self.edit("humanize", grant, grant.replace('sh "${CLAUDE_PLUGIN_ROOT}/tools/genprompt-humanize"',
                                                   "sh ${CLAUDE_PLUGIN_ROOT}/tools/genprompt-humanize"))
        self.assertTrue(any("humanize.md: :humanize must carry exactly one launcher grant" in e
                            for e in self.errors()))

    def test_humanize_grant_missing_is_an_error(self):
        self.edit("humanize", ", " + 'Bash(sh "${CLAUDE_PLUGIN_ROOT}/tools/genprompt-humanize":*)', "")
        self.assertTrue(any("humanize.md: :humanize must carry exactly one launcher grant" in e
                            and "(found: none)" in e for e in self.errors()))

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


class BlockGaps(unittest.TestCase):
    """1.12.0 (audit A2 #1, PLUGIN-CODE #1 and #3): a §6 row an archetype grades, or a flag its
    command offers, needs its block in the archetype's excerpt, or a smaller model improvises it."""

    def setUp(self):
        self.doc = load_doctor()
        self.doc.findings.clear()

    def test_the_audits_gaps_are_found(self):
        gaps = self.doc.block_gaps()
        for gap in ("U-hotfix: row 13 (stop-list) needs §4.13", "U-hotfix: row 5 (source of truth) needs §4.6",
                    "H-commit: row 6 (skepticism) needs §4.7", "H-commit: --pr needs §4.23",
                    "S-upgrade: row 13 (stop-list) needs §4.13"):
            self.assertIn(gap, gaps)
        # 1.11.1's lane K put the mode-flag lines in every excerpt, so the audit's flag gaps are gone
        for gap in ("U-hotfix: --attended needs §4.19", "I-roadmap: --attended needs §4.19",
                    "C-kickoff: --unattended needs §4.8"):
            self.assertNotIn(gap, gaps)

    def test_complete_excerpts_and_exempt_rows_have_no_gap(self):
        gaps = self.doc.block_gaps()
        for stem in ("A-redesign", "D-slice", "L-fix", "Y-feedback", "Z-sync",     # complete
                     "E-approve", "J-next", "K-resume"):           # deltas inherit the running prompt's
            self.assertEqual([g for g in gaps if g.startswith(stem + ":")], [], stem)
        # row 11 is `N/A: read-only / commit-only` for a read-only archetype
        self.assertEqual([g for g in gaps if "row 11" in g], [])
        # --short's §4.29 is read on demand by design (IMP-11), never carried
        self.assertEqual([g for g in gaps if "§4.29" in g], [])

    def test_a_new_gap_warns_a_baselined_one_is_info_and_a_fixed_one_says_so(self):
        gaps = self.doc.block_gaps()
        self.doc.check_block_gaps(baseline=frozenset(gaps[1:]) | {"Q-security: row 13 (stop-list) needs §4.13"})
        warns = [m for s, _a, m in self.doc.findings if s == "WARN"]
        self.assertEqual(len(warns), 1, warns)
        self.assertIn(gaps[0], warns[0])
        self.assertEqual(self.doc.info_counts["block gap (1.12.0 baseline)"], len(gaps) - 1)
        self.assertEqual(self.doc.info_counts["block gap fixed"], 1)

    def test_the_repo_has_no_new_gap(self):
        self.doc.check_block_gaps()
        self.assertEqual([f for f in self.doc.findings if f[0] in ("ERROR", "WARN")], [])
        self.assertEqual(sorted(self.doc.block_gaps()), sorted(self.doc.BLOCK_GAP_BASELINE))

    def test_a_renamed_row_or_block_is_an_error_not_a_silent_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(ROOT / "guide", root / "guide")
            shutil.copytree(ROOT / "commands", root / "commands")
            blocks = root / "guide" / "03-blocks.md"
            blocks.write_text(blocks.read_text(encoding="utf-8").replace(
                "### 4.7 Current-state skepticism", "### 4.7 Current-state doubt"), encoding="utf-8")
            self.doc.check_block_gaps(root=root)
        errors = [m for s, _a, m in self.doc.findings if s == "ERROR"]
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("§4.7", errors[0])
        self.assertIn("skepticism", errors[0])

    def edited_root(self, tmp: str, edits: dict[str, tuple[str, str]]) -> Path:
        root = Path(tmp)
        shutil.copytree(ROOT / "guide", root / "guide")
        shutil.copytree(ROOT / "commands", root / "commands")
        for rel, (old, new) in edits.items():
            f = root / rel
            text = f.read_text(encoding="utf-8")
            self.assertIn(old, text, rel)
            f.write_text(text.replace(old, new), encoding="utf-8")
        return root

    def test_a_term_matches_a_whole_word_only(self):
        # R-lint N9a: "mode" in "model" is no MODE block
        with tempfile.TemporaryDirectory() as tmp:
            self.doc.check_block_gaps(root=self.edited_root(tmp, {"guide/04-checklist.md": ("a MODE block", "a MODEL block")}))
        errors = [m for s, _a, m in self.doc.findings if s == "ERROR"]
        self.assertEqual(len(errors), 1, errors)
        self.assertIn('"mode"', errors[0])

    def test_inputs_it_cannot_parse_are_errors_not_fixed_gaps(self):
        # R-lint N9b: a reformatted flag table, an excerpt without its §6 table, or a shim without its
        # argument-hint gave no gaps, and the baseline read that as "block gap fixed"
        for rel, old, new, says in (
                ("guide/08-grammar.md", "| `--attended` / `--unattended` | Force", "| `--attended` / `--unattended` | x | y | Force",
                 "--attended"),
                ("guide/blocks/U-hotfix.md", "## §6", "## Section 6", "U-hotfix"),
                ("commands/hotfix.md", "argument-hint:", "argument-hints:", "hotfix")):
            self.doc.findings.clear()
            self.doc.info_counts.clear()
            with tempfile.TemporaryDirectory() as tmp:
                self.doc.check_block_gaps(root=self.edited_root(tmp, {rel: (old, new)}))
            errors = [m for s, _a, m in self.doc.findings if s == "ERROR"]
            self.assertTrue(any(says in e for e in errors), (rel, errors))


class OneWriter(unittest.TestCase):
    """R-lint-2: every line archive.py and doctor.py print goes through doctor.write(), which redacts
    secrets; a direct print or stream write is how H2 (the dry-run card) leaked."""

    # The Python floor check runs before anything is defined and prints only the version; FileLock
    # writes its token (pid, time, random hex) to the lock file it opened, not to a terminal.
    EXEMPT = {("doctor.py", "sys.exit", None), ("doctor.py", "os.write", "__enter__")}
    SIDE_DOOR = re.compile(r"logging\.\w+|os\.write|traceback\.print\w*|warnings\.warn\w*")
    SUBPROCESS = re.compile(r"subprocess\.(?:run|call|check_call|check_output|Popen)")

    def direct_writes(self, path: Path) -> list[str]:
        import ast
        tree = ast.parse(path.read_text(encoding="utf-8"))
        out = []

        def walk(node, func: str | None) -> None:
            for child in ast.iter_child_nodes(node):
                name = child.name if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) else func
                if isinstance(child, ast.Call):
                    f = child.func
                    what = (f.id if isinstance(f, ast.Name) else
                            ast.unparse(f) if isinstance(f, ast.Attribute) else "")
                    if self.SUBPROCESS.fullmatch(what):     # R-lint-4 N6: its output goes straight out
                        kw = {k.arg for k in child.keywords}
                        if "capture_output" not in kw and not {"stdout", "stderr"} <= kw:
                            what += " without capture"
                    direct = (what == "print" or what.endswith(" without capture") or self.SIDE_DOOR.fullmatch(what)
                              or re.fullmatch(r"sys\.(?:stdout|stderr|__stdout__|__stderr__)(?:\.buffer)?\.write", what)
                              or (what == "sys.exit" and child.args and (
                                  isinstance(child.args[0], ast.JoinedStr)
                                  or (isinstance(child.args[0], ast.Constant) and isinstance(child.args[0].value, str)))))
                    if direct and not (path.name == "doctor.py" and func == "write") \
                            and (path.name, what, func) not in self.EXEMPT:
                        out.append(f"{path.name}:{child.lineno} {what} in {func}")
                    # R-lint-3 M4: repr() writes a separator as an escape a shape cannot see past
                    if what in ("repr", "doctor.repr") and func != "shown":
                        out.append(f"{path.name}:{child.lineno} repr() in {func}: use shown()")
                # an f-string's !r is repr() too, unless it shows a constant
                if isinstance(child, ast.FormattedValue) and child.conversion == ord("r") \
                        and not isinstance(child.value, ast.Constant):
                    out.append(f"{path.name}:{child.lineno} !r in {func}: use shown()")
                if isinstance(child, ast.Raise) and isinstance(child.exc, ast.Call) \
                        and ast.unparse(child.exc.func) == "SystemExit" and child.exc.args \
                        and not (isinstance(child.exc.args[0], ast.Constant) and isinstance(child.exc.args[0].value, int)):
                    out.append(f"{path.name}:{child.lineno} SystemExit(<message>) in {func}")
                walk(child, name)
        walk(tree, None)
        return out

    def test_the_guard_finds_each_form(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "archive.py"
            f.write_text("import sys\ndef f(x):\n    print(x)\n    sys.stderr.write(x)\n    y = f'{x!r}'\n"
                         "    z = repr(x)\n    w = f'{\"c\"!r}'\n    raise SystemExit(f'bad {x}')\n", encoding="utf-8")
            got = self.direct_writes(f)
        self.assertEqual([g.split(" ", 1)[1].split(" in ")[0] for g in got],
                         ["print", "sys.stderr.write", "!r", "repr()", "SystemExit(<message>)"])

    def test_the_guard_finds_the_side_doors(self):
        # R-lint-4 N6: logging, os.write, a traceback or warning printer, and a subprocess whose
        # output is not captured each reach the terminal without redact()
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "archive.py"
            f.write_text("import logging, os, subprocess, traceback, warnings\ndef f(x):\n    logging.info(x)\n"
                         "    os.write(1, x)\n    traceback.print_exc()\n    warnings.warn(x)\n"
                         "    subprocess.run(['git'])\n    subprocess.run(['git'], stdout=subprocess.PIPE)\n"
                         "    subprocess.run(['git'], capture_output=True)\n"
                         "    subprocess.run(['git'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)\n",
                         encoding="utf-8")
            got = self.direct_writes(f)
        self.assertEqual([g.split(" ", 1)[1].split(" in ")[0] for g in got],
                         ["logging.info", "os.write", "traceback.print_exc", "warnings.warn",
                          "subprocess.run without capture", "subprocess.run without capture"])

    def test_both_tools_end_in_the_guarded_handler(self):
        for name in ("archive.py", "doctor.py"):
            src = (ROOT / "tools" / name).read_text(encoding="utf-8")
            self.assertRegex(src.split('if __name__ == "__main__":')[-1], r"sys\.exit\((?:doctor\.)?guarded\(main, ",
                             name)

    def test_an_uncaught_error_prints_its_type_and_a_redacted_message(self):
        doc = load_doctor()
        token = "gh" + "p_" + "a1B2c3D4e5" * 4

        def boom(_argv):
            raise KeyError(f"origin https://dev:{token}@github.com/o/r.git")
        buf = io.StringIO()
        with contextlib.redirect_stderr(buf), contextlib.redirect_stdout(buf):
            code = doc.guarded(boom, [], "archive.py")
        self.assertEqual(code, 1)
        self.assertIn("KeyError", buf.getvalue())
        self.assertIn("<redacted: a GitHub token>", buf.getvalue())
        self.assertNotIn("a1B2c3D4", buf.getvalue())
        self.assertNotIn("Traceback", buf.getvalue())

    def test_no_direct_print_or_stream_write(self):
        self.assertEqual([w for f in ("archive.py", "doctor.py") for w in self.direct_writes(ROOT / "tools" / f)], [])

    def test_the_writer_redacts_both_streams(self):
        doc = load_doctor()
        token = "gh" + "p_" + "a1B2c3D4e5" * 4
        for err in (False, True):
            buf = io.StringIO()
            with contextlib.redirect_stderr(buf) if err else contextlib.redirect_stdout(buf):
                doc.write(f"origin https://dev:{token}@github.com/o/r.git\n", err=err)
            self.assertNotIn("a1B2c3D4", buf.getvalue())
            self.assertIn("<redacted: a GitHub token>", buf.getvalue())


class FileRefs(unittest.TestCase):
    """1.11.0 (plan R2): a rules-file path in runtime Markdown must exist, sub-folders included."""

    def test_a_missing_sub_folder_path_is_found(self):
        doc = load_doctor()
        text = ("Grep `guide/humanize/examples.md`, then guide/humanize/x.md and guide\\blocks\\nope.md; "
                "guide/08-grammar.md and guide/blocks/picker.md exist.")
        self.assertEqual(doc.missing_file_refs(text), ["guide/humanize/x.md", "guide/blocks/nope.md"])

    def test_a_unit_test_path_is_not_a_rules_file(self):
        # PE ruling 12-12: the Agensi bundle leaves out tools/tests/, so CONTRIBUTING.md's mention
        # of a test file must not fail the extracted bundle's doctor run
        doc = load_doctor()
        self.assertEqual(doc.missing_file_refs("see tools/tests/test_nope.py and tools/nope.py"),
                         ["tools/nope.py"])

    def test_the_repo_names_no_missing_file(self):
        doc = load_doctor()
        doc.findings.clear()
        doc.check_suite()
        self.assertEqual([m for _s, _a, m in doc.findings if "file reference" in m], [])


if __name__ == "__main__":
    unittest.main()
