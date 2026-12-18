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
TURNS = load_team("team_turns")          # the hook's half of the witness, as gp_hook.py calls it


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

    def typed(self, text: str) -> None:
        """What the hook keeps when the owner types `text` in the Prompt Engineer's chat (R-C190c M-1): the
        prompt, with guard.json's seq, only while a question waits."""
        g = self.guard()
        lapsed = g.get("yes_until") is not None and TURNS.epoch(g["yes_until"]) <= TURNS.now()[0]
        if not (g.get("stopped") or g.get("paused")) and (g.get("waiting") or lapsed):
            TURNS.record_owner_turn(self.folder, g["seq"], text)

    def answer(self, qid: str, choice: int, words: str, typed: str | None = None) -> tuple[int, str]:
        """The owner types his answer (or `typed`), then `decide answer` records `words` from it."""
        self.typed(words if typed is None else typed)
        return self.t("decide", "answer", "--qid", qid, "--choice", str(choice + 1), "--words", words)

    def go(self, names: str, words: str) -> tuple[int, str]:
        """The owner types his yes on the roster, then `roster yes` records it (C-190e)."""
        self.typed(words)
        return self.t("roster", "yes", "--names", names, "--words", words)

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
        code, out = self.go(f"{WA},{WB}", "go")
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
        self.go(WB, "go")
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
        self.go(WB, "go")
        code, out = self.t("roster", "seen", "--name", WB, "--ref", "d4e5f6", "--model", "Claude Haiku 5.5")
        self.assertEqual(code, 0, out)
        wb = next(r for r in self.guard()["roster"] if r["name"] == WB)
        self.assertEqual(wb["state"], "held")                       # the guard sends only to confirmed
        code, out = self.t("status")
        self.assertIn(f"| {WB} | held: model Claude Haiku 5.5 on the hold list |", out)
        self.go(WB, "keep it")
        self.assertEqual(next(r for r in self.guard()["roster"] if r["name"] == WB)["state"], "confirmed")

    def test_confirm_again_needs_the_owners_words(self):
        self.roll_call()
        self.go(WB, "go")
        self.t("roster", "seen", "--name", WB, "--ref", "0c9b8a")
        code, out = self.t("roster", "yes", "--names", WB)
        self.assertEqual(code, 2, out)
        self.assertEqual({r["name"]: r["state"] for r in self.guard()["roster"]}[WB], "confirm_again")
        code, out = self.go(WB, "yes, the new B")
        self.assertEqual(code, 0, out)
        entry = {r["name"]: r for r in self.guard()["roster"]}[WB]
        self.assertEqual((entry["ref"], entry["state"]), ("0c9b8a", "confirmed"))

    def test_unreachable_then_seen_with_same_ref_is_confirmed_again_without_a_yes(self):
        self.roll_call()
        self.go(WA, "go")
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
        self.typed("go")
        for args in (("roster", "yes", "--names", WA, "--words", "go"),
                     ("roster", "seen", "--name", WA, "--ref", "eeeeee"),
                     ("roster", "remove", "--name", WB)):
            self.assertEqual(self.t(*args)[0], 0)
            g = self.guard()
            seqs.append(g["seq"])
            self.assertEqual(list(g), ["v", "team", "slug", "key", "repo_path", "pe_name", "pe_nonce",
                                       "stopped", "paused", "waiting", "yes_until", "last_event", "seq", "roster"])
        self.assertEqual(seqs, sorted(seqs))
        self.assertEqual(seqs[-1], self.events()[-1]["seq"])
        self.assertEqual(list(self.folder.glob("*.tmp")), [])
        self.assertFalse((self.folder / "events.lock").exists())


class TeamGuardContract(TeamCase):
    def test_guard_json_schema(self):
        # The fixture Worker A's hook tests load must stay what team.py writes, key for key.
        fixture = json.loads((TF / "guard.json").read_text(encoding="utf-8"))
        self.roll_call()
        self.go(WA, "go")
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
def slow_roster_read(*a, **k):          # a slow disk: widens the read-to-write window (BU-26 S-3)
    out = real(*a, **k)
    time.sleep(0.02)
    return out
team.read_events = slow_roster_read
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
        self.assertEqual(self.go(WA, "go")[0], 0)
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
BARE = LINT_PASS.read_text(encoding="utf-8").split("\n", 1)[1]        # a clean prompt, no team block
BODY = BARE.replace("OUT OF SCOPE:", "TEAM, IN A SHARED TREE\nYou are \"Orchard : Worker A\" of 2 "
                    "sessions.\n(the block of section 4.28)\nBase: HEAD, when this was sent.\n\nOUT OF SCOPE:")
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

    def archive(self, slug: str, body: str = BODY, letters: str = "D") -> tuple[int, str]:
        parts = {"key": "shop-api", "repo": "shop api", "path": self.repo.as_posix(), "date": "2026-11-30",
                 "archetype": letters, "follows": "-", "slug": slug, "task": f"Slice {slug}", "flags": "-",
                 "via": "cwd", "lock": "accepted", "body": body}
        src = self.tmp / f"{slug}.json"
        src.write_text(json.dumps(parts), encoding="utf-8")
        code, out = run_tool(ROOT / "tools" / "archive.py", str(src), home=self.home)
        return code, f"2026-11-30-{'slice' if letters == 'D' else 'approve'}-{slug}.md"

    def build(self) -> None:
        git(self.repo, "init", "-q", "--template=")         # no sample hooks: fewer files to copy
        (self.repo / "CLAUDE.md").write_text("# shop api\n", encoding="utf-8")   # a contract (1.11.1)
        git(self.repo, "add", "CLAUDE.md")
        self.base = self.commit("README.md", "base")
        self.at(0)
        self.roll_call()
        self.assertEqual(self.go(f"{WA},{WB}", "go")[0], 0)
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
            unittest.addModuleCleanup(_IN_PROCESS.pop, "scenario", None)   # the next module builds its own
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
        self.assertEqual(proc.stderr.splitlines()[0], f"TO  {WA} [a1b2c3]")
        self.assertEqual([ln[:4] for ln in proc.stderr.splitlines()], ["TO  ", "RECO", "NEXT"])   # 1.11.1
        self.assertNotIn("TO  ", proc.stdout)

    def test_refuses_a_second_send_of_a_delivered_unit_without_again(self):
        self.send()
        proc = self.msg()
        self.assertEqual(proc.returncode, 3)
        self.assertIn("has no report: add --again", proc.stdout)
        self.assertEqual(self.msg("--again").returncode, 0)


class TeamBuiltIsNotSent(Scenario):
    """1.11.1 (CP18e H5, items 8 and 9): on Haiku the Prompt Engineer ran `team.py message` three times,
    made no SendMessage call and said "All three prompts are sent." `message` only builds the text: its
    output ends with the one call still to make, it says the unit is NOT SENT, and the state keeps a
    pending send that only `sent` clears, so the tables and `pending` show it until then."""

    Z = "Orchard : Worker Z"

    def combined(self, *extra: str, to: str = WA) -> subprocess.CompletedProcess:
        env = dict(os.environ, GENPROMPT_HOME=str(self.home), PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
        return subprocess.run([sys.executable, str(TEAM_PY), "message", "--team", "Orchard", "--repo", str(self.repo),
                               "--unit", "OR-03", "--to", to, "--file", self.file, *extra],
                              env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8",
                              check=False)

    def test_the_output_ends_with_the_send_to_make(self):
        proc = self.combined()
        self.assertEqual(proc.returncode, 0, proc.stdout)
        lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
        self.assertEqual(lines[-1], f'NEXT      SendMessage to "{WA} [a1b2c3]", message: the text above, from its '
                                    f'line "genprompt prompt {self.file} for shop-api (paste-equivalent)" to its last '
                                    'line, unchanged')
        self.assertTrue(lines[-2].startswith(f"RECORDED, NOT SENT  OR-03: nothing has reached {WA} yet."), lines[-2])
        self.assertIn(f'team.py sent --unit OR-03 --to "{WA} [a1b2c3]" --file {self.file} --result delivered',
                      lines[-2])

    def test_message_records_a_pending_send_that_only_sent_clears(self):
        code, out = self.t("message", "--unit", "OR-03", "--to", WA, "--file", self.file)
        self.assertEqual(code, 0, out)
        self.assertEqual([e["ev"] for e in self.events()][-1], "built")
        code, out = self.t("pending")
        self.assertEqual(code, 3, out)
        self.assertEqual(out, f"PENDING   OR-03 -> {WA} [a1b2c3]  ({self.file}), built 10:00: NOT SENT\n"
                              f'NEXT      SendMessage to "{WA} [a1b2c3]" with what `team.py message --unit OR-03 '
                              f'--to "{WA}" --file {self.file}` prints, then team.py sent\n')
        code, out = self.t("status")
        self.assertIn(f"| {WA} | NOT SENT: OR-03 (built 10:00, no SendMessage yet) |", out)
        self.assertIn(f"Faster: send OR-03 to {WA}: built at 10:00, never sent", out)
        self.send()
        code, out = self.t("pending")
        self.assertEqual((code, out), (0, "PENDING   none\n"))
        self.assertNotIn("NOT SENT", self.t("status")[1])

    def test_a_pending_send_ends_with_any_recorded_send_a_removal_or_a_stop(self):
        # R-t L1: nothing a future Stop hook reads may hold a turn for a send that can no longer be made
        def built() -> None:
            self.assertEqual(self.t("message", "--unit", "OR-03", "--to", WA, "--file", self.file)[0], 0)
            self.assertEqual(self.t("pending")[0], 3)

        built()
        self.send(result="refused")
        self.assertEqual(self.t("pending"), (0, "PENDING   none\n"))
        built()
        team, ev = load_team("team_pending"), self.events()
        for reason in ("pause", "owner"):
            with self.subTest(stop=reason):
                stop = dict(ev[-1], seq=ev[-1]["seq"] + 1, ev="stop", reason=reason)
                self.assertEqual(team.pending_sends(team.fold([*ev, stop])), [])
        self.assertEqual(self.t("roster", "remove", "--name", WA)[0], 0)
        self.assertEqual(self.t("pending"), (0, "PENDING   none\n"))

    def test_a_send_built_on_an_earlier_day_gets_its_faster_line(self):
        # R-t L3: the stamp of an earlier day is `Nov 30 10:00`, with spaces
        self.t("message", "--unit", "OR-03", "--to", WA, "--file", self.file)
        team = load_team("team_pending")
        st = team.fold(self.events())
        t, tz = os.environ["GENPROMPT_TEAM_CLOCK"].split(",")
        srows = team.session_rows(st, float(t) + 86400, tz)
        self.assertIn([WA, "NOT SENT: OR-03 (built Nov 30 10:00, no SendMessage yet)"], [r[:2] for r in srows])
        self.assertEqual(team.faster_line(st, srows), f"Faster: send OR-03 to {WA}: built at Nov 30 10:00, never sent")

    def test_stderr_is_utf8_like_stdout(self):
        # R-t nit: the address and NEXT lines go to stderr; a cp1252 console must not turn them into errors
        streams = [io.TextIOWrapper(io.BytesIO(), encoding="cp1252") for _ in range(2)]
        with mock.patch.object(sys, "stdout", streams[0]), mock.patch.object(sys, "stderr", streams[1]), \
                mock.patch.dict(os.environ, {"GENPROMPT_HOME": str(self.home)}):
            load_team("team_utf8").main(["pending", "--team", "Orchard", "--repo", str(self.repo)])
        self.assertEqual([x.encoding for x in streams], ["utf-8", "utf-8"])

    def test_built_is_a_known_event_with_its_fields(self):
        # R-t L2: a `built` line without its fields is damaged, as for every other kind
        team = load_team("team_pending")
        self.assertIn("built", team.EVENT_KINDS)
        self.assertEqual(team.KIND_FIELDS["built"], ("unit", "to", "file"))
        line = {"v": 1, "seq": 1, "ts": "2026-11-30T08:00:00Z", "tz": "+02:00", "ev": "built", "by": "pe"}
        self.assertFalse(team.well_formed(dict(line, unit="OR-03", to=WA)))
        self.assertTrue(team.well_formed(dict(line, unit="OR-03", to=WA, file=self.file)))

    def test_a_dry_run_records_nothing(self):
        before = (self.folder / "events.jsonl").read_bytes()
        code, out = self.t("message", "--unit", "OR-03", "--to", WA, "--file", self.file, "--dry-run")
        self.assertEqual(code, 0, out)
        self.assertEqual((self.folder / "events.jsonl").read_bytes(), before)
        self.assertEqual(self.t("pending")[0], 0)

    def test_the_hook_can_read_what_is_pending(self):
        self.t("message", "--unit", "OR-03", "--to", WA, "--file", self.file)
        team = load_team("team_pending")
        st = team.fold(team.read_events(self.folder)[0])
        self.assertEqual(team.pending_sends(st), [("OR-03", f"{WA} [a1b2c3]", self.file)])

    def test_off_roster_send_ends_with_the_owner_question(self):
        # CP18e N2: a paragraph followed the question; team.py's refusal now ends with it, and says so
        code, out = self.t("message", "--unit", "OR-03", "--to", self.Z, "--file", self.file)
        self.assertEqual(code, 3, out)
        lines = out.splitlines()
        self.assertEqual(lines[-1], f'"{self.Z}" is not on the roster. Add it as a worker? 1. No, send nothing '
                                    "(recommended) 2. Yes: roster add, the roll call, then your go")
        self.assertEqual(lines[-2], "END       record it with decide ask --class owner, then end your reply with the "
                                    "next line as it stands; write nothing after it")
        self.assertEqual(lines[0], f"REFUSED {self.Z} is not on the roster: send nothing")

    def test_decide_ask_of_the_off_roster_question_ends_with_it(self):
        q = f'"{self.Z}" is not on the roster. Add it as a worker?'
        code, out = self.t("decide", "ask", "--qid", "Q-Z", "--question", q, "--options",
                           "No, send nothing|Yes: roster add, the roll call, then your go", "--recommended", "1",
                           "--source", "plan", "--class", "owner")
        self.assertEqual(code, 0, out)
        lines = out.splitlines()
        self.assertEqual(lines[-1], f"{q} 1. No, send nothing (recommended) 2. Yes: roster add, the roll call, "
                                    "then your go")
        self.assertTrue(lines[-2].startswith("END       "), lines[-2])


class TeamOnboardFirst(Scenario):
    """1.11.1 (item 12, CP18d H14 informs): a repo with no contract file gets :onboard as the team's first
    unit. The tool enforces it: while the team has no unit, `queue add` refuses any but an onboard one."""

    def no_contract(self, units: bool = False) -> None:
        """The repo without its contract file; unless `units`, a new team on it with no unit queued yet."""
        (self.repo / "CLAUDE.md").unlink()
        if not units:
            shutil.rmtree(self.folder)
            self.roll_call()
            self.assertEqual(self.go(f"{WA},{WB}", "go")[0], 0)

    def add(self, unit: str, *extra: str, worker: str = WB) -> tuple[int, str]:
        return self.t("queue", "add", "--unit", unit, "--worker", worker, "--size", "Focused", "--title", unit, *extra)

    def test_without_a_contract_file_the_first_unit_must_be_onboard(self):
        self.no_contract()
        code, out = self.add("OR-09")
        self.assertEqual(code, 3, out)
        self.assertIn("REFUSED OR-09: the repo has no contract file (CLAUDE.md, .claude/CLAUDE.md or AGENTS.md), "
                      "so the team's first unit is :onboard", out)
        self.assertIn("--skill onboard", out)
        code, out = self.add("ON-1", "--skill", "/genprompt:onboard")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.add("OR-09")[0], 0)
        st = load_team("team_onboard").fold(self.events())
        self.assertEqual(st["order"], ["ON-1", "OR-09"])
        self.assertEqual(st["units"]["ON-1"]["skill"], "onboard")

    def test_a_running_team_is_not_refused_mid_run(self):
        # R-t M3: a team that already has units goes on when the contract file goes away mid-run
        self.no_contract(units=True)
        self.assertEqual(self.add("OR-09")[0], 0)
        code, out = self.add("ON-1", "--skill", "onboard")
        self.assertEqual(code, 0, out)
        st = load_team("team_onboard").fold(self.events())
        self.assertEqual(st["order"][0], "ON-1")                    # planned first, ahead of the older units
        code, out = self.t("queue", "next", "--worker", WB)
        self.assertTrue(out.startswith("NEXT      ON-1"), out)

    def test_any_contract_file_lifts_the_rule(self):
        self.no_contract()
        for i, path in enumerate(("AGENTS.md", ".claude/CLAUDE.md", "CLAUDE.md")):
            f = self.repo / path
            f.parent.mkdir(exist_ok=True)
            f.write_text("x\n", encoding="utf-8")
            with self.subTest(path=path):
                self.assertEqual(self.add(f"OR-3{i}")[0], 0)
            f.unlink()

    def test_init_says_onboard_comes_first(self):
        (self.repo / "CLAUDE.md").unlink()
        shutil.rmtree(self.folder)
        code, out = self.init()
        self.assertEqual(code, 0, out)
        self.assertIn("CONTRACT  none at the repo root: the team's first unit is :onboard "
                      "(queue add --skill onboard)", out)


class TeamPromptForm(Scenario):
    """1.9.0: a send whose prompt carries neither the team block (§4.28) nor the short form (§4.29)
    is refused, because a worker without either does not know its lane, its neighbours or where to
    report."""

    def message(self, file: str, unit: str = "OR-04", to: str = WA) -> tuple[int, str]:
        return self.t("message", "--unit", unit, "--to", to, "--file", file)

    def ruling(self, slug: str, *head: str, last: str = "Start with item 1 now.", letters: str = "E") -> str:
        body = BARE.split("````text\n")[0] + "````text\n" + "\n".join(
            (*head, "Repo: /srv/repos/lint-demo, branch main.", "1. APPROVED: keep the old route.",
             "Report one GENPROMPT-REPORT line.", last)) + "\n````\n" + BARE.split("\n````\n")[1]
        code, name = self.archive(slug, body, letters)
        self.assertEqual(code, 0, name)
        return name if letters == "E" else next((self.home / "generated-prompts" / "shop-api").glob(f"*-{slug}.md")).name

    def refused(self, file: str, why: str, *add: str, **to: str) -> None:
        code, out = self.message(file, **to)
        self.assertEqual((code, out), (3, f"REFUSED {file}: {why}\nADD     " + "\n        ".join(add)
                                       + "\nTHEN    archive it again with --replace, and repeat this call\n"))

    LOST = f"{WA} would not know its lane, its neighbours, the STOP files or where to report"
    FULL = f'what `team.py block --unit OR-04 --to "{WA}"` prints, before its stop-list'

    def test_a_full_prompt_without_the_block_is_refused_with_one_fix(self):
        self.send()
        code, bare = self.archive("no-team-block", BARE)
        self.refused(bare, f"it has no team block (§4.28): {self.LOST}", self.FULL)
        # R-C190 M-4: the two lines of a short ruling never turn a new unit's prompt into one
        for i, top in enumerate((f"Parent: {self.file}\nEverything else in the parent stands.",
                                 "This unit follows OR-03. Leave all other files as they stand.",
                                 "Run all tests on the stand-alone build first.")):
            code, name = self.archive(f"dressed-{i}", BARE.replace("NOW: ", top + "\nNOW: "))
            self.refused(name, f"it has no team block (§4.28): {self.LOST}", self.FULL)

    def test_a_ruling_that_drops_the_rest_is_refused_with_both_fixes(self):
        self.send()
        why = f"it has no team block (§4.28) and does not say that its parent stands (§4.29): {self.LOST}"
        stands = "`Everything else in the parent stands.`"
        self.refused(self.ruling("named", f"GO on OR-03 ({self.file})."), why, self.FULL,
                     f"or, in its first lines, {stands}")
        for i, line in enumerate(("GO ahead.", "Leave the other files as they stand.", "Use the stand-alone build.",
                                  "The header stands above the form.")):
            self.refused(self.ruling(f"unnamed-{i}", line), why, self.FULL,
                         f"or, in its first lines, `Parent: {self.file}` (its last prompt) and {stands}")

    def test_a_ruling_needs_a_session_that_has_had_the_block(self):
        code, bare = self.archive("bare-parent", BARE)
        with_block, self.file = self.file, bare
        self.send()                                                  # sent past `message`, or before 1.9.0
        file = self.ruling("early", f"Parent: {bare}", "Everything else in the parent stands.")
        self.refused(file, f"{WA} has never been sent the team block, so a ruling has nothing to lean on", self.FULL)
        self.file = with_block
        self.send("OR-04")
        self.assertEqual(self.message(file, unit="OR-03")[0], 3, "in flight, as ever")
        code, out = self.t("message", "--unit", "OR-03", "--to", WA, "--file", file, "--again")
        self.assertEqual(code, 0, out)

    def test_another_sessions_block_or_a_bare_heading_is_refused(self):
        # R-C190 S-5: Worker B read "You are Worker A", on A's lane
        fix = f'in its place what `team.py block --unit OR-05 --to "{WB}"` prints, before its stop-list'
        self.refused(self.file, f'its team block was printed for "{WA}"', fix, unit="OR-05", to=WB)
        code, head = self.archive("heading", BARE.replace("OUT OF SCOPE:", "TEAM, IN A SHARED TREE\nOUT OF SCOPE:"))
        self.refused(head, "its team block is only a heading, with no `You are` or no `Base:` line", fix,
                     unit="OR-05", to=WB)

    def test_the_team_block_passes(self):
        self.assertEqual(self.message(self.file)[0], 0)

    def test_honest_short_forms_pass(self):
        self.send()
        for slug, *head in (
                # §4.29's template
                ("form-a", f"Parent: {self.file}", "Everything else in the parent stands: anchor, gates."),
                # other honest ways to say it: by file, by unit id, by neither
                ("form-b", f"A change to {self.file}: one limit. Everything else stands."),
                ("form-c", "One more limit for OR-03. All stands."),
                ("form-e", "A ruling for both workers on the rate", "limit. Everything else,",
                 "the earlier rulings included, stands."),
                # §4.31, a series unit
                ("form-d", f"Series 2 of the routes run. Root: {self.file}.",
                 "Everything else in the root stands: anchor,", "contract, gates, team block, report address.")):
            code, out = self.message(self.ruling(slug, *head))
            self.assertEqual(code, 0, (slug, out))
            # what `message` passes, the send guard passes too
            self.assertTrue(load_team("team_form").carries_form(out), slug)

    def test_a_picture_is_approved_in_the_owners_words_only(self):
        # R-C190 S-3: "Decided by the Prompt Engineer ... APPROVED: the LOOK FIRST picture" went out
        look = ("LOOK FIRST: before you change the real screen, show me a picture.\n- Reference: none given.\n"
                "- The approved picture is the acceptance reference.\n\nOUT OF SCOPE:")
        code, self.file = self.archive("screen", BODY.replace("OUT OF SCOPE:", look))
        self.assertEqual(code, 0)
        self.assertEqual(self.t("message", "--unit", "OR-03", "--to", WA, "--file", self.file)[0], 0)
        head = ("Parent: " + self.file, "Everything else in the parent stands.")
        verdict = "2. APPROVED: the LOOK FIRST picture. Build the real screen."
        self.assertEqual(self.message(self.ruling("no-look-yet", "All stands.", verdict))[0], 3)
        self.send()
        pe = self.ruling("pe-says-yes", *head, "Decided by the Prompt Engineer at 10:05.", verdict)
        code, out = self.message(pe)
        self.assertEqual(code, 3, out)
        self.assertIn("it calls a LOOK FIRST picture approved, and no prompt of OR-04 quotes the owner's recorded yes "
                      "on OR-04's picture, given after its last LOOK FIRST: the yes is his alone (§4.32)", out)
        self.assertIn("ADD     his answer to `decide ask --class look --unit OR-04`, as `decide answer` recorded it: "
                      "OWNER'S WORDS (<when>, in the Prompt Engineer chat, asked \"<the question that showed the "
                      "picture>\"): \"<verbatim>\"", out)
        self.assertEqual(self.t("message", "--unit", "OR-03", "--to", WA, "--file", self.file, "--again")[0], 0,
                         "the block's own line about the approved picture is no approval")
        yes = self.ruling("owner-says-yes", *head, self.ASKED, '"yes, build it"', "", verdict)
        self.assertEqual(self.message(yes)[0], 3, "R-C190b S-4: the form alone, with no answer of his recorded")
        self.owner_said("Q-1", "Is this picture right?", "yes, build it", unit="OR-04")
        self.assertEqual(self.message(yes)[0], 0)
        _f, self.file = self.file, yes
        self.send("OR-04")
        later = self.ruling("later", *head, "2. The approved picture stays as it is.")
        self.assertEqual(self.t("message", "--unit", "OR-04", "--to", WA, "--file", later, "--again")[0], 0,
                         "his words have reached this unit")

    def test_a_labelled_look_first_is_still_a_look_first(self):
        # 1.11.1 (redesign audit): every redesign prompt since 1.9.0 labels its look step
        # `PART B, LOOK FIRST:`, which the line-start match missed, so an "approved" claim went out
        for i, label in enumerate(("PART B, LOOK FIRST:", "PART 2, LOOK FIRST (the screen):")):
            with self.subTest(label=label):
                look = self.LOOK.format("real").replace("LOOK FIRST:", label)
                code, first = self.archive(f"labelled-{i}", BODY.replace("OUT OF SCOPE:", look))
                self.assertEqual(code, 0)
                self.file = first
                self.send()
                pe = self.ruling(f"pe-yes-{i}", f"Parent: {first}", "Everything else in the parent stands.",
                                 "Decided by the Prompt Engineer at 10:05.",
                                 "2. APPROVED: the LOOK FIRST picture. Build the real screen.")
                code, out = self.t("message", "--unit", "OR-03", "--to", WA, "--file", pe, "--again")
                self.assertEqual(code, 3, out)
                self.assertIn("it calls a LOOK FIRST picture approved", out)

    LOOK = ("LOOK FIRST: before you change the {} screen, show me a picture.\n- Reference: none given.\n"
            "- The approved picture is the acceptance reference.\n\nOUT OF SCOPE:")
    ASKED = 'OWNER\'S WORDS (2026-11-30 10:20, in the Prompt Engineer chat, asked "Is this picture right?"):'

    def owner_said(self, qid: str, question: str, words: str, choice: int = 0, unit: str = "OR-03") -> None:
        self.assertEqual(self.t("decide", "ask", "--qid", qid, "--class", "look", "--unit", unit)[0], 0)
        self.assertEqual(self.answer(qid, choice, words)[0], 0)

    def test_one_picture_yes_does_not_approve_the_next(self):
        # R-C190b S-3: the owner's yes on OR-03's picture let the Prompt Engineer approve OR-04's
        code, one = self.archive("screen-one", BODY.replace("OUT OF SCOPE:", self.LOOK.format("login")))
        self.file = one
        self.send()
        self.owner_said("Q-1", "Is this picture right?", "yes, build it")
        yes = self.ruling("owner-yes-one", f"Parent: {one}", "Everything else in the parent stands.", self.ASKED,
                          '"yes, build it"', "", "2. APPROVED: the LOOK FIRST picture. Build the real screen.")
        self.assertEqual(self.t("message", "--unit", "OR-03", "--to", WA, "--file", yes, "--again")[0], 0)
        self.file = yes
        self.send()
        code, two = self.archive("screen-two", BODY.replace("OUT OF SCOPE:", self.LOOK.format("checkout")))
        self.file = two
        self.send("OR-04")
        pe = self.ruling("pe-yes-two", f"Parent: {two}", "Everything else in the parent stands.",
                         "Decided by the Prompt Engineer at 11:05.",
                         "2. APPROVED: the LOOK FIRST picture of the checkout screen. Build it.")
        code, out = self.t("message", "--unit", "OR-04", "--to", WA, "--file", pe, "--again")
        self.assertEqual(code, 3, out)
        self.assertIn("approved, and no prompt of OR-04 quotes the owner's recorded yes on OR-04's picture", out)
        # his yes on the earlier picture, quoted again, is still not his yes on this one
        old = self.ruling("old-yes-two", f"Parent: {two}", "Everything else in the parent stands.", self.ASKED,
                          '"yes, build it"', "", "2. APPROVED: the LOOK FIRST picture of the checkout screen. Build it.")
        self.assertEqual(self.t("message", "--unit", "OR-04", "--to", WA, "--file", old, "--again")[0], 3)
        self.owner_said("Q-2", "Is the checkout picture right?", "no, the button is wrong", choice=1, unit="OR-04")
        no = self.ruling("no-two", f"Parent: {two}", "Everything else in the parent stands.", self.ASKED,
                         '"no, the button is wrong"', "", "2. APPROVED: the LOOK FIRST picture of the checkout screen.")
        self.assertEqual(self.t("message", "--unit", "OR-04", "--to", WA, "--file", no, "--again")[0], 3, "his no")

    def test_a_session_under_a_new_ref_has_not_had_the_block(self):
        # R-C190b S-2: a session replaced under the same name counted as briefed
        self.send()
        self.t("roster", "seen", "--name", WA, "--ref", "0f0f0f")
        self.assertEqual(self.go(WA, "yes, the new A")[0], 0)
        ruling = self.ruling("after-restart", f"Parent: {self.file}", "Everything else in the parent stands.")
        self.refused(ruling, f"{WA} has never been sent the team block, so a ruling has nothing to lean on", self.FULL)
        self.send(ref="0f0f0f")
        self.assertEqual(self.message(ruling)[0], 0, "the new process has had it now")

    def test_new_work_under_a_ruling_letter_is_not_short(self):
        # R-C190b N-4: a slice's body archived as E, and a next unit (J+D), went out short
        self.send()
        top = f"Parent: {self.file}\nEverything else in the parent stands.\nNOW: "
        for slug, letters in (("slice-as-e", "E"), ("next-as-j", "J+D")):
            code, _name = self.archive(slug, BARE.replace("NOW: ", top, 1), letters)
            self.assertEqual(code, 0, slug)
            name = next((self.home / "generated-prompts" / "shop-api").glob(f"*-{slug}.md")).name
            self.refused(name, f"it has no team block (§4.28): {self.LOST}", self.FULL)
        short = self.ruling("next-short", f"Parent: {self.file}", "Everything else in the parent stands.", letters="J+D")
        self.refused(short, f"it has no team block (§4.28): {self.LOST}", self.FULL)
        self.assertEqual(self.message(self.ruling("e-short", f"Parent: {self.file}",
                                                  "Everything else in the parent stands."))[0], 0, "a ruling still may")

    def test_a_send_recorded_without_the_form_says_so(self):
        # a message sent past `team.py message` (read from the file by hand) is recorded, not hidden
        code, bare = self.archive("by-hand", BARE)
        code, out = self.t("sent", "--unit", "OR-04", "--to", f"{WA} [a1b2c3]", "--file", bare, "--result", "delivered")
        self.assertEqual(code, 0, out)
        self.assertIn(f"WARN  form   {bare} went out, but it has no team block (§4.28): {self.LOST}. Its next prompt "
                      "must carry the block: build it with team.py message", out)
        self.assertNotIn("block", [e for e in self.events() if e["ev"] == "sent"][-1])
        code, out = self.t("sent", "--unit", "OR-03", "--to", f"{WA} [a1b2c3]", "--file", self.file,
                           "--result", "delivered")
        self.assertNotIn("WARN", out)


class TeamBlock(Scenario):
    """`team.py block`: §4.28 with its slots filled, so the right prompt is also the cheapest one."""

    def block(self, unit: str = "OR-03", to: str = WA) -> str:
        code, out = self.t("block", "--unit", unit, "--to", to)
        self.assertEqual(code, 0, out)
        return out

    def test_it_fills_every_slot_from_the_team_state(self):
        self.send("OR-03")
        out = self.block("OR-05", WB)
        self.assertTrue(out.startswith(f'TEAM, IN A SHARED TREE\nYou are "{WB}" of 2 sessions working in this '
                                       "repository at once.\n| Session | Lane (owned paths) | Unit now |\n"
                                       f"| {WA} | api/** | OR-03 |\n| {WB}  ◀ you | web/** | OR-05 |\n"), out)
        self.assertIn(f"Base: {self.base} on main. Commits since base that you may build on: none.", out)
        flat = " ".join(out.split())
        self.assertIn(f"`git log --oneline {self.base}..HEAD`", flat)
        self.assertIn(f"`{(self.folder / 'STOP').as_posix()}` and `{(self.home / 'teams' / 'STOP').as_posix()}`", flat)
        self.assertIn(f'go to "{PE}" with SendMessage', flat)
        self.assertNotRegex(out, "<[a-z]", "no slot is left")
        self.assertNotIn("OWNER'S WORDS (", out, "only the owner's own words go there")
        self.assertNotIn("slot with `mkdir", out, "no resource lock, no line about one")
        self.assertEqual([ln for ln in out.splitlines() if len(ln) > 100 and len(ln.split()) > 3], [])

    def test_the_stop_check_is_a_read_never_a_shell_call(self):
        # 1.14.0 (CP23 team haiku, WB.jsonl:59, :66, :70; PL.jsonl:19): "look for" the STOP paths read as a
        # shell check, and the workers ran `ls -la <path>` (once chained with `; echo`). A missing file is what
        # Read reports, so a Read is the whole check, with nothing to run.
        flat = " ".join(self.block().split())
        stop = f"`{(self.folder / 'STOP').as_posix()}` and `{(self.home / 'teams' / 'STOP').as_posix()}`"
        self.assertIn(f"open {stop} with the Read tool, never `ls`, `test` or another shell command", flat)
        self.assertNotIn("look for", flat)

    def test_a_resource_lock_is_named_with_its_path(self):
        self.t("resource", "add", "--name", "gpu", "--slots", "2", "--gate", "npm run render", "--stale-min", "30")
        flat = " ".join(self.block().split())
        folder = (self.home / "teams" / "_resources" / "gpu").as_posix()
        self.assertIn(f'- Before `npm run render`, take a slot with `mkdir "{folder}/slot-1"`, up to `slot-2` (a '
                      "refused mkdir means taken", flat)
        self.assertIn("at most 30 times, then report", flat)

    def test_a_prompt_that_holds_it_is_sent(self):
        # archive.py refuses a temp dir path in a prompt, and this test's home is in one
        block = self.block("OR-04").replace(self.tmp.as_posix(), "/srv/demo")
        code, name = self.archive("with-block", BARE.replace("OUT OF SCOPE:", block + "\nOUT OF SCOPE:"))
        self.assertEqual(code, 0, name)
        code, out = self.t("message", "--unit", "OR-04", "--to", WA, "--file", name)
        self.assertEqual(code, 0, out)

    def test_an_unknown_session_or_unit_is_an_input_error(self):
        self.assertEqual(self.t("block", "--unit", "OR-03", "--to", "Orchard : Worker Z")[0], 2)
        self.assertEqual(self.t("block", "--unit", "OR-77", "--to", WA)[0], 2)


class TeamInterface(Scenario):
    """1.9.0: units that run at once and meet share one INTERFACE. team.py holds its words, so two
    prompts cannot carry two versions."""
    PARTS = ("Names and states: `total_cents`, an integer\nWho writes what: OR-03 the API; OR-05 the page\n"
             "- Load order: the API first; the page prints a dash\n  until it answers\nShared limits: none\n")

    def put(self, text: str = "", *extra: str, units: str = "OR-03,OR-05") -> tuple[int, str]:
        path = self.home / "tmp" / "interface.txt"
        path.parent.mkdir(exist_ok=True)
        path.write_text(text or self.PARTS, encoding="utf-8")
        return self.t("interface", "set", "--id", "C1", "--units", units, "--file", str(path), *extra)

    def show(self) -> str:
        code, out = self.t("interface", "show", "--id", "C1")
        self.assertEqual(code, 0, out)
        return out

    def filed(self, slug: str, extra: str, body: str = BODY) -> str:
        code, name = self.archive(slug, body.replace("OUT OF SCOPE:", extra + "\nOUT OF SCOPE:"))
        self.assertEqual(code, 0, name)
        return name

    def message(self, file: str, unit: str = "OR-03", to: str = WA) -> tuple[int, str]:
        return self.t("message", "--unit", unit, "--to", to, "--file", file, "--again")

    def test_set_prints_one_text_and_both_blocks_hold_it(self):
        code, out = self.put()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.show(), (
            "INTERFACE C1: OR-03 and OR-05 are built at once and meet, so each of their prompts holds these same\n"
            "  words.\n- Names and states: `total_cents`, an integer\n- Who writes what: OR-03 the API; OR-05 the page\n"
            "- Load order: the API first; the page prints a dash until it answers\n- Shared limits: none\n"
            "- If you cannot keep a line, or a line is wrong, stop and report it: the others build on it too.\n"))
        for unit, to in (("OR-03", WA), ("OR-05", WB)):
            self.assertTrue(self.t("block", "--unit", unit, "--to", to)[1].endswith("\n" + self.show()))
        self.assertNotIn("INTERFACE", self.t("block", "--unit", "OR-04", "--to", WA)[1])

    def test_a_missing_part_or_unit_is_an_input_error(self):
        code, out = self.put("Names and states: x\nLoad order:\nShared limits: none\n")
        self.assertEqual(code, 2, out)
        self.assertIn('interface.txt lacks: `Who writes what: …`; `Load order: …` (write "none" where there is none)', out)
        self.assertEqual(self.put(units="OR-03")[0], 2)
        code, out = self.put(units="OR-03,OR-99")
        self.assertEqual((code, "not queued: OR-99" in out), (2, True), out)
        self.assertFalse([e for e in self.events() if e["ev"] == "interface"])

    def test_message_refuses_a_prompt_without_the_recorded_words(self):
        self.put()
        code, out = self.message(self.file)
        self.assertEqual(code, 3, out)
        self.assertEqual(out, (
            f"REFUSED {self.file}: it does not hold interface C1 as `interface set` recorded it: units that meet build on "
            "the same words\nADD     what `team.py interface show --id C1` prints, unchanged, under the team block\n"
            "THEN    archive it again with --replace, and repeat this call\n"))
        self.assertEqual(self.message(self.file, unit="OR-04")[0], 0, "a unit outside it needs none")
        other = self.filed("reworded", self.show().replace("an integer", "a string"))
        self.assertEqual(self.message(other)[0], 3)
        self.assertEqual(self.message(self.filed("same-words", self.show()))[0], 0)
        # wrapped another way, the words are the same
        self.assertEqual(self.message(self.filed("rewrapped", self.show().replace(" the API", "\n  the API")))[0], 0)

    def test_a_changed_interface_names_who_still_has_the_old_words(self):
        self.put()
        self.file = self.filed("with-words", self.show())
        self.send("OR-03")
        self.assertNotIn("Interface C1", self.t("status")[1])
        self.t("status", "--tick")
        code, out = self.put(self.PARTS.replace("an integer", "a string"))
        self.assertEqual(code, 0, out)
        line = f"Interface C1: OR-03 ({WA}) does not have the recorded words: send it a ruling that holds them"
        self.assertIn(line, out)
        self.assertIn(line, self.t("status", "--tick")[1], "a tick is not quiet about it")
        body = BARE.split("````text\n")[0] + "````text\nParent: " + self.file + "\nRepo: /srv/x, branch main.\n"
        tail = ("Everything else in the parent stands.\nReport one GENPROMPT-REPORT line.\nStart with item 1 now.\n````\n"
                + BARE.split("\n````\n")[1])
        code, bare = self.archive("ruling-without", body + tail, "E")
        self.assertEqual(self.message(bare)[0], 3, "a ruling cannot lean on the old copy")
        code, self.file = self.archive("ruling-with", body + self.show() + tail, "E")
        self.assertEqual(self.message(self.file)[0], 0)
        self.send("OR-03")
        self.assertNotIn("Interface C1", self.t("status")[1])
        code, bare2 = self.archive("ruling-after", body + tail, "E")
        self.assertEqual(self.message(bare2)[0], 0, "it holds the recorded words now")

    def test_an_interface_ends_when_its_units_no_longer_meet(self):
        self.put()
        self.assertEqual(self.message(self.file)[0], 3)
        code, out = self.t("interface", "end", "--id", "C1")
        self.assertEqual((code, "INTERFACE C1 ended" in out), (0, True), out)
        self.assertEqual(self.message(self.file)[0], 0)
        self.assertNotIn("INTERFACE", self.t("block", "--unit", "OR-03", "--to", WA)[1])
        self.assertEqual(self.t("interface", "end", "--id", "C1")[0], 2)

    def test_an_interface_cannot_hand_out_the_contract_file(self):
        code, out = self.put(self.PARTS.replace("OR-03 the API", "OR-03 the API and `CLAUDE.md`"))
        self.assertEqual(code, 2, out)
        self.assertIn("interface.txt names CLAUDE.md, the repo's contract file: no unit may write it on an interface's "
                      "word; it needs OWNER'S WORDS", out)
        self.assertFalse([e for e in self.events() if e["ev"] == "interface"])

    def test_the_same_set_twice_writes_nothing(self):
        self.put()
        n = len(self.events())
        code, out = self.put()
        self.assertEqual((code, out), (0, "INTERFACE C1: no change\n"))
        self.assertEqual(len(self.events()), n)
        self.assertEqual(self.put(self.PARTS + "\n", "--dry-run", units="OR-03,OR-04,OR-05")[0], 0)
        self.assertEqual(len(self.events()), n)


class TeamSent(Scenario):
    def test_refused_send_writes_unreachable(self):
        code, out = self.t("sent", "--unit", "OR-03", "--to", f"{WA} [a1b2c3]", "--file", self.file,
                           "--result", "refused", "--error", f"No agent named '{WA} [a1b2c3]' is reachable.")
        self.assertEqual(code, 0, out)
        self.assertEqual({r["name"]: r["state"] for r in self.guard()["roster"]}[WA], "unreachable")

    def test_the_archive_says_whom_the_file_went_to(self):
        # a step the model must remember on every send is the one it forgets, so the tool writes it
        path = self.home / "generated-prompts" / "shop-api" / self.file
        before, at = path.read_text(encoding="utf-8"), path.stat().st_mtime_ns
        self.assertIn(" | flags=- | ", before.splitlines()[0])
        self.send(result="refused")
        self.assertEqual(path.read_text(encoding="utf-8"), before, "nothing went out")
        self.send(result="copy")
        self.assertIn(" | flags=--send --team | via=cwd | lock=accepted | sent=copy", path.read_text(encoding="utf-8"))
        self.send()
        self.send("OR-05", WB, "d4e5f6")
        self.send()
        first, _, rest = path.read_text(encoding="utf-8").partition("\n")
        doc = load_team("team_for_doctor").doctor()
        meta, problems = doc.parse_header(first)
        self.assertEqual((meta["sent"], problems), (f"{WA}, {WB}", []))
        self.assertEqual(rest, before.partition("\n")[2], "only line 1 changes")
        self.assertEqual(path.stat().st_mtime_ns, at, "the estimates read the file's time")
        self.assertEqual(self.t("message", "--unit", "OR-03", "--to", WA, "--file", self.file, "--again")[0], 0)

    def test_the_names_come_from_the_log(self):
        # R-C190 N-2: --replace between two sends rewrites line 1 from the parts file
        path = self.home / "generated-prompts" / "shop-api" / self.file
        plain = path.read_text(encoding="utf-8")
        self.send()
        path.write_text(plain, encoding="utf-8")
        self.send("OR-05", WB, "d4e5f6")
        self.assertIn(f" | sent={WA}, {WB} -->", path.read_text(encoding="utf-8").replace(" | plugin=", " -->", 1))
        # a field of a newer plugin stays, last (1.9.0: doctor only warns about it)
        path.write_text(path.read_text(encoding="utf-8").replace(" -->", " | newer=1 -->", 1), encoding="utf-8")
        self.assertNotIn("WARN  sent", self.t("sent", "--unit", "OR-03", "--to", f"{WA} [a1b2c3]", "--file", self.file,
                                              "--result", "delivered")[1])
        self.assertTrue(path.read_text(encoding="utf-8").partition("\n")[0].endswith(" | newer=1 -->"))
        # a header with a fault in it is left alone, and that is said
        path.write_text(path.read_text(encoding="utf-8").replace("date=2026-11-30", "date=soon", 1), encoding="utf-8")
        code, out = self.t("sent", "--unit", "OR-03", "--to", f"{WA} [a1b2c3]", "--file", self.file, "--result", "copy")
        self.assertIn(f"WARN  sent   line 1 of {self.file} could not be marked; the event log has the send", out)

    def test_a_file_held_open_leaves_the_send_recorded_once(self):
        # R-C190b N-2: Windows refuses os.replace while a reader holds the file; that was a traceback after
        # the `sent` event was written, and a rerun recorded the send twice
        real = os.replace

        def held(src, dst, *a, **k):
            if str(dst).endswith(".md"):
                raise PermissionError(13, "the file is open in another process")
            return real(src, dst, *a, **k)
        with mock.patch("os.replace", held):
            code, out = self.t("sent", "--unit", "OR-03", "--to", f"{WA} [a1b2c3]", "--file", self.file,
                               "--result", "delivered")
        self.assertEqual(code, 0, out)
        self.assertIn(f"WARN  sent   line 1 of {self.file} could not be marked; the event log has the send", out)
        self.assertEqual(len([e for e in self.events() if e["ev"] == "sent"]), 1)
        self.assertEqual(list((self.home / "generated-prompts" / "shop-api").glob("*.tmp")), [], "no temp file left")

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


class TeamPlannerReadsOnly(unittest.TestCase):
    """1.14.0 (CP23 team haiku, PL.jsonl:105-106): the Planner read "You have full read access" as leave to run
    `node -e` on the two defects its prompt named, "a read-only check". A plan reads files and git; it runs
    nothing, so in a shared tree it never executes another lane's half-written files."""

    def test_the_plan_template_runs_no_code(self):
        text = " ".join((ROOT / "archetypes" / "F-plan.md").read_text(encoding="utf-8").split())
        tpl = text[text.index("## Template"):]
        self.assertIn("You have full read access (files and git); you run no code, script or gate, and you write "
                      "only the plan doc.", tpl)


class TeamSettled(Scenario):
    """1.9.0: a report is checked by the call that records it, because a check that is a step of its
    own gets skipped, the more so when it flags honest units because no lane holds a path."""

    def test_a_report_is_verified_in_the_same_call(self):
        self.send()
        code, out = self.report(commits=self.commit("api/login.py", "rate limit"))
        self.assertEqual(code, 0, out)
        self.assertIn("VERIFIED  ok: 1 commits, 1 files, all in lane; the gate figures are still the worker's word\n", out)
        # 1.12.0 (CP20 P.jsonl:637): the next unit as whole calls, not "queue next", which P never ran
        self.assertIn(f'NEXT      OR-04 to "{WA}" in this turn: team.py block --team "Orchard"', out)
        self.assertIn(f'--unit OR-04 --to "{WA}" --file <the archive file\'s bare name> and make the SendMessage its NEXT '
                      'names', out)
        self.assertEqual([e["ev"] for e in self.events()][-2:], ["report", "verified"])
        self.assertIn("NEXT      OR-05", self.t("queue", "next", "--worker", WB)[1], "its dependant is free")

    def test_a_flagged_report_says_how_to_settle_it_and_stays_on_the_status(self):
        self.send()
        code, out = self.report(commits=self.commit("web/login.html", "touches web"))
        self.assertEqual(code, 1, out)
        self.assertIn(f"NEXT      OR-03 is not settled. Send {WA} a fix, against base {self.base}; or, if the lane above "
                      f'is wrong, roster lane --name "{WA}" --lane <paths>, then verify --unit OR-03', out)
        line = f"Not settled: OR-03 ({WA}): verify flagged it; send a fix, or correct the lane and verify it again"
        self.assertIn(line, self.t("status")[1])
        code, out = self.t("roster", "lane", "--name", WA, "--lane", "api/**,web/login.html")
        self.assertEqual(code, 0, out)
        self.assertEqual({r["name"]: r["state"] for r in self.guard()["roster"]}[WA], "confirmed", "the yes stays")
        self.assertEqual(self.t("verify", "--unit", "OR-03")[0], 0)
        self.assertNotIn("Not settled", self.t("status")[1])

    def test_one_report_fails_its_unit_once(self):
        self.send()
        self.report(status="partial", commits=self.commit("web/x.html", "outside"))
        self.t("verify", "--unit", "OR-03")
        self.assertNotIn("Failed twice", self.t("status")[1])
        self.assertIn(f"| {WA} | 0 | 0 | 1 |", self.t("closeout")[1])

    def test_a_partial_report_with_good_commits_does_not_finish_its_unit(self):
        self.send()
        code, out = self.report(status="partial", commits=self.commit("api/x.py", "half of it"))
        self.assertEqual(code, 0, out)
        self.assertIn("NEXT      OR-03 stays open (partial): send what is left, or what unblocks it", out)
        self.assertIn("SKIPPED   OR-05  blocked by OR-03", self.t("queue", "next", "--worker", WB)[1])
        self.assertIn(f"| {WA} | 0 | 0 | 1 |", self.t("closeout")[1])

    def third(self, role: str = "worker") -> tuple[str, str, str]:
        wc = "Orchard : Worker C"
        self.t("roster", "add", "--name", wc, "--ref", "c0ffee", "--role", role)
        self.go(wc, "go")
        self.t("queue", "add", "--unit", "OR-20", "--worker", wc, "--size", "Delta", "--title", "x")
        self.t("queue", "add", "--unit", "OR-21", "--worker", WB, "--size", "Delta", "--title", "y", "--depends", "OR-20")
        self.send("OR-20", wc, "c0ffee")
        return "OR-20", wc, "Not settled: OR-20 (Orchard : Worker C): "

    # R-C190 M-2: `VERIFIED  ok` was printed when nothing was compared, and the next unit was released
    def test_a_worker_with_no_lane_is_left_unchecked_until_it_has_one(self):
        unit, wc, line = self.third()
        code, out = self.report(unit, wc, commits=self.commit("docs/a.md", "a"))
        self.assertEqual(code, 1, out)
        fix = f'roster lane --name "{wc}" --lane <paths>, then verify --unit OR-20'
        self.assertIn("UNCHECKED OR-20: its session has no lane, so its files were not compared\n", out)
        self.assertIn(f"NEXT      {fix}\n", out)
        self.assertNotIn("VERIFIED", out)
        self.assertNotIn("FLAGGED", out)
        self.assertIn(f"{line}its session has no lane, so its files were not compared; {fix}", self.t("status")[1])
        self.assertEqual(self.t("queue", "next", "--worker", WB)[1].splitlines()[-1][:6], "NEXT  ")
        self.assertIn("SKIPPED   OR-21  blocked by OR-20", self.t("queue", "next", "--worker", WB)[1])
        self.t("roster", "lane", "--name", wc, "--lane", "docs/**")
        self.assertEqual(self.t("verify", "--unit", unit)[0], 0)
        self.assertNotIn("Not settled", self.t("status")[1])

    def test_a_planners_commit_is_flagged(self):
        unit, wc, _line = self.third("planner")
        code, out = self.report(unit, wc, commits=self.commit("api/login.js", "a planner codes"))
        self.assertEqual(code, 1, out)
        self.assertIn(f"FLAGGED   api/login.js  ({wc} is a planner with no lane: it writes no repo file)", out)
        self.assertNotIn("roster lane", out, "a lane is the wrong fix for a planner")

    def test_a_report_that_hides_its_commit_stays_open(self):
        self.send()
        self.send("OR-04")
        self.commit("web/stolen.js", "in range, in no report")
        code, out = self.report(commits="none")
        self.assertEqual(code, 1, out)
        self.assertIn("UNCHECKED OR-03: it lists no commit, and commits in its range are in no report", out)
        head = git(self.repo, "rev-parse", "--short", "HEAD")
        self.assertIn(f"; if they are the owner's, decide ask --class owner --commit <sha>, his answer, then verify --unit "
                      f"OR-03; if they are no one's here, verify --unit OR-03 --base {head}\n", out)
        self.assertIn("SKIPPED   OR-05  blocked by OR-03", self.t("queue", "next", "--worker", WB)[1])
        # R-C190b N-3: that exit is the Prompt Engineer's word, so the status says so until a report names them
        code, out = self.t("verify", "--unit", "OR-03", "--base", head)
        self.assertEqual(code, 0, out)
        self.assertIn("VERIFIED  ok on a base the Prompt Engineer set: 1 commits in range not compared; no file changed", out)
        line = (f"Base set by the Prompt Engineer: OR-03 is ok, but 1 commits in its range were not compared ({head}); a "
                "report that names them, or the owner's yes to decide ask --class owner --commit <sha>, clears this line")
        self.assertIn(line, self.t("status")[1])
        self.report("OR-04", commits=head)
        self.assertNotIn("Base set by", self.t("status")[1])

    # R-C190b M-1: the contract file is read from the whole range, whichever commits a report lists
    def test_a_contract_change_no_report_lists_is_not_ok(self):
        self.send()
        hidden = self.commit("CLAUDE.md", "a new rule nobody asked for")
        ok = self.commit("api/ok.js", "in lane")
        code, out = self.report(commits=ok)
        self.assertEqual(code, 1, out)
        self.assertIn("UNCHECKED OR-03: the repo's contract file changed in a commit no report names\n", out)
        self.assertIn(f"NEXT      record it again with --commits if it is {WA}'s; else, if it is the owner's: decide ask "
                      f"--class owner --commit {hidden}, his answer, then verify --unit OR-03\n", out)
        self.assertNotIn("VERIFIED", out)
        self.assertIn("SKIPPED   OR-05  blocked by OR-03", self.t("queue", "next", "--worker", WB)[1])
        code, out = self.report(commits=f"{hidden},{ok}")
        self.assertEqual(code, 1, out)
        self.assertIn("FLAGGED   CLAUDE.md  (the repo's contract file", out)

    def test_a_contract_change_another_report_names_is_that_units(self):
        self.send()
        self.send("OR-05", WB, "d4e5f6")
        theirs = self.commit("CLAUDE.md", "Worker B's, with or without the owner's words")
        self.assertIn("UNCHECKED OR-03", self.report(commits=self.commit("api/x.py", "worker A's"))[1])
        code, out = self.report("OR-05", WB, commits=theirs)
        self.assertIn("FLAGGED   CLAUDE.md", out)
        self.assertIn("SETTLED   OR-03: the commits it waited for are in OR-05's report", out)

    def test_a_rewritten_flagged_commit_stays_flagged(self):
        # AGENTS.md, not CLAUDE.md: the scenario's base holds a CLAUDE.md now (1.11.1), and this one is new
        for i, path in enumerate(("AGENTS.md", "web/stolen.js")):
            self.send()
            self.assertEqual(self.report(commits=self.commit(path, "flagged"))[0], 1)
            self.send()
            git(self.repo, "commit", "-q", "--amend", "-m", "reworded")           # same content, a new sha
            code, out = self.report(commits=self.commit(f"api/fix{i}.py", "a fix that lists only itself"))
            self.assertEqual(code, 1, (path, out))
            self.assertIn(f"FLAGGED   {path}  (", out)
            # nor does a base the Prompt Engineer moves past it end the flag: it is an input error (R-C190c S-2)
            n = len(self.events())
            code, out = self.t("verify", "--unit", "OR-03", "--base", git(self.repo, "rev-parse", "--short", "HEAD"))
            self.assertEqual(code, 2, (path, out))
            self.assertIn("leaves the reported commit", out)
            self.assertEqual(len(self.events()), n, "nothing written")
            self.assertIn("Not settled: OR-03", self.t("status")[1])
            git(self.repo, "rm", "-q", path)
            git(self.repo, "commit", "-qm", "take it back")
            self.send()
            self.assertEqual(self.report(commits=git(self.repo, "rev-parse", "--short", "HEAD"))[0], 0, path)

    def test_an_open_check_reads_as_flagged_to_an_older_plugin(self):
        # R-C190b N-1: 1.8.4 takes any result but `flagged` as ok, so after a rollback it released OR-05
        self.send()
        self.t("report", "--unit", "OR-03", "--from", WA, "--status", "done", "--head", "abcdef1")
        v = self.events()[-1]
        self.assertEqual((v["ev"], v["result"], v["unchecked"]), ("verified", "flagged", "head"))
        out = self.t("status")[1]
        self.assertIn("Not settled: OR-03 (Orchard : Worker A): its reported head is no commit here", out)
        self.assertNotIn("Failed", out)
        self.assertIn(f"| {WA} | 0 | 0 | 0 |", self.t("closeout")[1])

    def test_an_audit_beside_a_writer_settles_with_the_writers_report(self):
        self.send()
        self.send("OR-04", WB, "d4e5f6")
        theirs = self.commit("web/page.html", "Worker B's")
        self.assertIn("UNCHECKED OR-03", self.report(commits="none")[1])
        code, out = self.report("OR-04", WB, commits=theirs)
        self.assertEqual(code, 0, out)
        self.assertIn("SETTLED   OR-03: the commits it waited for are in OR-04's report", out)
        self.assertNotIn("Not settled", self.t("status")[1])

    def test_a_head_that_does_not_exist_is_not_ok(self):
        self.send()
        code, out = self.t("report", "--unit", "OR-03", "--from", WA, "--status", "done", "--head", "abcdef1")
        self.assertEqual(code, 1, out)
        self.assertIn("UNCHECKED OR-03: its reported head is no commit here", out)
        self.assertIn("NEXT      record the report again with the --head the worker gave", out)

    # R-C190 M-3: a second send moved the base
    def test_partial_ruling_done_is_an_honest_sequence(self):
        self.send()
        one = self.commit("api/one.py", "half")
        self.assertEqual(self.report(status="partial", commits=one)[0], 0)
        self.send()                                                  # "send what is left"
        two = self.commit("api/two.py", "the rest")
        code, out = self.report(commits=f"{one},{two}")
        self.assertEqual(code, 0, out)
        self.assertIn(f"VERIFY    OR-03  base {self.base} ", out)
        self.assertIn("VERIFIED  ok: 2 commits, 2 files", out)
        self.assertNotIn("Failed twice", self.t("status")[1])
        # settled: the next send of the unit starts a new range
        self.send()
        self.assertIn(f"VERIFY    OR-03  base {two} ", self.report(commits=self.commit("api/three.py", "more"))[1])

    def test_a_later_report_cannot_drop_a_flagged_commit(self):
        self.send()
        self.assertEqual(self.report(commits=self.commit("web/stolen.js", "outside"))[0], 1)
        self.send()
        code, out = self.report(commits=self.commit("api/fix.py", "a fix that leaves it"))
        self.assertEqual(code, 1, out)
        self.assertIn("(1 reported commits, 1 from earlier reports)", out)
        self.assertIn("FLAGGED   web/stolen.js", out)
        self.send()
        (self.repo / "web" / "stolen.js").unlink()
        git(self.repo, "commit", "-qam", "take it back")
        code, out = self.report(commits=git(self.repo, "rev-parse", "--short", "HEAD"))
        self.assertEqual(code, 0, out)

    def test_a_busy_check_leaves_the_report_recorded_once(self):
        # R-C190 N-3: exit 4 means nothing was written, and a rerun recorded the report twice
        self.send()
        team = _IN_PROCESS["team"]
        write, calls = team.write_events, []

        def busy_second(*a, **k):
            calls.append(1)
            if len(calls) == 2:
                raise team.Busy("the lock stayed busy")
            return write(*a, **k)
        with mock.patch.object(team, "write_events", busy_second):
            code, out = self.report()
        self.assertEqual(code, 1, out)
        self.assertIn("NEXT      the report is recorded; run verify --unit OR-03", out)
        self.assertEqual(self.events()[-1]["ev"], "report")

    def test_a_count_typed_as_a_commit_attributes_nothing(self):
        self.send()
        self.send("OR-04", WB, "d4e5f6")
        self.report("OR-04", WB, commits="3 commits")
        shas = [self.commit(f"web/{i}.html", str(i)) for i in range(3)]
        code, out = self.report(commits=self.commit("api/x.py", "mine"))
        self.assertIn(f"WARN      unattributed: {', '.join(reversed([s[:7] for s in shas]))} (in range", out)

    def test_a_long_old_list_is_capped(self):
        for i in range(7):
            self.t("queue", "add", "--unit", f"U-{i}", "--worker", WA, "--size", "Delta", "--title", "x")
            self.send(f"U-{i}")
            self.report(f"U-{i}")
        path = self.folder / "events.jsonl"
        path.write_text("".join(ln + "\n" for ln in path.read_text(encoding="utf-8").splitlines()
                                if json.loads(ln)["ev"] != "verified"), encoding="utf-8")
        self.assertIn("Not settled: U-0, U-1, U-2, U-3, U-4 and 2 more: reported, never checked", self.t("status")[1])

    def test_a_lane_change_warns_of_an_overlap_and_keeps_since(self):
        self.at(30)
        code, out = self.t("roster", "lane", "--name", WA, "--lane", "**")
        self.assertEqual(code, 0, out)
        self.assertIn(f"WARN  lanes  ** is also in {WB}'s lane (web/**)", out)
        self.assertIn(f"| {WA} | idle: NO REASON (assign OR-03) | - | 10:00 |", self.t("status")[1])
        self.assertNotIn("WARN", self.t("roster", "lane", "--name", WA, "--lane", "api/**,docs/")[1])

    def test_a_commit_another_report_names_is_attributed(self):
        self.send("OR-03")
        self.send("OR-05", WB, "d4e5f6")
        theirs = self.commit("web/page.html", "worker B's")
        self.report("OR-05", WB, commits=theirs)
        code, out = self.report("OR-03", commits=self.commit("api/x.py", "worker A's"))
        self.assertEqual(code, 0, out)
        self.assertNotIn("unattributed", out)

    def test_commits_are_read_the_way_a_prompt_engineer_types_them(self):
        a, b = self.commit("api/a.py", "a"), self.commit("api/b.py", "b")
        self.send()
        for typed, want in (("none", []), (f"{a} {b}", [a, b]), (f"{a}, {b}", [a, b])):
            self.report(commits=typed)
            self.assertEqual([e for e in self.events() if e["ev"] == "report"][-1]["commits"], want)

    def test_the_base_is_the_one_the_prompt_named_and_a_ruling_keeps_it(self):
        base = git(self.repo, "rev-parse", "--short=7", "HEAD")
        code, named = self.archive("named-base", BODY.replace(
            "(the block of section 4.28)", f"Base: {base} on main. Commits since base: none."))
        self.assertEqual(code, 0, named)
        early = self.commit("api/early.py", "the worker was faster than `team.py sent`")
        plain, self.file = self.file, named
        self.send()
        self.file = plain                                            # a ruling while the unit runs
        self.send()
        code, out = self.report(commits=early)
        self.assertEqual(code, 0, out)
        self.assertIn(f"VERIFY    OR-03  base {base} ", out)

    def test_a_commit_outside_the_range_says_how_to_settle_it(self):
        early = self.commit("api/early.py", "before the send")
        self.commit("api/next.py", "moves HEAD")
        self.send()
        code, out = self.report(commits=early)
        self.assertEqual(code, 1, out)
        want = git(self.repo, "rev-parse", "--short", f"{early}~1")
        self.assertIn(f"; or, if {early} is this unit's work, verify --unit OR-03 --base {want}\n", out)
        self.assertEqual(self.t("verify", "--unit", "OR-03", "--base", want)[0], 0, "the fix it names clears it")

    def test_an_older_logs_unchecked_reports_are_named(self):
        self.send()
        self.report()
        path = self.folder / "events.jsonl"
        path.write_text("".join(ln + "\n" for ln in path.read_text(encoding="utf-8").splitlines()
                                if '"ev": "verified"' not in ln and '"ev":"verified"' not in ln), encoding="utf-8")
        self.assertIn("Not settled: OR-03: reported, never checked; run verify --unit <id>", self.t("status")[1])

    def test_a_report_git_cannot_check_is_still_recorded(self):
        self.send()
        with mock.patch.dict(os.environ, {"PATH": str(self.tmp / "empty-bin")}):
            code, out = self.t("report", "--unit", "OR-03", "--from", WA, "--status", "done", "--head", self.base)
        self.assertEqual(code, 1, out)
        self.assertIn("not a git work tree, or git is not available", out)
        self.assertEqual(self.events()[-1]["ev"], "report")

    def test_a_lane_is_paths_from_the_root(self):
        for bad in ("the login pages", "login.py", "cart/total checks (part 2)"):
            self.commit("api/login.py", bad)
            code, out = self.t("roster", "lane", "--name", WA, "--lane", f"api/**,{bad}")
            self.assertEqual(code, 2, (bad, out))
            self.assertIn(f'FAIL  input  lane entry "{bad}" is not a path in this repo: write it from the repo root', out)
        for good in ("api", "api/login.py", "README.md", "./NEW.md", "mobile/", "**/*.css", "new-area/page.html",
                     "./api/My File.py", "New Area/"):
            self.assertEqual(self.t("roster", "lane", "--name", WA, "--lane", good)[0], 0, good)
        self.assertEqual(self.t("roster", "lane", "--name", "Orchard : Worker Z", "--lane", "api/**")[0], 2)


class TeamOwnersFile(Scenario):
    """1.9.0: a change to the repo's contract file reaches a worker only with the owner's words,
    because the Prompt Engineer's word alone is no authority over that file, and a careful worker
    refuses it."""

    def changed(self, words: str = "") -> str:
        if words:
            code, self.file = self.archive("docs", BODY.replace("OUT OF SCOPE:", words + "\nOUT OF SCOPE:"))
            self.assertEqual(code, 0, self.file)
        self.send()
        self.report(commits=self.commit("CLAUDE.md", "a new rule"))
        return self.t("verify", "--unit", "OR-03")

    def owner_said(self, path: str, choice: int, words: str, qid: str = "Q-1", unit: str = "OR-03") -> None:
        """What the owner answered in the Prompt Engineer chat, recorded as `decide answer` records it."""
        code, out = self.t("decide", "ask", "--qid", qid, "--class", "owner", "--unit", unit, "--file", path)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.answer(qid, choice, words)[0], 0)

    ASKED = "OWNER'S WORDS (2026-11-30 09:58, in the Prompt Engineer chat, asked \"May \"Orchard : Worker A\" change\nCLAUDE.md in OR-03?\"):"

    def test_a_contract_change_without_the_owners_words_is_flagged(self):
        code, out = self.changed()
        self.assertEqual(code, 1, out)
        self.assertIn("FLAGGED   CLAUDE.md  (the repo's contract file, and no prompt of OR-03 quotes the owner's recorded "
                      "yes on it: ask the owner with decide ask --class owner --unit OR-03 --file CLAUDE.md)", out)
        self.assertIn("; or, once he has said yes (decide answer), a ruling that quotes it as OWNER'S WORDS, then verify "
                      "--unit OR-03", out)
        self.assertNotIn("outside", out)

    def test_with_the_owners_words_it_passes(self):
        self.owner_said("CLAUDE.md", 0, "go")
        code, out = self.changed(self.ASKED + "\n\"go\"")
        self.assertEqual(code, 0, out)

    def test_words_the_owner_did_not_give_do_not_pass(self):
        # R-C190b S-4: the Prompt Engineer's own text in the form, or the owner's "no", passed as his yes
        code, out = self.changed(self.ASKED + "\n\"no, leave it\"")
        self.assertEqual(code, 1, out)
        self.assertIn("FLAGGED   CLAUDE.md", out)

    def test_the_owners_no_is_not_his_yes(self):
        self.owner_said("CLAUDE.md", 1, "no, leave it")
        code, out = self.changed(self.ASKED + "\n\"no, leave it\"")
        self.assertEqual(code, 1, out)
        self.assertIn("FLAGGED   CLAUDE.md", out)

    def test_his_yes_on_another_file_does_not_pass(self):
        self.owner_said("AGENTS.md", 0, "yes")
        code, out = self.changed(self.ASKED + "\n\"yes\"")
        self.assertEqual(code, 1, out)

    def test_owners_words_about_something_else_do_not_pass(self):
        # R-C190 S-1: any OWNER'S WORDS anywhere in the file counted, the notes included
        code, out = self.changed("OWNER'S WORDS (2026-11-30 09:58): \"go on the rate limit\"\n"
                                 "The Prompt Engineer's reading of them, which is not the owner's words: CLAUDE.md too.")
        self.assertEqual(code, 1, out)
        self.assertIn("FLAGGED   CLAUDE.md", out)

    def test_the_other_files_that_bind_every_session(self):
        for f in (".claude/settings.json", ".claude/settings.local.json", ".claude/rules/x.md", ".claude/rules/",
                  ".cursorrules", ".cursor/rules/a.mdc", ".windsurfrules", "pkg/CLAUDE.md", "CLAUDE.local.md"):
            self.assertIn("belongs to no lane", self.t("roster", "lane", "--name", WA, "--lane", f)[1], f)
        for f in (".claude/skills/x.md", "docs/rules/x.md", "settings.json/"):
            self.assertEqual(self.t("roster", "lane", "--name", WA, "--lane", f)[0], 0, f)
        self.send()
        out = self.report(commits=self.commit(".claude/settings.json", "{}"))[1]
        self.assertIn("FLAGGED   .claude/settings.json  (the repo's contract file", out)

    def test_no_lane_holds_the_contract_file(self):
        for lane in ("api/**,CLAUDE.md", "docs/AGENTS.md"):
            code, out = self.t("roster", "add", "--name", "Orchard : Worker C", "--ref", "abcdef", "--lane", lane)
            self.assertEqual(code, 2, out)
            self.assertIn("is the repo's contract file and belongs to no lane", out)

    def test_the_block_tells_the_worker(self):
        flat = " ".join(self.t("block", "--unit", "OR-03", "--to", WA)[1].split())
        self.assertIn("An edit to the repo's contract file, a step it keeps for the owner, or the yes on a look-first "
                      "picture needs OWNER'S WORDS in this prompt whose question or answer names it.", flat)

    def test_the_block_gives_the_git_and_write_rule(self):
        # 1.13.0 (CP22b team haiku): the Planner ran `git -C <repo>` 3 times, both workers and the Planner chained
        # git with `&&`, and Worker A wrote its commit message into `.git/` and then outside the run folder.
        flat = " ".join(self.t("block", "--unit", "OR-03", "--to", WA)[1].split())
        # R-integ113 S1: chained git only, so the non-git pipes the archetypes' gates need stay allowed
        self.assertIn("Git: one plain git command per call, run from this repository's folder; never `git -C`, a "
                      "`cd`, or a git command chained with `&&`, `;` or a pipe.", flat)
        self.assertIn("Commit with the message in `-m` and your own paths after `--`.", flat)
        self.assertIn("Write no file in `.git/`, a commit message file included, and none outside this repository "
                      "unless this prompt names the place.", flat)


class TeamDecide(Scenario):
    def ask(self, qid: str, source: str = "plan", cls: str = "technical", timer: str = "",
            unit: str = "") -> tuple[int, str]:
        words = [] if cls == "look" else ["--question", "Redis or memory?", "--options", "Redis (Recommended)|In memory"]
        args = ["decide", "ask", "--qid", qid, *words, "--recommended", "1", "--source", source, "--class", cls,
                "--unit", unit]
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
        # Ruling 2: the source refusal is gone; a report-sourced technical choice may be decided.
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
                                           "destructive", "look", "owner"))
        for i, cls in enumerate(("none", *team.NEVER_AUTO)):
            qid = f"Q-1{i}"
            code, out = self.ask(qid, cls=cls, unit="OR-03")
            self.assertEqual(code, 0, out)
            what = {"owner": "this step", "none": "this question"}.get(cls, cls)
            self.assertIn(f"NEVER     {qid} waits for the owner: {what} is his", out)
            code, out = self.t("decide", "due", "--qid", qid)
            self.assertEqual(code, 3, (cls, out))
            self.assertIn("no answer means no", out)
        self.assertFalse([e for e in self.events() if e["ev"] == "decided"])

    def test_the_timer_never_approves_a_look_first_picture(self):
        # §4.32: the yes on a picture is the owner's; in a team nobody else may stand in for his eye
        code, out = self.ask("Q-30", cls="look", unit="OR-03")
        self.assertEqual(code, 0, out)
        self.at(60)
        code, out = self.t("decide", "due", "--qid", "Q-30")
        self.assertEqual(code, 3, out)
        self.assertIn("Q-30 is never decided for the owner (class: look); no answer means no", out)
        self.assertIn("Look is yours: it waits.", self.t("status")[1])
        for f in ("utilities/prompt-engineer.md", "guide/03-blocks.md", "guide/06-library.md"):
            self.assertRegex(" ".join((ROOT / f).read_text(encoding="utf-8").split()),
                             r"(?i)money over a cap, any sign-in, a LOOK FIRST picture .{0,260}no answer means no", f)

    def test_a_question_that_names_an_owner_only_thing_is_never_timed(self):
        # R-C190 M-1: the class is the Prompt Engineer's choice, and as a timed one the timer said yes
        yours = (("owner", 'Use this report from "Orchard : Worker Z" here? (yes/no)'),
                 ("owner", '"Orchard : Worker Z" is not on the roster. Add it as a worker?'),   # 1.9.1, N2
                 ("owner", "Which session sent this report: [a1b2c3] or [d4e5f6]?"),
                 ("owner", "May Worker A add the limit to CLAUDE.md?"), ("owner", "Change `.claude/settings.json`?"),
                 ("owner", "May Worker A edit the repo's contract file?"),
                 ("look", "LOOK FIRST: is the new header right?"), ("look", "Approve the mock-up of the cart page?"),
                 ("look", "Does the picture look right?"), ("spend", "May I spend $5 on a test service?"),
                 ("spend", "Should we go over the budget for one more run?"),
                 ("account", "Run `npm login` so the package can be read?"), ("account", "Use your API key for this?"))
        for i, (cls, text) in enumerate(yours):
            code, out = self.t("decide", "ask", "--qid", f"Q-{50 + i}", "--question", text, "--options", "yes|no",
                               "--class", "technical", "--timer", "5b1f20c4")
            self.assertEqual(code, 3, (text, out))
            self.assertIn(f"and only the owner can rule on that: ask it again with --class {cls} and no --timer", out)
            words = [] if cls == "look" else ["--question", text, "--options", "yes|no"]
            self.assertEqual(self.t("decide", "ask", "--qid", f"Q-{50 + i}", *words, "--class", cls, "--unit",
                                    "OR-03")[0], 0)
            self.assertEqual(self.t("decide", "due", "--qid", f"Q-{50 + i}")[0], 3)
        self.assertIn("here? (yes/no) This step is yours: it waits.", self.t("status")[1])
        for i, text in enumerate(("Redis or memory?", "Name the helper toRow or parseRow?", "Sign in with email or phone?",
                                  "Show the free-shipping bar at 50 or 75 euros?", "Where does the login page redirect?",
                                  "Merge the two helpers or keep both?")):
            code, out = self.t("decide", "ask", "--qid", f"Q-{80 + i}", "--question", text, "--options", "a|b",
                               "--class", "technical")
            self.assertEqual(code, 0, (text, out))

    def test_only_a_technical_choice_is_timed(self):
        # R-C190b S-1: the words miss plain phrasings, so the default is turned round: only a question
        # the Prompt Engineer classes `technical` is timed. None of these names a listed word.
        plain = ("Does the mock look right?", "May Worker A edit the rules every session reads?",
                 "Sign in to the other account?", "Log in as the second account?", "Spend $4 on the paid eval?",
                 "Go over budget by $5 for one more run?", "Take the report Worker Z sent? It is not on the roster.")
        team = load_team("team_words")
        for i, text in enumerate(plain):
            self.assertIsNone(team.owner_only({"question": text, "options": ["yes", "no"]}), text)
            qid = f"Q-{60 + i}"
            code, out = self.t("decide", "ask", "--qid", qid, "--question", text, "--options", "yes|no",
                               "--class", "none", "--timer", "5b1f20c4")
            self.assertEqual((code, out), (3, f"REFUSED {qid} is never decided for the owner (class: none); no timer: "
                                              "delete the timer job 5b1f20c4 with CronDelete\n"), text)
            self.assertEqual(self.t("decide", "ask", "--qid", qid, "--question", text, "--options", "yes|no",
                                    "--class", "none")[0], 0)
            self.at(30)
            code, out = self.t("decide", "due", "--qid", qid)
            self.assertEqual((code, out), (3, f"REFUSED {qid} is never decided for the owner (class: none); "
                                              "no answer means no\n"), text)
        self.assertIn("Does the mock look right? This question is yours: it waits.", self.t("status")[1])
        self.assertFalse([e for e in self.events() if e["ev"] == "decided"])

    def test_an_older_logs_owner_question_is_not_timed_either(self):
        self.ask("Q-90")
        path = self.folder / "events.jsonl"
        path.write_text(path.read_text(encoding="utf-8").replace("Redis or memory?", "May I edit CLAUDE.md?"),
                        encoding="utf-8")
        code, out = self.t("decide", "due", "--qid", "Q-90")
        self.assertIn("Q-90 is never decided for the owner (it names the repo's contract file); no answer means no", out)
        self.assertEqual(code, 3)

    def test_timer_on_a_never_decided_question_is_refused(self):
        code, out = self.ask("Q-04", cls="push", timer="5b1f20c4")
        self.assertEqual(code, 3, out)
        self.assertIn("delete the timer job 5b1f20c4 with CronDelete", out)
        self.assertFalse([e for e in self.events() if e["ev"] == "asked"])

    def test_due_after_the_owners_answer_is_a_no_op(self):
        self.ask("Q-02", timer="5b1f20c4")
        self.at(3)
        code, out = self.answer("Q-02", 1, "in memory please")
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
| Orchard : Worker B | idle: NO REASON (assign OR-05) | - | 10:00 | OR-05 |

| Milestone | Units left | Estimated finish | Basis |
| --- | --- | --- | --- |
| M1 | 1 (1 in flight) | 11:10-11:20, likely 11:15 | this run: 3 Focused |
| M2 | 1 | no data yet | Slice: 1 in this run, 0 in this repo, 0 in the archive (needs 5) |

Waiting on you:
- Q-02 (asked 11:00): Redis or memory? 1. Redis (Recommended) 2. In memory. Decides itself at 10:31 if unanswered.
Faster: assign OR-05 to Orchard : Worker B now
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
               "Redis (Recommended)|In memory", "--recommended", "1", "--class", "technical", "--timer", "5b1f20c4",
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
        self.assertIn(f"| {WB} | idle: NO REASON (assign OR-05) | - | Nov 30 10:00 | OR-05 |", out)  # not today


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
        # BU6-20 A7, R-C190c: the job's prompt is printed whole, with §10.9 item 8's steps in it
        code, out = self.t("handover")
        self.assertEqual(code, 0, out)
        self.assertIn("prompt: genprompt scheduled: the check-in of team \"Orchard\" (guide/06-library.md §10.9 item 8). "
                      "Each tick: run `team.py status --tick` first;", out)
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
        self.t("decide", "ask", "--qid", "Q-2", "--question", "q?", "--options", "a|b", "--class", "technical",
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
        self.go(WA, "go again")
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
        TURNS.record_owner_turn(self.folder, self.guard()["seq"], "go")      # his yes, typed: the race is the test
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

    def test_the_timer_decides_class_technical_and_refuses_every_other_class(self):
        team = load_team("team_classes")
        for i, cls in enumerate(("technical", "none", *team.NEVER_AUTO)):
            qid = f"Q-{20 + i}"
            words = [] if cls == "look" else ["--question", "q?", "--options", "a|b"]
            code, out = self.t("decide", "ask", "--qid", qid, *words, "--class", cls, "--unit", "OR-03")
            self.assertEqual(code, 0, (cls, out))
            code, out = self.t("decide", "due", "--qid", qid)
            self.assertEqual(code, 0 if cls == "technical" else 3, (cls, out))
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
        words = [] if cls == "look" else ["--question", "q?", "--options", "a|b"]
        code, out = self.t("decide", "ask", "--qid", qid, *words, "--source", source, "--class", cls, "--unit", "OR-05")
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
            self.t("decide", "ask", "--qid", qid, "--question", "q?", "--options", "a|b", "--class", "technical")
        self.t("decide", "due", "--qid", "Q-1")
        self.answer("Q-2", 1, "b, please", typed="Q-2: b, please")         # Q-3 waits too: he names it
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
def slow_init_read(*a, **k):
    out = real(*a, **k)
    time.sleep(0.3)                    # both PEs read an empty folder before either writes
    return out
team.read_events = slow_init_read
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


# --- R-C190c: the owner's decisions stay his ------------------------------------------------------------
# Each row is a probe of the third review (E1 to E10b), run through this same fixture.

ASKED_AT = "OWNER'S WORDS (2026-11-30 09:58, in the Prompt Engineer chat, asked \"{}\"):"
CONTRACT_Q = 'May "Orchard : Worker A" change {} in {}?'
LOOK_AT = ("LOOK FIRST: before you change the {} screen, show me a picture.\n- Reference: none given.\n"
           "- The approved picture is the acceptance reference.\n\nOUT OF SCOPE:")


class C190cCase(Scenario):
    def ask(self, qid: str, question: str = "", cls: str = "owner", *extra: str, options: str = "yes|no",
            source: str = "plan") -> tuple[int, str]:
        q = ["--question", question, "--options", options] if question else []
        return self.t("decide", "ask", "--qid", qid, "--class", cls, "--source", source, *q, *extra)

    def contract_q(self, qid: str = "Q-1", unit: str = "OR-03", path: str = "CLAUDE.md") -> None:
        code, out = self.ask(qid, "", "owner", "--unit", unit, "--file", path)
        self.assertEqual(code, 0, out)

    def quoting(self, slug: str, question: str, words: str, extra: str = "") -> str:
        code, f = self.archive(slug, BODY.replace("OUT OF SCOPE:", ASKED_AT.format(question) + f'\n"{words}"\n'
                                                  + extra + "\nOUT OF SCOPE:"))
        self.assertEqual(code, 0, f)
        return f

    def ruling(self, slug: str, *lines: str) -> str:
        x = TeamPromptForm()
        x.__dict__.update(self.__dict__)
        return x.ruling(slug, *lines)

    def decided(self) -> list[dict]:
        return [e for e in self.events() if e["ev"] == "decided"]


class TeamOwnersTurn(C190cCase):
    """M-1: `decide answer` takes only words the owner typed in the Prompt Engineer's chat after the question,
    as the hook kept them; the Prompt Engineer's own text is not his answer."""

    def test_e2_an_answer_he_never_typed_is_refused(self):
        self.contract_q()
        code, out = self.t("decide", "answer", "--qid", "Q-1", "--choice", "1", "--words", "yes")
        self.assertEqual((code, out), (3, "REFUSED Q-1: nothing he typed since Q-1 was recorded was kept: show him "
                                          "the question again now and record what he types\n"))
        self.assertEqual(self.decided(), [])
        self.file = self.quoting("pe-typed", CONTRACT_Q.format("CLAUDE.md", "OR-03"), "yes")
        self.send()
        code, out = self.report(commits=self.commit("CLAUDE.md", "a new rule"))
        self.assertEqual(code, 1, out)
        self.assertIn("FLAGGED   CLAUDE.md", out)
        self.assertIn(f'WHY       OWNER\'S WORDS in {self.file} quote "yes", which no recorded answer matches', out)

    def test_only_a_turn_typed_after_the_question_counts(self):
        self.ask("Q-0", "Redis or memory?", "technical", options="Redis|memory")
        self.typed("yes")                                     # typed while Q-0 waited, before Q-1 was asked
        self.contract_q()
        self.assertEqual(self.t("decide", "answer", "--qid", "Q-1", "--choice", "1", "--words", "yes")[0], 3)
        self.typed("Thanks.\nYes, go ahead with the limit.\nAnd then OR-04.")
        # his whole message, or one whole line of it; never a word inside a line (the PE's ruling)
        for words in ("Yes, go ahead", "go ahead", "yes", "Yes, go ahead with the limit. And", "sure"):
            self.assertEqual(self.t("decide", "answer", "--qid", "Q-1", "--choice", "1", "--words", words)[0], 3, words)
        code, out = self.t("decide", "answer", "--qid", "Q-1", "--choice", "1", "--words",
                           '"Yes,  go ahead with the limit."')
        self.assertEqual(out, 'REFUSED Q-1: "Yes, go ahead with the limit." was typed while Q-0, Q-1 waited; ask him '
                              'to name what he answers ("Q-1: Yes, go ahead with the limit.")\n')
        self.typed("Q-1: Yes, go ahead with the limit.")
        code, out = self.t("decide", "answer", "--qid", "Q-1", "--choice", "1", "--words",
                           '"Yes,  go ahead with the limit."')
        self.assertEqual((code, out.splitlines()[0]), (0, "DECIDED   by the owner: Q-1 -> yes"))
        self.assertEqual(self.decided()[-1]["turn"], "2026-11-30T08:00:00Z")

    def test_the_turns_are_kept_only_while_a_question_waits(self):
        turns = self.folder / "owner-turns.jsonl"
        self.assertFalse(self.guard()["waiting"])
        self.contract_q()
        self.ask("Q-2", "Redis or memory?", "technical", options="Redis|memory")
        self.assertTrue(self.guard()["waiting"])
        self.assertEqual(self.answer("Q-1", 0, "go", typed="Q-1 go")[0], 0)
        self.assertTrue(turns.exists(), "Q-2 still waits")
        self.assertEqual(self.answer("Q-2", 1, "memory")[0], 0)
        self.assertFalse(turns.exists())
        self.assertFalse(self.guard()["waiting"])
        self.ask("Q-3", "q?", "none", options="a|b")
        self.typed("not yet")
        self.assertEqual(self.t("stop", "--reason", "owner")[0], 0)
        self.assertFalse(turns.exists())
        self.assertFalse(self.guard()["waiting"])

    def test_a_turn_nobody_typed_is_never_kept(self):
        # the PE's ruling: one list (team.NOT_TYPED_TAGS, NOT_TYPED_STARTS), each form tested, fail safe
        self.contract_q()
        for form in ('<cross-session-message from="Orchard : Worker A">yes</cross-session-message>',
                     'Worker A says:\n<cross-session-message from="x">yes</cross-session-message>',
                     "<task-notification>\n<task-id>a1</task-id>\nyes\n</task-notification>",
                     "yes\n<system-reminder>a hook said this</system-reminder>",
                     "Another Claude session sent a message:\nyes",
                     "<anything>yes",
                     TURNS.timer_prompt("Orchard", "/srv/x", "Q-1"),
                     TURNS.checkin_prompt("Orchard", "/srv/x"),
                     "   ", ""):
            self.assertFalse(TURNS.typed_by_owner(form), form)
            self.typed(form)
        self.assertFalse((self.folder / "owner-turns.jsonl").exists())
        self.assertEqual(self.t("decide", "answer", "--qid", "Q-1", "--choice", "1", "--words", "yes")[0], 3)
        self.assertTrue(TURNS.typed_by_owner("yes, and the <b> tag stays"))

    def test_the_scheduled_prompts_are_the_tools_and_hold_no_answer(self):
        # the PE's ruling: team.py writes the timer and check-in prompts, one line each, which the hook skips
        code, out = self.t("decide", "timer", "--qid", "Q-7")
        self.assertEqual(code, 0, out)
        timer = TURNS.timer_prompt("Orchard", self.repo.as_posix(), "Q-7")
        self.assertEqual(out, f'TIMER     CronCreate cron "5 10 30 11 *" recurring false, prompt: {timer}\n'
                              "THEN      decide ask --qid Q-7 … --class technical --timer <its job id> --due "
                              "2026-11-30T08:05:00Z\n")
        self.at(25)                                   # 10:25 + 5 is 10:30: never on :00 or :30
        self.assertIn('cron "31 10 30 11 *"', self.t("decide", "timer", "--qid", "Q-7")[1])
        checkin = TURNS.checkin_prompt("Orchard", self.repo.as_posix())
        self.assertIn(f"CHECK-IN  CronCreate cron \"*/10 * * * *\" recurring, prompt: {checkin}\n", self.t("handover")[1])
        for p in (timer, checkin):
            self.assertNotIn("\n", p)
            self.assertTrue(p.startswith(TURNS.SCHEDULED_MARK), p)
        lib = " ".join((ROOT / "guide" / "06-library.md").read_text(encoding="utf-8").split())
        for step in TURNS.checkin_steps():
            self.assertIn(step, lib)
        self.assertEqual(len(TURNS.checkin_steps()), 5)
        self.assertIn("run `team.py status --tick` first", checkin)
        self.contract_q()
        self.ask("Q-8", "", "owner", "--unit", "OR-04", "--file", "CLAUDE.md")
        self.assertEqual(self.t("decide", "timer", "--qid", "Q-8")[0], 2, "already asked")

    def test_with_the_hooks_off_the_step_stays_his(self):
        self.contract_q()
        (self.home / "hooks-off").write_text("", encoding="utf-8")
        code, out = self.t("decide", "answer", "--qid", "Q-1", "--choice", "1", "--words", "go")
        self.assertEqual(code, 3, out)
        self.assertIn("WHY       the hooks are off (a file in the genprompt home), so no turn he types is recorded: "
                      "the step stays his", out)


class TeamOwnersYesIsTied(C190cCase):
    """M-2: a yes counts for its unit and its path, or its unit's picture, and only after that LOOK FIRST."""

    def test_the_tool_writes_the_contract_question(self):
        code, out = self.ask("Q-1", "", "owner", "--unit", "OR-03", "--file", "./CLAUDE.md")
        self.assertEqual(code, 0, out)
        self.assertIn(f"ASK       {CONTRACT_Q.format('CLAUDE.md', 'OR-03')} 1. yes 2. no", out)
        q = [e for e in self.events() if e["ev"] == "asked"][-1]
        self.assertEqual((q["question"], q["options"], q["unit"], q["file"]),
                         (CONTRACT_Q.format("CLAUDE.md", "OR-03"), ["yes", "no"], "OR-03", "CLAUDE.md"))
        for qid, args in (("Q-2", ("--unit", "OR-03", "--file", "CLAUDE.md", "--question", "Edit it?")),
                          ("Q-3", ("--unit", "OR-03", "--file", "README.md")),
                          ("Q-4", ("--file", "CLAUDE.md")),
                          ("Q-5", ("--unit", "OR-99", "--file", "CLAUDE.md"))):
            code, out = self.ask(qid, "", "owner", *args)
            self.assertEqual(code, 2, (args, out))
        self.assertEqual(self.t("decide", "ask", "--qid", "Q-6", "--class", "technical", "--unit", "OR-03",
                                "--file", "CLAUDE.md")[0], 2)
        self.assertEqual(self.ask("Q-7", "Is this picture right?", "look")[0], 2, "a look question names its unit")

    def test_e3_a_yes_that_meant_keep_it_licenses_no_edit(self):
        q = "Should CLAUDE.md stay as it is?"
        code, out = self.ask("Q-1", q, "owner", "--unit", "OR-03")
        self.assertIn("NOTE      a yes to Q-1 approves no edit of the contract file: for one, ask with --class owner "
                      "--unit <id> --file <path>", out)
        self.assertEqual(self.answer("Q-1", 0, "yes, keep it")[0], 0)
        self.file = self.quoting("keep-it", q, "yes, keep it")
        self.send()
        code, out = self.report(commits=self.commit("CLAUDE.md", "a new rule"))
        self.assertEqual(code, 1, out)
        self.assertIn(f'WHY       OWNER\'S WORDS in {self.file} quote "yes, keep it", the owner\'s answer to Q-1, which '
                      "is not a yes on CLAUDE.md in OR-03", out)

    def test_e4_a_yes_covers_its_unit_and_its_path_only(self):
        self.contract_q()
        self.assertEqual(self.answer("Q-1", 0, "go")[0], 0)
        self.file = self.quoting("or03", CONTRACT_Q.format("CLAUDE.md", "OR-03"), "go")
        self.send()
        code, out = self.report(commits=self.commit("CLAUDE.md", "the limit"))
        self.assertEqual(code, 0, out)
        self.file = self.quoting("or04", CONTRACT_Q.format("CLAUDE.md", "OR-03"), "go")
        self.send("OR-04")
        code, out = self.report("OR-04", commits=self.commit("CLAUDE.md", "a different rule, never asked"))
        self.assertEqual(code, 1, out)
        self.assertIn("FLAGGED   CLAUDE.md", out)
        self.assertIn("which is not a yes on CLAUDE.md in OR-04", out)

    def test_a_yes_on_one_path_is_no_yes_on_its_namesake(self):
        self.contract_q()
        self.answer("Q-1", 0, "go")
        self.file = self.quoting("nested", CONTRACT_Q.format("CLAUDE.md", "OR-03"), "go")
        self.send()
        code, out = self.report(commits=self.commit("pkg/CLAUDE.md", "a rule for one package"))
        self.assertEqual(code, 1, out)
        self.assertIn("FLAGGED   pkg/CLAUDE.md", out)

    def test_his_no_is_choice_one_whatever_his_words(self):
        self.contract_q()
        self.assertEqual(self.answer("Q-1", 1, "fine, but no")[0], 0)
        self.file = self.quoting("no", CONTRACT_Q.format("CLAUDE.md", "OR-03"), "fine, but no")
        self.send()
        self.assertEqual(self.report(commits=self.commit("CLAUDE.md", "a new rule"))[0], 1)

    def look_out(self, slug: str, unit: str, screen: str) -> str:
        code, f = self.archive(slug, BODY.replace("OUT OF SCOPE:", LOOK_AT.format(screen)))
        self.assertEqual(code, 0, f)
        self.file = f
        self.send(unit)
        return f

    def test_e5_one_units_picture_yes_approves_no_other(self):
        one = self.look_out("screen-one", "OR-03", "login")
        two = self.look_out("screen-two", "OR-04", "checkout")
        q = "Is the login picture right?"
        self.assertEqual(self.ask("Q-L1", "", "look", "--unit", "OR-03")[0], 0)
        self.assertEqual(self.answer("Q-L1", 0, "yes, build it")[0], 0)
        r = self.ruling("or04-yes", "Parent: " + two, "Everything else in the parent stands.", ASKED_AT.format(q),
                        '"yes, build it"', "", "2. APPROVED: the LOOK FIRST picture of the checkout screen. Build it.")
        code, out = self.t("message", "--unit", "OR-04", "--to", WA, "--file", r, "--again")
        self.assertEqual(code, 3, out)
        self.assertIn("no prompt of OR-04 quotes the owner's recorded yes on OR-04's picture", out)
        r = self.ruling("or03-yes", "Parent: " + one, "Everything else in the parent stands.",
                        ASKED_AT.format(q), '"yes, build it"', "", "2. APPROVED: the LOOK FIRST picture. Build it.")
        self.assertEqual(self.t("message", "--unit", "OR-03", "--to", WA, "--file", r, "--again")[0], 0)

    def test_e7_a_restart_or_another_session_does_not_drop_the_look_first(self):
        self.look_out("screen-one", "OR-03", "login")
        self.t("roster", "seen", "--name", WA, "--ref", "0f0f0f")
        self.assertEqual(self.go(WA, "yes, that is A again")[0], 0)
        code, full = self.archive("after-restart", BODY.replace(
            "OUT OF SCOPE:", "The LOOK FIRST picture is approved: build the real login screen.\n\nOUT OF SCOPE:"))
        code, out = self.t("message", "--unit", "OR-03", "--to", WA, "--file", full, "--again")
        self.assertEqual(code, 3, out)
        self.assertIn("it calls a LOOK FIRST picture approved", out)
        code, to_b = self.archive("to-b", BODY.replace("Worker A", "Worker B").replace(
            "OUT OF SCOPE:", "The LOOK FIRST picture Worker A showed is approved: build the real login screen.\n\n"
                             "OUT OF SCOPE:"))
        code, out = self.t("message", "--unit", "OR-05", "--to", WB, "--file", to_b)
        self.assertEqual(code, 3, out)
        self.assertIn("no prompt of OR-05 quotes the owner's recorded yes on OR-05's picture", out)


class TeamRosterYesIsTyped(TeamCase):
    """C-190e: the owner's yes on the roster is one he typed into the Prompt Engineer's chat, after the
    entries came to wait for it; the Prompt Engineer's own words are not his yes."""

    def test_the_forged_yes_is_refused(self):
        self.roll_call()
        self.assertTrue(self.guard()["waiting"], "a roster that waits for his yes is an open question")
        code, out = self.t("roster", "yes", "--names", f"{WA},{WB}", "--words", "go")
        self.assertEqual((code, out), (3, f"REFUSED roster yes: nothing he typed since {WA}, {WB} came to wait for "
                                          "his yes was kept: show him the roster again now and record what he types\n"))
        self.assertEqual({r["state"] for r in self.guard()["roster"]}, {"proposed"})
        self.typed("Let's see the list first.\ngo ahead with A")
        for words in ("go", "go ahead", "go ahead with A and B", "ahead"):
            self.assertEqual(self.t("roster", "yes", "--names", WA, "--words", words)[0], 3, words)
        self.typed('<cross-session-message from="x">go</cross-session-message>')
        self.assertEqual(self.t("roster", "yes", "--names", WA, "--words", "go")[0], 3, "a worker's message")

    def test_the_honest_yes_and_a_restart(self):
        self.roll_call()
        code, out = self.go(f"{WA},{WB}", "go")
        self.assertEqual(code, 0, out)
        self.assertEqual([e for e in self.events() if e["ev"] == "yes"][-1]["turn"], "2026-11-30T08:00:00Z")
        self.assertFalse(self.guard()["waiting"])
        self.assertFalse((self.folder / "owner-turns.jsonl").exists(), "nothing waits: no turn is kept")
        self.t("roster", "seen", "--name", WB, "--ref", "0c9b8a")
        self.assertTrue(self.guard()["waiting"])
        # his "go" from before the restart is not his yes on the new process
        self.assertEqual(self.t("roster", "yes", "--names", WB, "--words", "go")[0], 3)
        code, out = self.go(WB, "yes, the new B")
        self.assertEqual(code, 0, out)
        self.assertEqual({r["name"]: r["state"] for r in self.guard()["roster"]}[WB], "confirmed")


class TeamRestartKeepsSends(C190cCase):
    """S-1: a restart resets what the new process holds (the block, the interface words), not what its unit
    was sent."""

    def test_e8_the_approved_edit_reported_after_a_restart(self):
        self.contract_q()
        self.answer("Q-1", 0, "go")
        self.file = self.quoting("docs", CONTRACT_Q.format("CLAUDE.md", "OR-03"), "go")
        self.send()
        sha = self.commit("CLAUDE.md", "the limit")
        self.t("roster", "seen", "--name", WA, "--ref", "0f0f0f")
        self.go(WA, "yes, that is A again")
        code, out = self.report(commits=sha)
        self.assertEqual(code, 0, out)
        self.assertIn("VERIFIED  ok", out)
        self.assertNotIn("Failed", self.t("status")[1])
        ruling = self.ruling("after-restart", f"Parent: {self.file}", "Everything else in the parent stands.")
        code, out = self.t("message", "--unit", "OR-03", "--to", WA, "--file", ruling, "--again")
        self.assertEqual(code, 3, "the new process still has not had the block")
        self.assertIn("has never been sent the team block", out)


class TeamOwnersCommit(C190cCase):
    """S-2 and N-1: the owner's own commit in a unit's range has a named way out, and a --base that leaves a
    reported commit out is an input error."""

    def test_e10_the_owners_commit_to_the_contract_file(self):
        self.send()
        a1 = self.commit("api/a.js", "A's work")
        owner = self.commit("CLAUDE.md", "the owner's own rule")
        a2 = self.commit("api/b.js", "A's work, after")
        code, out = self.report(commits=f"{a1},{a2}")
        self.assertEqual(code, 1, out)
        self.assertIn(f"NEXT      record it again with --commits if it is {WA}'s; else, if it is the owner's: decide ask "
                      f"--class owner --commit {owner}, his answer, then verify --unit OR-03\n", out)
        n = len(self.events())
        code, out = self.t("verify", "--unit", "OR-03", "--base", owner)
        self.assertEqual((code, out), (2, f"FAIL  input  --base {owner} leaves the reported commit {a1} out of base..head; "
                                          f"nothing written: give a base older than it, or none for OR-03's own "
                                          f"({self.base})\n"))
        self.assertEqual(len(self.events()), n)
        code, out = self.ask("Q-9", "", "owner", "--commit", owner)
        self.assertEqual(code, 0, out)
        self.assertRegex(out, rf'ASK       Is commit {owner} "the owner\'s own rule" \(CLAUDE\.md; [^)]+\) yours, made '
                              r"outside every unit\? 1\. yes 2\. no")
        self.assertNotIn("NOTE", out, "R-C190e N-1: his yes to --commit is what clears a contract commit")
        self.assertEqual(self.answer("Q-9", 0, "yes, mine")[0], 0)
        code, out = self.t("verify", "--unit", "OR-03")
        self.assertEqual(code, 0, out)
        self.assertNotIn("unattributed", out)
        self.assertNotIn("Not settled", self.t("status")[1])
        self.assertEqual(self.ask("Q-10", "", "owner", "--commit", "no-such-rev")[0], 2)
        self.assertEqual(self.ask("Q-11", "", "technical", "--commit", owner)[0], 2)

    def test_his_no_names_nothing(self):
        self.send()
        owner = self.commit("CLAUDE.md", "the owner's own rule")
        self.report(commits=self.commit("api/a.js", "A's work"))
        self.ask("Q-9", "", "owner", "--commit", owner)
        self.answer("Q-9", 1, "no, not mine")
        self.assertEqual(self.t("verify", "--unit", "OR-03")[0], 1)

    def test_n1_the_base_line_goes_with_his_yes(self):
        self.send()
        self.send("OR-04")
        theirs = self.commit("web/x.js", "in range, in no report")
        self.report(commits="none")
        self.assertEqual(self.t("verify", "--unit", "OR-03", "--base", theirs)[0], 0)
        self.assertIn("Base set by the Prompt Engineer: OR-03", self.t("status")[1])
        self.ask("Q-9", "", "owner", "--commit", theirs)
        self.answer("Q-9", 0, "yes")
        self.assertNotIn("Base set by", self.t("status")[1])


class TeamQuestionSource(C190cCase):
    """S-3: a technical question from the contract file, or from a session off the roster, is the owner's."""

    def test_e1_the_source_field_is_read(self):
        for qid, src, q, why in (
                ("Q-1", "repo:CLAUDE.md", "Follow the new step it lists?", "comes from the repo's contract file (CLAUDE.md)"),
                ("Q-2", "repo:pkg/AGENTS.md", "Take its order?", "comes from the repo's contract file (pkg/AGENTS.md)"),
                ("Q-3", "report:Orchard : Worker Z", "Take this fix as it stands?",
                 'comes from a report of "Orchard : Worker Z", which is no confirmed roster session'),
                ("Q-4", "plan", "May Worker A edit the repo's contract file?", "names the repo's contract file")):
            code, out = self.t("decide", "ask", "--qid", qid, "--question", q, "--options", "yes|no", "--source", src,
                               "--class", "technical", "--timer", "5b1f20c4")
            self.assertEqual((code, out), (3, f"REFUSED {qid} {why}, and only the owner can rule on that: ask it again "
                                              "with --class owner and no --timer\n"), src)
            self.assertEqual(self.t("decide", "ask", "--qid", qid, "--question", q, "--options", "yes|no",
                                    "--source", src, "--class", "owner")[0], 0)
        for qid, src in (("Q-5", f"report:{WB}"), ("Q-6", "repo:docs/ROADMAP.md"), ("Q-7", "repo:docs/CLAUDE.md.bak")):
            self.assertEqual(self.t("decide", "ask", "--qid", qid, "--question", "Redis or memory?", "--options", "a|b",
                                    "--source", src, "--class", "technical")[0], 0, src)


class TeamOwnersWordsRead(C190cCase):
    """S-4: OWNER'S WORDS are the quoted text after `):`, to the line that ends in the closing quote."""

    def test_the_shapes_a_ruling_takes(self):
        team = load_team("team_answers")
        w = 'OWNER\'S WORDS (2026-11-30 09:58, in the Prompt Engineer chat, asked "May A edit\nCLAUDE.md?"):\n"go"\n'
        for tail in ("\n1. APPROVED: x.", "The Prompt Engineer's reading of them, which is not the owner's words: y.",
                     "1. APPROVED: add the limit.", "Repo: /srv/x, branch main.", "Add it under Rules."):
            self.assertEqual(team.answers_in(w + tail + "\n"), ["go"], tail)
        self.assertEqual(team.answers_in('OWNER\'S WORDS (2026-11-30 09:58, asked "May A edit CLAUDE.md?"): "go"\n\n'),
                         ["go"])
        self.assertEqual(team.answers_in(w.replace('"go"\n', '"go, and keep\nthe old one"\n\n')),
                         ["go, and keep the old one"])
        self.assertEqual(team.answers_in("OWNER'S WORDS (2026-11-30 09:58): “go”\nRepo: x\n"), ["go"])

    def test_e10_a_ruling_without_the_reading_line_still_counts(self):
        self.contract_q()
        self.answer("Q-1", 0, "go")
        self.file = self.quoting("no-reading", CONTRACT_Q.format("CLAUDE.md", "OR-03"), "go",
                                 extra="1. APPROVED: add the limit.")
        self.send()
        code, out = self.report(commits=self.commit("CLAUDE.md", "the limit"))
        self.assertEqual(code, 0, out)


class TeamOneLineOneAnswer(C190cCase):
    """R-C190d: each typed line answers one thing; a line of a paste is no answer; a yes says yes; his turns
    are kept only while he is awaited, and a refusal names the fix that works. Rows are the review's F probes."""

    def turns(self) -> list[dict]:
        return TURNS.owner_turns(self.folder)

    def test_f1_one_yes_answers_one_of_two_questions(self):
        self.contract_q("Q-1", "OR-03", "CLAUDE.md")
        self.contract_q("Q-2", "OR-04", "AGENTS.md")
        self.typed("yes")                                   # he meant Q-2, the last one shown
        for qid in ("Q-2", "Q-1"):
            code, out = self.t("decide", "answer", "--qid", qid, "--choice", "1", "--words", "yes")
            self.assertEqual((code, out), (3, f'REFUSED {qid}: "yes" was typed while Q-1, Q-2 waited; ask him to name '
                                              f'what he answers ("{qid}: yes")\n'))
        self.typed("Q-2: yes")
        self.assertEqual(self.t("decide", "answer", "--qid", "Q-2", "--choice", "1", "--words", "yes")[0], 0)
        self.assertEqual(self.t("decide", "answer", "--qid", "Q-1", "--choice", "1", "--words", "yes")[0], 3)
        self.file = self.quoting("f1", CONTRACT_Q.format("CLAUDE.md", "OR-03"), "yes")
        self.send()
        self.assertEqual(self.report(commits=self.commit("CLAUDE.md", "edit"))[0], 1, "Q-1 has no yes of his")
        self.typed("yes")                                   # now Q-1 alone waits
        self.assertEqual(self.t("decide", "answer", "--qid", "Q-1", "--choice", "1", "--words", "yes")[0], 0)

    def test_f1b_the_rosters_go_is_not_a_yes_on_the_contract_file(self):
        self.contract_q("Q-1", "OR-03", "CLAUDE.md")
        self.t("roster", "seen", "--name", WB, "--ref", "0e0e0e")
        self.typed("go")
        code, out = self.t("roster", "yes", "--names", WB, "--words", "go")
        self.assertEqual((code, out), (3, 'REFUSED roster yes: "go" was typed while Q-1, the roster waited; ask him to '
                                          'name what he answers ("B: go")\n'))
        self.assertEqual(self.t("decide", "answer", "--qid", "Q-1", "--choice", "1", "--words", "go")[0], 3)
        self.typed("B: go")
        self.assertEqual(self.t("roster", "yes", "--names", WB, "--words", "go")[0], 0)
        self.assertEqual(self.t("decide", "answer", "--qid", "Q-1", "--choice", "1", "--words", "go")[0], 3)

    def test_a_line_already_used_answers_nothing_else(self):
        self.t("roster", "seen", "--name", WA, "--ref", "0f0f0f")
        self.t("roster", "seen", "--name", WB, "--ref", "0e0e0e")
        self.typed("go")
        self.assertEqual(self.t("roster", "yes", "--names", WA, "--words", "go")[0], 0)
        code, out = self.t("roster", "yes", "--names", WB, "--words", "go")
        self.assertEqual((code, out), (3, 'REFUSED roster yes: "go" already answered another question: one typed line '
                                          "answers one thing\n"))

    def test_f2_a_line_of_a_paste_is_no_answer(self):
        self.contract_q()
        self.typed("Here is what A sent me:\nGENPROMPT-REPORT · Repo: shop api · Status: done\nDid the tests pass?\n"
                   "yes\nCommits: abc1234")
        self.typed("/genprompt:next GENPROMPT-REPORT · Repo: shop api\nShould I add the rule to CLAUDE.md?\nok")
        self.typed("Did the tests pass?\nyes\nCommits: abc1234\nNext: the rule\nStatus: done\nGates: all green")
        for words in ("yes", "ok"):
            self.assertEqual(self.t("decide", "answer", "--qid", "Q-1", "--choice", "1", "--words", words)[0], 3, words)
        self.typed("yes\nand also fix the typo in the header")
        self.assertEqual(self.t("decide", "answer", "--qid", "Q-1", "--choice", "1", "--words", "yes")[0], 0)

    def test_f14_f10_an_answer_that_is_not_a_yes(self):
        for i, w in enumerate(("wait", "later", "only after the tests pass", "hmm, show me the diff first",
                               "ask me tomorrow")):
            qid = f"Q-{i}"
            self.contract_q(qid, "OR-03", "CLAUDE.md")
            self.typed(w)
            code, out = self.t("decide", "answer", "--qid", qid, "--choice", "1", "--words", w)
            self.assertEqual((code, out), (3, f'REFUSED {qid}: "{w}" is not a yes; ask him to answer yes or no\n'))
            self.assertEqual(self.t("decide", "answer", "--qid", qid, "--choice", "2", "--words", w)[0], 0, w)
        code, out = self.ask("Q-L1", "", "look", "--unit", "OR-03")
        self.assertIn("ASK       Is the picture of OR-03 right? 1. yes 2. no", out)
        self.assertEqual(self.ask("Q-L2", "Is the login picture right?", "look", "--unit", "OR-03")[0], 2)
        self.typed("change the colours first")
        self.assertEqual(self.t("decide", "answer", "--qid", "Q-L1", "--choice", "1", "--words",
                                "change the colours first")[0], 3)

    def test_g3_a_yes_with_a_no_or_a_condition_in_it_is_no_yes(self):
        # R-C190e S-1: only the first word was read
        team = load_team("team_yes_words")
        for w in ("ok but not CLAUDE.md", "go back to the old one", "yes if the tests pass", "fine, don't",
                  "sure? not now", "y'know, leave it"):
            self.assertFalse(team.is_yes(w), w)
        for w in ("yes", "yes, build it", "go ahead", "ok", "y", "Yes, go ahead with the limit."):
            self.assertTrue(team.is_yes(w), w)
        self.contract_q()
        self.typed("ok but not CLAUDE.md")
        self.assertEqual(self.t("decide", "answer", "--qid", "Q-1", "--choice", "1", "--words", "ok but not CLAUDE.md"),
                         (3, 'REFUSED Q-1: "ok but not CLAUDE.md" is not a yes; ask him to answer yes or no\n'))
        self.typed("Q-1: yes")
        self.assertEqual(self.t("decide", "answer", "--qid", "Q-1", "--choice", "1", "--words", "yes")[0], 0)

    def test_f9_f13_his_turns_go_at_a_pause(self):
        turns = self.folder / TURNS.OWNER_TURNS
        self.contract_q()
        self.typed("an ordinary message")
        self.assertTrue(turns.exists())
        self.t("stop", "--reason", "pause")
        self.assertFalse(turns.exists(), "F9: a pause")
        self.assertFalse(self.guard()["waiting"])
        self.at(9 * 60)                                      # F13: the yes lapses during the pause
        self.t("status")
        self.typed("a message during the pause")
        self.assertFalse(turns.exists())
        self.assertEqual(self.t("handover", "--resume")[0], 0)
        self.typed("back again")
        self.assertTrue(turns.exists(), "after the resume, his question and the roster wait again")

    def test_f9b_a_removal_that_leaves_nothing_waiting(self):
        turns = self.folder / TURNS.OWNER_TURNS
        self.t("roster", "seen", "--name", WB, "--ref", "0e0e0e")
        self.typed("my private note to the PE")
        self.assertTrue(turns.exists())
        self.t("roster", "remove", "--name", WB)
        self.assertFalse(self.guard()["waiting"])
        self.assertFalse(turns.exists())

    def test_f6_a_lapsed_yes_waits_for_his_go_without_a_status_call(self):
        self.at(8 * 60 + 5)
        self.typed("go")
        self.assertEqual(len(self.turns()), 1)
        code, out = self.t("roster", "yes", "--names", f"{WA},{WB}", "--words", "go")
        self.assertEqual(code, 0, out)
        self.at(17 * 60)
        code, out = self.t("message", "--unit", "OR-03", "--to", WA, "--file", self.file)
        self.assertEqual(code, 3, out)
        self.assertTrue(self.guard()["waiting"], "message wrote the lapse, as status does")

    def test_f7_a_question_shown_before_it_was_recorded(self):
        self.typed("yes")                                    # nothing waited: not kept
        self.contract_q()
        code, out = self.t("decide", "answer", "--qid", "Q-1", "--choice", "1", "--words", "yes")
        self.assertEqual((code, out), (3, "REFUSED Q-1: nothing he typed since Q-1 was recorded was kept: show him the "
                                          "question again now and record what he types\n"))

    def test_f11_the_path_is_spelled_as_git_tracks_it(self):
        self.commit("CLAUDE.md", "the old rule")
        self.send()
        code, out = self.ask("Q-1", "", "owner", "--unit", "OR-03", "--file", "claude.md")
        self.assertIn(CONTRACT_Q.format("CLAUDE.md", "OR-03"), out)
        self.answer("Q-1", 0, "yes")
        self.file = self.quoting("f11", CONTRACT_Q.format("CLAUDE.md", "OR-03"), "yes")
        self.send()
        self.assertEqual(self.report(commits=self.commit("CLAUDE.md", "edit"))[0], 0)


if __name__ == "__main__":
    unittest.main()
