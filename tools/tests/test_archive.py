"""tools/archive.py: the deterministic archive writer. Every test writes into a temporary
GENPROMPT_HOME, never into ~/.genprompt."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import FIXTURES, ROOT, error_lines, run_tool  # noqa: E402

ARCHIVE_PY = ROOT / "tools" / "archive.py"
DOCTOR = ROOT / "tools" / "doctor.py"
PASS_FILE = FIXTURES / "lint" / "2026-10-07-slice-s02-lint-pass.md"
BODY = PASS_FILE.read_text(encoding="utf-8").split("\n", 1)[1]


# 1.9.0: archive.py writes the plugin's own version as line 1's last field
VERSION = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
PLUGIN = f" | plugin={VERSION} -->"
ARCHIVED = PASS_FILE.read_text(encoding="utf-8").replace(" -->", PLUGIN, 1)


def parts(**over) -> dict:
    p = {"key": "lint-demo", "repo": "lint-demo", "path": "/srv/repos/lint-demo",
         "date": "2026-10-07", "archetype": "D", "follows": "-", "slug": "s02-lint-pass",
         "task": "Slice S02: add the settings page", "flags": "-", "via": "cwd", "lock": "accepted",
         "body": BODY}
    p.update(over)
    return p


class ArchiveWriter(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.home = Path(self._tmp.name)
        self.arch = self.home / "generated-prompts"
        self.shard = self.arch / "by-repo" / "lint-demo.tsv"
        self.file = self.arch / "lint-demo" / "2026-10-07-slice-s02-lint-pass.md"

    def tearDown(self):
        self._tmp.cleanup()

    def run_archive(self, data: dict, *flags: str) -> tuple[int, str]:
        src = self.home.parent / f"{self.home.name}-parts.json"
        src.write_text(json.dumps(data), encoding="utf-8")
        try:
            return run_tool(ARCHIVE_PY, *flags, str(src), home=self.home)
        finally:
            src.unlink()

    def data_rows(self) -> list[str]:
        return [ln for ln in self.shard.read_text(encoding="utf-8").splitlines()
                if ln.strip() and not ln.startswith("#")]

    # E-13 (§8.1): --split siblings are separate archive.py runs sharing one follows and slug base.
    def test_split_siblings_archive_under_one_follows(self):
        parent = "2026-10-06-plan-settings.md"
        for slug, task in (("s02-w1", "W1/2: settings API"), ("s02-w2", "W2/2: settings UI"),
                           ("s02-merge", "merge/2: merge and verify W1, W2")):
            code, out = self.run_archive(parts(slug=slug, task=task, follows=parent, flags="--split"))
            self.assertEqual(code, 0, out)
            self.assertNotIn("unknown flag", out)
        rows = self.data_rows()
        self.assertEqual([re.split(r"\t| \| ", r)[2] for r in rows],
                         ["s02-w1", "s02-w2", "s02-merge"])
        for slug in ("s02-w1", "s02-w2", "s02-merge"):
            head = (self.arch / "lint-demo" / f"2026-10-07-slice-{slug}.md").read_text(
                encoding="utf-8").splitlines()[0]
            self.assertIn(f"follows={parent}", head)

    def test_new_shard_gets_header_lines_and_a_valid_file(self):
        code, out = self.run_archive(parts())
        self.assertEqual(code, 0, out)
        self.assertIn("ARCHIVED", out)
        lines = self.shard.read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines[0], "# genprompt shard: lint-demo  (path: /srv/repos/lint-demo)")
        self.assertEqual(lines[2], "# schema: v3")
        self.assertEqual(lines[3], "2026-10-07 | D | s02-lint-pass | 2026-10-07-slice-s02-lint-pass.md | "
                                   "Slice S02: add the settings page")
        self.assertEqual(self.file.read_text(encoding="utf-8"), ARCHIVED)
        # doctor agrees: the per-file lint and the whole-archive check are both clean
        code, out = run_tool(DOCTOR, "--prompt", str(self.file))
        self.assertEqual(code, 0, out)
        code, out = run_tool(DOCTOR, "--archive", home=self.home)
        self.assertEqual(error_lines(out), [], out)

    def test_existing_shard_appends_below_the_last_line(self):
        self.assertEqual(self.run_archive(parts())[0], 0)
        code, out = self.run_archive(parts(slug="s03-next", task="Slice S03"))
        self.assertEqual(code, 0, out)
        self.assertEqual(len(self.data_rows()), 2)
        self.assertTrue(self.data_rows()[1].startswith("2026-10-07 | D | s03-next | 2026-10-07-slice-s03-next.md"))
        self.assertEqual(self.shard.read_text(encoding="utf-8").count("# schema: v3"), 1)

    def test_legacy_shard_row_goes_below_the_marker(self):
        self.shard.parent.mkdir(parents=True)
        self.shard.write_text("# genprompt shard: lint-demo  (path: x)\n# Fields: d\n"
                              "# schema: legacy rows first; v3 rows go below the marker line at the end of this file\n"
                              "2026-06-01 | slice | old | - | old row\n# --- v3 ---", encoding="utf-8")
        code, out = self.run_archive(parts())
        self.assertEqual(code, 0, out)
        lines = self.shard.read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines[-2], "# --- v3 ---")
        self.assertTrue(lines[-1].startswith("2026-10-07 | D | s02-lint-pass"))

    def test_existing_file_is_refused_without_replace(self):
        self.assertEqual(self.run_archive(parts())[0], 0)
        before = (self.shard.read_text(encoding="utf-8"), self.file.read_text(encoding="utf-8"))
        code, out = self.run_archive(parts(task="a second try"))
        self.assertEqual(code, 3, out)
        self.assertIn("REFUSED", out)
        self.assertEqual((self.shard.read_text(encoding="utf-8"), self.file.read_text(encoding="utf-8")), before)

    def test_the_refusal_steers_to_a_new_slug_not_to_replace(self):
        # S-3 (F-HR-1): the lure was "Use --replace to fix"; §10.6: a new request, a new slug.
        self.assertEqual(self.run_archive(parts())[0], 0)
        code, out = self.run_archive(parts(task="a second try"))
        self.assertEqual(code, 3, out)
        self.assertIn("A new request: pick a new slug (`<slug>-reissue-<n>`); --replace only "
                      "re-archives this same request (§10.6)", out)
        self.assertNotIn("Use --replace to fix", out)

    def test_dry_run_writes_nothing(self):
        code, out = self.run_archive(parts(), "--dry-run")
        self.assertEqual(code, 0, out)
        self.assertIn("DRY RUN: nothing written.", out)
        self.assertIn("row          2026-10-07 | D | s02-lint-pass", out)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_fail_refuses_before_writing_and_keeps_the_parts_file(self):
        # IMP-02 (1.6.0): the checks run on the composed text first; a FAIL writes nothing, and the
        # parts file, which holds the whole prompt, stays where it is
        bad = BODY.split("| # | Item |")[0]                    # no self-check table
        src = self.home.parent / f"{self.home.name}-kept.json"
        src.write_text(json.dumps(parts(body=bad)), encoding="utf-8")
        self.addCleanup(src.unlink)
        code, out = run_tool(ARCHIVE_PY, str(src), home=self.home)
        self.assertEqual(code, 4, out)
        self.assertIn("FAIL  self-check", out)
        self.assertIn("NOT ARCHIVED: 1 check(s) FAILED", out)
        self.assertNotIn("ARCHIVED WITH ERRORS", out)
        self.assertFalse(self.file.exists())
        self.assertFalse(self.shard.exists())
        self.assertTrue(src.exists())

    def test_warnings_alone_archive_with_exit_0(self):
        code, out = self.run_archive(parts(body=BODY.replace("Start with CHECKPOINT A now.", "Thanks.")))
        self.assertEqual(code, 0, out)
        self.assertIn("WARN  terminal-imperative", out)
        self.assertIn("(1 warning(s))", out)

    def test_a_refused_run_needs_no_replace(self):
        # IMP-02: a refusal wrote nothing, so the fixed re-run is a plain run, and --replace keeps
        # its one job (rewriting a file this turn archived)
        bad = BODY.split("| # | Item |")[0]
        self.assertEqual(self.run_archive(parts(body=bad))[0], 4)
        code, out = self.run_archive(parts(task="Slice S02, fixed"))
        self.assertEqual(code, 0, out)
        self.assertEqual(self.file.read_text(encoding="utf-8"), ARCHIVED)
        self.assertEqual(self.data_rows(), ["2026-10-07 | D | s02-lint-pass | 2026-10-07-slice-s02-lint-pass.md | "
                                            "Slice S02, fixed"])
        code, out = self.run_archive(parts(task="Slice S02, again"), "--replace")
        self.assertEqual(code, 0, out)
        self.assertIn("(replaced)", out)

    def test_replace_never_duplicates_the_row(self):
        self.assertEqual(self.run_archive(parts(slug="s01-first", task="first"))[0], 0)
        self.assertEqual(self.run_archive(parts())[0], 0)
        self.assertEqual(self.run_archive(parts(slug="s03-third", task="third"))[0], 0)
        for _ in range(2):
            self.assertEqual(self.run_archive(parts(task="again"), "--replace")[0], 0)
        rows = self.data_rows()
        self.assertEqual(len(rows), 3, rows)
        self.assertEqual(sum(1 for r in rows if "2026-10-07-slice-s02-lint-pass.md" in r), 1)
        self.assertTrue(rows[1].endswith("| again"), rows)        # rewritten in place, order kept

    def test_replace_on_a_new_file_just_archives_it(self):
        code, out = self.run_archive(parts(), "--replace")
        self.assertEqual(code, 0, out)
        self.assertEqual(len(self.data_rows()), 1)

    def test_task_is_normalised_not_refused(self):
        code, out = self.run_archive(parts(task="has a | pipe and an em—dash " + "x" * 220))
        self.assertEqual(code, 0, out)
        self.assertIn("WARN  task  replaced '|'", out)
        task = self.data_rows()[0].split(" | ", 4)[4]
        self.assertLessEqual(len(task), 200)
        self.assertNotIn("|", task)

    def test_bad_structural_field_exits_2_and_writes_nothing(self):
        code, out = self.run_archive(parts(slug="Not A Slug"))
        self.assertEqual(code, 2, out)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_22_and_23_row_self_checks_are_accepted_by_archive_and_doctor(self):
        # E-08 appends row 23; every prompt archived before it has 22 rows. Both stay valid.
        head = BODY.split("| # | Item |")[0]
        for rows in (22, 23):
            table = "| # | Item | Verdict | Reason |\n|---|---|---|---|\n" + "".join(
                f"| {n} | item {n} | PASS | reason {n} |\n" for n in range(1, rows + 1))
            code, out = self.run_archive(parts(body=head + table, slug=f"s02-rows-{rows}"))
            self.assertEqual(code, 0, out)
            self.assertIn("PASS  self-check", out)
        code, out = run_tool(DOCTOR, "--archive", home=self.home)
        self.assertEqual(error_lines(out), [], out)

    def test_status_row_writes_only_the_shard(self):
        code, out = self.run_archive({"key": "lint-demo", "path": "/srv/repos/lint-demo", "date": "2026-10-08",
                                      "archetype": "none", "slug": "s02-closeout",
                                      "task": "status: verified, no prompt emitted; abc1234"})
        self.assertEqual(code, 0, out)
        self.assertEqual(self.data_rows(), ["2026-10-08 | none | s02-closeout | - | "
                                            "status: verified, no prompt emitted; abc1234"])
        self.assertFalse((self.arch / "lint-demo").exists())

    def test_missing_or_unknown_vocabulary_warns_but_archives(self):
        data = parts(via="guess")
        data.pop("lock")
        code, out = self.run_archive(data)
        self.assertEqual(code, 0, out)
        self.assertIn("WARN  header-vocab", out)
        self.assertIn("lock missing", out)
        self.assertIn("via=guess is not argument|continuation|cwd|ask", out)
        self.assertTrue(self.file.exists())

    def test_doctor_stats_count_via_lock_and_flags(self):
        runs = [("s10-a", "--go --brief", "argument", "go"),          # an archived pre-1.7.0 header
                ("s11-b", "-", "cwd", "accepted"),
                ("s12-c", "--verbose", "continuation", "corrected"),
                ("s13-d", "--unattended", "cwd", "accepted")]
        for slug, flags, via, lock in runs:
            self.assertEqual(self.run_archive(parts(slug=slug, flags=flags, via=via, lock=lock))[0], 0)
        old = parts(slug="s09-old")
        for k in ("flags", "via", "lock"):
            old.pop(k)
        self.assertEqual(self.run_archive(old)[0], 0)          # a pre-E-05 style header
        code, out = run_tool(DOCTOR, "--archive", home=self.home)
        self.assertEqual(error_lines(out), [], out)
        self.assertIn("Measured (flags/via/lock in the header): 4 file(s); 1 older file(s) predate the fields", out)
        self.assertIn("via:   argument 1, continuation 1, cwd 2", out)
        self.assertIn("lock:  go 1, accepted 2, corrected 1; correction rate 33% of 3 confirmed locks", out)
        self.assertIn("flags: --go 1/4, --dry-run 0/4, --verbose 1/4, --unattended 1/4, --brief 1/4", out)
        self.assertNotIn("WARN", out.split("Summary:")[0])         # old headers are never flagged

    def test_auto_go_is_counted_apart_from_confirmed_locks(self):
        for slug, lock in (("s20-a", "auto"), ("s21-b", "auto"), ("s22-c", "accepted"), ("s23-d", "corrected")):
            self.assertEqual(self.run_archive(parts(slug=slug, flags="-", via="argument", lock=lock))[0], 0)
        code, out = run_tool(DOCTOR, "--archive", home=self.home)
        self.assertEqual(error_lines(out), [], out)
        self.assertIn("lock:  auto 2, accepted 1, corrected 1; correction rate 50% of 2 confirmed locks", out)

    def test_optional_header_fields_are_written_in_order(self):
        code, out = self.run_archive(parts(lock="go", flags="--go", via="cwd"))
        self.assertEqual(code, 0, out)
        first = self.file.read_text(encoding="utf-8").splitlines()[0]
        self.assertTrue(first.endswith("| follows=- | flags=--go | via=cwd | lock=go" + PLUGIN), first)

    # E-12 (§10.8): `sent` is written only with --send, and no --send means no field at all.
    # A17 (1.8.3, the PE's ruling (i)): §10.8 item 5, the parts always carry copy and only the hook
    # writes a name, so a lone named `sent` in parts is refused (below); the case that wrote one
    # here became a team record (§10.9 item 4), whose ", "-joined names list archive.py still takes.
    def test_sent_field_records_delivered_declined_or_nothing(self):
        team = "genprompt : Worker B, genprompt : Worker C"
        cases = [("s30-team", "--send --team", team, f"| lock=accepted | sent={team}"),
                 ("s31-copy", "--go --send", "copy", "| lock=go | sent=copy"),
                 ("s32-none", "-", None, "| lock=accepted")]
        for slug, flags, sent, tail in cases:
            data = parts(slug=slug, flags=flags, lock="go" if "--go" in flags else "accepted")
            if sent is not None:
                data["sent"] = sent
            code, out = self.run_archive(data)
            self.assertEqual(code, 0, out)
            self.assertNotIn("WARN  header-vocab", out)
            path = self.arch / "lint-demo" / f"2026-10-07-slice-{slug}.md"
            first = path.read_text(encoding="utf-8").splitlines()[0]
            self.assertTrue(first.endswith(tail + PLUGIN), first)
            if sent is None:
                self.assertNotIn("sent=", first)
        code, out = run_tool(DOCTOR, "--archive", home=self.home)
        self.assertEqual(error_lines(out), [], out)
        self.assertIn("send:  sent 1, declined 1 (of 2 --send request(s)", out)
        self.assertIn("--send 2/3", out)

    # A17 (1.8.3), the Reviewer's A10 N-1 and the PE's ruling (i): §10.8 item 5, the parts always
    # carry copy and only the hook writes a name (mark_sent, after the yes and the send). So any
    # parts whose flags hold --send but not --team, and whose `sent` is anything but copy, are a
    # structural error on every path (a plain run, --dry-run, --replace): exit 2, nothing
    # written. A team record (§10.9 item 4) keeps its names list; copy passes, --replace included.
    # A17 S-1 (the Reviewer, reversing the PE's earlier keep-the-WARN): a MISSING sent is refused
    # too, because mark_sent needs the literal ` | sent=copy` and the hook skips without a word,
    # so the send happens and the archive never shows it.
    def test_a_named_sent_with_send_is_refused_on_every_path_unless_team(self):
        for i, (flags, sent) in enumerate((("--send", "genprompt : Worker B"),
                                           ("--go --send", "genprompt : Worker B"),
                                           ("--send", "genprompt : Worker B, genprompt : Worker C"),
                                           ("--go --send", None))):
            got = "sent missing" if sent is None else f"sent={sent!r}"
            for mode in ((), ("--dry-run",), ("--replace",)):
                data = parts(slug=f"s5{i}-named", flags=flags, sent=sent)
                if sent is None:
                    data.pop("sent")
                code, out = self.run_archive(data, *mode)
                self.assertEqual(code, 2, (flags, sent, mode, out))
                self.assertIn(f"{got} with --send: sent must be copy; the hook writes the name", out)
                self.assertFalse((self.arch / "lint-demo" / f"2026-10-07-slice-s5{i}-named.md").exists())
        team = parts(slug="s53-team", flags="--send --team", sent="shop : Worker A, shop : Worker B")
        self.assertEqual(self.run_archive(team)[0], 0)
        copy = parts(slug="s54-copy", flags="--go --send", sent="copy")
        self.assertEqual(self.run_archive(copy)[0], 0)
        code, out = self.run_archive(dict(copy, task="Slice S02, again"), "--replace")
        self.assertEqual(code, 0, out)
        self.assertIn("(replaced)", out)

    # The reader side is unchanged: old records whose header names one session (the pre-JC-1
    # repeat-send fixtures, archived with the name in parts) still read clean in doctor.
    def test_old_named_sent_headers_still_read_clean(self):
        doc = _load_archive().doctor
        text = (ROOT / "evals" / "fixtures" / "repeat-send" / "pass.jsonl").read_text(encoding="utf-8")
        named = set(re.findall(r"genprompt v3: ([^>]*?\| sent=(?!copy)[^>|]*?) -->", text))
        self.assertTrue(named)
        for h in named:
            meta = dict(f.partition("=")[::2] for f in h.split(" | "))
            self.assertEqual(meta["flags"], "--send")
            self.assertEqual(doc.vocab_problems(meta), [], h)

    # A17 N-1 (the Reviewer): under --send --team, `sent` is copy or ", "-joined names that each
    # match doctor.SENT_NAME_RE (§10.9 item 4); anything else is refused on every path, as the
    # lone-name case above is. 1.9.0: a missing team sent too, or the send never shows in the archive.
    def test_a_team_sent_must_be_copy_or_bare_names(self):
        good = ("copy", "shop : Worker A", "shop : Worker A, shop : Worker B")
        for i, sent in enumerate(good):
            code, out = self.run_archive(parts(slug=f"s6{i}-team", flags="--send --team", sent=sent))
            self.assertEqual(code, 0, (sent, out))
        garbage = ("genprompt : Worker B [de1b13]", "shop : Worker A, , shop : Worker B",
                   "shop : Worker A,  shop : Worker B")
        for i, flags in enumerate(("--send --team", "--go --send --team")):
            for mode in ((), ("--dry-run",), ("--replace",)):
                code, out = self.run_archive(parts(slug=f"s6{i}-none", flags=flags), *mode)
                self.assertEqual(code, 2, (flags, mode, out))
                self.assertIn("sent missing with --send --team: give the bare session names the prompt "
                              "goes to, joined by \", \", or copy (§10.9 item 4)", out)
                self.assertFalse((self.arch / "lint-demo" / f"2026-10-07-slice-s6{i}-none.md").exists())
        for i, sent in enumerate(garbage):
            for mode in ((), ("--dry-run",), ("--replace",)):
                code, out = self.run_archive(parts(slug=f"s7{i}-team", flags="--send --team", sent=sent),
                                             *mode)
                self.assertEqual(code, 2, (sent, mode, out))
                self.assertIn(f"sent={sent!r} with --send --team: each name must be a bare session name",
                              out)
                self.assertFalse((self.arch / "lint-demo" / f"2026-10-07-slice-s7{i}-team.md").exists())

    # A17 N-2 (the Reviewer), A-184: SENT_NAME_RE stays loose for free-text names, so it passes an
    # item ending in "," and checks each item alone. The --team branch also refuses a trailing
    # comma on any item (mid-string too) and the same name twice, naming the first in item order.
    def test_a_team_sent_refuses_a_trailing_comma_and_duplicates(self):
        refused = (("shop : Worker A,", "a name ends in ','"),
                   ("shop : Worker A, shop : Worker B,", "a name ends in ','"),
                   ("shop : Worker A,, shop : Worker B", "a name ends in ','"),
                   ("shop : Worker A, shop : Worker A", "'shop : Worker A' is named twice"),
                   ("shop : Worker A, shop : Worker B, shop : Worker A",
                    "'shop : Worker A' is named twice"),
                   # R-A184 N-1: the first duplicate is the first item that repeats an earlier
                   # one, not the first name that occurs twice.
                   ("shop : Worker A, shop : Worker B, shop : Worker B, shop : Worker A",
                    "'shop : Worker B' is named twice"))
        for i, (sent, cause) in enumerate(refused):
            for mode in ((), ("--dry-run",), ("--replace",)):
                code, out = self.run_archive(parts(slug=f"s8{i}-team", flags="--send --team", sent=sent),
                                             *mode)
                self.assertEqual(code, 2, (sent, mode, out))
                self.assertIn(f"sent={sent!r} with --send --team: {cause}", out)
                self.assertFalse((self.arch / "lint-demo" / f"2026-10-07-slice-s8{i}-team.md").exists())
        # A comma inside a name is free text, not a trailing comma; a duplicate is the exact string,
        # so names differing only in case are two names.
        for slug, sent in (("s89-team", "shop : Worker A,B"), ("s88-team", "shop : Worker A, shop : Worker a")):
            code, out = self.run_archive(parts(slug=slug, flags="--send --team", sent=sent))
            self.assertEqual(code, 0, (sent, out))

    def test_sent_field_lint(self):
        # A missing sent and a bad name are refused before the lint (the tests above); doctor's own
        # messages for them stay pinned on its reader side (test_dispatch's SentLint).
        bad = [({"flags": "-", "sent": "copy"}, "sent is set but flags has no --send")]
        for i, (extra, msg) in enumerate(bad):
            code, out = self.run_archive(parts(slug=f"s4{i}-lint", **extra), "--dry-run")
            self.assertEqual(code, 0, out)
            self.assertIn("WARN  header-vocab", out)
            self.assertIn(msg, out)

    def test_parts_on_stdin(self):
        head, rest = BODY.split("````text", 1)
        prompt, self_check = rest.split("````\n", 1)
        data = parts(body=None, header_table=head.strip(), prompt="````text" + prompt + "````",
                     self_check=self_check.strip())
        data.pop("body")
        env = dict(os.environ, GENPROMPT_HOME=str(self.home), PYTHONIOENCODING="utf-8")
        proc = subprocess.run([sys.executable, str(ARCHIVE_PY), "-"], input=json.dumps(data), env=env,
                              capture_output=True, encoding="utf-8", check=False)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertTrue(self.file.exists())


def _load_archive():
    import importlib.util
    spec = importlib.util.spec_from_file_location("archive_tool_rows", ARCHIVE_PY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def full_table(verdict: str = "PASS", rows=range(1, 24)) -> str:
    return "| # | Item | Verdict | Reason |\n|---|---|---|---|\n" + "".join(
        f"| {n} | item {n} | {verdict} | model reason {n} |\n" for n in rows)


class Landed(unittest.TestCase):
    """IMP-09 (1.6.0): the parts' `landed` goes into line 1 after `lock`, and doctor counts it."""
    setUp, tearDown, run_archive = ArchiveWriter.setUp, ArchiveWriter.tearDown, ArchiveWriter.run_archive

    def test_archive_writes_landed_into_line_1(self):
        code, out = self.run_archive(parts(landed="partial", follows="2026-10-06-plan-settings.md"))
        self.assertEqual(code, 0, out)
        first = self.file.read_text(encoding="utf-8").splitlines()[0]
        self.assertIn("| lock=accepted | landed=partial" + PLUGIN, first)
        self.assertIn("PASS  header-vocab", out)

    def test_archive_summary_counts_landed(self):
        for slug, word in (("s02-a", "yes"), ("s02-b", "no"), ("s02-c", "yes")):
            self.assertEqual(self.run_archive(parts(slug=slug, landed=word))[0], 0)
        code, out = run_tool(DOCTOR, "--archive", home=self.home)
        self.assertIn("landed: yes 2, no 1; first pass 67% landed (of 3 follow-ups)", out)


class PluginVersion(unittest.TestCase):
    """1.9.0: line 1 ends with the plugin version that wrote the record, read by the tool from
    plugin.json, so records can be compared by version. Never from the parts, never a failure."""
    setUp, tearDown, run_archive = ArchiveWriter.setUp, ArchiveWriter.tearDown, ArchiveWriter.run_archive

    def first(self) -> str:
        return self.file.read_text(encoding="utf-8").splitlines()[0]

    def test_the_tool_writes_it_last_and_ignores_the_parts(self):
        self.assertEqual(self.run_archive(parts(plugin="9.9.9", flags="--send", sent="copy"))[0], 0)
        self.assertTrue(self.first().endswith("| lock=accepted | sent=copy" + PLUGIN), self.first())
        self.assertNotIn("9.9.9", self.first())
        code, out = run_tool(DOCTOR, "--prompt", str(self.file))
        self.assertIn("PASS  header ", out)
        code, out = run_tool(DOCTOR, "--archive", home=self.home)
        self.assertEqual(error_lines(out), [], out)

    def test_replace_over_an_older_record_adds_it(self):
        self.run_archive(parts())
        self.file.write_text(PASS_FILE.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
        self.assertNotIn("plugin=", self.first())
        code, out = self.run_archive(parts(), "--replace")
        self.assertEqual(code, 0, out)
        self.assertTrue(self.first().endswith(PLUGIN), self.first())

    def test_no_usable_plugin_json_leaves_the_field_out(self):
        # a skill folder may keep plugin.json elsewhere, or not at all
        arc = _load_archive()
        meta = self.home / ".claude-plugin" / "plugin.json"
        self.assertIsNone(arc.plugin_version(self.home))
        meta.parent.mkdir()
        for raw in ("", "[]", "{}", '{"version": 2}', '{"version": "1 | x=2"}', '{"version": "-->"}', "\xff"):
            meta.write_bytes(raw.encode("latin-1"))
            self.assertIsNone(arc.plugin_version(self.home), raw)
        with mock.patch.object(arc, "plugin_version", return_value=None):
            line = arc.header_line(parts())
        self.assertTrue(line.endswith("| lock=accepted -->"), line)
        for good in ("1.9.0", "2.0.0-rc.1"):
            meta.write_text(json.dumps({"version": good}), encoding="utf-8")
            self.assertEqual(arc.plugin_version(self.home), good)

    def test_doctor_counts_the_versions(self):
        self.run_archive(parts(slug="a-1"))
        self.run_archive(parts(slug="a-2"))
        old = self.arch / "lint-demo" / "2026-10-07-slice-a-2.md"
        old.write_text(old.read_text(encoding="utf-8").replace(PLUGIN, " -->", 1), encoding="utf-8")
        _code, out = run_tool(DOCTOR, "--archive", home=self.home)
        self.assertIn(f"plugin: {VERSION} 1; 1 without the field", out)


class RecordWarnings(unittest.TestCase):
    """1.9.0: a record that cannot be trusted is said so when it is archived, and is archived all the
    same: `landed` left open though the prompt follows one, a self-check with one reason pasted down
    its rows, and grounding notes or self-check reasons copied from an earlier prompt."""
    setUp, tearDown, run_archive = ArchiveWriter.setUp, ArchiveWriter.tearDown, ArchiveWriter.run_archive
    GROUND = ("**Grounded by:** read-only pass over CLAUDE.md, composer.json and git status.\n"
              "- The settings page reads config/app.php:12.")

    def body(self, reason=None, ground=GROUND) -> str:
        text, _sep, _table = BODY.partition("| # | Item |")
        if ground:
            text = text.replace("````text", ground + "\n\n````text", 1)
        rows = "".join(f"| {n} | Item {n} | PASS | {(reason or 'see line {n} of the block').format(n=n)} |\n"
                       for n in range(1, 24))
        return f"{text}| # | Item | Verdict | Reason |\n|---|---|---|---|\n{rows}"

    def warns(self, *flags, code=0, **over) -> str:
        over.setdefault("body", self.body())
        got, out = self.run_archive(parts(**over), *flags)
        self.assertEqual(got, code, out)
        return "\n".join(ln for ln in out.splitlines()
                         if ln.startswith(("WARN  landed", "WARN  one-reason", "WARN  copied", "WARN  record")))

    def age(self, name: str, hours: float) -> None:
        then = time.time() - hours * 3600
        os.utime(self.arch / "lint-demo" / name, (then, then))

    def test_landed_left_open_warns_only_when_it_follows_a_prompt(self):
        over = {"slug": "b-1", "follows": "2026-10-06-plan-settings.md"}
        for word in ("-", None):
            got = self.warns("--dry-run", landed=word, **over)
            self.assertIn("2026-10-06-plan-settings.md", got)
            self.assertIn("yes, partial, or no", got)
            # the honest way out: an unchecked `-` beats a guessed `yes` (R-A190 S-5)
            self.assertIn("If you could not check, leave it and say so in the grounding notes", got)
        for word in ("yes", "partial", "no"):
            self.assertEqual(self.warns("--dry-run", landed=word, **over), "", word)
        self.assertEqual(self.warns("--dry-run", landed="-"), "")
        # a short ruling's parent is still running by definition (§4.29)
        self.assertEqual(self.warns("--dry-run", landed="-", **{**over, "flags": "--team --short"}), "")
        # the notes say it could not be checked: the record is honest, so there is nothing left to ask
        for said, want in (("`landed` is open: the branch could not be read.", False),
                           ("landed: not checked (no git in this session).", False),
                           ("I couldn't tell whether the previous\n  prompt landed.", False),
                           ("It is unknown if the plan landed; CI is green.", False),
                           ("The plan landed at a1b2c3d, and CI was not checked.", True),
                           ("The plan has not landed on main.", True),
                           ("CI was not checked. The plan landed.", True)):
            got = self.warns("--dry-run", landed="-", body=self.body(ground=f"{self.GROUND}\n- {said}"), **over)
            self.assertEqual("WARN  landed" in got, want, said)
        # it never blocks, and says how to mend the record
        got = self.warns(landed="-", **over)
        self.assertIn("--replace", got)
        self.assertTrue((self.arch / "lint-demo" / "2026-10-07-slice-b-1.md").is_file())

    def test_a_staged_send_is_never_told_to_replace(self):
        # the hook attaches the staged file's text on the yes: a second archive run would find the
        # record staged already and print the wrong way out
        got = self.warns(follows="2026-10-06-plan-settings.md", flags="--send", sent="copy",
                         send_request="n" * 32)
        self.assertIn("WARN  landed", got)
        self.assertNotIn("--replace", got)

    def test_the_one_reason_quote_never_holds_a_secret(self):
        # R-lint-2 M3: the WARN quoted the lowercased reason, cut to 60 characters, before redaction:
        # a lowercased key matches no shape, and a cut token is too short for its own
        key = "sk" + "-" + "Ab12Cd34Ef56Gh78Ij90Kl12Mn34"
        token = "gh" + "p_" + "a1B2c3D4e5" * 3 + "f6G7h8"
        for reason in (f"checked with {key} on the staging API", "a" * 50 + " via " + token):
            code, out = self.run_archive(parts(body=self.body(reason)), "--dry-run")
            self.assertEqual(code, 4, out)
            self.assertIn("WARN  one-reason", out)
            for value in (key, token):
                for i in range(3, len(value) - 8):           # no 8-character piece, in any case
                    self.assertNotIn(value[i:i + 8].lower(), out.lower(), (reason, value[i:i + 8]))
        # the quote keeps the model's own case
        got = self.warns("--dry-run", body=self.body("Met By The Gate"))
        self.assertIn("'Met By The Gate'", got)

    def test_one_reason_for_most_rows_warns(self):
        for reason in ("see prompt", "met.", "grounded in abc1234 and the report"):
            got = self.warns("--dry-run", body=self.body(reason))
            self.assertIn("WARN  one-reason", got, reason)
            self.assertIn("19 of 19 PASS rows", got)
        self.assertEqual(self.warns("--dry-run"), "")
        # under half the rows may share one; rows 15, 16, 21 and 22 are the tool's own and not counted
        table = self.body().splitlines()
        half = [re.sub(r"see line \d+ of the block", "labelled", ln) if re.match(r"\| [1-9] \|", ln) else ln
                for ln in table]
        self.assertEqual(self.warns("--dry-run", body="\n".join(half)), "")
        # a short ruling's S-table has no such rows
        short = self.body("met")
        short = re.sub(r"(?m)^\| (\d+) \| Item", r"| S\1 | Item", short)
        self.assertEqual(self.warns("--dry-run", flags="--short", body=short), "")

    def test_grounding_copied_from_an_older_unit_warns(self):
        self.assertEqual(self.warns(slug="u-1"), "")
        own = self.body("row {n} is met by line {n}")
        # one batch shares its grounding honestly
        self.assertEqual(self.warns(slug="u-2", body=own), "")
        for n in ("u-1", "u-2"):
            self.age(f"2026-10-07-slice-{n}.md", 3)
        got = self.warns(slug="u-3", body=self.body("line {n} holds row {n}"))
        self.assertIn("WARN  copied", got)
        self.assertIn("grounding notes", got)
        self.assertNotIn("self-check reasons", got)
        self.assertIn("2026-10-07-slice-u-", got)
        self.age("2026-10-07-slice-u-3.md", 2)
        # whitespace and line breaks do not hide it; a changed finding does clear it
        wrapped = self.body("{n}: yes", self.GROUND.replace(" ", "  ").replace("over CLAUDE", "over\nCLAUDE"))
        self.assertIn("WARN  copied", self.warns("--dry-run", slug="u-4", body=wrapped))
        fresh = self.body("{n}: yes", self.GROUND.replace(":12", ":40"))
        self.assertEqual(self.warns("--dry-run", slug="u-4", body=fresh), "")

    def test_a_running_batch_is_silent_and_a_reuse_after_a_gap_is_said_once(self):
        # R-A190 S-1: the first rule compared with the batch's first prompt, so it nagged the tail of
        # any batch that ran past an hour. The newest prompt with the same content decides.
        def put(slug: str, minutes: float) -> None:
            self.assertEqual(self.run_archive(parts(slug=slug, body=self.body()))[0], 0)
            self.age(f"2026-10-07-slice-{slug}.md", minutes / 60)
        put("u-1", 70)
        got = self.warns("--dry-run", slug="u-9")                          # 70 minutes: a reuse
        self.assertIn("the grounding notes and the self-check reasons are word for word those of "
                      "2026-10-07-slice-u-1.md (1 h before)", got)
        put("u-2", 50)
        self.assertEqual(self.warns("--dry-run", slug="u-9"), "")          # 50 minutes: the batch
        put("u-3", 200)                                                    # an older one changes nothing
        self.assertEqual(self.warns("--dry-run", slug="u-9"), "")
        # each part is judged by its own newest match, and named with it
        for n, minutes in ((1, 400), (2, 400), (3, 400)):
            self.age(f"2026-10-07-slice-u-{n}.md", minutes / 60)
        self.assertEqual(self.run_archive(parts(slug="w-1", body=self.body("{n}: own")))[0], 0)
        got = self.warns("--dry-run", slug="u-9")
        self.assertIn("self-check reasons", got)
        self.assertNotIn("grounding notes", got)
        self.age("2026-10-07-slice-w-1.md", 3)
        self.assertRegex(self.warns("--dry-run", slug="u-9"),
                         r"the grounding notes are word for word those of 2026-10-07-slice-w-1\.md \(3 h before\), "
                         r"and the self-check reasons are word for word those of 2026-10-07-slice-u-\d\.md \(7 h before\)")

    def test_the_folder_s_own_clock_decides_after_the_write(self):
        # a share whose clock runs behind: its files look older than they are (R-A190 N-12)
        arc = _load_archive()
        folder = self.arch / "lint-demo"
        folder.mkdir(parents=True)
        p = parts(slug="u-2", body=self.body())
        for name, minutes in (("2026-10-07-slice-u-1.md", 130), ("2026-10-07-slice-u-2.md", 120)):
            (folder / name).write_text(arc.compose(p), encoding="utf-8")
            self.age(name, minutes / 60)
        self.assertEqual(arc.record_warnings(arc.compose(p), p, folder / "2026-10-07-slice-u-2.md"), [])

    def test_a_check_that_cannot_run_never_fails_the_archive(self):
        # R-A190 S-6: the checks run after the write, so their exception left a half-told run
        self.assertEqual(self.warns(slug="u-1"), "")
        old = self.arch / "lint-demo" / "2026-10-07-slice-u-1.md"
        old.write_text(old.read_text(encoding="utf-8").replace("| 3 | Item", f"| {'9' * 5000} | Item"),
                       encoding="utf-8")                                    # int() refuses that row
        self.age(old.name, 3)
        code, out = self.run_archive(parts(slug="u-2", body=self.body()))
        self.assertEqual(code, 0, out)
        self.assertIn("ARCHIVED ", out)
        arc = _load_archive()
        p, target = parts(body=self.body()), self.file
        with mock.patch.object(arc, "one_reason", side_effect=RecursionError("x")):
            for dry in (True, False):
                self.assertEqual(arc.record_checks("", p, target, dry),
                                 [("record", "WARN", "the record checks could not run (RecursionError); "
                                                     "this prompt is not affected")])

    def test_where_the_one_reason_line_lies(self):
        arc = _load_archive()

        def table(same: int, passes: int = 19) -> str:
            rows = [r for r in range(1, 24) if r not in (15, 16, 21, 22)]
            return "| # | Item | Verdict | Reason |\n|---|---|---|---|\n" + "".join(
                f"| {r} | i | {'PASS' if i < passes else 'N/A'} | {'met' if i < same else f'line {r}'} |\n"
                for i, r in enumerate(rows))
        self.assertEqual(arc.one_reason(table(10)), (10, 19, "met"))
        self.assertIsNone(arc.one_reason(table(9)))
        self.assertEqual(arc.one_reason(table(3, passes=5)), (3, 5, "met"))
        self.assertIsNone(arc.one_reason(table(4, passes=4)))               # too few rows to judge

    def test_self_check_copied_from_an_older_unit_warns(self):
        self.assertEqual(self.warns(slug="u-1"), "")
        self.age("2026-10-07-slice-u-1.md", 3)
        got = self.warns(slug="u-2", body=self.body(ground="**Grounded by:** " + "a fresh read of it " * 9))
        self.assertIn("self-check reasons", got)
        self.assertNotIn("grounding notes", got)
        # one pasted reason is said once, as that
        self.assertEqual(self.warns(slug="v-1", body=self.body("met", ""))[:16], "WARN  one-reason")
        self.age("2026-10-07-slice-v-1.md", 3)
        self.assertNotIn("copied", self.warns(slug="v-2", body=self.body("met", "")))

    def test_the_same_request_is_no_copy(self):
        self.assertEqual(self.warns(slug="u-1"), "")
        self.age("2026-10-07-slice-u-1.md", 3)
        self.assertEqual(self.warns("--replace", slug="u-1"), "")
        self.age("2026-10-07-slice-u-1.md", 3)
        self.assertEqual(self.warns(slug="u-1-reissue-2"), "")

    def test_the_copy_check_reads_a_bounded_number_of_files(self):
        arc = _load_archive()
        folder = self.arch / "lint-demo"
        folder.mkdir(parents=True)
        for n in range(arc.COPY_FILES + 15):
            f = folder / f"2026-10-07-slice-n-{n}.md"
            f.write_text("x", encoding="utf-8")
            os.utime(f, (time.time() - 9000 - n,) * 2)
        read = []
        real = Path.read_text
        with mock.patch.object(Path, "read_text", autospec=True,
                               side_effect=lambda s, *a, **k: read.append(s.name) or real(s, *a, **k)):
            self.assertEqual(arc.copied_from(self.body(), folder / "2026-10-07-slice-new.md"), [])
        self.assertEqual(len(read), arc.COPY_FILES)
        self.assertIn("2026-10-07-slice-n-0.md", read)          # the newest first
        # a file that cannot be read is skipped, never an error
        (folder / "2026-10-07-slice-n-0.md").write_bytes(b"\xff\xfe\x00")
        os.utime(folder / "2026-10-07-slice-n-0.md", (time.time() - 9000,) * 2)
        self.assertEqual(arc.copied_from(self.body(), folder / "2026-10-07-slice-new.md"), [])

    def test_a_dangling_entry_or_a_huge_file_is_passed_over(self):
        arc = _load_archive()
        target = self.arch / "lint-demo" / "2026-10-07-slice-new.md"
        target.parent.mkdir(parents=True)
        (target.parent / "big.md").write_text(self.body() + "x" * arc.COPY_MAX_BYTES, encoding="utf-8")
        (target.parent / "ok.md").write_text(self.body(), encoding="utf-8")

        class Entry:
            def __init__(self, name, size):
                self.name, self.size = name, size

            def stat(self):
                if self.size is None:
                    raise FileNotFoundError(self.name)                     # a link to nothing
                return mock.Mock(st_mtime=time.time() - 9000, st_size=self.size)
        for size, hits in ((10, ["ok.md", "ok.md"]), (arc.COPY_MAX_BYTES + 1, [])):
            entries = [Entry("gone.md", None), Entry("big.md", arc.COPY_MAX_BYTES + 1), Entry("ok.md", size)]
            with mock.patch.object(arc.os, "scandir", return_value=entries):
                self.assertEqual([h[1] for h in arc.copied_from(self.body(), target)], hits)

    def test_a_prompt_written_later_is_never_the_source(self):
        # U4 (1.10.0): doctor --outcomes runs this check on old records, whose folder also holds the
        # prompts written after them. Only an earlier prompt can be the one copied from.
        arc = _load_archive()
        folder = self.arch / "lint-demo"
        folder.mkdir(parents=True)
        old, mine, later = (folder / f"2026-10-07-slice-{n}.md" for n in ("old", "mine", "later"))
        for f, hours in ((old, 5), (mine, 3), (later, 1)):
            f.write_text(self.body(), encoding="utf-8")
            os.utime(f, (time.time() - hours * 3600,) * 2)
        got = arc.copied_from(self.body(), mine, mine.stat().st_mtime)
        self.assertEqual([(what, name) for what, name, _h in got],
                         [("grounding notes", old.name), ("self-check reasons", old.name)])

    def test_a_dry_run_keeps_a_batch_partner_whose_clock_runs_ahead(self):
        # R-U4 S3: a dry run gives no clock, so the cutoff is not applied: on a share whose mtimes
        # run ahead of the local clock, the batch partner still silences the old copy
        arc = _load_archive()
        folder = self.arch / "lint-demo"
        folder.mkdir(parents=True)
        partner, old = folder / "2026-10-07-slice-partner.md", folder / "2026-10-07-slice-old.md"
        for f, offset in ((partner, 30), (old, -5 * 3600)):
            f.write_text(self.body(), encoding="utf-8")
            os.utime(f, (time.time() + offset,) * 2)
        self.assertEqual(arc.copied_from(self.body(), folder / "2026-10-07-slice-new.md"), [])
        # with the record's own clock given, the partner written after it is passed over
        got = arc.copied_from(self.body(), folder / "2026-10-07-slice-new.md", time.time())
        self.assertEqual({name for _w, name, _h in got}, {old.name})

    def test_a_prompt_rewritten_within_the_same_float_mtime_is_read_again(self):
        # R-U4 delta: the notes cache is keyed on st_mtime_ns, so a rewrite whose mtime differs by
        # less than a float can hold (same size) is not served from the cache
        arc = _load_archive()
        folder = self.arch / "lint-demo"
        folder.mkdir(parents=True)
        f = folder / "2026-10-07-slice-old.md"
        f.write_text(self.body("reason a{n}"), encoding="utf-8")

        def stamp(ns: int) -> os.stat_result:
            os.utime(f, ns=(ns, ns))
            return f.stat()
        # two stamps 100 ns apart (NTFS keeps 100 ns) that read back as one float mtime
        base = int((time.time() - 5 * 3600) * 1e7) * 100
        for ns in range(base, base + 100_000, 1000):
            a, b = stamp(ns), stamp(ns + 100)
            if a.st_mtime == b.st_mtime and a.st_mtime_ns != b.st_mtime_ns:
                break
        else:
            self.fail("found no two stamps 100 ns apart with one float mtime")
        stamp(ns)
        target = folder / "2026-10-07-slice-new.md"
        self.assertEqual(arc.copied_from(self.body("reason b{n}", ""), target), [])
        f.write_text(self.body("reason b{n}"), encoding="utf-8")
        stamp(ns + 100)
        got = arc.copied_from(self.body("reason b{n}", ""), target)
        self.assertEqual([(what, name) for what, name, _h in got], [("self-check reasons", f.name)])

    def test_each_earlier_prompt_is_read_once_per_process(self):
        # R-U4 S2: doctor --outcomes runs the copy check on every record of a folder; each
        # neighbour's notes are parsed once, not once per record that looks at them
        arc = _load_archive()
        folder = self.arch / "lint-demo"
        folder.mkdir(parents=True)
        for n in range(5):
            f = folder / f"2026-10-07-slice-n-{n}.md"
            f.write_text(self.body(f"reason {n} for row {{n}}"), encoding="utf-8")
            os.utime(f, (time.time() - 9000 - n,) * 2)
        read = []
        real = Path.read_text
        with mock.patch.object(Path, "read_text", autospec=True,
                               side_effect=lambda s, *a, **k: read.append(s.name) or real(s, *a, **k)):
            for target in ("2026-10-07-slice-a.md", "2026-10-07-slice-b.md"):
                self.assertEqual(arc.copied_from(self.body("fresh {n}", ""), folder / target), [])
        self.assertEqual(sorted(read), sorted(f"2026-10-07-slice-n-{n}.md" for n in range(5)))


class ToolRows(unittest.TestCase):
    """IMP-03 (1.6.0): archive.py decides rows 15, 16, 21 and 22 and writes them into the table."""
    HEAD = BODY.split("| # | Item |")[0]
    setUp, tearDown, run_archive = ArchiveWriter.setUp, ArchiveWriter.tearDown, ArchiveWriter.run_archive

    def test_tool_rows_replace_the_model_verdicts(self):
        code, out = self.run_archive(parts(body=self.HEAD + full_table("FAIL")))
        self.assertEqual(code, 0, out)
        stored = self.file.read_text(encoding="utf-8")
        for n in (15, 16, 21, 22):
            self.assertRegex(stored, rf"\| {n} \| item {n} \| PASS \| tool: ", n)
            self.assertIn(f"NOTE  row {n}: model FAIL -> tool PASS", out)
        self.assertIn("| 14 | item 14 | FAIL | model reason 14 |", stored)    # the model's rows stay
        self.assertIn("SELF-CHECK  tool rows  15 PASS · 16 PASS · 21 PASS · 22 PASS", out)

    def test_dry_run_prints_the_tool_rows(self):
        code, out = self.run_archive(parts(body=self.HEAD + full_table()), "--dry-run")
        self.assertEqual(code, 0, out)
        self.assertIn("SELF-CHECK  tool rows  15 PASS · 16 PASS · 21 PASS · 22 N/A", out)
        self.assertNotIn("NOTE  row 15", out)

    def test_row21_warn_passes_only_with_a_why(self):
        arc = _load_archive()
        results = [("terminal-imperative", "PASS", "ok"), ("one-fence", "PASS", "ok"),
                   ("placeholders", "PASS", "ok"), ("length", "WARN", "300 counted lines, cap 260"),
                   ("line-width", "PASS", "ok")]
        bare = arc.tool_verdicts(results, {21: ("PASS", "")}, dry=False)
        self.assertEqual(bare[21][0], "FAIL")
        why = arc.tool_verdicts(results, {21: ("PASS", "measured-large: three lanes")}, dry=False)
        self.assertEqual(why[21][0], "PASS")
        self.assertIn("why it ships: measured-large: three lanes", why[21][1])
        imperative = arc.tool_verdicts([("terminal-imperative", "WARN", "no verb")], {}, dry=True)
        self.assertEqual(imperative[15][0], "FAIL")           # a WARN on 15 or 16 is a FAIL

    def test_short_s_table_is_left_alone(self):
        s_table = ("| # | Item | Verdict | Reason |\n|---|---|---|---|\n"
                   + "".join(f"| S{n} | short {n} | PASS | r |\n" for n in range(1, 8)))
        arc = _load_archive()
        text = self.HEAD + s_table
        self.assertEqual(arc.apply_tool_rows(text, [], dry=False), (text, {}, []))
        code, out = self.run_archive(parts(body=self.HEAD + full_table("FAIL"), flags="--short"),
                                     "--dry-run")
        self.assertNotIn("SELF-CHECK  tool rows", out)


BASE_REF = "aa96986"          # the archive.py before the dry-run guard


class CardWarn(unittest.TestCase):
    """1.4.1 (CP9 L3): a run whose own git was denied skipped the card step (no `--card`) and its
    dry run and real archive both passed silently. A prompt archived for a repo with no profile
    card now prints one WARN line (exit code and writes unchanged), unless the request is a dry run
    (`--dry-run` in `flags`) or the record is a status row."""

    # CP9 L4 (1.4.1): two no-git runs saw the first wording, judged the card to need git stamps
    # and skipped it; the line now says the card is due now and needs no git.
    # CP11 attempt 7 L3 (1.6.0): a card-less run saw this line as its last tool output and still put
    # the card off to "a follow-up turn"; the line now says in this turn, not a follow-up.
    WARN = ("WARN  card     no profile card for lint-demo: derive it and run archive.py --card now, "
            "in this turn, not a follow-up; no git is needed (PROTOCOL Step 2)")

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.home = Path(self._tmp.name) / "gp-home"
        self.src = Path(self._tmp.name) / "parts.json"
        self.card = self.home / "generated-prompts" / "by-repo" / "lint-demo.profile.md"

    def tearDown(self):
        self._tmp.cleanup()

    def run_archive(self, data: dict, *flags: str) -> tuple[int, str]:
        self.src.write_text(json.dumps(data), encoding="utf-8")
        return run_tool(ARCHIVE_PY, *flags, str(self.src), home=self.home)

    def test_warns_in_the_dry_run_and_the_real_archive_when_the_card_is_absent(self):
        code, out = self.run_archive(parts(flags="--go"), "--dry-run")
        self.assertEqual(code, 0, out)
        self.assertEqual(out.count(self.WARN), 1, out)
        self.assertLess(out.index(self.WARN), out.index("DRY RUN: nothing written."))
        self.assertFalse(self.home.exists(), "looking for the card creates nothing")
        code, out = self.run_archive(parts(flags="--go"))
        self.assertEqual(code, 0, out)
        self.assertEqual(out.count(self.WARN), 1, out)
        self.assertIn("--card now, in this turn, not a follow-up", out)
        self.assertIn("ARCHIVED", out)
        self.assertFalse(self.card.exists(), "the WARN writes no card")

    def test_the_warn_is_not_counted_as_a_lint_warning(self):
        body = BODY.replace("Start with CHECKPOINT A now.", "Thanks.")
        code, out = self.run_archive(parts(body=body))
        self.assertEqual(code, 0, out)
        self.assertIn(self.WARN, out)
        self.assertIn("(1 warning(s))", out)

    def test_no_warn_when_the_card_exists(self):
        self.card.parent.mkdir(parents=True)
        self.card.write_text("---\nrepo: lint-demo\n---\n", encoding="utf-8")
        for flags in (("--dry-run",), ()):
            with self.subTest(flags=flags):
                code, out = self.run_archive(parts(flags="--go"), *flags)
                self.assertEqual(code, 0, out)
                self.assertNotIn("WARN  card", out)

    def test_no_warn_for_a_dry_run_request(self):
        for flags in ("--dry-run", "--go --dry-run"):
            with self.subTest(flags=flags):
                code, out = self.run_archive(parts(flags=flags), "--dry-run")
                self.assertEqual(code, 0, out)
                self.assertNotIn("WARN  card", out)

    def test_no_warn_for_a_status_row(self):
        code, out = self.run_archive({"key": "lint-demo", "path": "/srv/repos/lint-demo",
                                      "date": "2026-10-08", "archetype": "none",
                                      "slug": "s02-closeout",
                                      "task": "status: verified, no prompt emitted; abc1234"})
        self.assertEqual(code, 0, out)
        self.assertNotIn("WARN  card", out)


class DryRunGuard(unittest.TestCase):
    """1.4.0 fix (CP8 L1): a parts file whose flags record --dry-run is never written, even without
    the CLI flag; the run becomes a dry run. Only `flags` triggers it."""

    LINE = "dry-run signalled in parts: not written"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.home = Path(self._tmp.name) / "gp-home"
        self.src = Path(self._tmp.name) / "parts.json"
        self.file = self.home / "generated-prompts" / "lint-demo" / "2026-10-07-slice-s02-lint-pass.md"

    def tearDown(self):
        self._tmp.cleanup()

    def run_archive(self, data: dict, *flags: str) -> tuple[int, str]:
        self.src.write_text(json.dumps(data), encoding="utf-8")
        return run_tool(ARCHIVE_PY, *flags, str(self.src), home=self.home)

    def test_flags_dry_run_without_the_cli_flag_writes_nothing(self):
        for flags in ("--dry-run", "--go --dry-run --verbose"):
            with self.subTest(flags=flags):
                code, out = self.run_archive(parts(flags=flags))
                self.assertEqual(code, 0, out)
                self.assertEqual(out.splitlines()[0], self.LINE)
                self.assertEqual(out.count(self.LINE), 1)
                self.assertIn("DRY RUN: nothing written.", out)
                self.assertNotIn("ARCHIVED", out)
                self.assertFalse(self.home.exists(), "nothing may be written")

    def test_replace_is_downgraded_too(self):
        code, out = self.run_archive(parts(flags="--dry-run"), "--replace")
        self.assertEqual(code, 0, out)
        self.assertIn(self.LINE, out)
        self.assertFalse(self.home.exists())

    def test_downgraded_run_exits_as_the_dry_run_would(self):
        bad = BODY.split("| # | Item |")[0]                     # no self-check table: lint FAIL
        guarded = self.run_archive(parts(flags="--dry-run", body=bad))
        plain = self.run_archive(parts(flags="--dry-run", body=bad), "--dry-run")
        self.assertEqual(guarded[0], plain[0])
        self.assertEqual(guarded[1], self.LINE + "\n" + plain[1])
        self.assertFalse(self.home.exists())

    # Unit 4 widened (1.8.0, PE ruling): the hook's dry-run record for the repo's key guards the
    # archive too, when the call and the parts' flags both leave --dry-run off.
    def record(self, dry: bool) -> None:
        repo = Path(self._tmp.name) / "lint-demo"
        (repo / ".git").mkdir(parents=True, exist_ok=True)
        with mock.patch.dict(os.environ, {"GENPROMPT_HOME": str(self.home)}):
            self.assertTrue(_load_archive().mark_request(repo, dry))

    def test_a_fresh_dry_run_request_record_writes_nothing(self):
        self.record(True)
        code, out = self.run_archive(parts(flags="--go"))
        self.assertEqual(code, 0, out)
        self.assertEqual(out.splitlines()[0], "dry-run request recorded by the hook: not written")
        self.assertIn("DRY RUN: nothing written.", out)
        self.assertNotIn("ARCHIVED", out)
        self.assertFalse((self.home / "generated-prompts").exists())

    def test_a_non_dry_run_request_record_still_archives(self):
        self.record(False)
        code, out = self.run_archive(parts(flags="--go"))
        self.assertEqual(code, 0, out)
        self.assertNotIn("not written", out)
        self.assertTrue(self.file.is_file(), out)

    def test_cli_dry_run_is_the_normal_dry_run(self):
        code, out = self.run_archive(parts(flags="--dry-run"), "--dry-run")
        self.assertEqual(code, 0, out)
        self.assertNotIn(self.LINE, out)
        self.assertIn("DRY RUN: nothing written.", out)
        self.assertFalse(self.home.exists())

    def test_parts_without_dry_run_still_write(self):
        # protects real users and CP8 L3's --write runs
        for i, flags in enumerate(("-", "--go --verbose", "--dry-runner")):
            with self.subTest(flags=flags):
                self.home = Path(self._tmp.name) / f"gp-home{i}"
                self.file = self.home / "generated-prompts" / "lint-demo" / "2026-10-07-slice-s02-lint-pass.md"
                code, out = self.run_archive(parts(flags=flags))
                self.assertEqual(code, 0, out)
                self.assertNotIn(self.LINE, out)
                self.assertIn("ARCHIVED", out)
                self.assertTrue(self.file.exists())

    def test_no_text_match_triggers_it(self):
        body = BODY.replace("| 21 | Length | PASS | 24 lines, Slice cap 260 |",
                            "| 21 | Length | PASS | 24 lines, Slice cap 260 |\n"
                            "| 22 | Archive | N/A | dry run (--dry-run) |")
        code, out = self.run_archive(parts(body=body))
        self.assertEqual(code, 0, out)
        self.assertIn("ARCHIVED", out)
        self.assertTrue(self.file.exists())

    def run_base(self, *args: str) -> tuple[int, str]:
        """Run archive.py as it was at BASE_REF, as if it sat at tools/archive.py."""
        src = subprocess.run(["git", "-C", str(ROOT), "show", f"{BASE_REF}:tools/archive.py"],
                             capture_output=True, check=False)
        if src.returncode != 0:
            self.skipTest(f"{BASE_REF} is not in this clone")
        old = Path(self._tmp.name) / "archive_base.py"
        old.write_bytes(src.stdout)
        boot = ("import sys; p, f = sys.argv[1], sys.argv[2]; sys.argv = [f] + sys.argv[3:]; "
                "exec(compile(open(p, encoding='utf-8').read(), f, 'exec'), "
                "{'__name__': '__main__', '__file__': f})")
        env = dict(os.environ, GENPROMPT_HOME=str(self.home), PYTHONIOENCODING="utf-8",
                   PYTHONDONTWRITEBYTECODE="1")
        proc = subprocess.run([sys.executable, "-c", boot, str(old), str(ARCHIVE_PY), *args],
                              cwd=str(ROOT), env=env, capture_output=True, check=False)
        return proc.returncode, proc.stdout.decode("utf-8") + proc.stderr.decode("utf-8")

    def run_new(self, *args: str) -> tuple[int, str]:
        env = dict(os.environ, GENPROMPT_HOME=str(self.home), PYTHONIOENCODING="utf-8",
                   PYTHONDONTWRITEBYTECODE="1")
        proc = subprocess.run([sys.executable, str(ARCHIVE_PY), *args], cwd=str(ROOT), env=env,
                              capture_output=True, check=False)
        return proc.returncode, proc.stdout.decode("utf-8") + proc.stderr.decode("utf-8")

    # R11 (1.4.1) adds one lint row, "PASS  home-path ...", to every clean run on purpose. The guard
    # must add nothing else, so that row is the only line dropped before the byte comparison.
    HOME_PATH_ROW = re.compile(r"^PASS  home-path .*\r?\n", re.M)
    # 1.4.1 (CP9 L1) adds one --where line, the user-level word, on purpose; dropped the same way.
    USER_LEVEL_ROW = re.compile(r"^user-level (?:present|unreadable|none)\r?\n", re.M)
    # 1.4.1 (CP9 L3) adds the no-card WARN to a non-dry-run request's dry run; dropped the same way.
    CARD_WARN_ROW = re.compile(r"^WARN  card     no profile card for .*\r?\n", re.M)
    # 1.5.0 (CP10 L3) adds --where's refused-call cue line after the four; dropped the same way.
    WHERE_NOTE_ROW = re.compile(
        r'^note "Permission to use Bash has been denied" refuses only that command, .*\r?\n', re.M)

    # 1.9.0 ends line 1 with the plugin's version; dropped the same way.
    PLUGIN_FIELD = re.compile(r"(?<=\S) \| plugin=\S+(?= -->)")

    def test_where_and_a_clean_dry_run_are_byte_identical_to_the_base(self):
        self.src.write_text(json.dumps(parts()), encoding="utf-8")
        for args in (["--where"], ["--dry-run", str(self.src)]):
            with self.subTest(args=args[0]):
                base, new = self.run_base(*args), self.run_new(*args)
                rows = len(self.HOME_PATH_ROW.findall(new[1]))
                self.assertEqual(rows, 1 if args[0] == "--dry-run" else 0, new[1])
                words = len(self.USER_LEVEL_ROW.findall(new[1]))
                self.assertEqual(words, 1 if args[0] == "--where" else 0, new[1])
                cards = len(self.CARD_WARN_ROW.findall(new[1]))   # parts() flags "-": no card
                self.assertEqual(cards, 1 if args[0] == "--dry-run" else 0, new[1])
                notes = len(self.WHERE_NOTE_ROW.findall(new[1]))
                self.assertEqual(notes, 1 if args[0] == "--where" else 0, new[1])
                new_out = self.WHERE_NOTE_ROW.sub("", self.CARD_WARN_ROW.sub("", self.USER_LEVEL_ROW.sub(
                    "", self.HOME_PATH_ROW.sub("", new[1]))))
                new_out, fields = self.PLUGIN_FIELD.subn("", new_out)
                self.assertEqual(fields, 1 if args[0] == "--dry-run" else 0, new[1])
                self.assertEqual((new[0], new_out), base)
                self.assertEqual(base[0], 0, base[1])
        self.assertFalse(self.home.exists())


FAKE_HOME = r"C:\Users\gp-test-user" if os.name == "nt" else "/home/gp-test-user"
SEP = "\\" if os.name == "nt" else "/"


def under_home(*parts_: str) -> str:
    return SEP.join((FAKE_HOME, *parts_))


class SensitivePath(unittest.TestCase):
    """R11 (scope ruling): the temp dir (so the scratchpad), ~/.claude and the credential folders FAIL
    in any spelling; the repo, a split lane, a sibling worktree, the genprompt home and other home
    paths pass. Path.home() points at a fake home (HOME, USERPROFILE) and the temp dir at a sandbox
    folder (TMPDIR, TEMP, TMP); nothing reads the real ones."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(self._tmp.name)
        self.home = base / "gp-home"
        self.temp = base / "fake-temp"
        self.temp.mkdir()
        self.file = self.home / "generated-prompts" / "lint-demo" / "2026-10-07-slice-s02-lint-pass.md"

    def tearDown(self):
        self._tmp.cleanup()

    def run_archive(self, data: dict, *flags: str) -> tuple[int, str]:
        src = self.home.parent / "parts.json"
        src.write_text(json.dumps(data), encoding="utf-8")
        env = dict(os.environ, GENPROMPT_HOME=str(self.home), PYTHONIOENCODING="utf-8",
                   PYTHONDONTWRITEBYTECODE="1", HOME=FAKE_HOME, USERPROFILE=FAKE_HOME,
                   TMPDIR=str(self.temp), TEMP=str(self.temp), TMP=str(self.temp))
        try:
            proc = subprocess.run([sys.executable, str(ARCHIVE_PY), *flags, str(src)], env=env,
                                  capture_output=True, encoding="utf-8", errors="replace", check=False)
            return proc.returncode, proc.stdout + proc.stderr
        finally:
            src.unlink()

    def archive(self, grounding: str, repo: str = "/srv/repos/lint-demo", block_line: str = "",
                *flags: str) -> tuple[int, str]:
        body = BODY.replace("/srv/repos/lint-demo", repo).replace(
            "Grounding: the gates come from package.json:7-9 (fixture).", grounding)
        if block_line:
            body = body.replace("WHAT YOU CANNOT DO:", f"{block_line}\n\nWHAT YOU CANNOT DO:")
        # --replace by default, so one test can archive several variants under the same name
        return self.run_archive(parts(path=repo, body=body), *(flags or ("--replace",)))

    def assert_pass(self, *args, **kw):
        code, out = self.archive(*args, **kw)
        self.assertEqual(code, 0, out)
        self.assertIn("PASS  home-path", out)

    def assert_fail(self, *args, **kw):
        code, out = self.archive(*args, **kw)
        self.assertEqual(code, 4, out)                     # IMP-02: refused, nothing written
        self.assertIn("NOT ARCHIVED", out)
        self.assertIn("FAIL  home-path", out)
        self.assertNotIn(FAKE_HOME, out)                   # reported by line number, never echoed
        self.assertNotIn(str(self.temp), out)
        return out

    # must pass
    def test_split_lane_workspace_passes(self):
        repo = under_home("Work", "lint-demo")
        self.assert_pass("Grounding: package.json:7-9.", repo,
                         f"WORKSPACE: {under_home('Work', 'lint-demo-split-s02', 'w1')} (lane W1).")

    def test_sibling_worktree_passes(self):
        repo = under_home("Work", "lint-demo")
        self.assert_pass(f"Grounding: {under_home('Work', 'lint-demo-wt-c')} is occupied by another "
                         f"session; do not touch it.", repo)

    def test_brief_under_the_genprompt_home_passes(self):
        self.assert_pass(f"Grounding: the brief is {under_home('.genprompt', 'briefs', 'r1.md')}.")

    def test_tilde_environment_fact_passes(self):
        self.assert_pass("Grounding: composer runs as `php ~/bin/composer.phar` on this machine.")

    def test_repo_scaffolded_under_the_temp_dir_passes(self):
        repo = str(self.temp / "newapp")
        self.assert_pass(f"Grounding: {repo}{SEP}package.json:7-9 (just scaffolded).", repo)

    def test_other_home_paths_pass(self):
        self.assert_pass(f"Grounding: {under_home('.config', 'gh')} and {under_home('Downloads', 'a.csv')} "
                         f"and ~/.claude-mem/notes and {under_home('AppData', 'Roaming', 'x')}.")

    # must fail
    def test_scratchpad_in_autonomy_fails(self):
        pad = SEP.join((str(self.temp), "claude", "abc123", "scratchpad", "notes.md"))
        out = self.assert_fail("Grounding: package.json:7-9.", block_line=f"AUTONOMY: keep notes in {pad}.")
        self.assertIn("NOT ARCHIVED", out)                 # IMP-02: refused before the write
        self.assertFalse(self.file.exists())

    def test_home_appdata_temp_fails(self):
        pad = under_home("AppData", "Local", "Temp", "claude", "abc", "scratchpad")
        self.assert_fail("Grounding: package.json:7-9.", block_line=f"AUTONOMY: notes go in {pad}.")

    def test_dot_claude_in_grounding_fails(self):
        self.assert_fail(f"Grounding: read {under_home('.claude', 'CLAUDE.md')} for the rules.")

    def test_tilde_spellings_fail(self):
        self.assert_fail("Grounding: package.json:7-9.",
                         block_line="AUTONOMY: keep notes in ~/AppData/Local/Temp/claude/abc/scratchpad.")
        self.assert_fail("Grounding: read ~/.claude/CLAUDE.md for the rules.")

    def test_home_variable_and_credential_folders_fail(self):
        for g in ("Grounding: deploy key is $HOME/.ssh/id_ed25519.",
                  "Grounding: profile in ${HOME}/.aws/credentials.",
                  f"Grounding: {under_home('.kube', 'config')} selects the cluster.",
                  "Grounding: ~/.docker/config.json and ~/.gnupg hold the logins."):
            with self.subTest(g=g):
                self.assert_fail(g)

    def test_other_spellings_fail(self):
        odd = FAKE_HOME.upper().replace("\\", "/") + "/.CLAUDE/settings.json"
        self.assert_fail(f"Grounding: {odd}.")
        if os.name == "nt":
            self.assert_fail("Grounding: /c/Users/gp-test-user/.claude/settings.json.")

    def test_dry_run_reports_it(self):
        code, out = self.archive("Grounding: read ~/.claude/CLAUDE.md.", "/srv/repos/lint-demo", "",
                                 "--dry-run")
        self.assertEqual(code, 1, out)
        self.assertIn("FAIL  home-path", out)

    def test_merge_gate_r11_ships_the_narrowed_scope(self):
        """1.4.1 merge gate: 77c0b33's scope ships, not e0b6d26's wider "user's home outside the repo"
        rule. Home paths for a sibling repo, a reference repo and a split lane pass; the OS temp dir
        (scratchpad too), <home>/.claude and the credential folders fail."""
        repo = under_home("Work", "lint-demo")
        for name, grounding in (
                ("sibling repo", f"Grounding: {under_home('Work', 'billing-api')} owns the client; "
                                 f"do not edit it."),
                ("reference repo", f"Grounding: mirror {under_home('Work', 'ui-kit', 'src', 'Button.tsx')}:12 "
                                   f"(reference only)."),
                ("split lane", f"Grounding: lane W2 works in {under_home('Work', 'lint-demo-split-s02', 'w2')}.")):
            with self.subTest(must="pass", case=name):
                self.assert_pass(grounding, repo)
        fails = {
            "temp dir": SEP.join((str(self.temp), "build.log")),
            "scratchpad": SEP.join((str(self.temp), "claude", "abc123", "scratchpad", "notes.md")),
            ".claude": under_home(".claude", "settings.json"),
        }
        for folder in (".ssh", ".aws", ".gnupg", ".kube", ".docker"):
            fails[folder] = under_home(folder, "config")
        for name, path in fails.items():
            with self.subTest(must="fail", case=name):
                self.assert_fail(f"Grounding: see {path}.", repo)

    def test_user_level_path_is_a_fail_here(self):
        code, out = self.archive("Grounding: user-level: /etc/claude/CLAUDE.md read.")
        self.assertEqual(code, 4, out)                     # IMP-02: refused, nothing written
        self.assertIn("FAIL  user-level", out)
        code, out = self.archive("Grounding: user-level: present.", "/srv/repos/lint-demo", "", "--replace")
        self.assertEqual(code, 0, out)
        self.assertIn("PASS  user-level", out)


# Built at run time so this public repo holds no secret-shaped literal; none is real.
FAKE_TOKEN = "gh" + "p_" + "a1B2c3D4e5" * 3 + "f6G7h8"
TOKEN_URL = "https://dev:" + FAKE_TOKEN + "@github.com/o/lint-demo.git"


class SecretRefused(unittest.TestCase):
    """1.12.0 (PLUGIN-CODE #8): a record holding a likely secret is refused before anything is
    written (exit 4), as a credential folder's path is (R11): an archived prompt is pasted on, and a
    secret written to the home stays there. Refusing beats redacting: a redacted prompt silently
    changes what the worker reads, and the parts file is fixed and re-run like any other refusal."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.home = Path(self._tmp.name) / "home"
        self.file = self.home / "generated-prompts" / "lint-demo" / "2026-10-07-slice-s02-lint-pass.md"

    def tearDown(self):
        self._tmp.cleanup()

    def run_archive(self, data: dict, *flags: str) -> tuple[int, str]:
        src = Path(self._tmp.name) / "parts.json"
        src.write_text(json.dumps(data), encoding="utf-8")
        return run_tool(ARCHIVE_PY, *flags, str(src), home=self.home)

    def assert_refused(self, data: dict, *flags: str) -> str:
        code, out = self.run_archive(data, *flags)
        self.assertEqual(code, 4, out)
        self.assertIn("NOT ARCHIVED", out)
        self.assertRegex(out, r"FAIL  secret\s+.*a GitHub token")
        self.assertNotIn(FAKE_TOKEN, out)                  # named by kind and line, never echoed
        self.assertNotIn("a1B2c3D4e5", out)
        self.assertFalse(self.file.exists())
        self.assertFalse((self.home / "generated-prompts" / "by-repo" / "lint-demo.tsv").exists())
        return out

    def test_a_lone_surrogate_is_bad_input_and_writes_nothing(self):
        # R-lint-4 N4: a lone `\ud800` raised UnicodeEncodeError mid-write, leaving a 0-byte record
        src = Path(self._tmp.name) / "parts.json"
        for field in ("body", "task", "repo"):
            data = parts(**{field: "XSURRX " + (BODY if field == "body" else "x")})
            src.write_text(json.dumps(data).replace("XSURRX", "\\ud800"), encoding="utf-8")
            for flags in ((), ("--dry-run",)):
                code, out = run_tool(ARCHIVE_PY, *flags, str(src), home=self.home)
                self.assertEqual(code, 2, out)
                self.assertIn("lone surrogate", out)
                self.assertNotIn("Traceback", out)
                self.assertFalse((self.home / "generated-prompts").exists(), field)

    def test_a_token_in_the_block_is_refused(self):
        self.assert_refused(parts(body=BODY.replace("WHAT YOU CANNOT DO:",
                                                    f"Remote: {TOKEN_URL}\n\nWHAT YOU CANNOT DO:")))

    def test_a_token_in_the_grounding_notes_or_the_task_is_refused(self):
        self.assert_refused(parts(body=BODY.replace("(fixture)", f"(fixture; origin {TOKEN_URL})")))
        out = self.assert_refused(parts(task=f"push to {TOKEN_URL}"))
        self.assertIn("the task", out)

    def test_the_dry_run_refuses_a_task_too(self):
        code, out = self.run_archive(parts(task=f"push to {TOKEN_URL}"), "--dry-run")
        self.assertEqual(code, 4, out)
        self.assertNotIn("a1B2c3D4", out)

    def test_a_status_row_holding_a_token_is_refused(self):
        # R-lint H1: a status row has no record, so the record's checks never ran on its task
        for flags in ((), ("--dry-run",)):
            code, out = self.run_archive({"key": "lint-demo", "path": "/srv/repos/lint-demo", "date": "2026-10-08",
                                          "archetype": "none", "slug": "s02-status",
                                          "task": f"status: pushed to {TOKEN_URL}"}, *flags)
            self.assertEqual(code, 4, out)
            self.assertRegex(out, r"FAIL  secret\s+.*a GitHub token")
            self.assertIn("NOT ARCHIVED", out)
            self.assertNotIn("a1B2c3D4", out)
            self.assertFalse((self.home / "generated-prompts" / "by-repo" / "lint-demo.tsv").exists())

    def test_a_long_task_is_checked_before_it_is_cut(self):
        # R-lint N2: the 200-character cut left a token too short for its shape, and wrote that part
        task = "Slice S02: " + "x" * 175 + " " + TOKEN_URL
        self.assertLess(len(task) - len(TOKEN_URL), 200)
        self.assert_refused(parts(task=task))

    def test_no_output_echoes_a_value(self):
        # R-lint M1: install-mark quoted the line, cut to 60 characters, in the real run and the dry run;
        # the dry run printed line 1 (repo=) whole
        install = f"STAGE 2: `npm install left-pad --registry https://u:{FAKE_TOKEN}@npm.corp.dev/`.\n\n"
        data = parts(archetype="D+S", body=BODY.replace("WHAT YOU CANNOT DO:", install + "WHAT YOU CANNOT DO:"))
        for flags in ((), ("--dry-run",)):
            _code, out = self.run_archive(data, *flags)
            self.assertIn("install-mark", out)
            self.assertNotIn("a1B2c3D4", out)
        # R-lint-3: a parts field is now refused by name before line 1 is ever composed or shown
        code, out = self.run_archive(parts(repo=TOKEN_URL), "--dry-run")
        self.assertEqual(code, 4, out)
        self.assertIn("the repo field holds a GitHub token", out)
        self.assertNotIn("line 1", out)
        self.assertNotIn("a1B2c3D4", out)

    def test_a_clean_record_archives(self):
        code, out = self.run_archive(parts(body=BODY.replace("WHAT YOU CANNOT DO:",
                                                             "Remote: https://github.com/o/lint-demo.git\n\n"
                                                             "WHAT YOU CANNOT DO:")))
        self.assertEqual(code, 0, out)
        self.assertIn("PASS  secret", out)
        self.assertTrue(self.file.exists())

    def run_card(self, *flags: str, **over) -> tuple[int, str]:
        repo = Path(self._tmp.name) / "lint-demo"
        repo.mkdir(exist_ok=True)
        (repo / "package.json").write_text("{}\n", encoding="utf-8")
        card = {"repo": "lint-demo", "path": str(repo), "derived": "2026-11-10", "user_level": "none",
                "stamp_files": ["package.json"], **over}
        src = Path(self._tmp.name) / "card.json"
        src.write_text(json.dumps({"card": card, "flags": "--go"}), encoding="utf-8")
        return run_tool(ARCHIVE_PY, "--card", *flags, str(src), home=self.home)

    def assert_card_refused(self, code: int, out: str, field: str) -> None:
        self.assertEqual(code, 4, out)                     # R-lint-2: a secret refuses, as in a record
        self.assertIn(f"card: {field} holds a GitHub token", out)
        self.assertIn("CARD NOT WRITTEN", out)
        self.assertNotIn("a1B2c3D4", out)
        self.assertFalse((self.home / "generated-prompts" / "by-repo" / "lint-demo.profile.md").exists())

    def test_a_card_holding_a_token_is_not_written(self):
        for flags in ((), ("--dry-run",)):
            self.assert_card_refused(*self.run_card(*flags, repo=TOKEN_URL), "repo")

    def test_a_card_stamp_entry_holding_a_token_is_not_written(self):
        # R-lint-2 H2: stamp_files is a list, so the string fields' check passed over it, and the dry
        # run printed the card text raw
        for flags in ((), ("--dry-run",)):
            self.assert_card_refused(*self.run_card(*flags, stamp_files=["package.json", FAKE_TOKEN]),
                                     "stamp_files entry")

    def test_a_folder_named_with_a_token_keys_no_card(self):
        # R-lint-3 M5: --where printed the folder's key, lowercased with `_` as `-`, which redact() cannot
        # read and which still shows most of the token
        repo = Path(self._tmp.name) / FAKE_TOKEN
        repo.mkdir()
        (repo / "package.json").write_text("{}\n", encoding="utf-8")
        arc = _load_archive()
        self.assertIsNone(arc.cwd_key(self.home, repo))
        self.assertEqual(arc.cwd_card(self.home, repo), "card none")

    def test_a_secret_in_the_record_refuses_the_dry_run_too(self):
        # R-lint-2 N12: a dry run with a secret exits 4, as the real run does, not 1 ("archived")
        for body in (BODY.replace("WHAT YOU CANNOT DO:", f"Remote: {TOKEN_URL}\n\nWHAT YOU CANNOT DO:"),
                     BODY.replace("WHAT YOU CANNOT DO:", "-----BEGIN " + "RSA PRIVATE KEY-----\n"
                                  + "MIIEow" + "a1B2c3D4e5" * 8 + "\n-----END RSA PRIVATE KEY-----\n\n"
                                  "WHAT YOU CANNOT DO:")):
            code, out = self.run_archive(parts(body=body), "--dry-run")
            self.assertEqual(code, 4, out)
            self.assertNotIn("a1B2c3D4", out)
        code, out = self.run_archive(parts(repo=TOKEN_URL), "--dry-run")
        self.assertEqual(code, 4, out)


class TmpPrune(unittest.TestCase):
    """R13: after a clean run, parts files in <home>/tmp/ older than 7 days go; nothing else does."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.home = Path(self._tmp.name) / "gp-home"
        self.tmp = self.home / "tmp"
        self.tmp.mkdir(parents=True)
        self.old = time.time() - 8 * 86400

    def tearDown(self):
        self._tmp.cleanup()

    def make(self, path: Path, old: bool, text: str = "{}") -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        if old:
            os.utime(path, (self.old, self.old))
        return path

    def test_prunes_only_old_parts_files_in_tmp(self):
        stale = self.make(self.tmp / "stale.json", True)
        fresh = self.make(self.tmp / "fresh.json", False)
        other = self.make(self.tmp / "keep.txt", True, "x")
        nested = self.make(self.tmp / "sub" / "deep.json", True)
        outside = self.make(self.home / "outside.json", True)
        current = self.make(self.tmp / "current.json", True, json.dumps(parts()))
        os.utime(current, (self.old, self.old))
        code, out = run_tool(ARCHIVE_PY, str(current), home=self.home)
        self.assertEqual(code, 0, out)
        self.assertIn("PRUNED    1 parts file(s)", out)
        self.assertFalse(stale.exists())
        for kept in (fresh, other, nested, outside, current):
            self.assertTrue(kept.exists(), kept.name)

    def test_no_prune_after_a_failed_or_dry_run(self):
        stale = self.make(self.tmp / "stale.json", True)
        bad = BODY.split("| # | Item |")[0]
        src = self.make(self.tmp / "bad.json", False, json.dumps(parts(body=bad)))
        self.assertEqual(run_tool(ARCHIVE_PY, str(src), home=self.home)[0], 4)    # IMP-02: refused
        self.assertTrue(stale.exists())
        src.write_text(json.dumps(parts(slug="s03-dry")), encoding="utf-8")
        self.assertEqual(run_tool(ARCHIVE_PY, "--dry-run", str(src), home=self.home)[0], 0)
        self.assertTrue(stale.exists())

    def files(self) -> set[str]:
        base = Path(self._tmp.name)
        return {p.relative_to(base).as_posix() for p in base.rglob("*") if p.is_file()}

    def test_merge_gate_r13_prunes_only_tmp_and_never_on_dry_run_or_where(self):
        """1.4.1 merge gate: pruning deletes only old *.json directly under <GENPROMPT_HOME>/tmp/, and
        nothing at all under --dry-run or --where. GENPROMPT_HOME is a fake home in a temp dir."""
        base = Path(self._tmp.name)
        outside = [self.make(self.home / "old-root.json", True),
                   self.make(self.home / "generated-prompts" / "lint-demo" / "old.json", True),
                   self.make(self.home / "generated-prompts" / "by-repo" / "lint-demo.tsv", True, "x"),
                   self.make(self.tmp / "sub" / "deep.json", True),
                   self.make(base / "beside-home" / "tmp" / "old.json", True)]
        src = base / "parts.json"
        src.write_text(json.dumps(parts()), encoding="utf-8")

        def seed() -> list[Path]:
            return [self.make(self.tmp / f"stale{i}.json", True) for i in range(3)]

        stale = seed()
        before = self.files()
        code, out = run_tool(ARCHIVE_PY, str(src), home=self.home)
        self.assertEqual(code, 0, out)
        self.assertIn("PRUNED    3 parts file(s)", out)
        gone = before - self.files()
        self.assertEqual(gone, {p.relative_to(base).as_posix() for p in stale})
        for kept in outside:
            self.assertTrue(kept.exists(), kept.name)

        src.write_text(json.dumps(parts(slug="s03-gate")), encoding="utf-8")
        for args in (["--dry-run", str(src)], ["--where"]):
            with self.subTest(args=args[0]):
                seed()
                before = self.files()
                code, out = run_tool(ARCHIVE_PY, *args, home=self.home)
                self.assertEqual(code, 0, out)
                self.assertNotIn("PRUNED", out)
                self.assertEqual(self.files(), before)

    def test_no_tmp_folder_is_fine(self):
        self.tmp.rmdir()
        src = Path(self._tmp.name) / "p.json"
        src.write_text(json.dumps(parts()), encoding="utf-8")
        code, out = run_tool(ARCHIVE_PY, str(src), home=self.home)
        self.assertEqual(code, 0, out)
        self.assertNotIn("PRUNED", out)


# Card-by-tool (1.4.1): `archive.py --card` writes the profile card from the parts' `card` section,
# with git stamps it takes itself, the LOCK-UL enum enforced, and one card-state line printed last
# that is the lock's Stack `card` slot verbatim (CP9 matches it).
class CardByTool(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(self._tmp.name)
        self.home = base / "home"
        self.repo = base / "Shop_Front"
        self.repo.mkdir()
        (self.repo / "package.json").write_text("{}\n", encoding="utf-8")
        (self.repo / "CLAUDE.md").write_text("# contract\n", encoding="utf-8")
        self.card = self.home / "generated-prompts" / "by-repo" / "shop-front.profile.md"

    def tearDown(self):
        self._tmp.cleanup()

    def git(self, *args: str) -> str:
        return subprocess.run(["git", "-C", str(self.repo), "-c", "user.email=t@example.invalid",
                               "-c", "user.name=t", "-c", "commit.gpgsign=false", *args],
                              capture_output=True, encoding="utf-8", check=True).stdout.strip()

    def commit_all(self) -> None:
        self.git("init", "-q")
        self.git("add", "package.json", "CLAUDE.md")
        self.git("commit", "-q", "-m", "init")

    def section(self, **over) -> dict:
        c = {"repo": "Shop_Front", "path": str(self.repo), "derived": "2026-11-10",
             "user_level": "none", "stamp_files": ["package.json", "CLAUDE.md"],
             "ancestors": "none found", "stack": "node 22"}
        c.update(over)
        return c

    OMIT = object()

    def run_card(self, card: dict, *flags: str, **top) -> tuple[int, str]:
        # Card parts carry the request's flags, as prompt parts do (CP11 a2 L1); flags=OMIT sends
        # none, flags=None sends JSON null.
        top.setdefault("flags", "--go")
        if top["flags"] is self.OMIT:
            del top["flags"]
        src = Path(self._tmp.name) / "card.json"
        src.write_text(json.dumps({"card": card, **top}), encoding="utf-8")
        return run_tool(ARCHIVE_PY, "--card", *flags, str(src), home=self.home)

    @staticmethod
    def card_lines(out: str) -> list[str]:
        return [ln for ln in out.splitlines() if ln.startswith("card ")]

    def test_writes_the_card_with_git_stamps_and_prints_card_new(self):
        self.commit_all()
        sha = self.git("log", "-1", "--format=%h", "--", "package.json")
        code, out = self.run_card(self.section())
        self.assertEqual(code, 0, out)
        text = self.card.read_text(encoding="utf-8")
        self.assertIn(f"stamp:    package.json@{sha} ; CLAUDE.md@{sha}\n", text)
        self.assertIn("key:      shop-front\n", text)
        self.assertIn("ancestors:   none found · user-level: none\n", text)
        self.assertIn("gates:       NOT CACHED", text)

    def test_printed_line_matches_the_written_card(self):
        self.commit_all()
        (self.repo / "package.json").write_text('{"x": 1}\n', encoding="utf-8")   # dirty
        code, out = self.run_card(self.section())
        self.assertEqual(code, 0, out)
        self.assertEqual(self.card_lines(out), ["card new"])
        self.assertEqual(out.strip().splitlines()[-1], "card new")
        stamp_line = next(ln for ln in out.splitlines() if ln.startswith("stamp "))
        written = next(ln for ln in self.card.read_text(encoding="utf-8").splitlines()
                       if ln.startswith("stamp:"))
        self.assertEqual(stamp_line.split(None, 1)[1], written.split(None, 1)[1])
        self.assertIn(" dirty", written)

    def test_user_level_outside_the_enum_is_refused_and_nothing_written(self):
        self.commit_all()
        for bad in ("~/.claude/CLAUDE.md", "not scanned", "Present"):
            code, out = self.run_card(self.section(user_level=bad))
            self.assertEqual(code, 2, out)
            self.assertIn("user_level must be present, unreadable or none", out)
            self.assertEqual(self.card_lines(out), [])
            self.assertFalse(self.card.exists())
        self.assertFalse((self.home / "generated-prompts").exists())

    def test_no_repo_stamps_are_the_honest_unverified_string(self):
        code, out = self.run_card(self.section())          # the folder is not a git work tree
        self.assertEqual(code, 0, out)
        front = self.card.read_text(encoding="utf-8")
        self.assertIn("stamp:    package.json@unverified (git unavailable) ; "
                      "CLAUDE.md@unverified (git unavailable)\n", front)
        self.assertEqual(self.card_lines(out), ["card new"])
        _c, dout = run_tool(DOCTOR, "--archive", home=self.home)
        self.assertNotIn("stamp is not", dout)

    def test_no_git_binary_stamps_are_the_honest_unverified_string(self):
        self.commit_all()
        src = Path(self._tmp.name) / "card.json"
        src.write_text(json.dumps({"card": self.section(), "flags": "--go"}), encoding="utf-8")
        env = dict(os.environ, PATH="", GENPROMPT_HOME=str(self.home), PYTHONIOENCODING="utf-8")
        proc = subprocess.run([sys.executable, str(ARCHIVE_PY), "--card", str(src)], cwd=str(ROOT),
                              env=env, capture_output=True, encoding="utf-8", check=False)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("package.json@unverified (git unavailable)", self.card.read_text(encoding="utf-8"))

    def test_dry_run_writes_nothing_and_says_so(self):
        self.commit_all()
        for flags, top in ((("--dry-run",), {}), ((), {"flags": "--go --dry-run"})):
            code, out = self.run_card(self.section(), *flags, **top)
            self.assertEqual(code, 0, out)
            self.assertEqual(self.card_lines(out), ["card not written (--dry-run)"])
            self.assertEqual(out.strip().splitlines()[-1], "card not written (--dry-run)")
            self.assertFalse((self.home / "generated-prompts").exists())

    # CP11 attempt 2, L1: real card parts carried no `flags`, so a --card call that left off
    # --dry-run under a --dry-run request wrote the card. (a)-(c) pin the request's flags rule.
    def test_a_flags_with_dry_run_and_no_cli_flag_writes_nothing(self):
        self.commit_all()
        code, out = self.run_card(self.section(), flags="--go --dry-run")
        self.assertEqual(code, 0, out)
        self.assertIn("dry-run signalled in parts: not written", out)
        self.assertEqual(self.card_lines(out), ["card not written (--dry-run)"])
        self.assertFalse(self.card.exists())
        self.assertFalse((self.home / "generated-prompts").exists())

    def test_b_card_parts_with_no_flags_exit_2_and_write_nothing(self):
        self.commit_all()
        # P1-3 (1.7.0): blank strings pin the strip() half, a list and null the isinstance half
        cases = [((), self.OMIT), (("--dry-run",), self.OMIT),
                 ((), ""), ((), "  "), ((), ["--dry-run"]), ((), None)]
        for cli, flags in cases:
            with self.subTest(cli=cli, flags="(absent)" if flags is self.OMIT else flags):
                shutil.rmtree(self.home, ignore_errors=True)   # one case's write never fails the next
                code, out = self.run_card(self.section(), *cli, flags=flags)
                self.assertEqual(code, 2, out)
                self.assertIn("`flags`", out)
                self.assertEqual(self.card_lines(out), [])
                self.assertFalse(self.card.exists())
                self.assertFalse((self.home / "generated-prompts").exists())
                self.assertFalse(self.home.exists(), "nothing under the home, not even the folder")

    def test_d_empty_card_input_names_the_case_and_writes_nothing(self):
        # CP11 attempt 5, L2: a card-fresh run called `--card --dry-run` with nothing on stdin, got a
        # bare JSON parse error, and fell back to deriving (it read derive.md).
        self.commit_all()
        env = dict(os.environ, GENPROMPT_HOME=str(self.home), PYTHONIOENCODING="utf-8",
                   PYTHONDONTWRITEBYTECODE="1")
        blank = Path(self._tmp.name) / "blank.json"
        blank.write_text(" \n", encoding="utf-8")
        bom = Path(self._tmp.name) / "bom.json"
        bom.write_text("﻿", encoding="utf-8")
        for label, args, stdin in (("empty stdin", (), ""), ("blank stdin", (), "  \n\t\n"),
                                   ("blank stdin, -", ("-",), "\n"), ("blank file", (str(blank),), ""),
                                   # N-4: a BOM is stripped on stdin as utf-8-sig strips it in a file
                                   ("BOM-only stdin", (), "﻿"), ("BOM, blank stdin", ("-",), "﻿ \n"),
                                   ("BOM-only file", (str(bom),), "")):
            for cli in ((), ("--dry-run",)):
                with self.subTest(label, cli=cli):
                    proc = subprocess.run([sys.executable, str(ARCHIVE_PY), "--card", *cli, *args],
                                          input=stdin, env=env, capture_output=True,
                                          encoding="utf-8", check=False)
                    out = proc.stdout + proc.stderr
                    self.assertEqual(proc.returncode, 2, out)
                    self.assertIn("FAIL  input  card input is empty", out)
                    self.assertIn("do not call --card", out)
                    self.assertIn("the card you read stands", out)
                    # N-3: the way out names both cases
                    self.assertIn("To write or refresh a card, pass its JSON on stdin or as a file.", out)
                    self.assertNotIn("Expecting value", out)
                    self.assertNotIn("BOM", out)
                    self.assertEqual(self.card_lines(out), [])
                    self.assertFalse(self.home.exists(), "nothing under the home, not even the folder")

    def test_e_card_json_on_stdin_with_a_bom_is_read(self):
        # N-4: a BOM before real card JSON on stdin is stripped, as utf-8-sig strips it in a file
        self.commit_all()
        env = dict(os.environ, GENPROMPT_HOME=str(self.home), PYTHONIOENCODING="utf-8",
                   PYTHONDONTWRITEBYTECODE="1")
        proc = subprocess.run([sys.executable, str(ARCHIVE_PY), "--card"],
                              input="﻿" + json.dumps({"card": self.section(), "flags": "--go"}),
                              env=env, capture_output=True, encoding="utf-8", check=False)
        out = proc.stdout + proc.stderr
        self.assertEqual(proc.returncode, 0, out)
        self.assertEqual(self.card_lines(out), ["card new"])

    def test_c_flags_without_dry_run_writes_the_card(self):
        self.commit_all()
        code, out = self.run_card(self.section(), flags="--go")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.card_lines(out), ["card new"])
        self.assertTrue(self.card.is_file())
        # the CLI --dry-run still wins over flags that do not name it
        self.card.unlink()
        code, out = self.run_card(self.section(), "--dry-run", flags="--go")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.card_lines(out), ["card not written (--dry-run)"])
        self.assertFalse(self.card.exists())

    # M-1 (1.7.0): the card's `path` is model-written, and the stamps run `git -C <path>`.
    def test_m1_unc_path_is_refused_before_any_git_or_filesystem_call(self):
        """A UNC or device path is refused by its spelling alone: even the is_dir() check would
        be a network touch, so neither it nor git may run (spied in-process)."""
        import contextlib
        import io
        from unittest import mock
        arc = _load_archive()
        calls: list[str] = []

        def spy_git(repo, *args):
            calls.append(f"git {repo} {' '.join(args)}")
            return None

        def spy_is_dir(path_self):
            calls.append(f"is_dir {path_self}")
            return False

        # D-M1b: the NT object prefix \??\ (\??\UNC\host\share, \??\C:\x) is opened by Win32 too.
        for unc in ("//h/s", "\\\\h\\s", "\\\\?\\C:\\x", "\\\\.\\x", "\\??\\UNC\\h\\s", "\\??\\C:\\x"):
            for dry in (False, True):
                with self.subTest(path=unc, dry=dry):
                    calls.clear()
                    buf = io.StringIO()
                    with mock.patch.object(arc, "_git", spy_git), \
                            mock.patch.object(arc.Path, "is_dir", spy_is_dir), \
                            mock.patch.dict(os.environ, {"GENPROMPT_HOME": str(self.home)}), \
                            contextlib.redirect_stdout(buf):
                        code = arc.write_card({"card": self.section(path=unc), "flags": "--go"}, dry)
                    out = buf.getvalue()
                    self.assertEqual(code, 2, out)
                    self.assertEqual(calls, [], "a git or is_dir call was made for a UNC path")
                    self.assertIn("FAIL  card", out)
                    self.assertIn("UNC", out)
                    self.assertTrue(out.strip().splitlines()[-1].startswith("CARD NOT WRITTEN"), out)
                    self.assertFalse((self.home / "generated-prompts").exists())

    # D-M1c: each stamp_files entry reaches `git -C <path> log -- <entry>`, so it must name a file
    # inside the card's folder, never one outside it.
    def test_m1c_stamp_files_outside_the_card_folder_are_refused(self):
        self.commit_all()
        cases = (("//host/share/x", "UNC or device path"), ("\\\\host\\share\\x", "UNC or device path"),
                 ("/etc/passwd", "absolute path"), ("\\x\\y", "absolute path"),
                 ("C:/x/package.json", "drive-letter path"), ("c:x", "drive-letter path"),
                 ("../package.json", "`..` part"), ("a\\..\\..\\b", "`..` part"))
        for entry, why in cases:
            with self.subTest(entry=entry):
                code, out = self.run_card(self.section(stamp_files=["package.json", entry]))
                self.assertEqual(code, 2, out)
                problem = [ln for ln in out.splitlines() if "stamp_files entry" in ln]
                self.assertEqual(len(problem), 1, out)
                self.assertIn(repr(entry), problem[0])
                self.assertIn(why, problem[0])
                self.assertEqual(self.card_lines(out), [])
                self.assertFalse(self.card.exists())

    def test_m1c_a_plain_repo_relative_stamp_file_still_passes(self):
        self.commit_all()
        code, out = self.run_card(self.section(stamp_files=["package.json", "tools/archive.py"]))
        self.assertEqual(code, 0, out)
        self.assertEqual(self.card_lines(out), ["card new"])
        self.assertIn("tools/archive.py@missing", self.card.read_text(encoding="utf-8"))

    # M1c-1: git reads `:(top)`, `:/` and `:!` in a pathspec as magic, so from a sub-root a stamp
    # could name a file outside the card's folder. Stamps are literal file names.
    def test_m1c_pathspec_magic_cannot_reach_outside_a_sub_root(self):
        self.commit_all()
        (self.repo / "secret.txt").write_text("root\n", encoding="utf-8")
        for sub in ("a", "b"):
            d = self.repo / "packages" / sub
            d.mkdir(parents=True)
            (d / "package.json").write_text(f'{{"name": "{sub}"}}\n', encoding="utf-8")
        self.git("add", "secret.txt", "packages")
        self.git("commit", "-q", "-m", "subs")
        sub_a = self.repo / "packages" / "a"
        card = self.home / "generated-prompts" / "by-repo" / "a.profile.md"
        for entry in (":(top)secret.txt", ":/secret.txt", ":(top)packages/b/package.json",
                      ":!package.json"):
            with self.subTest(entry=entry):
                if card.exists():
                    card.unlink()
                code, out = self.run_card(self.section(path=str(sub_a), repo="a",
                                                       stamp_files=["package.json", entry]))
                self.assertEqual(code, 0, out)
                stamp = next(ln for ln in card.read_text(encoding="utf-8").splitlines()
                             if ln.startswith("stamp:"))
                self.assertIn(f"{entry}@missing", stamp)

    # M1c-2: a NUL or other control character in a stamp entry crashed the git call (ValueError).
    def test_m1c_control_characters_in_a_stamp_entry_are_refused(self):
        self.commit_all()
        for entry in ("pack\x00age.json", "a\x1fb", "a\tb", "package.json\n"):
            with self.subTest(entry=entry):
                code, out = self.run_card(self.section(stamp_files=["package.json", entry]))
                self.assertEqual(code, 2, out)
                problem = [ln for ln in out.splitlines() if "stamp_files entry" in ln]
                self.assertEqual(len(problem), 1, out)
                self.assertIn("control character", problem[0])
                self.assertNotIn("Traceback", out)
                self.assertFalse(self.card.exists())

    def test_m1_a_monorepo_sub_root_with_its_own_manifest_writes_its_card(self):
        """guide/01-target-profile.md: "Resolve to the nearest manifest" and, in a monorepo, "one
        profile per root". A sub-root inside the work tree is a legitimate card path; its stamp is
        its own manifest's commit, not the root's."""
        self.commit_all()
        root_sha = self.git("log", "-1", "--format=%h", "--", "package.json")
        sub = self.repo / "packages" / "core"
        sub.mkdir(parents=True)
        (sub / "package.json").write_text('{"name": "core"}\n', encoding="utf-8")
        self.git("add", "packages/core/package.json")
        self.git("commit", "-q", "-m", "core")
        sub_sha = self.git("log", "-1", "--format=%h", "--", "packages/core/package.json")
        self.assertNotEqual(sub_sha, root_sha)
        code, out = self.run_card(self.section(path=str(sub), repo="core",
                                               stamp_files=["package.json"]))
        self.assertEqual(code, 0, out)
        self.assertEqual(self.card_lines(out), ["card new"])
        card = self.home / "generated-prompts" / "by-repo" / "core.profile.md"
        self.assertIn(f"stamp:    package.json@{sub_sha}\n", card.read_text(encoding="utf-8"))

    def test_m1_the_repo_root_still_writes_the_card_in_any_slash_style(self):
        """Positive control for the UNC check: a local repo root spelt with forward slashes and a
        trailing slash is not a UNC path, and its card is written."""
        self.commit_all()
        sha = self.git("log", "-1", "--format=%h", "--", "package.json")
        code, out = self.run_card(self.section(path=self.repo.as_posix() + "/"))
        self.assertEqual(code, 0, out)
        self.assertEqual(self.card_lines(out), ["card new"])
        self.assertIn(f"package.json@{sha}", self.card.read_text(encoding="utf-8"))

    def test_d_card_flags_outside_the_step_6_vocabulary_exit_2_and_write_nothing(self):
        # P1-4 (1.7.0): a misspelt --dry-run is not --dry-run, so the card was written (rc 0)
        self.commit_all()
        for flags, token in (("--DRY-RUN", "--DRY-RUN"), ("dry-run", "dry-run"),
                             ("--dry_run", "--dry_run"), ("--go,--dry-run", "--go,--dry-run"),
                             ("--dry-run,", "--dry-run,")):
            with self.subTest(flags=flags):
                shutil.rmtree(self.home, ignore_errors=True)
                code, out = self.run_card(self.section(), flags=flags)
                self.assertEqual(code, 2, out)
                self.assertIn(f"unknown flag {token}", out)
                self.assertEqual(self.card_lines(out), [])
                self.assertFalse(self.card.exists())
                self.assertFalse(self.home.exists(), "nothing under the home, not even the folder")
        # the pinned names, and `-`, behave as before
        for flags, line in (("--go", "card new"), ("--go --dry-run", "card not written (--dry-run)"),
                            ("-", "card new")):
            with self.subTest(flags=flags):
                self.card.unlink(missing_ok=True)
                code, out = self.run_card(self.section(), flags=flags)
                self.assertEqual(code, 0, out)
                self.assertEqual(self.card_lines(out), [line])
                self.assertEqual(self.card.is_file(), line == "card new")
    # Unit 4 (1.8.0), the 1.7.0 known issue: under a typed --dry-run request, a --card call that
    # leaves --dry-run off its command line AND its parts' flags wrote the card. The hook records
    # the request's own word (mark_request); a fresh dry-run record makes --card a dry run.
    def record(self, dry: bool, age_s: float = 0) -> Path:
        arc = _load_archive()
        with mock.patch.dict(os.environ, {"GENPROMPT_HOME": str(self.home)}):
            self.assertTrue(arc.mark_request(self.repo, dry))
        rec = arc.request_file(self.home, "shop-front")
        if age_s:
            data = json.loads(rec.read_text(encoding="utf-8"))
            rec.write_text(json.dumps({**data, "at": data["at"] - age_s}), encoding="utf-8")
        return rec

    def test_d_a_fresh_dry_run_request_record_writes_nothing(self):
        self.commit_all()
        self.record(True)
        code, out = self.run_card(self.section(), flags="--go")
        self.assertEqual(code, 0, out)
        self.assertIn("dry-run request recorded by the hook: not written", out)
        self.assertEqual(self.card_lines(out), ["card not written (--dry-run)"])
        self.assertFalse(self.card.exists())
        self.assertFalse((self.home / "generated-prompts").exists())

    def test_f_mark_request_sweeps_stale_temp_files(self):                 # C-4 (Reviewer)
        # a hook thread cut off mid-write leaves its temp file; the next record clears it
        rec = self.record(False)
        stale = rec.with_name(f"{rec.name}.111.tmp")
        fresh = rec.with_name(f"{rec.name}.222.tmp")
        for f in (stale, fresh):
            f.write_text("{", encoding="utf-8")
        old = time.time() - 3600
        os.utime(stale, (old, old))
        self.record(True)
        self.assertFalse(stale.exists())
        self.assertTrue(fresh.exists(), "a temp file this young may be another writer's")

    def test_g_the_record_lives_15_minutes(self):                          # R-2 (ii) (Reviewer)
        self.commit_all()
        ttl = _load_archive().REQUEST_TTL_S
        self.assertEqual(ttl, 15 * 60)
        self.record(True, ttl - 30)
        code, out = self.run_card(self.section(), flags="--go")
        self.assertEqual(self.card_lines(out), ["card not written (--dry-run)"], out)
        self.record(True, ttl + 30)
        code, out = self.run_card(self.section(), flags="--go")
        self.assertEqual(self.card_lines(out), ["card new"], out)

    def test_e_a_stale_or_non_dry_run_request_record_still_writes(self):
        self.commit_all()
        ttl = _load_archive().REQUEST_TTL_S
        for dry, age in ((True, ttl + 60), (False, 0)):
            with self.subTest(dry=dry, age=age):
                self.record(dry, age)
                code, out = self.run_card(self.section(), flags="--go")
                self.assertEqual(code, 0, out)
                self.assertEqual(self.card_lines(out), ["card new"])
                self.assertTrue(self.card.is_file())
                self.card.unlink()

    def test_missing_field_or_newline_is_refused(self):
        code, out = self.run_card(self.section(stamp_files=[]))
        self.assertEqual(code, 2, out)
        code, out = self.run_card(self.section(stack="a\nb"))
        self.assertEqual(code, 2, out)
        self.assertFalse(self.card.exists())


class SendStaging(unittest.TestCase):
    """JC-1 (1.8.0): the command turn that asks `Send to …? (yes/no)` archives with sent=copy and a
    send_request; archive.py stages the hook's record for it, and mark_sent later rewrites only the
    `sent=` field after a real send (docs/design-JC-1-send-turn.md)."""

    TO, FROM = "genprompt : Worker B", "genprompt : Generator"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.home = Path(self._tmp.name) / "gp-home"
        self.src = Path(self._tmp.name) / "parts.json"
        self.file = self.home / "generated-prompts" / "lint-demo" / "2026-10-07-slice-s02-lint-pass.md"
        self.rec = self.home / "tmp" / "send" / "s-x.json"

    def tearDown(self):
        self._tmp.cleanup()

    def hook_record(self, nonce: str = "abc123def456", age_s: float = 0) -> None:
        self.rec.parent.mkdir(parents=True, exist_ok=True)
        self.rec.write_text(json.dumps({"v": 1, "session_id": "s-x", "nonce": nonce,
                                        "at": time.time() - age_s}), encoding="utf-8")

    def run_archive(self, **over) -> tuple[int, str]:
        p = parts(flags="--go --send", sent="copy", send_request="abc123def456", send_to=self.TO,
                  send_from=self.FROM)
        p.update(over)
        self.src.write_text(json.dumps(p), encoding="utf-8")
        return run_tool(ARCHIVE_PY, str(self.src), home=self.home)

    def test_a_send_request_stages_the_hooks_record(self):
        self.hook_record()
        code, out = self.run_archive()
        self.assertEqual(code, 0, out)
        self.assertIn(f"SEND      staged for {self.TO}", out)
        rec = json.loads(self.rec.read_text(encoding="utf-8"))
        self.assertEqual((rec["file"], rec["key"], rec["repo_path"], rec["send_to"], rec["send_from"]),
                         (self.file.name, "lint-demo", "/srv/repos/lint-demo", self.TO, self.FROM))
        self.assertIn(" | sent=copy |", self.file.read_text(encoding="utf-8").splitlines()[0])

    def test_no_fresh_record_warns_and_still_archives(self):
        for n, setup in enumerate((lambda: None, lambda: self.hook_record(nonce="other0000000"),
                                   lambda: self.hook_record(age_s=3 * 3600))):
            with self.subTest(n=n):
                setup()
                code, out = self.run_archive(slug=f"s0{n}-send")
                self.assertEqual(code, 0, out)
                self.assertIn("ARCHIVED  ", out)
                self.assertIn("WARN  send     not staged", out)
                self.rec.unlink(missing_ok=True)

    def test_a_named_sent_with_a_send_request_is_refused(self):
        # The Reviewer's S-3 on A10 (1.8.2): sent stays copy until the hook names the session,
        # so parts that ask to send and already claim a name are a structural error: nothing is
        # written and the hook's record is left as it was (no silent drop).
        self.hook_record()
        before = self.rec.read_text(encoding="utf-8")
        code, out = self.run_archive(sent=self.TO)
        self.assertEqual(code, 2, out)
        self.assertIn("sent must be copy; the hook writes the name", out)
        self.assertNotIn("record dropped", out)
        self.assertFalse(self.file.exists())
        self.assertEqual(self.rec.read_text(encoding="utf-8"), before)

    def test_mark_sent_rewrites_only_the_sent_field(self):
        self.hook_record()
        self.run_archive()
        before = self.file.read_text(encoding="utf-8")
        arc = _load_archive()
        self.assertFalse(arc.mark_sent(self.home, "lint-demo", self.file.name, "bad [ref]"))
        self.assertFalse(arc.mark_sent(self.home, "lint-demo", "../x.md", self.TO))
        self.assertTrue(arc.mark_sent(self.home, "lint-demo", self.file.name, self.TO))
        after = self.file.read_text(encoding="utf-8")
        self.assertEqual(after, before.replace(" | sent=copy |", f" | sent={self.TO} |", 1))
        self.assertFalse(arc.mark_sent(self.home, "lint-demo", self.file.name, self.TO), "once only")
        code, dout = run_tool(DOCTOR, "--archive", home=self.home)
        self.assertNotIn("sent=", "\n".join(error_lines(dout)), dout)


class WhereLines(unittest.TestCase):
    """HC-p (1.7.0): the hook's preload and `--where` print the same five rows from one function,
    `where_lines(cwd)`, so a preloaded run reads exactly what its fallback call would print."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(self._tmp.name)
        self.home = base / "home"
        self.repo = base / "Shop_Front"
        (self.repo / ".git").mkdir(parents=True)

    def tearDown(self):
        self._tmp.cleanup()

    def test_where_lines_equal_the_where_output_for_the_same_cwd_and_home(self):
        code, out = run_tool(ARCHIVE_PY, "--where", home=self.home, cwd=self.repo)
        self.assertEqual(code, 0, out)
        arc = _load_archive()
        with mock.patch.dict(os.environ, {"GENPROMPT_HOME": str(self.home)}):
            rows = arc.where_lines(self.repo)
        self.assertEqual(len(rows), 5)
        self.assertEqual("".join(f"{r}\n" for r in rows), out)
        self.assertTrue(rows[3].startswith("card ") and "shop-front.profile.md" in rows[3], rows)
        self.assertEqual(rows[4], arc.WHERE_NOTE)
        self.assertFalse(self.home.exists())


if __name__ == "__main__":
    unittest.main()
