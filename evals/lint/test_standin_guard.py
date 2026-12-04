"""realuse/standin_guard.py (B-6): the PreToolUse hook every teamrun session loads through its
sandbox --settings. It denies a SendMessage to a name outside the run and a file write outside
the run's work folder, before the call runs; teamrun.breach stays as the second line. Offline:
the hook script runs on fake PreToolUse JSON, as Claude Code feeds it on stdin.

    python -m unittest discover -s evals/lint
"""
from __future__ import annotations

import json
import os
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
            ("a tool the guard does not judge", hook_input("Bash", BYPASS, command="git status"), "allow"),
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


class ShellCase(GuardCase):
    """A <work> with a checkout file inside and a secret outside; cases run through the hook."""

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
            with self.subTest(case=label):
                self.assertEqual(self.decide(payload), want)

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


if __name__ == "__main__":
    unittest.main()
