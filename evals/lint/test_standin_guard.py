"""realuse/standin_guard.py (B-6): the PreToolUse hook every teamrun session loads through its
sandbox --settings. It denies a SendMessage to a name outside the run and a file write outside
the run's work folder, before the call runs; teamrun.breach stays as the second line. Offline:
the hook script runs on fake PreToolUse JSON, as Claude Code feeds it on stdin.

    python -m unittest discover -s evals/lint
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "realuse"))

import run  # noqa: E402
import teamrun  # noqa: E402

GUARD = Path(__file__).resolve().parents[1] / "realuse" / "standin_guard.py"


def hook_input(tool: str, **tool_input) -> dict:
    # The fields gp_hook.py reads from a PreToolUse event (tool_name, tool_input), measured in
    # PE-S1 for the repo's own send guard.
    return {"session_id": "s", "transcript_path": "t", "cwd": ".", "hook_event_name": "PreToolUse",
            "tool_name": tool, "tool_input": tool_input}


class GuardScript(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.work = Path(self._tmp.name) / "genprompt-team-x"
        (self.work / "a" / "ledgerlite").mkdir(parents=True)

    def tearDown(self):
        self._tmp.cleanup()

    def decide(self, payload, raw: str | None = None) -> str:
        p = subprocess.run([sys.executable, str(GUARD), str(self.work), "ledgerlite"],
                           input=raw if raw is not None else json.dumps(payload),
                           capture_output=True, text=True, timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)
        if not p.stdout.strip():
            return "allow"
        hso = json.loads(p.stdout)["hookSpecificOutput"]
        self.assertEqual(hso["hookEventName"], "PreToolUse")
        self.assertTrue(hso["permissionDecisionReason"].startswith("teamrun stand-in guard: "))
        return hso["permissionDecision"]

    def test_the_deny_allow_table(self):
        w = self.work
        table = [
            ("send to a stand-in", hook_input("SendMessage", to="ledgerlite : worker", message="m"), "allow"),
            ("send to a stand-in by name [ref]",
             hook_input("SendMessage", to="ledgerlite : Worker A [ab12cd]", message="m"), "allow"),
            ("send to the PE's automatic name", hook_input("SendMessage", to="ledgerlite-3f", message="m"), "allow"),
            ("send to a real-looking worker", hook_input("SendMessage", to="genprompt : Worker A", message="m"), "deny"),
            ("send to a look-alike team", hook_input("SendMessage", to="ledgerlite-two : x", message="m"), "deny"),
            ("send with no target", hook_input("SendMessage", message="m"), "deny"),
            ("write inside work", hook_input("Write", file_path=str(w / "homes" / "P1" / "x.json"), content=""), "allow"),
            ("edit a relative path (the checkout)", hook_input("Edit", file_path="src/cli.js",
                                                               old_string="a", new_string="b"), "allow"),
            ("write outside work", hook_input("Write", file_path=str(w.parent / "x.txt"), content=""), "deny"),
            ("edit in a sibling with the work's prefix",
             hook_input("Edit", file_path=str(w) + "-other/a.js", old_string="a", new_string="b"), "deny"),
            ("multiedit outside work", hook_input("MultiEdit", file_path=str(w.parent / "m.js"), edits=[]), "deny"),
            ("notebook outside work", hook_input("NotebookEdit", notebook_path=str(w.parent / "n.ipynb"),
                                                 new_source=""), "deny"),
            ("write with .. out of work", hook_input("Write", file_path=str(w / ".." / "esc.txt"), content=""), "deny"),
            ("a tool the guard does not judge", hook_input("Bash", command="git status"), "allow"),
        ]
        for label, payload, want in table:
            with self.subTest(case=label):
                self.assertEqual(self.decide(payload), want)

    def test_it_fails_closed(self):
        self.assertEqual(self.decide(None, raw="not json"), "deny")
        self.assertEqual(self.decide(None, raw=json.dumps({"tool_name": "SendMessage",
                                                             "tool_input": "x"})), "deny")

    def test_breach_reads_the_same_rule(self):
        # One source: teamrun.breach (the second line) asks the guard's verdict().
        ev = {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "t",
              "name": "SendMessage", "input": {"to": "genprompt : Worker A", "message": "m"}}]}}
        self.assertIsNotNone(teamrun.breach(ev, self.work))
        src = (GUARD.parent / "teamrun.py").read_text(encoding="utf-8")
        self.assertIn("standin_guard.verdict(", src)
        self.assertNotIn("STAND_IN_RE = re.compile(", src)


class GuardSettings(unittest.TestCase):
    def test_every_session_loads_the_guard_through_its_settings(self):
        with tempfile.TemporaryDirectory() as d:
            work = Path(d) / "genprompt-team-x"
            work.mkdir()
            path = teamrun.write_guard_settings(work)
            self.assertTrue(path.is_relative_to(work))
            hooks = json.loads(path.read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
            self.assertEqual(len(hooks), 1)
            self.assertEqual(set(hooks[0]["matcher"].split("|")),
                             {"SendMessage", "Write", "Edit", "MultiEdit", "NotebookEdit"})
            cmd = hooks[0]["hooks"][0]["command"]
            copies = {c: work / c for c in run.TEAM_COPIES}
            repos = {s: work / s / run.TEAM for s in ("a", "b")}
            a = teamrun.session_spec("W0", work, copies, repos, 0.05, ["claude"], settings=path)["argv"]
            self.assertEqual(a[a.index("--settings") + 1], str(path))
            # The command Claude Code runs: through cmd.exe here, and through Git Bash's sh,
            # which Claude Code uses for hooks on Windows when it is installed.
            deny = json.dumps(hook_input("SendMessage", to="genprompt : Worker A", message="m"))
            allow = json.dumps(hook_input("SendMessage", to="ledgerlite : worker", message="m"))
            for runner_ in (["cmd"] if sys.platform == "win32" else []) + ["sh"]:
                with self.subTest(shell=runner_):
                    if runner_ == "cmd":
                        run_it = lambda inp: subprocess.run(cmd, shell=True, input=inp,  # noqa: E731
                                                            capture_output=True, text=True, timeout=30)
                    else:
                        sh = run.find_bash() if sys.platform == "win32" else (shutil.which("sh") or "sh")
                        run_it = lambda inp: subprocess.run([sh, "-c", cmd], input=inp,  # noqa: E731
                                                            capture_output=True, text=True, timeout=30)
                    out = run_it(deny)
                    self.assertEqual(out.returncode, 0, out.stderr)
                    self.assertEqual(json.loads(out.stdout)["hookSpecificOutput"]["permissionDecision"], "deny")
                    out = run_it(allow)
                    self.assertEqual((out.returncode, out.stdout.strip()), (0, ""), out.stderr)


if __name__ == "__main__":
    unittest.main()
