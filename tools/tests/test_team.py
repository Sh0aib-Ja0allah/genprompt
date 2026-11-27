"""tools/team.py: team state, roster and the owner's yes, the guard's snapshot (BU-03), and the
subcommands, tables and estimates built on them (BU-04). Every write goes to a temporary
GENPROMPT_HOME; every team, session and repo name here is made up."""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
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


def load_team(name: str = "team_under_test"):
    spec = importlib.util.spec_from_file_location(name, TEAM_PY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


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
        return run_tool(TEAM_PY, args[0], "--team", team, "--repo", str(self.repo), *args[1:],
                        home=self.home)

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
        self.assertEqual(code, 3, out)
        self.assertIn("is led by another Prompt Engineer session", out)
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
import importlib.util, io, contextlib, sys
spec = importlib.util.spec_from_file_location("team_writer", sys.argv[1])
team = importlib.util.module_from_spec(spec); spec.loader.exec_module(team)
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
            self.assertEqual(team.read_guard(path), {"v": 1})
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
        folder = self.home / "teams" / "quipe@shop-api"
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


if __name__ == "__main__":
    unittest.main()
