"""realuse/step0.py (1.6.0, BU6-03): Step-0 calls, card-first order and aborted runs per stream.

    python -m unittest discover -s evals/lint

Every stream here is synthetic; the "home" is a made-up path passed in as the marks.
"""
from __future__ import annotations

import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "realuse"))

import step0  # noqa: E402

FAKE_HOME = "q:/nohome/someone"
MARKS = [FAKE_HOME, FAKE_HOME.replace("/", "\\")]


def tool(name: str, **inp) -> dict:
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": name, "input": inp}]}}


def result(turns: int, text: str = "done", is_error: bool = False) -> dict:
    return {"type": "result", "subtype": "success", "num_turns": turns, "result": text, "is_error": is_error}


WHERE = 'python3 "${CLAUDE_PLUGIN_ROOT}/tools/archive.py" --where'
WHERE_RETRY = 'python "${CLAUDE_PLUGIN_ROOT}/tools/archive.py" --where'
LAUNCHER_WHERE = 'sh "${CLAUDE_PLUGIN_ROOT}/tools/genprompt-archive" --where'
RULES = "q:/sandbox/home/local-rules.md"
CARD = "q:/sandbox/home/generated-prompts/by-repo/demo/profile.md"


def lines(*rows: dict) -> str:
    return "\n".join(json.dumps(r) for r in [{"type": "system", "subtype": "init"}, *rows]) + "\n"


class Step0Test(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gp-step0-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def facts(self, *rows: dict) -> dict:
        return step0.analyse([{"type": "system"}, *rows], MARKS)

    def test_counts_where_calls_before_other_tools(self):
        f = self.facts(tool("Bash", command=WHERE), tool("Bash", command=WHERE_RETRY),
                       tool("Glob", pattern="**/*"), tool("Bash", command=WHERE), result(9))
        self.assertEqual((f["where_before_other"], f["where_total"]), (2, 3))
        self.assertEqual(f["first_other"], "3:Glob")
        preload = self.facts(tool("Read", file_path=RULES), tool("Read", file_path=CARD),
                             tool("Bash", command="git status"), result(5))
        self.assertEqual((preload["where_before_other"], preload["where_total"]), (0, 0))
        self.assertEqual(self.facts(tool("Bash", command=LAUNCHER_WHERE), result(2))["where_total"], 1)

    def test_card_first_order_detected(self):
        first = self.facts(tool("Bash", command=WHERE), tool("Read", file_path=RULES),
                           tool("Read", file_path=CARD), tool("Glob", pattern="*"), result(4))
        self.assertEqual((first["reads_rules"], first["reads_card"], first["card_first"]), (1, 1, "yes"))
        late = self.facts(tool("Bash", command=WHERE), tool("Read", file_path="x/guide/blocks/derive.md"),
                          tool("Read", file_path=CARD), result(4))
        self.assertEqual(late["card_first"], "no")
        self.assertEqual(self.facts(tool("Bash", command=WHERE), result(1))["card_first"], "n/a")

    def test_aborted_run_listed_with_error_text(self):
        err = (f'Shell command failed for pattern "!`python3 "{FAKE_HOME}/plugin/tools/archive.py" '
               '--where`": [stderr] Python was not found')
        run = self.tmp / "I2.json"
        run.write_text(lines(result(0, err)), encoding="utf-8")
        ok = self.tmp / "C1.json"
        ok.write_text(lines(tool("Bash", command=WHERE), result(3)), encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = step0.main([str(self.tmp)], MARKS)
        self.assertEqual(code, 0)
        rows = dict(ln.split("  ", 1) for ln in out.getvalue().splitlines())
        self.assertIn("aborted=yes, names the real home", rows["I2.json"])
        self.assertIn("aborted=no", rows["C1.json"])
        self.assertEqual((self.tmp / "I2.aborted.txt").read_text(encoding="utf-8"), err + "\n")
        self.assertFalse((self.tmp / "C1.aborted.txt").exists())
        self.assertNotIn(FAKE_HOME, out.getvalue())     # the text is saved, never printed
        refused = self.facts(result(0, 'Shell command permission check failed for pattern "!`x`"'))
        self.assertTrue(refused["aborted"])
        self.assertFalse(refused["abort_names_home"])

    def test_preload_read_from_the_masked_hook_response_row(self):
        # HC-p (1.7.0, T7): the probe's --include-hook-events rows, masked at write time, show
        # whether the UserPromptSubmit hook attached Step 0's --where rows to the run's prompt
        ctx = ("genprompt Step 0 --where rows for THIS prompt (/gp-cand:fix), from the plugin's "
               "hook:\nhome <REALHOME>/.genprompt")
        out = json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": ctx}})

        def hook(event: str = "UserPromptSubmit", stdout: str = out) -> dict:
            return {"type": "system", "subtype": "hook_response", "hook_event": event,
                    "output": stdout, "stdout": stdout, "stderr": "", "exit_code": 0}

        cases = [((hook(),), "hook"), ((), "none"), ((hook(stdout=""),), "none"),
                 ((hook("SessionStart"),), "none"),
                 (({"type": "system", "subtype": "hook_started", "hook_event": "UserPromptSubmit"},), "none")]
        for rows, want in cases:
            with self.subTest(rows=rows):
                f = self.facts(*rows, tool("Read", file_path=CARD), result(3))
                self.assertEqual(f["preload"], want)
                self.assertIn(f"preload={want}", step0.row("r.jsonl", f))
        run = self.tmp / "gp-fix-haiku.jsonl"
        run.write_text(lines(hook(), tool("Read", file_path=CARD), result(3)), encoding="utf-8")
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            step0.main([str(run)], MARKS)
        self.assertIn("where_before_other=0", printed.getvalue())
        self.assertIn("preload=hook", printed.getvalue())

    def test_missing_stream_is_reported_not_crashed(self):
        empty = self.tmp / "empty.jsonl"
        empty.write_text("not json\n", encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = step0.main([str(self.tmp / "nowhere"), str(empty)], MARKS)
        self.assertEqual(code, 2)
        self.assertEqual(out.getvalue().splitlines(),
                         [f"{self.tmp / 'nowhere'}  missing", "empty.jsonl  no stream rows"])

    def test_cli_prints_one_row_per_run(self):
        for i in range(3):
            (self.tmp / f"gp-fix-haiku-r{i}.jsonl").write_text(
                lines(tool("Bash", command=WHERE), tool("Read", file_path=CARD), result(3 + i)),
                encoding="utf-8")
        (self.tmp / "notes.txt").write_text("not a run\n", encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = step0.main([str(self.tmp)], MARKS)
        rows = out.getvalue().splitlines()
        self.assertEqual(code, 0)
        self.assertEqual([r.split("  ")[0] for r in rows],
                         [f"gp-fix-haiku-r{i}.jsonl" for i in range(3)])
        self.assertTrue(all("where_before_other=1" in r and "card_first=yes" in r for r in rows))

    def test_probe_card_record_is_not_a_run(self):
        # CP11 attempt 3: compare writes card-before.json (home -> card digest) into the work dir,
        # and the folder scan read it as a stream with no rows, so a complete step exited 2.
        (self.tmp / "gp-cand-fix-haiku-r1.jsonl").write_text(
            lines(tool("Bash", command=WHERE), result(3)), encoding="utf-8")
        (self.tmp / "card-before.json").write_text(
            json.dumps({"gp-cand-fix-r1": None, "gp-cand-plan-r1": "ab12"}, indent=1) + "\n",
            encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = step0.main([str(self.tmp)], MARKS)
        self.assertEqual(code, 0)
        self.assertEqual([r.split("  ")[0] for r in out.getvalue().splitlines()],
                         ["gp-cand-fix-haiku-r1.jsonl"])


if __name__ == "__main__":
    unittest.main()
