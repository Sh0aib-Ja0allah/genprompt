"""tools/team.py: team state, roster and the owner's yes, the guard's snapshot (BU-03), and the
subcommands, tables and estimates built on them (BU-04). Every write goes to a temporary
GENPROMPT_HOME; every team, session and repo name here is made up."""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import FIXTURES, ROOT, run_tool  # noqa: E402

TEAM_PY = ROOT / "tools" / "team.py"
TF = FIXTURES / "team"
NONCE = "7f3c9a0e51b2"
CLOCK = "1796025600,+02:00"          # 2026-11-30T08:00:00Z, a made-up Monday morning
PE = "Orchard : Prompt Engineer"
WA, WB = "Orchard : Worker A", "Orchard : Worker B"
# BU-53 A4: init's refusal names the takeover that runs here (BU-47), not one "there".
TAKEOVER = "take it over here with handover --resume --pe-nonce <this session's nonce>, or stop it first"


def load_team(name: str = "team_under_test"):
    spec = importlib.util.spec_from_file_location(name, TEAM_PY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_IN_PROCESS: dict = {}


def rmtree(path: Path) -> None:
    """shutil.rmtree that also removes git's read-only object files on Windows."""
    def writable_then_retry(func, p, _exc):
        os.chmod(p, 0o700)
        func(p)
    shutil.rmtree(path, onerror=writable_then_retry)


def run_in_process(home: Path, *argv: str) -> tuple[int, str]:
    """team.py's main() in this process, returning what run_tool would (exit code, stdout then
    stderr) without starting Python per call (BU-30). team.py reads the home and the clock from
    the environment on every call, so nothing is cached between calls. The command line itself
    stays covered by the subprocess tests (the two writers, the init race, the import probe,
    UTF-8 stdout, message's stdout/stderr split, usage)."""
    team = _IN_PROCESS.get("team") or _IN_PROCESS.setdefault("team", load_team("team_in_process"))
    out, err = io.StringIO(), io.StringIO()
    with mock.patch.dict(os.environ, {"GENPROMPT_HOME": str(home)}), \
            contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        os.environ.pop("GENPROMPT_HOOKS", None)          # BU-42: a set switch would add a line
        try:
            code = team.main(list(argv))
        except SystemExit as exc:                      # what the process would exit with
            code = exc.code if isinstance(exc.code, int) else (0 if exc.code is None else 1)
        except Exception:                              # noqa: BLE001 - a crash is exit 1 + traceback
            traceback.print_exc()
            code = 1
    return code, out.getvalue() + err.getvalue()


class TeamCase(unittest.TestCase):
    """A temp home with one hook registration, and a made-up repo folder (not a git repo)."""
    repo_name = "shop api"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.home = self.tmp / "home"
        self.repo = self.tmp / "work" / self.repo_name
        self.repo.mkdir(parents=True)
        self.register(NONCE)
        self.clock = mock.patch.dict(os.environ, {"GENPROMPT_TEAM_CLOCK": CLOCK})
        self.clock.start()

    def tearDown(self):
        self.clock.stop()
        self._tmp.cleanup()

    def register(self, nonce: str, mode: str = "bypassPermissions", sid: str | None = None) -> Path:
        reg = json.loads((TF / "registry.json").read_text(encoding="utf-8"))
        reg.update(nonce=nonce, mode=mode, session_id=sid or f"sid-{nonce}")
        p = self.home / "teams" / "_registry" / f"{reg['session_id']}.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(reg), encoding="utf-8")
        return p

    def t(self, *args: str, team: str = "Orchard") -> tuple[int, str]:
        return run_in_process(self.home, args[0], "--team", team, "--repo", str(self.repo), *args[1:])

    def init(self, team: str = "Orchard", nonce: str = NONCE) -> tuple[int, str]:
        return self.t("init", "--pe-name", f"{team} : Prompt Engineer", "--pe-nonce", nonce, team=team)

    @property
    def folder(self) -> Path:
        return self.home / "teams" / "orchard@shop-api"

    def events(self) -> list[dict]:
        return [json.loads(ln) for ln in (self.folder / "events.jsonl").read_text(encoding="utf-8").splitlines()
                if ln.strip()]

    def guard(self) -> dict:
        return json.loads((self.folder / "guard.json").read_text(encoding="utf-8"))

    def roll_call(self) -> None:
        self.assertEqual(self.init()[0], 0)
        self.assertEqual(self.t("roster", "add", "--name", WA, "--ref", "a1b2c3", "--lane", "api/**")[0], 0)
        self.assertEqual(self.t("roster", "add", "--name", WB, "--ref", "d4e5f6", "--lane", "web/**")[0], 0)


class TeamInit(TeamCase):
    def test_init_links_an_existing_registration(self):
        code, out = self.init()
        self.assertEqual(code, 0, out)
        ev = self.events()
        self.assertEqual([e["ev"] for e in ev], ["init", "registration"])
        self.assertEqual([e["seq"] for e in ev], [1, 2])
        self.assertEqual(list(ev[0])[:6], ["v", "seq", "ts", "tz", "ev", "by"])
        self.assertEqual(ev[0]["ts"], "2026-11-30T08:00:00Z")
        self.assertEqual(ev[0]["tz"], "+02:00")
        self.assertEqual(ev[0]["pe_nonce"], NONCE)
        self.assertEqual(ev[1]["mode"], "bypassPermissions")
        self.assertIn("TEAM      Orchard on shop-api  ({home}/teams/orchard@shop-api)", out)
        self.assertEqual(self.guard()["pe_nonce"], NONCE)

    def test_init_refuses_an_unknown_nonce_and_writes_nothing(self):
        code, out = self.init(nonce="000000000000")
        self.assertEqual(code, 3, out)
        self.assertIn("no Prompt Engineer registration has this nonce", out)
        self.assertFalse(self.folder.exists())

    def test_init_refuses_a_second_pe_on_the_same_team_and_repo(self):
        self.assertEqual(self.init()[0], 0)
        self.register("aaaaaaaaaaaa")
        code, out = self.init(nonce="aaaaaaaaaaaa")
        self.assertIn("is led by another Prompt Engineer session", out)
        self.assertEqual(code, 3, out)
        self.assertIn(TAKEOVER, out)                                    # BU-53 A4
        self.assertEqual(len(self.events()), 2)

    def test_init_warns_when_mode_is_not_bypass(self):
        self.register(NONCE, mode="acceptEdits")
        code, out = self.init()
        self.assertEqual(code, 0, out)
        self.assertIn("WARN  mode   team mode is supported in bypass mode only (this session: acceptEdits)", out)

    def test_slug_and_key_folder_name(self):
        team = load_team()
        self.assertEqual(team.slugify("Orchard Team_2"), "orchard-team-2")
        self.assertEqual(team.slugify("  --Big  Repo!! "), "big-repo")
        self.assertRegex(team.slugify("チーム"), r"^team-[0-9a-f]{8}$")
        self.assertNotEqual(team.slugify("チーム"), team.slugify("ほか"))
        self.assertEqual(team.repo_key("D:/work/Shop_API app"), "shop-api-app")
        self.assertEqual(team.team_dir(Path("/h"), "Orchard", "/srv/repos/shop api").name, "orchard@shop-api")

    def test_team_folder_can_never_be_named_like_the_registry(self):
        team = load_team()
        for name in ("_registry", "pe", "registry"):
            d = team.team_dir(Path("/h"), name, "/srv/x")
            self.assertIn("@", d.name)
            self.assertNotEqual(d, team.registry_dir(Path("/h")))
        self.assertFalse(team.slugify("_registry").startswith("_"))


class TeamRoster(TeamCase):
    def test_roll_call_then_yes_confirms_at_the_seen_ref(self):
        self.roll_call()
        self.assertEqual({r["name"]: r["state"] for r in self.guard()["roster"]}, {WA: "proposed", WB: "proposed"})
        code, out = self.t("roster", "yes", "--names", f"{WA},{WB}", "--words", "go")
        self.assertEqual(code, 0, out)
        g = self.guard()
        self.assertEqual({(r["name"], r["ref"], r["state"]) for r in g["roster"]},
                         {(WA, "a1b2c3", "confirmed"), (WB, "d4e5f6", "confirmed")})
        self.assertEqual(g["yes_until"], "2026-11-30T16:00:00Z")      # ruling 1: 8 h idle
        yes = [e for e in self.events() if e["ev"] == "yes"][0]
        self.assertEqual((yes["by"], yes["words"]), ("owner", "go"))
        self.assertEqual(yes["names"], [f"{WA} [a1b2c3]", f"{WB} [d4e5f6]"])

    def test_new_ref_moves_confirmed_to_confirm_again(self):
        self.roll_call()
        self.t("roster", "yes", "--names", WB, "--words", "go")
        code, out = self.t("roster", "seen", "--name", WB, "--ref", "0c9b8a")
        self.assertEqual(code, 0, out)
        self.assertIn(f"ROSTER    {WB}: confirmed [d4e5f6] -> confirm_again [0c9b8a]", out)
        self.assertIn("needs the owner's yes again", out)
        entry = {r["name"]: r for r in self.guard()["roster"]}[WB]
        self.assertEqual((entry["ref"], entry["state"]), ("0c9b8a", "confirm_again"))
        ca = [e for e in self.events() if e["ev"] == "confirm_again"][0]
        self.assertEqual((ca["old_ref"], ca["new_ref"], ca["seen"]), ("d4e5f6", "0c9b8a", "listing"))

    def test_a_stated_model_is_kept_apart_from_the_sheets(self):
        # 1.6.0 PE-E2: a report's model must not overwrite the team sheet's, or no mismatch shows.
        self.assertEqual(self.init()[0], 0)
        self.t("roster", "add", "--name", WA, "--ref", "a1b2c3", "--model", "Opus 5.5")
        code, out = self.t("roster", "seen", "--name", WA, "--ref", "a1b2c3", "--model", "haiku", "--seen", "report")
        self.assertEqual(code, 0, out)
        team = load_team("team_models")
        r = team.fold(team.read_events(self.folder)[0])["roster"][WA]
        self.assertEqual((r.get("model"), r.get("model_stated")), ("Opus 5.5", "haiku"))

    def test_a_model_on_the_owners_hold_list_holds_the_session(self):
        code, out = self.t("init", "--pe-name", PE, "--pe-nonce", NONCE, "--hold-model", "Fable,haiku")
        self.assertEqual(code, 0, out)
        self.t("roster", "add", "--name", WB, "--ref", "d4e5f6", "--model", "Opus 5.5")
        self.t("roster", "yes", "--names", WB, "--words", "go")
        code, out = self.t("roster", "seen", "--name", WB, "--ref", "d4e5f6", "--model", "Claude Haiku 5.5")
        self.assertEqual(code, 0, out)
        wb = next(r for r in self.guard()["roster"] if r["name"] == WB)
        self.assertEqual(wb["state"], "held")                       # the guard sends only to confirmed
        code, out = self.t("status")
        self.assertIn(f"| {WB} | held: model Claude Haiku 5.5 on the hold list |", out)
        self.t("roster", "yes", "--names", WB, "--words", "keep it")
        self.assertEqual(next(r for r in self.guard()["roster"] if r["name"] == WB)["state"], "confirmed")

    def test_confirm_again_needs_the_owners_words(self):
        self.roll_call()
        self.t("roster", "yes", "--names", WB, "--words", "go")
        self.t("roster", "seen", "--name", WB, "--ref", "0c9b8a")
        code, out = self.t("roster", "yes", "--names", WB)
        self.assertEqual(code, 2, out)
        self.assertEqual({r["name"]: r["state"] for r in self.guard()["roster"]}[WB], "confirm_again")
        code, out = self.t("roster", "yes", "--names", WB, "--words", "yes, the new B")
        self.assertEqual(code, 0, out)
        entry = {r["name"]: r for r in self.guard()["roster"]}[WB]
        self.assertEqual((entry["ref"], entry["state"]), ("0c9b8a", "confirmed"))

    def test_unreachable_then_seen_with_same_ref_is_confirmed_again_without_a_yes(self):
        self.roll_call()
        self.t("roster", "yes", "--names", WA, "--words", "go")
        code, out = self.t("roster", "unreachable", "--name", WA, "--how", "not-listed")
        self.assertEqual(code, 0, out)
        self.assertEqual({r["name"]: r["state"] for r in self.guard()["roster"]}[WA], "unreachable")
        yes_count = len([e for e in self.events() if e["ev"] == "yes"])
        code, out = self.t("roster", "seen", "--name", WA, "--ref", "a1b2c3")
        self.assertEqual(code, 0, out)
        self.assertEqual({r["name"]: r["state"] for r in self.guard()["roster"]}[WA], "confirmed")
        self.assertEqual(len([e for e in self.events() if e["ev"] == "yes"]), yes_count)

    def test_every_transition_rewrites_guard_json_atomically(self):
        self.roll_call()
        seqs = []
        for args in (("roster", "yes", "--names", WA, "--words", "go"),
                     ("roster", "seen", "--name", WA, "--ref", "eeeeee"),
                     ("roster", "remove", "--name", WB)):
            self.assertEqual(self.t(*args)[0], 0)
            g = self.guard()
            seqs.append(g["seq"])
            self.assertEqual(list(g), ["v", "team", "slug", "key", "repo_path", "pe_name", "pe_nonce",
                                       "stopped", "yes_until", "last_event", "seq", "roster"])
        self.assertEqual(seqs, sorted(seqs))
        self.assertEqual(seqs[-1], self.events()[-1]["seq"])
        self.assertEqual(list(self.folder.glob("*.tmp")), [])
        self.assertFalse((self.folder / "events.lock").exists())


class TeamGuardContract(TeamCase):
    def test_guard_json_schema(self):
        # The fixture Worker A's hook tests load must stay what team.py writes, key for key.
        fixture = json.loads((TF / "guard.json").read_text(encoding="utf-8"))
        self.roll_call()
        self.t("roster", "yes", "--names", WA, "--words", "go")
        self.t("roster", "seen", "--name", WB, "--ref", "0c9b8a")
        g = self.guard()
        self.assertEqual(list(g), list(fixture))
        for k in fixture:
            self.assertIs(type(g[k]) if g[k] is not None else str, type(fixture[k]), k)
        self.assertEqual([list(r) for r in g["roster"]], [list(r) for r in fixture["roster"]])
        self.assertEqual(g["repo_path"], self.repo.as_posix())

    def test_carrier_function_is_importable_by_path(self):
        # The guard imports carrier() by path; importing must read, write and print nothing.
        probe = ("import importlib.util, sys\n"
                 "spec = importlib.util.spec_from_file_location('t', sys.argv[1])\n"
                 "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\n"
                 "sys.stderr.write(m.carrier('2026-11-30-slice-login-rate-limit.md', 'shop-api', "
                 "'D:/work/shop api', 'Orchard : Prompt Engineer'))\n")
        home = self.tmp / "untouched-home"
        env = dict(os.environ, GENPROMPT_HOME=str(home), PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
        proc = subprocess.run([sys.executable, "-c", probe, str(TEAM_PY)], env=env, capture_output=True,
                              encoding="utf-8", check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout, "")
        self.assertFalse(home.exists())
        self.assertEqual(proc.stderr,
                         "genprompt prompt 2026-11-30-slice-login-rate-limit.md for shop-api (paste-equivalent)\n"
                         "First run `git rev-parse --show-toplevel`. If it is not D:/work/shop api (same "
                         "directory; slash style and drive-letter case aside), reply \"wrong session\" to the "
                         "sender and read no further.\n"
                         "When done, send your report with SendMessage to \"Orchard : Prompt Engineer\".\n")


WRITER = """
import importlib.util, io, contextlib, sys, time
spec = importlib.util.spec_from_file_location("team_writer", sys.argv[1])
team = importlib.util.module_from_spec(spec); spec.loader.exec_module(team)
real = team.read_events
def slow(*a, **k):                     # a slow disk: widens the read-to-write window (BU-26 S-3)
    out = real(*a, **k)
    time.sleep(0.02)
    return out
team.read_events = slow
bad = 0
for i in range(int(sys.argv[3])):
    with contextlib.redirect_stdout(io.StringIO()):
        bad += team.main(["roster", "add", "--team", "Orchard", "--repo", sys.argv[2],
                          "--name", f"Orchard : W{sys.argv[4]}{i}", "--ref", "abcdef"]) != 0
sys.exit(1 if bad else 0)
"""


class TeamLock(TeamCase):
    def test_two_writers_lose_no_event(self):
        # The same read-then-append gap archive.py had (tools/archive.py:315 read, :539 write).
        self.assertEqual(self.init()[0], 0)
        n = 60
        env = dict(os.environ, GENPROMPT_HOME=str(self.home), PYTHONDONTWRITEBYTECODE="1")
        procs = [subprocess.Popen([sys.executable, "-c", WRITER, str(TEAM_PY), str(self.repo), str(n), tag],
                                  env=env) for tag in ("x", "y")]
        self.assertEqual([p.wait(timeout=300) for p in procs], [0, 0])
        ev = self.events()
        self.assertEqual([e["seq"] for e in ev], list(range(1, 2 * n + 3)))
        self.assertEqual(len([e for e in ev if e["ev"] == "roster"]), 2 * n)
        self.assertEqual(self.guard()["seq"], 2 * n + 2)

    def test_lock_busy_exits_4_and_writes_nothing(self):
        self.assertEqual(self.init()[0], 0)
        (self.folder / "events.lock").write_text("4242 1.0\n", encoding="ascii")      # a live holder
        with mock.patch.dict(os.environ, {"GENPROMPT_TEAM_LOCK_WAIT": "0.3"}):
            code, out = self.t("roster", "add", "--name", WA, "--ref", "a1b2c3")
        self.assertEqual(code, 4, out)
        self.assertIn("BUSY", out)
        self.assertEqual(len(self.events()), 2)
        self.assertEqual((self.folder / "events.lock").read_text(encoding="ascii"), "4242 1.0\n")

    def test_stale_lock_older_than_60s_is_broken_with_a_warning(self):
        self.assertEqual(self.init()[0], 0)
        lock = self.folder / "events.lock"
        lock.write_text("99999 0\n", encoding="ascii")
        old = time.time() - 300
        os.utime(lock, (old, old))
        code, out = self.t("roster", "add", "--name", WA, "--ref", "a1b2c3")
        self.assertEqual(code, 0, out)
        self.assertIn("broke a stale lock", out)
        self.assertEqual(len(self.events()), 3)

    def test_permission_error_on_create_counts_as_busy(self):
        self.assertEqual(self.init()[0], 0)
        team = load_team("team_perm")
        doc = team.doctor()
        real_open, calls = os.open, []

        def flaky(path, flags, *a):
            if str(path).endswith("events.lock"):
                calls.append(path)
                if len(calls) <= 3:
                    raise PermissionError(13, "lock being deleted")
            return real_open(path, flags, *a)

        with mock.patch.dict(os.environ, {"GENPROMPT_HOME": str(self.home)}), \
                mock.patch.object(doc.os, "open", flaky), mock.patch.object(team, "say", lambda *_: None):
            code = team.main(["roster", "add", "--team", "Orchard", "--repo", str(self.repo),
                              "--name", WA, "--ref", "a1b2c3"])
        self.assertEqual(code, 0)
        self.assertEqual(len(calls), 4)
        self.assertEqual(len(self.events()), 3)

    def test_guard_json_reader_retries_on_permission_error(self):
        team = load_team("team_reader")
        path = self.tmp / "guard.json"
        path.write_text(json.dumps({"v": 1}), encoding="utf-8")
        real, calls = Path.read_text, []

        def flaky(self_path, *a, **k):
            calls.append(1)
            if len(calls) <= 2:
                raise PermissionError(13, "being replaced")
            return real(self_path, *a, **k)

        with mock.patch.object(Path, "read_text", flaky):
            self.assertEqual(team.read_guard(path, wait=30), {"v": 1})
        self.assertEqual(len(calls), 3)
        with mock.patch.object(Path, "read_text", side_effect=PermissionError(13, "held")):
            self.assertIsNone(team.read_guard(path, wait=0.05))


class TeamCorrupt(TeamCase):
    def test_torn_last_line_is_skipped_and_reported(self):
        self.roll_call()
        with (self.folder / "events.jsonl").open("a", encoding="utf-8") as h:
            h.write('{"v":1,"seq":5,"ts":"2026-11-30T08:0')
        code, out = self.t("roster", "show")
        self.assertEqual(code, 1, out)
        self.assertRegex(out, r"WARN  state  line 5 unreadable, skipped")
        self.assertIn(f"ROSTER    {WA} [a1b2c3] proposed", out)

    def test_bad_line_in_the_middle_shows_the_seq_gap(self):
        self.roll_call()
        lines = (self.folder / "events.jsonl").read_text(encoding="utf-8").splitlines()
        lines[2] = "not json at all"
        (self.folder / "events.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
        code, out = self.t("roster", "show")
        self.assertEqual(code, 1, out)
        self.assertIn("WARN  state  line 3 unreadable, skipped", out)
        self.assertIn("WARN  state  seq gap: 3 missing", out)

    def test_a_write_after_a_torn_line_starts_a_fresh_line(self):
        self.roll_call()
        with (self.folder / "events.jsonl").open("a", encoding="utf-8") as h:
            h.write('{"v":1,"se')
        self.assertEqual(self.t("roster", "yes", "--names", WA, "--words", "go")[0], 0)
        raw = (self.folder / "events.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(raw[-2], '{"v":1,"se')
        last = json.loads(raw[-1])
        self.assertEqual((last["ev"], last["seq"]), ("yes", 5))

    def test_missing_guard_json_is_rebuilt_by_the_next_locked_call(self):
        self.roll_call()
        (self.folder / "guard.json").unlink()
        self.assertEqual(self.t("roster", "seen", "--name", WA, "--ref", "bbbbbb")[0], 0)
        g = self.guard()
        self.assertEqual(g["seq"], 5)
        self.assertEqual(len(g["roster"]), 2)

    def test_unreadable_registry_file(self):
        reg = self.home / "teams" / "_registry"
        for p in reg.glob("*.json"):
            p.unlink()
        (reg / "broken.json").write_text("{", encoding="utf-8")
        code, out = self.init()
        self.assertEqual(code, 2, out)
        self.assertIn("unreadable", out)
        self.assertFalse(self.folder.exists())


class TeamUnicode(TeamCase):
    def test_non_ascii_session_and_team_names_round_trip(self):
        code, out = self.init(team="Équipe")
        self.assertEqual(code, 0, out)
        name = "Équipe : Worker Ä"
        self.assertEqual(self.t("roster", "add", "--name", name, "--ref", "a1b2c3", team="Équipe")[0], 0)
        folder = self.home / "teams" / "equipe@shop-api"
        g = json.loads((folder / "guard.json").read_text(encoding="utf-8"))
        self.assertEqual((g["team"], g["roster"][0]["name"]), ("Équipe", name))
        self.assertIn(name, (folder / "events.jsonl").read_text(encoding="utf-8"))     # literal UTF-8

    def test_utf8_stdout_on_windows(self):
        self.init(team="Équipe")
        env = {k: v for k, v in os.environ.items() if k != "PYTHONIOENCODING"}
        env.update(GENPROMPT_HOME=str(self.home), PYTHONDONTWRITEBYTECODE="1")
        proc = subprocess.run([sys.executable, str(TEAM_PY), "roster", "add", "--team", "Équipe", "--repo",
                               str(self.repo), "--name", "Équipe : Worker Ä", "--ref", "a1b2c3"],
                              env=env, capture_output=True, check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("Équipe : Worker Ä", proc.stdout.decode("utf-8"))


class TeamPaths(TeamCase):
    def test_home_with_spaces(self):
        self.home = self.tmp / "a home" / "with spaces"
        self.register(NONCE)
        code, out = self.init()
        self.assertEqual(code, 0, out)
        self.assertTrue((self.home / "teams" / "orchard@shop-api" / "events.jsonl").is_file())
        self.assertIn("{home}/teams/orchard@shop-api", out)

    def test_paths_printed_posix_style(self):
        code, out = self.init()
        self.assertEqual(code, 0, out)
        self.assertNotIn("\\", out)
        self.assertNotIn(str(self.home), out)
        self.assertNotIn(self.home.as_posix(), out)
        code, out = self.t("status", "--where")
        self.assertIn(f"folder {self.folder.as_posix()}", out)      # the one place the home prints


# --- BU-04 ---------------------------------------------------------------------------------------

LINT_PASS = FIXTURES / "lint" / "2026-10-07-slice-s02-lint-pass.md"
BODY = LINT_PASS.read_text(encoding="utf-8").split("\n", 1)[1]
T0 = 1796025600                       # 2026-11-30T08:00:00Z (10:00 at +02:00)


def git(repo: Path, *args: str) -> str:
    env = dict(os.environ, GIT_AUTHOR_NAME="Fixture", GIT_AUTHOR_EMAIL="fixture@example.invalid",
               GIT_COMMITTER_NAME="Fixture", GIT_COMMITTER_EMAIL="fixture@example.invalid")
    return subprocess.run(["git", "-c", "core.autocrlf=false", "-c", "init.defaultBranch=main", "-C", str(repo),
                           *args], capture_output=True, encoding="utf-8", check=True, env=env).stdout.strip()


class Scenario(TeamCase):
    """A team with two confirmed workers, three queued units and a clean archive file, in a git repo."""

    def at(self, minutes: float) -> None:
        os.environ["GENPROMPT_TEAM_CLOCK"] = f"{T0 + int(minutes * 60)},+02:00"

    def commit(self, path: str, msg: str) -> str:
        f = self.repo / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(msg + "\n", encoding="utf-8")
        git(self.repo, "add", path)
        git(self.repo, "commit", "-q", "-m", msg)
        return git(self.repo, "rev-parse", "--short", "HEAD")

    def archive(self, slug: str, body: str = BODY) -> tuple[int, str]:
        parts = {"key": "shop-api", "repo": "shop api", "path": self.repo.as_posix(), "date": "2026-11-30",
                 "archetype": "D", "follows": "-", "slug": slug, "task": f"Slice {slug}", "flags": "-",
                 "via": "cwd", "lock": "accepted", "body": body}
        src = self.tmp / f"{slug}.json"
        src.write_text(json.dumps(parts), encoding="utf-8")
        code, out = run_tool(ROOT / "tools" / "archive.py", str(src), home=self.home)
        return code, f"2026-11-30-slice-{slug}.md"

    def build(self) -> None:
        git(self.repo, "init", "-q", "--template=")         # no sample hooks: fewer files to copy
        self.base = self.commit("README.md", "base")
        self.at(0)
        self.roll_call()
        self.assertEqual(self.t("roster", "yes", "--names", f"{WA},{WB}", "--words", "go")[0], 0)
        for unit, worker, size, dep, ms in (("OR-03", WA, "Slice", "", "M1"), ("OR-04", WA, "Focused", "", "M1"),
                                            ("OR-05", WB, "Slice", "OR-03", "M2")):
            code, out = self.t("queue", "add", "--unit", unit, "--worker", worker, "--size", size, "--title",
                               f"Unit {unit}", "--depends", dep, "--milestone", ms)
            self.assertEqual(code, 0, out)
        code, self.file = self.archive("login-rate-limit")
        self.assertEqual(code, 0)

    # BU-30: the scenario is built once per run, at one fixed path, and kept as a template; every
    # test starts from a fresh copy put back at that same path. The archive, the shard, events.jsonl
    # and guard.json store the repo's absolute path, so a copy anywhere else would point at the
    # template; at the same path nothing a test reads or writes is shared with another test.
    @staticmethod
    def _template() -> dict:
        if "scenario" not in _IN_PROCESS:
            base = Path(tempfile.mkdtemp(prefix="team-scenario-"))
            unittest.addModuleCleanup(rmtree, base)
            b = Scenario()
            b.tmp = base / "work-copy"
            b.home, b.repo = b.tmp / "home", b.tmp / "work" / Scenario.repo_name
            b.repo.mkdir(parents=True)
            b.register(NONCE)
            with mock.patch.dict(os.environ, {"GENPROMPT_TEAM_CLOCK": CLOCK}):
                b.build()
            shutil.copytree(b.tmp, base / "template")
            for f in (base / "template").rglob("*"):         # nothing may point at the template
                if f.is_file() and ".git" not in f.parts:
                    text = f.read_text(encoding="utf-8", errors="replace")
                    assert str(base / "template") not in text and (base / "template").as_posix() not in text, f
            _IN_PROCESS["scenario"] = {"work": b.tmp, "template": base / "template", "base": b.base,
                                       "file": b.file}
        return _IN_PROCESS["scenario"]

    def setUp(self):
        s = self._template()
        self.tmp = s["work"]
        if self.tmp.exists():
            rmtree(self.tmp)
        shutil.copytree(s["template"], self.tmp)
        self.home, self.repo = self.tmp / "home", self.tmp / "work" / self.repo_name
        self.base, self.file = s["base"], s["file"]
        self.clock = mock.patch.dict(os.environ, {"GENPROMPT_TEAM_CLOCK": CLOCK})
        self.clock.start()
        self.at(0)

    def tearDown(self):
        self.clock.stop()

    def send(self, unit: str = "OR-03", to: str = WA, ref: str = "a1b2c3", result: str = "delivered") -> None:
        code, out = self.t("sent", "--unit", unit, "--to", f"{to} [{ref}]", "--file", self.file, "--result", result)
        self.assertEqual(code, 0, out)

    def report(self, unit: str = "OR-03", sender: str = WA, status: str = "done", commits: str = "") -> tuple[int, str]:
        head = git(self.repo, "rev-parse", "--short", "HEAD")
        return self.t("report", "--unit", unit, "--from", sender, "--status", status, "--head", head,
                      "--commits", commits, "--header", "GENPROMPT-REPORT · Repo: shop api · Status: " + status)


class TeamQueue(Scenario):
    def test_next_follows_own_queue_then_longest_other_then_audit(self):
        code, out = self.t("queue", "next", "--worker", WA)
        self.assertIn("NEXT      OR-03  Unit OR-03  (Slice, own queue)", out)
        code, out = self.t("queue", "next", "--worker", WB)
        self.assertIn("SKIPPED   OR-05  blocked by OR-03", out)
        self.assertIn("from Orchard : Worker A's queue", out)          # nothing of its own to start

    def test_unit_with_unverified_dependency_is_skipped_with_its_blocker(self):
        self.send()
        code, out = self.t("queue", "next", "--worker", WB)
        self.assertIn("SKIPPED   OR-05  blocked by OR-03", out)
        code, out = self.t("status")
        self.assertIn(f"| {WB} | idle: blocked by OR-03 |", out)

    def test_lane_overlap_with_another_active_team_on_the_key_warns(self):
        self.register("bbbbbbbbbbbb")
        self.t("init", "--pe-name", "Pear : Prompt Engineer", "--pe-nonce", "bbbbbbbbbbbb", "--other-team-ok",
               "yes, a second team", team="Pear")
        self.t("roster", "add", "--name", "Pear : Worker A", "--ref", "ffffff", "--lane", "api/v2/**", team="Pear")
        code, out = self.t("queue", "add", "--unit", "OR-09", "--worker", WA, "--size", "Delta", "--title", "x")
        self.assertEqual(code, 0, out)
        self.assertIn("WARN  lanes  api/** is also owned by team pear (active)", out)

    def test_duplicate_unit_id(self):
        code, out = self.t("queue", "add", "--unit", "OR-03", "--worker", WA, "--size", "Slice", "--title", "again")
        self.assertEqual(code, 2, out)
        self.assertIn("already queued", out)

    def test_an_unknown_dependency_is_refused(self):
        # 1.6.0 PE-E9: a typo'd dependency would block its unit forever.
        code, out = self.t("queue", "add", "--unit", "OR-09", "--worker", WB, "--size", "Delta", "--title", "x",
                           "--depends", "OR-03,OR-99")
        self.assertEqual(code, 2, out)
        self.assertIn("FAIL  input  OR-09 depends on OR-99, which is not queued", out)
        self.assertNotIn("OR-09", [e.get("unit") for e in self.events()])

    def test_a_dependency_cycle_is_refused(self):
        # A unit may not wait on itself; and a log written before this check (here OR-20 queued on a
        # then-unknown OR-21) must not let OR-21 close the loop.
        code, out = self.t("queue", "add", "--unit", "OR-19", "--worker", WB, "--size", "Delta", "--title", "x",
                           "--depends", "OR-19")
        self.assertEqual(code, 2, out)
        self.assertIn("FAIL  input  OR-19 would close a cycle: OR-19 -> OR-19", out)
        seq = self.events()[-1]["seq"] + 1
        line = {"v": 1, "seq": seq, "ts": "2026-11-30T08:00:00Z", "tz": "+02:00", "ev": "queued", "by": "pe",
                "unit": "OR-20", "title": "old", "worker": WB, "size": "Delta", "depends": ["OR-21"], "milestone": "-"}
        with (self.folder / "events.jsonl").open("a", encoding="utf-8", newline="\n") as h:
            h.write(json.dumps(line) + "\n")
        code, out = self.t("queue", "add", "--unit", "OR-21", "--worker", WB, "--size", "Delta", "--title", "y",
                           "--depends", "OR-20")
        self.assertEqual(code, 2, out)
        self.assertIn("FAIL  input  OR-21 would close a cycle: OR-21 -> OR-20 -> OR-21", out)

    def test_the_next_column_shows_what_a_unit_waits_for(self):
        self.send()
        code, out = self.t("status")
        self.assertIn(f"| {WB} | idle: blocked by OR-03 | - | 10:00 | OR-05 (after OR-03) |", out)


class TeamMessage(Scenario):
    def msg(self, *extra: str, to: str = WA) -> subprocess.CompletedProcess:
        env = dict(os.environ, GENPROMPT_HOME=str(self.home), PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
        return subprocess.run([sys.executable, str(TEAM_PY), "message", "--team", "Orchard", "--repo", str(self.repo),
                               "--unit", "OR-03", "--to", to, "--file", self.file, *extra],
                              env=env, capture_output=True, encoding="utf-8", check=False)

    def test_carrier_is_exactly_three_lines_then_the_archived_block(self):
        proc = self.msg()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        team = load_team("team_carrier")
        archived = (self.home / "generated-prompts" / "shop-api" / self.file).read_text(encoding="utf-8")
        lines = archived.splitlines()
        start = next(i for i, ln in enumerate(lines) if ln.startswith("````text"))
        end = next(i for i in range(start + 1, len(lines)) if lines[i] == "````")
        block = "\n".join(lines[start:end + 1])
        self.assertEqual(proc.stdout, team.carrier(self.file, "shop-api", self.repo.as_posix(), PE) + block + "\n")
        self.assertEqual(proc.stdout.splitlines()[3], "````text")

    def test_refuses_a_file_archive_py_left_with_errors(self):
        # archive.py refuses such a prompt since 1.6.0 (IMP-02, exit 4), but an archive.py before it
        # wrote first: rebuild that file by hand from a clean archive, minus its self-check table
        code, bad = self.archive("no-self-check")
        self.assertEqual(code, 0)
        path = self.home / "generated-prompts" / "shop-api" / bad
        path.write_text(path.read_text(encoding="utf-8").split("| # | Item |")[0], encoding="utf-8")
        self.file = bad
        proc = self.msg()
        self.assertEqual(proc.returncode, 3)
        self.assertIn("did not archive clean", proc.stdout)
        self.assertNotIn("genprompt prompt", proc.stdout)

    def test_refuses_a_file_with_no_shard_row(self):
        shard = self.home / "generated-prompts" / "by-repo" / "shop-api.tsv"
        shard.write_text("\n".join(ln for ln in shard.read_text(encoding="utf-8").splitlines()
                                   if self.file not in ln) + "\n", encoding="utf-8")
        proc = self.msg()
        self.assertEqual(proc.returncode, 3)
        self.assertIn("has no shard row", proc.stdout)

    def test_refuses_a_recipient_not_confirmed(self):
        self.t("roster", "seen", "--name", WA, "--ref", "999999")
        proc = self.msg()
        self.assertEqual(proc.returncode, 3)
        self.assertIn("is confirm_again, not confirmed", proc.stdout)

    def test_refuses_when_the_yes_has_expired(self):
        self.at(9 * 60)                                          # 9 h after the last event
        proc = self.msg()
        self.assertEqual(proc.returncode, 3)
        self.assertIn("the owner's yes has expired", proc.stdout)

    def test_refuses_when_a_stop_file_exists(self):
        for stop in (self.folder / "STOP", self.home / "teams" / "STOP"):
            stop.write_text("", encoding="utf-8")
            proc = self.msg()
            self.assertEqual(proc.returncode, 3, stop)
            self.assertIn("REFUSED stop file present", proc.stdout)
            stop.unlink()

    def test_address_goes_to_stderr_with_the_ref(self):
        proc = self.msg()
        self.assertEqual(proc.stderr, f"TO  {WA} [a1b2c3]\n")
        self.assertNotIn("TO  ", proc.stdout)

    def test_refuses_a_second_send_of_a_delivered_unit_without_again(self):
        self.send()
        proc = self.msg()
        self.assertEqual(proc.returncode, 3)
        self.assertIn("has no report: add --again", proc.stdout)
        self.assertEqual(self.msg("--again").returncode, 0)


class TeamSent(Scenario):
    def test_refused_send_writes_unreachable(self):
        code, out = self.t("sent", "--unit", "OR-03", "--to", f"{WA} [a1b2c3]", "--file", self.file,
                           "--result", "refused", "--error", f"No agent named '{WA} [a1b2c3]' is reachable.")
        self.assertEqual(code, 0, out)
        self.assertEqual({r["name"]: r["state"] for r in self.guard()["roster"]}[WA], "unreachable")

    def test_did_you_mean_part_of_the_error_is_not_stored(self):
        self.t("sent", "--unit", "OR-03", "--to", f"{WA} [a1b2c3]", "--file", self.file, "--result", "refused",
               "--error", f"No agent named '{WA} [a1b2c3]' is reachable. Did you mean: Other : Worker Q?")
        ev = [e for e in self.events() if e["ev"] == "unreachable"][-1]
        self.assertEqual(ev["error"], f"No agent named '{WA} [a1b2c3]' is reachable.")
        self.assertNotIn("Other : Worker Q", (self.folder / "events.jsonl").read_text(encoding="utf-8"))

    def test_copy_result_in_fallback(self):
        self.send(result="copy")
        sent = [e for e in self.events() if e["ev"] == "sent"][-1]
        self.assertEqual(sent["result"], "copy")
        self.assertRegex(sent["carrier_sha256"], r"^[0-9a-f]{64}$")
        code, out = self.t("status")
        self.assertIn(f"| {WA} | working | OR-03 Unit OR-03 (Slice) |", out)


class TeamReport(Scenario):
    def test_report_from_a_name_not_confirmed_is_refused(self):
        self.send()
        self.t("roster", "unreachable", "--name", WA)
        code, out = self.report()
        self.assertEqual(code, 3, out)
        self.assertFalse([e for e in self.events() if e["ev"] == "report"])

    def test_report_without_a_sent_for_the_unit_is_refused(self):
        code, out = self.report()
        self.assertEqual(code, 3, out)
        self.assertIn("no send of OR-03 is recorded", out)


class TeamVerify(Scenario):
    def test_reported_commits_inside_the_lane_pass(self):
        self.send()
        a = self.commit("api/login.py", "rate limit")
        self.report(commits=a)
        code, out = self.t("verify", "--unit", "OR-03")
        self.assertEqual(code, 0, out)
        self.assertIn("VERIFIED  ok", out)

    def test_file_outside_the_lane_is_flagged(self):
        self.send()
        a = self.commit("web/login.html", "touches web")
        self.report(commits=a)
        code, out = self.t("verify", "--unit", "OR-03")
        self.assertEqual(code, 1, out)
        self.assertIn("FLAGGED   web/login.html  (outside Orchard : Worker A's lane: api/**)", out)

    def test_other_workers_commit_in_range_is_unattributed_not_flagged(self):
        self.send()
        other = self.commit("web/page.html", "worker B, same folder")
        mine = self.commit("api/x.py", "worker A")
        self.report(commits=mine)
        code, out = self.t("verify", "--unit", "OR-03")
        self.assertEqual(code, 0, out)
        self.assertIn(f"WARN      unattributed: {other[:7]}", out)
        self.assertNotIn("FLAGGED", out)

    def test_reported_sha_outside_the_range_fails(self):
        self.send()
        mine = self.commit("api/x.py", "worker A")
        self.report(commits=f"{mine},{self.base}")
        code, out = self.t("verify", "--unit", "OR-03")
        self.assertEqual(code, 1, out)
        self.assertIn(f"FAIL  commit {self.base} is not between base and head", out)

    def test_repo_path_with_spaces(self):
        self.assertIn(" ", str(self.repo))
        self.send()
        self.report(commits=self.commit("api/y.py", "spaces"))
        self.assertEqual(self.t("verify", "--unit", "OR-03")[0], 0)

    def test_h1_a_rev_git_reads_as_an_option_is_refused_and_writes_nothing(self):
        # H-1 (1.7.0): `--base=--output=<file>` made verify's rev-list write <file>, outside the repo
        self.send()
        self.report(commits=self.commit("api/login.py", "rate limit"))
        target = self.tmp / "escaped"
        n = len(self.events())
        code, out = self.t("verify", "--unit", "OR-03", f"--base=--output={target.as_posix()}")
        self.assertEqual(code, 2, out)
        self.assertIn("is not a commit: a rev never starts with '-'", out)
        self.assertEqual(sorted(p.name for p in self.tmp.glob("escaped*")), [])
        self.assertEqual(len(self.events()), n, "nothing recorded")
        # a report or a draft never stores such a rev either
        code, out = self.t("report", "--unit", "OR-03", "--from", WA, "--status", "done",
                           f"--head=--output={target.as_posix()}")
        self.assertEqual(code, 2, out)
        code, out = self.t("report", "--unit", "OR-03", "--from", WA, "--status", "done",
                           "--head", self.base, "--commits", f"{self.base},--output=x")
        self.assertEqual(code, 2, out)
        code, out = self.t("queue", "draft", "--unit", "OR-04", "--base=--output=x", "--file", "tmp/d.json")
        self.assertEqual(code, 2, out)
        self.assertIn("is not a commit", out)
        self.assertEqual(len(self.events()), n, "nothing recorded")
        # a real base still verifies
        code, out = self.t("verify", "--unit", "OR-03", f"--base={self.base}")
        self.assertEqual(code, 0, out)
        self.assertIn("VERIFIED  ok", out)

    def test_no_git_on_path_is_a_clean_error(self):
        self.send()
        self.report(commits=self.commit("api/z.py", "z"))
        with mock.patch.dict(os.environ, {"PATH": str(self.tmp / "empty-bin")}):
            code, out = self.t("verify", "--unit", "OR-03")
        self.assertEqual(code, 2, out)
        self.assertIn("not a git work tree, or git is not available", out)


class TeamDecide(Scenario):
    def ask(self, qid: str, source: str = "plan", cls: str = "none", timer: str = "") -> tuple[int, str]:
        args = ["decide", "ask", "--qid", qid, "--question", "Redis or memory?", "--options",
                "Redis (Recommended)|In memory", "--recommended", "0", "--source", source, "--class", cls]
        if timer:
            args += ["--timer", timer, "--due", "2026-11-30T08:31:00Z"]
        return self.t(*args)

    def test_plan_question_is_decided_by_the_pe_when_due(self):
        self.assertEqual(self.ask("Q-02", timer="5b1f20c4")[0], 0)
        self.at(31)
        code, out = self.t("decide", "due", "--qid", "Q-02")
        self.assertEqual(code, 0, out)
        self.assertIn("DECIDED   Decided by the Prompt Engineer at 10:31: Q-02 -> Redis (Recommended)", out)
        d = [e for e in self.events() if e["ev"] == "decided"][-1]
        self.assertEqual((d["by"], d["choice"]), ("pe", 0))

    def test_question_from_a_report_is_decided_when_due(self):
        # Ruling 2: the source refusal is gone; a report-sourced question of class none may be decided.
        code, out = self.ask("Q-03", source=f"report:{WB}", timer="77aa11bb")
        self.assertEqual(code, 0, out)
        self.assertIn("AUTO      Q-03 decides itself", out)
        self.assertEqual(self.t("decide", "due", "--qid", "Q-03")[0], 0)
        self.assertEqual([e for e in self.events() if e["ev"] == "decided"][-1]["by"], "pe")

    def test_question_from_repo_text_is_decided_when_due(self):
        self.assertEqual(self.ask("Q-05", source="repo:docs/ROADMAP.md", timer="88bb22cc")[0], 0)
        code, out = self.t("decide", "due", "--qid", "Q-05")
        self.assertEqual(code, 0, out)
        self.assertIn("Decided by the Prompt Engineer", out)

    def test_each_never_auto_class_is_never_decided(self):
        team = load_team("team_classes")
        self.assertEqual(team.NEVER_AUTO, ("push", "merge", "release", "deploy", "spend", "install", "account",
                                           "destructive"))
        for i, cls in enumerate(team.NEVER_AUTO):
            qid = f"Q-1{i}"
            code, out = self.ask(qid, cls=cls)
            self.assertEqual(code, 0, out)
            self.assertIn(f"NEVER     {qid} waits for the owner: {cls} is his", out)
            code, out = self.t("decide", "due", "--qid", qid)
            self.assertEqual(code, 3, (cls, out))
            self.assertIn("no answer means no", out)
        self.assertFalse([e for e in self.events() if e["ev"] == "decided"])

    def test_timer_on_a_never_decided_question_is_refused(self):
        code, out = self.ask("Q-04", cls="push", timer="5b1f20c4")
        self.assertEqual(code, 3, out)
        self.assertIn("delete the timer job 5b1f20c4 with CronDelete", out)
        self.assertFalse([e for e in self.events() if e["ev"] == "asked"])

    def test_due_after_the_owners_answer_is_a_no_op(self):
        self.ask("Q-02", timer="5b1f20c4")
        self.at(3)
        code, out = self.t("decide", "answer", "--qid", "Q-02", "--choice", "1", "--words", "in memory please")
        self.assertEqual(code, 0, out)
        self.assertIn("DO NOW    CronDelete 5b1f20c4", out)
        self.at(31)
        code, out = self.t("decide", "due", "--qid", "Q-02")
        self.assertEqual(code, 0, out)
        self.assertIn("ALREADY   Q-02 answered by the owner at 10:03", out)
        decided = [e for e in self.events() if e["ev"] == "decided"]
        self.assertEqual([(d["by"], d["choice"]) for d in decided], [("owner", 1)])


GOLDEN = """| Session | State | Doing now | Since | Next |
| --- | --- | --- | --- | --- |
| Orchard : Worker A | working | OR-04 Unit OR-04 (Focused) | 11:00 | - |
| Orchard : Worker B | idle: blocked by OR-03 | - | 10:00 | OR-05 (after OR-03) |

| Milestone | Units left | Estimated finish | Basis |
| --- | --- | --- | --- |
| M1 | 1 (1 in flight) | 11:10-11:20, likely 11:15 | this run: 3 Focused |
| M2 | 1 | no data yet | Slice: 1 in this run, 0 in this repo, 0 in the archive (needs 5) |

Waiting on you:
- Q-02 (asked 11:00): Redis or memory? 1. Redis (Recommended) 2. In memory. Decides itself at 10:31 if unanswered.
Faster: nothing the state shows
"""


class TeamStatus(Scenario):
    def golden_scenario(self) -> None:
        # Three Focused units of this run took 10, 15 and 20 minutes; OR-04 is now 5 minutes in.
        for i, mins in enumerate((10, 15, 20)):
            unit = f"OR-1{i}"
            self.t("queue", "add", "--unit", unit, "--worker", WA, "--size", "Focused", "--title", unit,
                   "--milestone", "M0")
            self.at(i * 30)
            self.send(unit)
            self.at(i * 30 + mins)
            self.report(unit)
        self.at(55)
        self.send("OR-03")
        self.at(56)
        self.report("OR-03", status="done")
        self.at(60)
        self.send("OR-04")
        self.t("decide", "ask", "--qid", "Q-02", "--question", "Redis or memory?", "--options",
               "Redis (Recommended)|In memory", "--recommended", "0", "--class", "none", "--timer", "5b1f20c4",
               "--due", "2026-11-30T08:31:00Z")
        self.at(65)

    def test_tables_exact_text(self):
        self.golden_scenario()
        code, out = self.t("status")
        self.assertEqual(code, 0, out)
        self.assertEqual(out, GOLDEN)

    def test_quiet_tick_prints_only_no_news_since(self):
        self.golden_scenario()
        self.t("status", "--tick")
        self.at(75)
        code, out = self.t("status", "--tick")
        self.assertEqual(code, 0, out)
        self.assertTrue(out.startswith("no news since 11:05\n"), out)
        self.assertNotIn("| Session |", out)
        self.assertEqual([e["printed"] for e in self.events() if e["ev"] == "tick"], ["tables", "quiet"])

    def test_changed_tick_prints_tables(self):
        self.golden_scenario()
        self.t("status", "--tick")
        self.at(70)
        self.report("OR-04")
        code, out = self.t("status", "--tick")
        self.assertIn("| Session |", out)
        self.assertIn("CHECK-IN  run CronList; re-create the 10-minute job if it is missing", out)

    def test_idle_worker_with_queue_and_no_reason_is_shown(self):
        self.t("queue", "add", "--unit", "OR-06", "--worker", WB, "--size", "Delta", "--title", "free unit")
        code, out = self.t("status")
        self.assertIn(f"| {WB} | idle: blocked by OR-03 |", out)
        self.t("roster", "seen", "--name", WB, "--ref", "d4e5f6")
        team_events = self.events()
        self.assertTrue(team_events)
        lines = (self.folder / "events.jsonl").read_text(encoding="utf-8").splitlines()
        (self.folder / "events.jsonl").write_text("\n".join(ln for ln in lines if '"unit":"OR-05"' not in ln) + "\n",
                                                  encoding="utf-8")
        code, out = self.t("status")
        self.assertIn(f"| {WB} | idle: NO REASON (assign OR-06) |", out)

    def test_yes_expiry_is_written_on_the_first_call_after_it(self):
        self.at(8 * 60 + 1)
        code, out = self.t("status")
        self.assertEqual(code, 0, out)
        ev = [e for e in self.events() if e["ev"] == "yes_expired"]
        self.assertEqual(ev[-1]["reason"], "idle")
        self.assertEqual({r["state"] for r in self.guard()["roster"]}, {"expired"})

    def test_a_model_mismatch_prints_under_the_tables(self):
        # 1.6.0 PE-E2: the sheet said one model, the worker's first report another.
        self.t("roster", "add", "--name", "Orchard : Worker C", "--ref", "c0c0c0", "--model", "Opus 5.5")
        self.t("roster", "seen", "--name", "Orchard : Worker C", "--ref", "c0c0c0", "--model", "haiku")
        code, out = self.t("status")
        self.assertIn("Model: Orchard : Worker C runs haiku, the sheet says Opus 5.5", out)
        self.assertNotIn("Model: Orchard : Worker A", out)                  # no stated model, no line

    def test_no_state(self):
        code, out = self.t("status", team="Nobody")
        self.assertEqual(code, 2, out)
        self.assertIn("no team state for Nobody", out)


class TeamEstimates(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.home = Path(self._tmp.name)
        self.team = load_team("team_estimates")

    def tearDown(self):
        self._tmp.cleanup()

    def prompt(self, key: str, name: str, letters: str, follows: str, minute: float) -> Path:
        f = self.home / "generated-prompts" / key / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(f"<!-- genprompt v3: key={key} | repo={key} | path=/srv/{key} | date=2026-10-01 | "
                     f"archetype={letters} | follows={follows} -->\nbody\n", encoding="utf-8")
        t = 1790000000 + minute * 60
        os.utime(f, (t, t))
        return f

    def chain(self, key: str, letters: str, gaps: list[float], tag: str) -> None:
        minute, prev = 0.0, "-"
        for i, g in enumerate([0.0, *gaps]):
            minute += g
            name = f"2026-10-01-slice-{tag}-{i}.md"
            self.prompt(key, name, letters, prev, minute)
            prev = name

    def test_source_order_run_then_repo_then_archive_then_no_data(self):
        t = self.team
        run = {"Slice": [10, 20, 30]}
        repo = {"Slice": [1, 2, 3, 4, 5], "Focused": [5, 6, 7, 8, 9]}
        arch = {"Slice": [9] * 9, "Focused": [9] * 9, "Program": [9] * 9}
        self.assertEqual(t.pick("Slice", run, repo, arch)[0], "this run")
        self.assertEqual(t.pick("Focused", run, repo, arch)[0], "this repo")
        self.assertEqual(t.pick("Program", run, repo, arch)[0], "the archive")
        self.assertIsNone(t.pick("Delta", run, repo, arch))
        self.assertEqual(t.pick("Slice", {"Slice": [1, 2]}, {}, {"Slice": [1, 2, 3, 4]}), None)

    def test_follows_pairs_not_shard_neighbours(self):
        # Two chains written interleaved: a next-file pairing would mix them.
        for i in range(3):
            self.prompt("app", f"2026-10-01-slice-a-{i}.md", "D", f"2026-10-01-slice-a-{i - 1}.md" if i else "-", i * 40)
            self.prompt("app", f"2026-10-01-fix-b-{i}.md", "L", f"2026-10-01-fix-b-{i - 1}.md" if i else "-",
                        i * 40 + 5)
        got = self.team.archive_samples(self.home, "app")
        self.assertEqual(sorted(got["Slice"]), [40.0, 40.0])
        self.assertEqual(sorted(got["Focused"]), [40.0, 40.0])

    def test_excluded_gaps(self):
        self.chain("app", "D", [0.5, 30, 2000], "x")        # under 1 min, ok, over 24 h
        self.prompt("app", "2026-10-01-slice-neg.md", "D", "2026-10-01-slice-x-2.md", -100)
        self.prompt("other", "2026-10-01-slice-cross.md", "D", "2026-10-01-slice-x-1.md", 50)
        got = self.team.archive_samples(self.home, "app")
        self.assertEqual(got, {"Slice": [30.0]})
        self.assertEqual(self.team.archive_samples(self.home, "other"), {})

    def test_replaced_file_is_left_out(self):
        self.chain("app", "D", [30, 30], "r")
        f = self.home / "generated-prompts" / "app" / "2026-10-01-slice-r-2.md"
        later = time.time() + 600                 # rewritten long after it was created (--replace)
        os.utime(f, (later, later))
        got = self.team.archive_samples(self.home, "app")
        self.assertEqual(got.get("Slice"), [30.0])

    def test_worked_example_convolution(self):
        # design 4.3, made-up minutes: Slice 20/30/40/90, Focused 10/15/25, OR-04 25 min in.
        t = self.team
        left = t.remaining([20, 30, 40, 90], 25)
        self.assertEqual(sorted(left), [5, 15, 65])
        a = t.convolve(t.dist(left), t.dist([10, 15, 25]))
        self.assertEqual([t.quantile(a, q) for q in (0.25, 0.5, 0.75)], [25, 30, 75])
        b = t.dist([20, 40])
        m = t.max_of([a, b])
        self.assertEqual([t.quantile(m, q) for q in (0.25, 0.5, 0.75)], [30, 40, 75])
        self.assertAlmostEqual(sum(m.values()), 1.0)

    def test_in_flight_unit_uses_samples_longer_than_elapsed_and_overdue_when_none(self):
        t = self.team
        self.assertEqual(t.remaining([10, 20, 30], 15), [5, 15])
        self.assertIsNone(t.remaining([10, 20, 30], 45))

    def test_no_fixture_or_default_holds_a_measured_number(self):
        # PLAN.md F-8's quartiles must never become defaults (library statistics banned at runtime).
        src = TEAM_PY.read_text(encoding="utf-8")
        for n in ("169", "149", "369", "230"):
            self.assertNotRegex(src, rf"\b{n}\b", n)


class TeamTime(Scenario):
    def test_durations_across_midnight(self):
        team = load_team("team_midnight")
        self.assertEqual(team.local_hhmm("2026-11-30T21:50:00Z", "+02:00", "2026-11-30"), "23:50")
        self.assertEqual(team.local_hhmm("2026-11-30T22:20:00Z", "+02:00", "2026-11-30"), "Dec 01 00:20")
        st = {"units": {"X": {"sent": ("2026-11-30T21:50:00Z", "+02:00"), "reported": ("2026-11-30T22:20:00Z", "+02:00"),
                              "size": "Slice"}}}
        self.assertEqual(team.run_samples(st), ({"Slice": [30.0]}, 0))

    def test_daylight_saving_change_does_not_bend_durations(self):
        team = load_team("team_dst")
        st = {"units": {"X": {"sent": ("2026-03-29T00:30:00Z", "+01:00"), "reported": ("2026-03-29T01:30:00Z", "+02:00"),
                              "size": "Focused"}}}
        self.assertEqual(team.run_samples(st), ({"Focused": [60.0]}, 0))

    def test_clock_set_back_gives_no_negative_duration(self):
        self.at(30)
        self.send()
        self.at(10)                               # the PC's clock went back 20 minutes
        self.report()
        team = load_team("team_back")
        st = team.fold([json.loads(ln) for ln in (self.folder / "events.jsonl").read_text(encoding="utf-8").splitlines()])
        samples, negative = team.run_samples(st)
        self.assertEqual((samples, negative), ({}, 1))

    def test_sleeping_pc_gap_over_24h_is_not_a_sample_and_since_shows_the_date(self):
        self.send()
        self.at(26 * 60)
        self.report()
        team = load_team("team_sleep")
        st = team.fold([json.loads(ln) for ln in (self.folder / "events.jsonl").read_text(encoding="utf-8").splitlines()])
        self.assertEqual(team.run_samples(st), ({}, 0))
        self.at(27 * 60)
        code, out = self.t("status")
        self.assertIn(f"| {WB} | idle: blocked by OR-03 | - | Nov 30 10:00 | OR-05 (after OR-03) |", out)  # not today


class TeamPrivacy(Scenario):
    def test_no_absolute_home_path_in_any_output_but_where(self):
        outs = [self.t("status")[1], self.t("queue", "show")[1], self.t("roster", "show")[1],
                self.t("handover")[1], self.t("sweep", "--dry-run")[1]]
        self.send()
        outs += [self.t("decide", "ask", "--qid", "Q-1", "--question", "q?", "--options", "a|b",
                        "--class", "none")[1],
                 self.t("stop", "--reason", "pause")[1]]
        for out in outs:
            self.assertNotIn(self.home.as_posix(), out)
            self.assertNotIn(str(self.home), out)
        self.assertIn(self.home.as_posix(), self.t("status", "--where")[1])

    def test_carrier_repo_path_is_the_only_exempt_path(self):
        env = dict(os.environ, GENPROMPT_HOME=str(self.home), PYTHONIOENCODING="utf-8")
        proc = subprocess.run([sys.executable, str(TEAM_PY), "message", "--team", "Orchard", "--repo", str(self.repo),
                               "--unit", "OR-03", "--to", WA, "--file", self.file], env=env, capture_output=True,
                              encoding="utf-8", check=False)
        self.assertEqual(proc.returncode, 0, proc.stdout)
        arch = load_team("team_priv").archive()
        hits = arch.sensitive_path_lines(proc.stdout, self.repo.as_posix(), arch.sensitive_roots())
        self.assertEqual(hits, [])
        self.assertEqual(proc.stdout.splitlines()[1].count(self.repo.as_posix()), 1)
        self.assertNotIn(self.home.as_posix(), proc.stdout)

    def test_state_holds_no_prompt_or_report_body(self):
        self.send()
        self.report()
        raw = (self.folder / "events.jsonl").read_text(encoding="utf-8")
        self.assertNotIn("NOW: Slice S02", raw)                  # a line of the archived prompt
        self.assertNotIn("CHECKPOINT A", raw)


class TeamHandover(Scenario):
    def test_handover_is_read_only(self):
        before = (self.folder / "events.jsonl").read_bytes()
        code, out = self.t("handover")
        self.assertEqual(code, 0, out)
        self.assertIn("NEXT      1. ListAgents roll call", out)
        self.assertEqual((self.folder / "events.jsonl").read_bytes(), before)

    def test_handover_check_in_hint_names_the_steps_to_copy(self):
        # BU6-20 A7: the spec's check-in line now says to Read section 10.9 item 8 and copy its
        # steps in full into the job's prompt; the hint says the same, not "the check-in line".
        code, out = self.t("handover")
        self.assertEqual(code, 0, out)
        self.assertIn("prompt: §10.9 item 8's steps, copied in full", out)
        self.assertNotIn("the check-in line", out)

    def test_resume_moves_confirmed_to_confirm_again_and_refuses_with_stop_file(self):
        (self.folder / "STOP").write_text("", encoding="utf-8")
        code, out = self.t("handover", "--resume")
        self.assertEqual(code, 3, out)
        (self.folder / "STOP").unlink()
        code, out = self.t("handover", "--resume")
        self.assertEqual(code, 0, out)
        self.assertEqual({r["state"] for r in self.guard()["roster"]}, {"confirm_again"})

    def test_a_takeover_in_a_non_bypass_session_is_told_its_mode(self):
        # BU-48 (the Reviewer's N6c/N9 trace): a live team led by nonce A, a confirmed roster;
        # registration B in mode default. init refuses B; the takeover goes through handover.
        self.register("bbbbbbbbbbbb", mode="default")
        before = (self.folder / "events.jsonl").read_bytes()
        code, out = self.init(nonce="bbbbbbbbbbbb")
        self.assertEqual(code, 3, out)
        self.assertIn("is led by another Prompt Engineer session", out)
        self.assertIn(TAKEOVER, out)                                    # BU-53 A4
        self.assertEqual((self.folder / "events.jsonl").read_bytes(), before)
        code, out = self.t("handover", "--resume", "--pe-nonce", "bbbbbbbbbbbb")
        self.assertEqual(code, 0, out)
        self.assertIn("WARN  mode   team mode is supported in bypass mode only (this session: default); "
                      "it falls back to copy/paste", out)
        self.assertIn("RECONFIRM roll call, then the owner's yes, before any send", out)
        resume, reg = self.events()[-2:]
        self.assertEqual((resume["ev"], resume["nonce"]), ("resume", "bbbbbbbbbbbb"))
        self.assertEqual((reg["ev"], reg["mode"]), ("registration", "default"))
        g = self.guard()
        self.assertEqual(g["pe_nonce"], "bbbbbbbbbbbb")
        self.assertEqual({r["state"] for r in g["roster"]}, {"confirm_again"})


class TeamStopCheckIn(Scenario):
    """BU-53 A6: no re-create of the check-in job after pause or stop (BU-49), so a stopped or
    paused team's tick never tells the PE to re-create it."""

    def test_a_stopped_or_paused_teams_tick_has_no_check_in_line(self):
        self.t("stop", "--reason", "pause")
        code, out = self.t("status", "--tick")
        self.assertNotIn("CHECK-IN", out)
        self.t("handover", "--resume")
        self.assertIn("CHECK-IN  run CronList", self.t("status", "--tick")[1])   # running again
        self.t("stop", "--reason", "owner")
        code, out = self.t("status", "--tick")
        self.assertNotIn("CHECK-IN", out)


class TeamStop(Scenario):
    def test_stop_expires_the_yes_and_lists_cron_deletes(self):
        self.t("decide", "ask", "--qid", "Q-2", "--question", "q?", "--options", "a|b", "--class", "none",
               "--timer", "5b1f20c4",
               "--due", "2026-11-30T08:31:00Z")
        code, out = self.t("stop", "--reason", "owner")
        self.assertEqual(code, 0, out)
        self.assertIn("DO NOW    CronDelete the check-in job, and the timers 5b1f20c4", out)
        self.assertIn("send each worker an :approve prompt", out)
        g = self.guard()
        self.assertTrue(g["stopped"])
        self.assertIsNone(g["yes_until"])
        self.assertEqual({r["state"] for r in g["roster"]}, {"expired"})

    def test_message_refused_after_stop_until_resume(self):
        self.t("stop", "--reason", "owner")
        code, out = self.t("message", "--unit", "OR-03", "--to", WA, "--file", self.file)
        self.assertEqual(code, 3, out)
        self.register("c0ffee000002")                  # BU-26 N-3: a stopped team resumes on a fresh one
        self.t("handover", "--resume", "--pe-nonce", "c0ffee000002")
        self.t("roster", "yes", "--names", WA, "--words", "go again")
        code, out = self.t("message", "--unit", "OR-03", "--to", WA, "--file", self.file)
        self.assertEqual(code, 0, out)


class TeamSweep(Scenario):
    def test_sweep_deletes_only_old_or_stopped_registrations_never_creates(self):
        old = self.register("cccccccccccc", sid="old-session")
        data = json.loads(old.read_text(encoding="utf-8"))
        data["registered_at"] = "2026-11-01T08:00:00Z"
        old.write_text(json.dumps(data), encoding="utf-8")
        fresh = self.register("dddddddddddd", sid="fresh-session")
        data = json.loads(fresh.read_text(encoding="utf-8"))
        data["registered_at"] = "2026-11-30T07:00:00Z"
        fresh.write_text(json.dumps(data), encoding="utf-8")
        before = sorted(p.name for p in (self.home / "teams" / "_registry").iterdir())
        code, out = self.t("sweep")
        self.assertEqual(code, 0, out)
        after = sorted(p.name for p in (self.home / "teams" / "_registry").iterdir())
        self.assertEqual(sorted(set(before) - set(after)), ["old-session.json"])
        self.assertTrue(set(after) <= set(before))

    def test_sweep_breaks_a_stale_lock_only_through_the_serialized_break(self):
        # BU-31 N-2: while another breaker holds events.lock.break, sweep leaves the lock alone;
        # with the break free it removes the stale lock the same way a writer would.
        lock, brk = self.folder / "events.lock", self.folder / "events.lock.break"
        lock.write_text("99999 0\n", encoding="ascii")
        old = time.time() - 600
        os.utime(lock, (old, old))
        brk.write_text("", encoding="ascii")
        code, out = self.t("sweep")
        self.assertEqual(code, 0, out)
        self.assertTrue(lock.exists(), out)
        self.assertNotIn("stale lock", out)
        brk.unlink()
        code, out = self.t("sweep")
        self.assertEqual(code, 0, out)
        self.assertFalse(lock.exists(), out)
        self.assertIn("events.lock  (stale lock)", out)
        self.assertFalse(brk.exists())

    def test_sweep_says_when_it_leaves_a_lock_retaken_in_between(self):
        # BU-37 (the Reviewer's N-2 on 7c986fb): the lock looked stale, but break_stale() found it
        # re-taken; sweep must say it left it, not print nothing.
        lock = self.folder / "events.lock"
        lock.write_text("99999 0\n", encoding="ascii")
        old = time.time() - 600
        os.utime(lock, (old, old))
        team = load_team("team_sweep_retaken")
        out = io.StringIO()
        with mock.patch.dict(os.environ, {"GENPROMPT_HOME": str(self.home)}), \
                mock.patch.object(team.doctor().FileLock, "break_stale", lambda self: False), \
                contextlib.redirect_stdout(out):
            code = team.main(["sweep", "--team", "Orchard", "--repo", str(self.repo)])
        self.assertEqual(code, 0, out.getvalue())
        self.assertIn("SWEEP     lock in use, left", out.getvalue())
        self.assertNotIn("DELETED", out.getvalue())
        self.assertTrue(lock.exists())


class TeamDryRun(Scenario):
    def test_every_subcommand_dry_run_writes_nothing(self):
        def snapshot():
            return {p.relative_to(self.home).as_posix(): (p.stat().st_mtime_ns, p.stat().st_size)
                    for p in self.home.rglob("*") if p.is_file()}
        self.send("OR-04")
        before = snapshot()
        calls = [("init", "--pe-name", PE, "--pe-nonce", NONCE), ("roster", "add", "--name", "Orchard : W9", "--ref", "abcdef"),
                 ("queue", "add", "--unit", "OR-99", "--worker", WA, "--size", "Delta", "--title", "x"),
                 ("message", "--unit", "OR-03", "--to", WA, "--file", self.file),
                 ("sent", "--unit", "OR-03", "--to", f"{WA} [a1b2c3]", "--file", self.file, "--result", "delivered"),
                 ("report", "--unit", "OR-04", "--from", WA, "--status", "done", "--head", "abc1234"),
                 ("decide", "ask", "--qid", "Q-9", "--question", "q?", "--options", "a|b", "--class", "none"),
                 ("status", "--tick"), ("handover", "--resume"), ("stop", "--reason", "pause"), ("sweep",)]
        for call in calls:
            code, out = self.t(call[0], *call[1:], "--dry-run")
            self.assertIn(code, (0, 1, 3), (call, out))
        self.assertEqual(snapshot(), before)


class TeamOwnerSafety(Scenario):
    """BU-26, the Reviewer's findings on BU-04: the yes and the timer fail closed."""

    def tick(self, team, minutes: float) -> int:
        self.at(minutes)
        with mock.patch.dict(os.environ, {"GENPROMPT_HOME": str(self.home)}), \
                mock.patch.object(team, "say", lambda m="": None):
            return team.main(["status", "--tick", "--team", "Orchard", "--repo", str(self.repo)])

    def states(self) -> set:
        return {r["state"] for r in self.guard()["roster"]}

    def append_asked(self, qid: str, **cls) -> None:
        seq = self.events()[-1]["seq"] + 1
        line = {"v": 1, "seq": seq, "ts": "2026-11-30T08:00:00Z", "tz": "+02:00", "ev": "asked", "by": "pe",
                "qid": qid, "question": "q?", "options": ["a", "b"], "recommended": 0, "source": "plan",
                "timer": "-", "due": "-", **cls}
        with (self.folder / "events.jsonl").open("a", encoding="utf-8", newline="\n") as h:
            h.write(json.dumps(line) + "\n")

    def test_ticks_alone_never_keep_the_yes_alive(self):
        team = load_team("team_ticks")
        self.send()
        for m in range(10, 9 * 60 + 1, 10):                     # the check-in, 54 ticks over 9 h
            self.assertIn(self.tick(team, m), (0, 1))
        self.assertEqual(self.states(), {"expired"})
        self.assertIsNone(self.guard()["yes_until"])
        expired = [e for e in self.events() if e["ev"] == "yes_expired"]
        self.assertEqual(len(expired), 1)
        self.assertEqual(expired[0]["ts"], "2026-11-30T16:10:00Z")   # the first tick past 8 h

    def test_a_send_at_7h_keeps_the_yes_to_15h(self):
        team = load_team("team_send_7h")
        self.send()
        for m in range(10, 7 * 60, 10):
            self.tick(team, m)
        self.at(7 * 60)
        self.send("OR-04")
        self.assertEqual(self.guard()["yes_until"], "2026-11-30T23:00:00Z")
        for m in range(7 * 60 + 10, 15 * 60, 10):
            self.tick(team, m)
        self.assertEqual(self.states(), {"confirmed"})
        self.tick(team, 15 * 60 + 10)
        self.assertEqual(self.states(), {"expired"})
        self.assertIsNone(self.guard()["yes_until"])

    def test_a_delivered_send_recorded_after_the_yes_ran_out_does_not_revive_it(self):
        # BU-33 S-1: the yes from T0 lapsed at T0+8h; a send logged at T0+9h, before any call wrote
        # yes_expired, must not extend it (written into the log, as a racing or older writer would).
        seq = self.events()[-1]["seq"] + 1
        line = {"v": 1, "seq": seq, "ts": "2026-11-30T17:00:00Z", "tz": "+02:00", "ev": "sent", "by": "pe",
                "unit": "OR-03", "to": f"{WA} [a1b2c3]", "file": self.file, "key": "shop-api",
                "carrier_sha256": "-", "result": "delivered", "msg_id": "-", "base": "-"}
        with (self.folder / "events.jsonl").open("a", encoding="utf-8", newline="\n") as h:
            h.write(json.dumps(line) + "\n")
        self.at(9 * 60)
        code, out = self.t("status")
        self.assertIn(code, (0, 1), out)
        self.assertEqual(self.states(), {"expired"})
        self.assertIsNone(self.guard()["yes_until"])

    def test_sent_delivered_is_refused_once_the_yes_has_ended(self):
        # BU-33 S-1: `sent --result delivered` after the yes ran out is refused under the lock;
        # refused, held and copy are still recorded.
        self.at(9 * 60)
        code, out = self.t("sent", "--unit", "OR-03", "--to", f"{WA} [a1b2c3]", "--file", self.file,
                           "--result", "delivered")
        self.assertEqual(code, 3, out)
        self.assertIn("REFUSED the yes has ended; ask the owner again", out)
        self.assertFalse([e for e in self.events() if e["ev"] == "sent"])
        code, out = self.t("sent", "--unit", "OR-03", "--to", f"{WA} [a1b2c3]", "--file", self.file,
                           "--result", "copy")
        self.assertEqual(code, 0, out)
        self.assertEqual([e["result"] for e in self.events() if e["ev"] == "sent"], ["copy"])

    def test_a_yes_built_before_a_new_ref_is_refused(self):
        # BU-33 N-1: a `roster seen` with a new ref lands between the yes's read and its write; the
        # yes must not re-confirm the dead process's old ref.
        team = load_team("team_stale_yes")
        real, fired = team.write_events, []

        def seen_first(folder, new, dry, check=None):
            if not fired and new and new[0][0] == "yes":
                fired.append(1)
                real(folder, [("confirm_again", "pe", {"name": WA, "old_ref": "a1b2c3", "new_ref": "fff000",
                                                       "seen": "listing"})], dry)
            return real(folder, new, dry, check)

        out = io.StringIO()
        with mock.patch.dict(os.environ, {"GENPROMPT_HOME": str(self.home)}), \
                mock.patch.object(team, "write_events", seen_first), contextlib.redirect_stdout(out):
            code = team.main(["roster", "yes", "--team", "Orchard", "--repo", str(self.repo), "--names", WA,
                              "--words", "go"])
        self.assertEqual(code, 3, out.getvalue())
        self.assertIn("changed", out.getvalue())
        wa = next(r for r in self.guard()["roster"] if r["name"] == WA)
        self.assertEqual((wa["ref"], wa["state"]), ("fff000", "confirm_again"))

    def test_ask_with_a_class_off_the_list_exits_2(self):
        code, out = self.t("decide", "ask", "--qid", "Q-5", "--question", "q?", "--options", "a|b",
                           "--class", "Push")
        self.assertEqual(code, 2, out)
        self.assertFalse([e for e in self.events() if e["ev"] == "asked"])

    def test_ask_without_a_class_exits_2(self):
        code, out = self.t("decide", "ask", "--qid", "Q-6", "--question", "q?", "--options", "a|b")
        self.assertEqual(code, 2, out)
        self.assertIn("--class", out)
        self.assertFalse([e for e in self.events() if e["ev"] == "asked"])

    def test_due_refuses_a_class_team_py_did_not_write(self):
        self.append_asked("Q-7", **{"class": "deployment"})
        self.append_asked("Q-8")                                 # no class at all
        for qid in ("Q-7", "Q-8"):
            code, out = self.t("decide", "due", "--qid", qid)
            self.assertEqual(code, 3, (qid, out))
            self.assertIn("no answer means no", out)
        self.assertFalse([e for e in self.events() if e["ev"] == "decided"])

    def test_the_timer_decides_class_none_and_refuses_every_never_auto_class(self):
        team = load_team("team_classes")
        for i, cls in enumerate(("none", *team.NEVER_AUTO)):
            qid = f"Q-{20 + i}"
            code, out = self.t("decide", "ask", "--qid", qid, "--question", "q?", "--options", "a|b",
                               "--class", cls)
            self.assertEqual(code, 0, (cls, out))
            code, out = self.t("decide", "due", "--qid", qid)
            self.assertEqual(code, 0 if cls == "none" else 3, (cls, out))
        decided = [e["qid"] for e in self.events() if e["ev"] == "decided"]
        self.assertEqual(decided, ["Q-20"])

    def test_resume_after_stop_needs_a_fresh_registration(self):
        self.assertEqual(self.t("stop", "--reason", "owner")[0], 0)
        code, out = self.t("handover", "--resume")
        self.assertEqual(code, 3, out)
        self.assertIn("fresh registration", out)
        code, out = self.t("handover", "--resume", "--pe-nonce", NONCE)
        self.assertEqual(code, 3, out)
        self.assertIn("fresh registration", out)
        self.assertFalse([e for e in self.events() if e["ev"] == "resume"])
        self.register("c0ffee000001")
        code, out = self.t("handover", "--resume", "--pe-nonce", "c0ffee000001")
        self.assertEqual(code, 0, out)
        g = self.guard()
        self.assertFalse(g["stopped"])
        self.assertEqual(g["pe_nonce"], "c0ffee000001")             # the guard follows the new PE


class TeamDraft(Scenario):
    """1.6.0 PE-E4: the next prompt drafted while the current unit runs (design-PE-ws-t-1-6-0 §2)."""

    def draft_file(self, unit: str) -> Path:
        f = self.home / "tmp" / f"next-orchard@shop-api-{unit}.json"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("{}", encoding="utf-8")
        return f

    def test_queue_draft_records_file_and_base_and_status_shows_it(self):
        f = self.draft_file("OR-04")
        code, out = self.t("queue", "draft", "--unit", "OR-04", "--file", str(f), "--base", self.base)
        self.assertEqual(code, 0, out)
        self.assertIn(f"DRAFTED   OR-04  base {self.base}  {{home}}/tmp/next-orchard@shop-api-OR-04.json", out)
        ev = [e for e in self.events() if e["ev"] == "drafted"][-1]
        self.assertEqual((ev["unit"], ev["base"], ev["by"]), ("OR-04", self.base, "pe"))
        self.assertEqual(ev["file"], "{home}/tmp/next-orchard@shop-api-OR-04.json")
        self.send("OR-03")                                   # OR-04 is now Worker A's next unit
        code, out = self.t("status")
        self.assertIn("| OR-04 (draft ready) |", out)

    def test_a_draft_for_an_unqueued_or_in_flight_unit_or_outside_tmp_is_refused(self):
        f = self.draft_file("OR-03")
        code, out = self.t("queue", "draft", "--unit", "OR-99", "--file", str(f), "--base", self.base)
        self.assertEqual(code, 2, out)
        self.send("OR-03")
        code, out = self.t("queue", "draft", "--unit", "OR-03", "--file", str(f), "--base", self.base)
        self.assertEqual(code, 2, out)
        self.assertIn("in flight", out)
        outside = self.tmp / "elsewhere.json"
        outside.write_text("{}", encoding="utf-8")
        code, out = self.t("queue", "draft", "--unit", "OR-04", "--file", str(outside), "--base", self.base)
        self.assertEqual(code, 2, out)
        self.assertIn("tmp/", out)
        self.assertFalse([e for e in self.events() if e["ev"] == "drafted"])

    def test_queue_next_says_recheck_when_head_moved_past_the_base(self):
        f = self.draft_file("OR-03")
        self.t("queue", "draft", "--unit", "OR-03", "--file", str(f), "--base", self.base)
        code, out = self.t("queue", "next", "--worker", WA)
        self.assertIn("NEXT      OR-03  Unit OR-03  (Slice, own queue)  draft ready", out)
        self.assertIn(f"DRAFT     base {self.base} = HEAD: archive it as it stands", out)
        head = self.commit("api/moved.py", "moved on")
        code, out = self.t("queue", "next", "--worker", WA)
        self.assertIn(f"DRAFT     base {self.base}, HEAD now {head}: re-check the draft first", out)

    def test_a_send_clears_the_draft(self):
        f = self.draft_file("OR-03")
        self.t("queue", "draft", "--unit", "OR-03", "--file", str(f), "--base", self.base)
        self.assertIn("| OR-03 (draft ready) |", self.t("status")[1])
        self.send("OR-03")
        code, out = self.t("status")
        self.assertNotIn("draft ready", out)
        team = load_team("team_draft_fold")
        st = team.fold(team.read_events(self.folder)[0])
        self.assertNotIn("draft", st["units"]["OR-03"])

    def test_stop_lists_drafts_and_sweep_deletes_a_stopped_teams_drafts(self):
        # DECIDE 4 (ruled as recommended): stop lists them; sweep deletes the drafts of a stopped
        # team, a write path team.py gains under {home}/tmp/ (its file list says so).
        f = self.draft_file("OR-04")
        other = self.home / "tmp" / "next-elsewhere@shop-api-X-1.json"
        other.write_text("{}", encoding="utf-8")
        self.t("queue", "draft", "--unit", "OR-04", "--file", str(f), "--base", self.base)
        code, out = self.t("sweep")
        self.assertTrue(f.exists(), out)                      # the team is not stopped yet
        code, out = self.t("stop", "--reason", "owner")
        self.assertIn("DRAFTS    left in tmp/: 1 (never archived; delete or reuse)", out)
        code, out = self.t("sweep", "--dry-run")
        self.assertIn("would delete  {home}/tmp/next-orchard@shop-api-OR-04.json  (draft of a stopped team)", out)
        self.assertTrue(f.exists())
        code, out = self.t("sweep")
        self.assertEqual(code, 0, out)
        self.assertFalse(f.exists(), out)
        self.assertTrue(other.exists())                       # another team's draft is not this team's


class TeamFaster(Scenario):
    """1.6.0 PE-E15: one `Faster:` line under the tables, the first rule that fires (design §3)."""

    def faster(self) -> str:
        code, out = self.t("status")
        lines = [ln for ln in out.splitlines() if ln.startswith("Faster:")]
        self.assertEqual(len(lines), 1, out)
        return lines[0]

    def ask(self, qid: str, source: str, cls: str = "none") -> None:
        code, out = self.t("decide", "ask", "--qid", qid, "--question", "q?", "--options", "a|b",
                           "--source", source, "--class", cls)
        self.assertEqual(code, 0, out)

    def test_rule_1_an_owner_answer_that_frees_an_idle_worker(self):
        self.ask("Q-3", f"report:{WB}")
        self.assertEqual(self.faster(), f"Faster: your answer on Q-3 frees {WB}")

    def test_rule_2_an_idle_worker_with_no_reason(self):
        # The scenario's Worker A has a queue and nothing in flight.
        self.assertEqual(self.faster(), f"Faster: assign OR-03 to {WA} now")

    def test_rule_3_split_a_large_unit_others_wait_on(self):
        self.send("OR-04")                                   # Worker A busy; OR-03 (Slice) still queued
        self.t("queue", "add", "--unit", "OR-09", "--worker", WB, "--size", "Delta", "--title", "x",
               "--depends", "OR-03")
        self.t("queue", "add", "--unit", "OR-10", "--worker", WB, "--size", "Delta", "--title", "y",
               "--depends", "OR-03")
        self.assertEqual(self.faster(), "Faster: split OR-03 (Slice): 3 units wait on it")

    def test_rule_4_a_worker_for_a_crowded_lane(self):
        self.send("OR-03")
        self.t("queue", "add", "--unit", "OR-06", "--worker", WB, "--size", "Delta", "--title", "w")
        self.send("OR-06", to=WB, ref="d4e5f6")
        for unit in ("OR-11", "OR-12"):
            self.t("queue", "add", "--unit", unit, "--worker", WA, "--size", "Delta", "--title", unit)
        self.assertEqual(self.faster(), "Faster: a worker for lane api/ (3 queued)")

    def test_rule_5_nothing_the_state_shows(self):
        self.send("OR-03")
        self.assertEqual(self.faster(), "Faster: nothing the state shows")

    def test_the_line_never_names_a_never_auto_action(self):
        team = load_team("team_faster_words")
        for i, cls in enumerate(team.NEVER_AUTO):
            self.ask(f"Q-{i + 1}", f"report:{WB}", cls)
        line = self.faster()
        self.assertEqual(line, f"Faster: your answer on Q-1 frees {WB}")
        for word in team.NEVER_AUTO:
            self.assertNotIn(word, line.lower())


class TeamResource(Scenario):
    """1.6.0 PE-E12: resource locks, slot folders a worker takes with mkdir (design §5)."""

    def res_dir(self) -> Path:
        return self.home / "teams" / "_resources" / "db"

    def hold(self, slot: int, who: str, unit: str, minutes_ago: float) -> Path:
        d = self.res_dir() / f"slot-{slot}"
        d.mkdir(parents=True)
        owner = d / "owner.txt"
        owner.write_text(f"{who}, {unit}, 2026-11-30T08:00Z\n", encoding="utf-8")
        t = T0 - minutes_ago * 60
        os.utime(owner, (t, t))
        return d

    def add(self, slots: str = "2") -> None:
        code, out = self.t("resource", "add", "--name", "db", "--slots", slots, "--gate", "npm run e2e")
        self.assertEqual(code, 0, out)

    def test_add_creates_the_folder_and_show_lists_free_slots(self):
        self.add()
        self.assertTrue((self.res_dir() / "resource.json").is_file())
        ev = [e for e in self.events() if e["ev"] == "resource"][-1]
        self.assertEqual((ev["name"], ev["slots"], ev["gate"], ev["stale_min"], ev["action"]),
                         ("db", 2, "npm run e2e", 60, "add"))
        code, out = self.t("resource", "show")
        self.assertIn("RESOURCE  db slot-1  free", out)
        self.assertIn("RESOURCE  db slot-2  free", out)

    def test_a_slot_with_an_owner_file_shows_as_held_with_its_name(self):
        self.add()
        self.send("OR-03")
        self.hold(1, WA, "OR-03", 5)
        code, out = self.t("resource", "show")
        self.assertIn(f"RESOURCE  db slot-1  held by {WA} (OR-03) since 09:55", out)
        code, out = self.t("status")
        self.assertIn(f"| {WA} | working | OR-03 Unit OR-03 (Slice) (db) |", out)

    def test_an_old_owner_file_shows_stale_and_waits_on_the_owner(self):
        self.add()
        self.hold(2, WB, "OR-05", 90)
        code, out = self.t("resource", "show")
        self.assertIn("RESOURCE  db slot-2  STALE since 08:30 (60 min)", out)
        code, out = self.t("status")
        self.assertIn("- resource db slot-2 is stale since 08:30 (held by Orchard : Worker B): "
                      "break it with team.py resource break?", out)

    def test_break_refuses_a_live_slot_and_removes_a_stale_one_with_an_event(self):
        self.add()
        live = self.hold(1, WA, "OR-03", 5)
        code, out = self.t("resource", "break", "--name", "db", "--slot", "1", "--why", "hung")
        self.assertEqual(code, 3, out)
        self.assertTrue(live.exists())
        stale = self.hold(2, WB, "OR-05", 90)
        code, out = self.t("resource", "break", "--name", "db", "--slot", "2", "--why", "hung")
        self.assertEqual(code, 0, out)
        self.assertFalse(stale.exists())
        ev = [e for e in self.events() if e["ev"] == "resource"][-1]
        self.assertEqual((ev["action"], ev["slot"], ev["by"]), ("break", 2, "pe"))
        code, out = self.t("resource", "break", "--name", "db", "--slot", "1", "--why", "owner says",
                           "--force", "--words", "free it")
        self.assertEqual(code, 0, out)
        self.assertFalse(live.exists())
        ev = [e for e in self.events() if e["ev"] == "resource"][-1]
        self.assertEqual((ev["by"], ev["words"]), ("owner", "free it"))

    def test_two_concurrent_mkdirs_of_one_slot_let_exactly_one_in(self):
        # The atomicity a worker's `mkdir "<resource dir>/slot-<n>"` relies on.
        import threading
        self.add("1")
        slot, gate, won = self.res_dir() / "slot-1", threading.Barrier(8), []

        def take():
            gate.wait()
            try:
                os.mkdir(slot)
                won.append(1)
            except FileExistsError:
                pass

        threads = [threading.Thread(target=take) for _ in range(8)]
        for th in threads:
            th.start()
        for th in threads:
            th.join()
        self.assertEqual(len(won), 1)


class TeamCloseout(Scenario):
    """1.6.0 PE-E11: `team.py closeout`, from events only, read-only (design-IMP-09-10-E11 §4)."""

    def unit_done(self, unit: str, sent_at: float, report_at: float, path: str) -> None:
        self.at(sent_at)
        self.send(unit)
        self.at(report_at)
        self.report(unit, commits=self.commit(path, f"{unit} work"))
        code, out = self.t("verify", "--unit", unit)
        self.assertEqual(code, 0, out)

    def closeout(self) -> str:
        before = (self.folder / "events.jsonl").read_bytes()
        code, out = self.t("closeout")
        self.assertEqual(code, 0, out)
        self.assertEqual((self.folder / "events.jsonl").read_bytes(), before)    # read-only
        return out

    def test_counts_per_worker_and_per_skill_from_the_log(self):
        self.unit_done("OR-03", 0, 25, "api/a.py")
        out = self.closeout()
        self.assertIn("| Worker | Verified | First pass | Rework | Median send to report | Idle |", out)
        self.assertIn(f"| {WA} | 1 | 1 | 0 | 25 min | 0 min |", out)
        self.assertIn("Skills: slice 1 (1 first pass, median 25 min)", out)
        self.assertIn("Never sent: OR-04, OR-05", out)

    def test_first_pass_against_rework(self):
        self.at(0)
        self.send("OR-03")
        self.at(20)
        self.report("OR-03", status="partial")
        self.unit_done("OR-03", 30, 40, "api/b.py")
        out = self.closeout()
        self.assertIn(f"| {WA} | 1 | 0 | 1 |", out)
        self.assertIn("Skills: slice 1 (0 first pass,", out)

    def test_median_send_to_report_minutes(self):
        self.unit_done("OR-03", 0, 10, "api/c.py")
        self.unit_done("OR-04", 15, 45, "api/d.py")
        out = self.closeout()
        self.assertIn(f"| {WA} | 2 | 2 | 0 | 20 min | 0 min |", out)        # (10 + 30) / 2; a 5-min gap is no idle

    def test_idle_gaps_over_ten_minutes_across_midnight(self):
        # 13:50 UTC is 23:50 at +10:00; the next send at 00:20 the next day is a 30-minute gap.
        os.environ["GENPROMPT_TEAM_CLOCK"] = f"{T0 + 5 * 3600},+10:00"
        self.send("OR-03")
        os.environ["GENPROMPT_TEAM_CLOCK"] = f"{T0 + 5 * 3600 + 50 * 60},+10:00"
        self.report("OR-03", commits=self.commit("api/e.py", "e"))
        self.t("verify", "--unit", "OR-03")
        os.environ["GENPROMPT_TEAM_CLOCK"] = f"{T0 + 6 * 3600 + 20 * 60},+10:00"
        self.send("OR-04")
        out = self.closeout()
        self.assertIn(f"| {WA} | 1 | 1 | 0 | 50 min | 30 min |", out)

    def test_owner_and_prompt_engineer_decisions_are_counted_apart(self):
        for qid in ("Q-1", "Q-2", "Q-3"):
            self.t("decide", "ask", "--qid", qid, "--question", "q?", "--options", "a|b", "--class", "none")
        self.t("decide", "due", "--qid", "Q-1")
        self.t("decide", "answer", "--qid", "Q-2", "--choice", "1", "--words", "b, please")
        out = self.closeout()
        self.assertIn("Decisions: 1 by the owner, 1 by the Prompt Engineer", out)
        self.assertIn("Open questions: Q-3", out)

    def test_a_team_with_no_units_says_so(self):
        team = "Pear"
        self.register("bbbbbbbbbbbb")
        self.t("init", "--pe-name", "Pear : Prompt Engineer", "--pe-nonce", "bbbbbbbbbbbb", "--other-team-ok",
               "yes", team=team)
        code, out = self.t("closeout", team=team)
        self.assertEqual(code, 0, out)
        self.assertIn("CLOSEOUT  Pear on shop-api: no units", out)


class TeamGuardOff(Scenario):
    """BU-42: while either hooks off switch is set, every status table says the guard is off, in
    words that name neither switch (the PE's model reads this output before the owner does)."""

    def status(self, *extra: str, **env: str) -> str:
        team = _IN_PROCESS.get("team") or _IN_PROCESS.setdefault("team", load_team("team_in_process"))
        out = io.StringIO()
        with mock.patch.dict(os.environ, {"GENPROMPT_HOME": str(self.home), **env}), \
                contextlib.redirect_stdout(out):
            if "GENPROMPT_HOOKS" not in env:
                os.environ.pop("GENPROMPT_HOOKS", None)
            team.main(["status", *extra, "--team", "Orchard", "--repo", str(self.repo)])
        return out.getvalue()

    def test_the_environment_switch_shows_the_line(self):
        out = self.status(GENPROMPT_HOOKS="off")
        self.assertIn("Guard: OFF (set in the environment)", out)
        self.assertLess(out.index("Guard: OFF"), out.index("| Session |"))

    def test_the_file_in_the_home_shows_the_line(self):
        (self.home / "hooks-off").write_text("", encoding="utf-8")
        self.assertIn("Guard: OFF (a file in the genprompt home)", self.status())
        (self.home / "hooks-off").unlink()
        (self.home / "hooks-off").mkdir()                        # run.sh's -e: a folder counts too
        self.assertIn("Guard: OFF (a file in the genprompt home)", self.status())

    def test_neither_switch_shows_nothing(self):
        self.assertNotIn("Guard:", self.status())
        for near in ("OFF", " off", "off ", "0"):               # run.sh compares `= off` exactly
            self.assertNotIn("Guard:", self.status(GENPROMPT_HOOKS=near), near)

    def test_a_switch_set_between_two_ticks_shows_on_the_next_tick(self):
        self.status("--tick")
        quiet = self.status("--tick")
        self.assertIn("no news since", quiet)
        (self.home / "hooks-off").write_text("", encoding="utf-8")
        out = self.status("--tick")
        self.assertIn("Guard: OFF (a file in the genprompt home)", out)
        self.assertNotIn("no news since", out)

    def test_quiet_ticks_keep_showing_an_off_guard(self):
        # BU-42 (the Reviewer's N-1 on 98208d8): only a change reaches the digest, so while the
        # switch stays on, every later quiet tick still says the guard is off, above its one line.
        (self.home / "hooks-off").write_text("", encoding="utf-8")
        self.status("--tick")
        for _ in range(2):
            out = self.status("--tick")
            self.assertTrue(out.startswith("Guard: OFF (a file in the genprompt home)\nno news since"), out)
            self.assertNotIn("| Session |", out)

    def test_quiet_ticks_keep_showing_a_stop(self):
        # BU-42 (4m): a STOP file present across quiet ticks shows on each, under an off guard.
        (self.folder / "STOP").write_text("", encoding="utf-8")
        (self.home / "hooks-off").write_text("", encoding="utf-8")
        self.status("--tick")
        for _ in range(2):
            lines = self.status("--tick").splitlines()
            self.assertEqual(lines[0], "Guard: OFF (a file in the genprompt home)", lines)
            self.assertTrue(lines[1].startswith("STOPPED by the owner's file at "), lines)
            self.assertTrue(lines[2].startswith("no news since"), lines)

    def test_a_stop_file_made_between_two_ticks_shows_on_the_next_tick(self):
        # BU-42b: the STOPPED line was outside the digest, so a quiet tick hid a new STOP file.
        self.status("--tick")
        self.assertIn("no news since", self.status("--tick"))
        (self.folder / "STOP").write_text("", encoding="utf-8")
        out = self.status("--tick")
        self.assertIn("STOPPED by the owner's file at", out)
        self.assertNotIn("no news since", out)

    def test_the_line_names_neither_switch(self):
        (self.home / "hooks-off").write_text("", encoding="utf-8")
        for out in (self.status(), self.status(GENPROMPT_HOOKS="off")):
            self.assertIn("Guard: OFF (", out)
            self.assertNotIn("GENPROMPT_HOOKS", out)
            self.assertNotIn("hooks-off", out)

    # BU-57 (the Reviewer's freeze S-1): with the PE's registration file gone, run.sh exits before
    # the guard, so a missing registration is a third off state, and the tables must say so.
    NO_REG = "Guard: OFF (no registration for this team's Prompt Engineer)"

    def drop_registration(self) -> None:
        regs = list((self.home / "teams" / "_registry").glob("*.json"))
        self.assertTrue(regs)
        for p in regs:
            p.unlink()

    def test_a_missing_registration_shows_the_line_in_the_tables(self):
        self.assertNotIn("Guard:", self.status())                # present: no line
        self.drop_registration()
        out = self.status()
        self.assertIn(self.NO_REG, out)
        self.assertLess(out.index(self.NO_REG), out.index("| Session |"))

    def test_a_missing_registration_shows_on_the_next_tick_and_every_quiet_one(self):
        self.status("--tick")
        self.assertIn("no news since", self.status("--tick"))
        self.drop_registration()
        out = self.status("--tick")                              # the digest changed: tables
        self.assertIn(self.NO_REG, out)
        self.assertNotIn("no news since", out)
        quiet = self.status("--tick")
        self.assertTrue(quiet.startswith(self.NO_REG + "\nno news since"), quiet)

    def test_a_paused_team_shows_no_registration_line(self):
        code, out = self.t("stop", "--reason", "pause")
        self.assertEqual(code, 0, out)
        self.drop_registration()
        self.assertNotIn("no registration", self.status())

    def test_a_stopped_team_shows_no_registration_line(self):
        code, out = self.t("stop", "--reason", "owner")
        self.assertEqual(code, 0, out)
        for p in (self.home / "teams" / "_registry").glob("*.json"):
            p.unlink()
        self.assertNotIn("no registration", self.status())


class TeamCli(unittest.TestCase):
    def test_usage_and_unknown_subcommand(self):
        code, out = run_tool(TEAM_PY, "frobnicate", "--team", "x", "--repo", ".")
        self.assertEqual(code, 2, out)
        code, out = run_tool(TEAM_PY)
        self.assertEqual(code, 2, out)


INIT_RACE = """
import importlib.util, io, contextlib, sys, time
spec = importlib.util.spec_from_file_location("team_init_race", sys.argv[1])
team = importlib.util.module_from_spec(spec); spec.loader.exec_module(team)
real = team.read_events
def slow(*a, **k):
    out = real(*a, **k)
    time.sleep(0.3)                    # both PEs read an empty folder before either writes
    return out
team.read_events = slow
with contextlib.redirect_stdout(io.StringIO()):
    code = team.main(["init", "--team", "Orchard", "--repo", sys.argv[2], "--pe-name", "Orchard : Prompt Engineer",
                      "--pe-nonce", sys.argv[3]])
sys.exit(code)
"""


class TeamReviewFixes(TeamCase):
    """BU-26: the Reviewer's findings on BU-03, each test seen failing on 501cded's code first."""

    def run_main(self, team, *argv: str) -> tuple[int, str]:
        said = []
        with mock.patch.dict(os.environ, {"GENPROMPT_HOME": str(self.home)}), \
                mock.patch.object(team, "say", lambda m="": said.append(m)):
            code = team.main(list(argv))
        return code, "\n".join(said)

    def test_guard_replace_retries_a_permission_error(self):
        self.roll_call()
        team = load_team("team_replace_retry")
        real, calls, opened = os.replace, [], []

        def flaky(src, dst):
            calls.append(dst)
            if len(calls) <= 2:
                raise PermissionError(13, "a reader holds guard.json")
            return real(src, dst)

        real_open = Path.open

        def spy_open(path, mode="r", *a, **k):
            if path.name == "guard.json" and any(ch in mode for ch in "wa+"):
                opened.append(mode)
            return real_open(path, mode, *a, **k)

        # BU-51: the retry is what is pinned here, not the 50 ms window: under load one retry pause
        # outlasted it (2 of 24 runs at 8 copies), so the window is widened for this test only.
        # Running out of the window is test_guard_write_failure_fails_closed's case.
        with mock.patch.object(team.os, "replace", flaky), mock.patch.object(Path, "open", spy_open), \
                mock.patch.object(team, "REPLACE_RETRY_S", 30.0):
            code, out = self.run_main(team, "roster", "add", "--team", "Orchard", "--repo", str(self.repo),
                                      "--name", "Orchard : Worker C", "--ref", "c0c0c0")
        self.assertEqual(code, 0, out)
        self.assertEqual(len(calls), 3)
        self.assertEqual(opened, [])                                    # never written in place
        self.assertEqual(self.guard()["seq"], self.events()[-1]["seq"])

    def test_guard_write_failure_fails_closed(self):
        self.roll_call()
        old_seq = self.guard()["seq"]
        team = load_team("team_fail_closed")
        with mock.patch.object(team.os, "replace", side_effect=PermissionError(13, "held")):
            code, out = self.run_main(team, "roster", "remove", "--team", "Orchard", "--repo", str(self.repo),
                                      "--name", WB)
        self.assertEqual(code, 1, out)
        self.assertIn("FAIL  guard  guard.json not rewritten (", out)
        self.assertIn("the next locked call rebuilds it", out)
        self.assertEqual(self.guard()["seq"], old_seq)                  # stale, and its seq says so
        self.assertGreater(self.events()[-1]["seq"], old_seq)
        self.assertEqual(list(self.folder.glob("*.tmp")), [])

    def test_two_pes_running_init_at_once_one_is_refused(self):
        self.register("bbbbbbbbbbbb")
        env = dict(os.environ, GENPROMPT_HOME=str(self.home), PYTHONDONTWRITEBYTECODE="1")
        procs = [subprocess.Popen([sys.executable, "-c", INIT_RACE, str(TEAM_PY), str(self.repo), nonce], env=env)
                 for nonce in (NONCE, "bbbbbbbbbbbb")]
        codes = sorted(p.wait(timeout=120) for p in procs)
        self.assertEqual(codes, [0, 3])
        inits = [e for e in self.events() if e["ev"] == "init"]
        self.assertEqual(len(inits), 1)

    def test_a_line_missing_its_kind_fields_is_damaged_not_a_crash(self):
        self.roll_call()
        with (self.folder / "events.jsonl").open("a", encoding="utf-8") as h:
            h.write('{"v":1,"seq":5,"ts":"2026-11-30T08:00:00Z","tz":"+02:00","ev":"roster","by":"pe"}\n')
            h.write('{"v":1,"seq":"6","ts":"2026-11-30T08:00:00Z","tz":"+02:00","ev":"tick","by":"tool"}\n')
        code, out = self.t("roster", "show")
        self.assertEqual(code, 1, out)
        self.assertIn("WARN  state  line 5 unreadable, skipped", out)
        self.assertIn("WARN  state  line 6 unreadable, skipped", out)
        code, out = self.t("status")
        self.assertEqual(code, 1, out)
        self.assertIn("| Session |", out)

    def test_init_refused_when_the_nonces_team_is_stopped(self):
        self.assertEqual(self.init()[0], 0)
        self.assertEqual(self.t("stop", "--reason", "owner")[0], 0)
        code, out = self.init()
        self.assertEqual(code, 3, out)
        self.assertIn("type the command again", out)

    def test_init_refused_for_an_old_registration_with_no_team(self):
        reg = self.register("eeeeeeeeeeee")
        data = json.loads(reg.read_text(encoding="utf-8"))
        data["registered_at"] = "2026-11-20T08:00:00Z"                  # 10 days before the clock
        reg.write_text(json.dumps(data), encoding="utf-8")
        code, out = self.init(nonce="eeeeeeeeeeee")
        self.assertEqual(code, 3, out)
        self.assertIn("older than 7 days", out)
        self.assertFalse(self.folder.exists())

    def test_slug_keeps_accented_letters_and_hashes_lost_ones(self):
        team = load_team("team_slug")
        self.assertEqual(team.slugify("Équipe"), "equipe")
        self.assertEqual(team.slugify("Équipe Été"), "equipe-ete")
        self.assertRegex(team.slugify("Bjørn"), r"^bj-rn-[0-9a-f]{8}$")     # ø has no ASCII form
        self.assertNotEqual(team.slugify("Bjørn"), team.slugify("Bjrn"))
        self.assertRegex(team.slugify("チーム"), r"^team-[0-9a-f]{8}$")


class TeamFailedTwice(Scenario):
    def test_status_flags_a_unit_that_failed_twice(self):
        self.send()
        self.at(10)
        self.report(status="partial")
        self.at(20)
        self.send()
        self.at(30)
        self.report(status="blocked")
        code, out = self.t("status")
        self.assertIn("Failed twice: OR-03 (partial 10:10, blocked 10:30): do not send it again unchanged; use "
                      ":investigate, another worker, or ask the owner", out)


if __name__ == "__main__":
    unittest.main()
