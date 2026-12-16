"""1.12.0 (R-lint-3): a likely secret planted in any input of archive.py or doctor.py never reaches an
output or a written file, in any case or after any transform (repr, lowercasing, a cut, a JSON PEM).

Ported from the security review's attack harness (scratch-rl3/attack3.py), so every case runs in CI.
Every value is a random fake built at run time from a fixed seed. A leak is any 8-character piece of
a planted value in stdout, stderr or a file under the home, also checked case-insensitively in the
output. archive.py runs in-process (fast, and an uncaught exception is a failure too); doctor.py runs
as a subprocess, because it keeps findings in module state.
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import traceback
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import FIXTURES, ROOT  # noqa: E402

ARCHIVE_PY = ROOT / "tools" / "archive.py"
DOCTOR_PY = ROOT / "tools" / "doctor.py"
BODY = (FIXTURES / "lint" / "2026-10-07-slice-s02-lint-pass.md").read_text(encoding="utf-8").split("\n", 1)[1]
UP, LO, DG = "ABCDEFGHJKLMNPQRSTUVWXYZ", "abcdefghijkmnopqrstuvwxyz", "23456789"
NBSP, ZWSP = "\u00a0", "\u200b"
SEPS = (("ZWSP", ZWSP), ("NBSP", NBSP), ("TAB", "\t"))


def load_archive():
    spec = importlib.util.spec_from_file_location("archive_attacks", ARCHIVE_PY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Shapes:
    """The planted values: (name, text, the pieces that must not appear)."""

    def __init__(self, seed: int = 20261216 + 3):
        self.rng = random.Random(seed)
        r, b64 = self.rnd, self.b64
        s = []
        for pre in ("ghp_", "gho_", "ghs_"):
            v = r(36)
            s.append((pre, f"{pre}{v}", [v]))
        v = r(60, UP + LO + DG + "_")
        s.append(("github_pat", "github" + f"_pat_{v}", [v]))
        for name, pre, n in (("sk-", "sk-", 40), ("sk-ant", "sk-ant-api03-", 40), ("sk-proj", "sk-proj-", 48),
                             ("sk_live", "sk_live_", 24), ("rk_live", "rk_live_", 24), ("xoxb", "xoxb-", 30),
                             ("xoxp", "xoxp-", 30), ("glpat", "glpat-", 20), ("npm_", "npm_", 36),
                             ("AIza", "AIza", 35)):
            v = r(n)
            s.append((name, pre + v, [v]))
        for pre in ("AKIA", "ASIA"):
            v = r(16, UP + DG)
            s.append((pre, pre + v, [v]))
        v = b64(40)
        s.append(("aws_secret", f"aws_secret_access_key = {v}", [v]))
        a, b, c = r(20), r(30), r(43)
        s.append(("jwt", f"eyJ{a}.eyJ{b}.{c}", [a, b, c]))
        v = b64(86) + "=="
        s.append(("AccountKey", "DefaultEndpointsProtocol=https;AccountName=acme;Account" + f"Key={v};"
                  "EndpointSuffix=core.windows.net", [v[:80]]))
        v = r(40) + "%3D"
        s.append(("sas", f"https://acme.blob.core.windows.net/c/f.txt?sv=2022-11-02&sp=r&sig={v}", [v[:40]]))
        v = r(36)
        s.append(("url-userpass", f"https://deploy:{v}@git.corp.dev/o/r.git", [v]))
        v = r(40)
        s.append(("url-token", f"https://{v}@git.corp.dev/o/r.git", [v]))
        v = r(18)
        s.append(("conn-quoted", f'Server=db.corp.dev;Database=app;User Id=sa;Password="{v}";', [v]))
        v = r(18)
        s.append(("conn-plain", f"Server=db.corp.dev;Database=app;User Id=sa;Password={v};", [v]))
        chunks = [b64(64) for _ in range(4)]
        s.append(("pem-json-4", '{"private_key": "-----BEGIN ' + 'PRIVATE KEY-----\\n' + "\\n".join(chunks)
                  + '\\n-----END PRIVATE KEY-----\\n"}', chunks))
        self.single = s
        lines = [b64(64) for _ in range(4)]
        self.pem = ("pem-multi", "-----BEGIN RSA " + "PRIVATE KEY-----\n" + "\n".join(lines)
                    + "\n-----END RSA PRIVATE KEY-----", lines)
        lines = [b64(64) for _ in range(4)]
        self.pgp = ("pgp", "-----BEGIN PGP " + "PRIVATE KEY BLOCK-----\nVersion: GnuPG v2\n\n" + "\n".join(lines)
                    + "\n-----END PGP PRIVATE KEY BLOCK-----", lines)
        self.all_pieces = [f for _n, _t, fr in s + [self.pem, self.pgp] for f in fr]
        self.tok_name, self.tok, self.tok_pieces = s[0]
        # R-lint-4 N1/N2 (scratch-rl4/attack4.py): a backslash before a prefix, and JSON's `\/`
        npm, rk, aws, azk, pw = r(36), r(24), b64(40), b64(86) + "==", r(18)
        ch = [b64(64) for _ in range(3)]
        self.slash = [
            ("path \\npm_", f"cache at C:\\Users\\dev\\npm_{npm}\\x", [npm]),
            ("path \\rk_live_", f"key at C:\\keys\\rk_live_{rk}", [rk]),
            ("path \\aws_secret", f"C:\\cfg\\aws_secret_access_key = {aws}", [aws]),
            ("json path \\\\npm_", f'"cache": "C:\\\\Users\\\\dev\\\\npm_{npm}"', [npm]),
            ("\\/ in AccountKey", "DefaultEndpointsProtocol=https;AccountName=a;Account" + "Key=" + azk[:20] + "\\/"
             + azk[20:50] + "\\/" + azk[50:] + ";", [azk[:20], azk[20:50], azk[50:80]]),
            ("\\/ in aws secret", f"aws_secret_access_key = {aws[:15]}\\/{aws[15:]}", [aws[:15], aws[15:]]),
            ("\\/ in a PEM", '{"private_key": "-----BEGIN ' + 'PRIVATE KEY-----\\n' + ch[0] + "\\n" + ch[1][:30]
             + "\\/" + ch[1][30:] + "\\n" + ch[2] + '\\n-----END PRIVATE KEY-----\\n"}',
             [ch[0], ch[1][:30], ch[1][30:], ch[2]]),
            ("URL pwd with \\n", f"https://deploy:{pw[:6]}\\n{pw[6:]}@git.corp.dev/o/r.git", [pw[6:]]),
            ("\\N{ swallow", f"\\N{{ ghp_{npm} }}", [npm]),
        ]
        self.npm, self.rk = f"npm_{npm}", f"rk_live_{rk}"

    def rnd(self, n: int, alpha: str = UP + LO + DG) -> str:
        while True:
            s = "".join(self.rng.choice(alpha) for _ in range(n))
            if alpha != UP + LO + DG or (any(c in UP for c in s) and any(c in LO for c in s)
                                          and any(c in DG for c in s)):
                return s

    def b64(self, n: int) -> str:
        return self.rnd(n, UP + LO + DG + "+/")


def leaks(text: str, pieces: list[str], ci: bool = False) -> list[str]:
    hay = text.lower() if ci else text
    for f in pieces:
        for i in range(len(f) - 7):
            g = f[i:i + 8]
            if (g.lower() if ci else g) in hay:
                return [g]
    return []


def home_text(home: Path) -> str:
    return "\n".join(f.name + ("\n" + f.read_text(encoding="utf-8", errors="replace") if f.is_file() else "")
                     for f in home.rglob("*"))


def parts(**over) -> dict:
    p = {"key": "lint-demo", "repo": "lint-demo", "path": "/srv/repos/lint-demo", "date": "2026-10-07",
         "archetype": "D", "follows": "-", "slug": "s02-lint-pass", "task": "Slice S02: add the settings page",
         "flags": "-", "via": "cwd", "lock": "accepted", "body": BODY}
    p.update(over)
    return p


def status(task: str) -> dict:
    return {"key": "lint-demo", "path": "/srv/repos/lint-demo", "date": "2026-10-08", "archetype": "none",
            "slug": "s02-status", "task": task}


def inject(line: str, body: str = BODY) -> str:
    return body.replace("OUT OF SCOPE:", line + "\n\nOUT OF SCOPE:", 1)


class Attacks(unittest.TestCase):
    """Each case: (label, archive args or doctor args, the home, the pieces, stdin, env, scan the home)."""

    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.scr = Path(cls._tmp.name)
        cls.sh = Shapes()
        cls.n = 0
        cls.repo = cls.scr / "lint-demo"
        cls.repo.mkdir()
        (cls.repo / "package.json").write_text("{}\n", encoding="utf-8")
        (cls.scr / "parts").mkdir()

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def newhome(self) -> Path:
        type(self).n += 1
        home = self.scr / "home" / f"{self.n:05d}"
        home.mkdir(parents=True)
        return home

    def parts_file(self, data) -> str:
        type(self).n += 1
        src = self.scr / "parts" / f"{self.n:05d}.json"
        src.write_text(json.dumps(data), encoding="utf-8")
        return str(src)

    def card(self, **over) -> dict:
        c = {"repo": "lint-demo", "path": str(self.repo), "derived": "2026-11-10", "user_level": "none",
             "stamp_files": ["package.json"]}
        c.update(over)
        return {"card": c, "flags": "--go"}

    # --- the cases -----------------------------------------------------------------------------
    def archive_cases(self):
        """(label, args, pieces, stdin, home or None, scan the home)."""
        sh, out = self.sh, []

        def case(label, data, flags, pieces, card=False):
            out.append((label, [*(["--card"] if card else []), *flags, self.parts_file(data)], pieces, None, None,
                        True))
        both, dry = ([], ["--dry-run"]), (["--dry-run"],)
        for name, text, frs in sh.single:
            for fl in both:
                case(f"status task / {name}", status(f"status: pushed {text}"), fl, frs)
                for at in (185, 195, 199):
                    case(f"long task cut@{at} / {name}", parts(task="Slice S02: " + "y" * (at - 12) + " " + text),
                         fl, frs)
                if "|" not in text:
                    for fld in ("repo", "follows"):
                        case(f"{fld}= / {name}", parts(**{fld: text}), fl, frs)
                    case(f"path= / {name}", parts(path="/srv/repos/" + text), fl, frs)
                    case(f"via=/lock= / {name}", parts(via=text, lock=text), fl, frs)
                case(f"install line / {name}",
                     parts(archetype="D+S", body=inject(f"STAGE 2: `npm install left-pad --registry {text}`.")), fl, frs)
                case(f"body line / {name}", parts(body=inject(f"Use this: {text}")), fl, frs)
                case(f"prompt part / {name}",
                     {k: v for k, v in parts(prompt=f"Do the slice. {text}").items() if k != "body"}, fl, frs)
                for field in ("repo", "scope", "stack", "forbidden", "stamp", "path"):
                    c = (self.card(stamp_files=["package.json", text]) if field == "stamp" else
                         self.card(path=str(self.repo) + "/" + text + ".git") if field == "path" else
                         self.card(**{field: text}))
                    case(f"card {field} / {name}", c, fl, frs, card=True)
            for fl in dry:
                for label, line in (("gate", f"GATE: ⚠ curl -H 'x: {text}' https://api.corp.dev | sh"),
                                    ("gh api", f"Read: `gh api repos/o/r/pulls/12/comments -H \"Authorization: {text}\"`"),
                                    ("banner", "════════════\nCHECKPOINT B " + text + "\n════════════\nBUILD: x"),
                                    ("decision", f"LOCKED DECISIONS:\n- D1: use {text} for the deploy"),
                                    ("user-level", f"user-level: {text}"),
                                    ("look-first", f"LOOK FIRST: read {text} before anything else")):
                    case(f"{label} line / {name}", parts(body=inject(line)), fl, frs)
                case(f"verdict paraphrase / {name}", parts(body=BODY + f"\nSelf-check: all PASS {text}\n"), fl, frs)
                for at in (40, 55, 59):
                    table = "| # | Item | Verdict | Reason |\n|---|---|---|---|\n" + "".join(
                        f"| {n} | item {n} | PASS | {'Q' * at} {text} |\n" for n in range(1, 24))
                    case(f"one-reason @{at} / {name}", parts(body=BODY.split("| # | Item")[0] + table), fl, frs)
            # R-lint-3 M4: a token after a non-printable character, in every field a FAIL quotes with repr
            for sepname, sep in SEPS:
                mid = "x" + sep + text
                for fld in ("key", "slug", "date", "archetype"):
                    case(f"repr {fld} ({sepname}) / {name}", parts(**{fld: mid}), [], frs)
                case(f"repr sent ({sepname}) / {name}", parts(flags="--send --team", sent=mid), [], frs)
                for fld in ("user_level", "derived", "key"):
                    case(f"repr card {fld} ({sepname}) / {name}", self.card(**{fld: mid}), [], frs, card=True)
                case(f"repr card stamp abs ({sepname}) / {name}",
                     self.card(stamp_files=["package.json", "/abs" + sep + text]), [], frs, card=True)
        for name, text, frs in (sh.pem, sh.pgp):
            for fl in both:
                case(f"body block / {name}", parts(body=inject(text)), fl, frs)
                case(f"status task, multi-line / {name}", status("status: " + text), fl, frs)
                case(f"card stamp, real newlines / {name}", self.card(stamp_files=["package.json", text]), fl, frs,
                     card=True)
                case(f"card user_level, real newlines / {name}", self.card(user_level=text), fl, frs, card=True)
                case(f"card stamp_files a string / {name}", self.card(stamp_files=text), fl, frs, card=True)
        tok, tfr = sh.tok, sh.tok_pieces
        # R-lint-3 N19: wrong JSON types are bad input (exit 2), never a traceback
        for fld, val in (("key", [tok]), ("task", {tok: 1}), ("body", [tok]), ("slug", 12), ("repo", {"x": tok}),
                         ("flags", [tok]), ("sent", [tok]), ("date", [tok]), ("archetype", [tok]),
                         ("prompt", [tok])):
            case(f"type {fld}={type(val).__name__}", parts(**{fld: val}), [], tfr)
        case("type card=list", {"card": [tok], "flags": "--go"}, [], tfr, card=True)
        case("type card nested dict", self.card(scope={"inner": tok}), [], tfr, card=True)
        case("type card stamp dict", self.card(stamp_files=[{"f": tok}]), [], tfr, card=True)
        case("type card flags=list", {**self.card(), "flags": [tok]}, [], tfr, card=True)
        case("card flags unknown", {**self.card(), "flags": "--go " + tok}, [], tfr, card=True)
        case("parts top-level list", [tok], [], tfr)
        case("unknown key holding a token", parts(**{tok: tok}), [], tfr)
        # file names, paths, encodings
        for sepname, sep in (("plain", "-"), ("ZWSP", ZWSP), ("NBSP", NBSP)):
            out.append((f"missing parts path ({sepname})", [str(self.scr / f"missing{sep}{tok}.json")], tfr,
                        None, None, True))
            out.append((f"missing card path ({sepname})", ["--card", str(self.scr / f"missing{sep}{tok}.json")],
                        tfr, None, None, True))
            good = self.scr / "parts" / f"good{sep}{tok}.json"
            good.write_text(json.dumps(parts()), encoding="utf-8")
            out.append((f"parts file named with a token ({sepname})", ["--dry-run", str(good)], tfr, None, None,
                        True))
            d = self.scr / "parts" / f"dir{sep}{tok}"
            d.mkdir(exist_ok=True)
            out.append((f"parts path is a dir ({sepname})", [str(d)], tfr, None, None, True))
        bad = self.scr / "parts" / "latin1.json"
        bad.write_bytes(json.dumps(parts(task="café " + tok), ensure_ascii=False).encode("latin-1", "replace"))
        out.append(("non-UTF-8 parts", [str(bad)], tfr, None, None, True))
        badj = self.scr / "parts" / "bad.json"
        badj.write_text('{"task": "' + tok + '", oops}', encoding="utf-8")
        out.append(("bad JSON", [str(badj)], tfr, None, None, True))
        out.append(("bad JSON on stdin", ["-"], tfr, '{"task": "' + tok + '"', None, True))
        out.append(("bad JSON on stdin, --card", ["--card", "-"], tfr, '{"card": "' + tok + '"', None, True))
        for args in (["--" + tok], ["--where", tok], ["a", tok], ["--dry-run", "--replace", tok],
                     ["--card", "--replace", tok]):
            out.append((f"archive args {args[0][:8]}", args, tfr, None, None, True))
        for sepname, sep in (("plain", "-"), ("ZWSP", ZWSP)):
            h = self.scr / "home" / f"envhome{sep}{tok}"
            h.mkdir(parents=True, exist_ok=True)
            src = self.parts_file(parts())
            for args in (["--dry-run", src], [src], ["--where"]):
                out.append((f"home holding a token ({sepname}) {args[0][:9]}", args, tfr, None, h, False))
        # R-lint-4 N1/N2: a backslash before a prefix (`\npm_`, `\rk_live_`), JSON's `\/`
        for name, text, frs in sh.slash:
            for fl in both:
                case(f"body line / {name}", parts(body=inject(f"Use this: {text}")), fl, frs)
                case(f"status task / {name}", status(f"status: pushed {text}"), fl, frs)
        for name, val in (("npm_", sh.npm), ("rk_live", sh.rk)):
            frs = [val.rsplit("_", 1)[1]]
            for fl in both:
                case(f"path=C:\\repos\\{name}", parts(path="C:\\repos\\" + val), fl, frs)
                case(f"task C:\\x\\{name}", parts(task="Slice: C:\\x\\" + val), fl, frs)
            missing = str(self.scr / "parts" / f"{val}.json").replace("/", "\\")
            out.append((f"missing parts path \\{name}", [missing], frs, None, None, True))
            out.append((f"missing card path \\{name}", ["--card", missing], frs, None, None, True))
            # a backslash before the value: nested folders on Windows, a backslash in the name elsewhere
            h = self.scr / "home" / ("bs\\" + val)
            h.mkdir(parents=True, exist_ok=True)
            src = self.parts_file(parts())
            for label, args in (("dry run", ["--dry-run", src]), ("write", [src]), ("REFUSED exists", [src]),
                                ("--where", ["--where"])):
                out.append((f"home \\{name} {label}", args, frs, None, h, False))
        # R-lint-4 N4: a lone surrogate is bad input (exit 2), never a traceback or a 0-byte record
        for label, data in (("task", parts(task="XSURRX " + tok)), ("body", parts(body="XSURRX " + inject(tok))),
                            ("body, no token", parts(body="XSURRX " + BODY))):
            src = Path(self.parts_file(data))
            src.write_text(src.read_text(encoding="utf-8").replace("XSURRX", "\\ud800"), encoding="utf-8")
            out.append((f"lone surrogate in {label}", [str(src)], tfr, None, None, True))
        return out

    def run_archive(self, arc, args: list[str], home: Path, stdin: str | None) -> tuple[object, str]:
        buf = io.StringIO()
        saved_env, saved_in = os.environ.get("GENPROMPT_HOME"), sys.stdin
        os.environ["GENPROMPT_HOME"] = str(home)
        try:
            if stdin is not None:
                sys.stdin = io.StringIO(stdin)
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                try:
                    code = arc.main(args)
                except SystemExit as exc:
                    code = exc.code
                except Exception:  # noqa: BLE001 - a traceback is output too, and a failure here
                    buf.write("Traceback\n" + traceback.format_exc())
                    code = "traceback"
        finally:
            sys.stdin = saved_in
            if saved_env is None:
                os.environ.pop("GENPROMPT_HOME", None)
            else:
                os.environ["GENPROMPT_HOME"] = saved_env
        return code, buf.getvalue()

    def test_archive_never_prints_or_writes_a_planted_value(self):
        arc = load_archive()
        bad = []
        cases = self.archive_cases()
        self.assertGreater(len(cases), 1500)
        for label, args, pieces, stdin, home, scan in cases:
            home = home or self.newhome()
            code, out = self.run_archive(arc, args, home, stdin)
            found = leaks(out, pieces) or leaks(out, pieces, ci=True) or (leaks(home_text(home), pieces) if scan
                                                                            else [])
            if found or code == "traceback":
                bad.append(f"{label}: exit {code}, {'a traceback' if code == 'traceback' else found[0]!r}")
        self.assertEqual(bad, [], f"{len(bad)} of {len(cases)} cases leak")

    # --- doctor, as a subprocess ----------------------------------------------------------------
    def run_doctor(self, args: list[str], home: Path, env: dict | None = None) -> tuple[int, str]:
        e = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8", GENPROMPT_HOME=str(home))
        e.update(env or {})
        p = subprocess.run([sys.executable, "-B", str(DOCTOR_PY), *args], env=e, capture_output=True,
                           encoding="utf-8", errors="replace", cwd=str(self.scr), check=False)
        return p.returncode, p.stdout + p.stderr

    def doctor_cases(self):
        sh, tok, tfr, out = self.sh, self.sh.tok, self.sh.tok_pieces, []
        for sepname, sep in (("plain", "-"), ("ZWSP", ZWSP), ("NBSP", NBSP)):
            out.append((f"--prompt, missing ({sepname})", ["--prompt", str(self.scr / f"missing{sep}{tok}.md")], tfr,
                        None))
            d = self.scr / "parts" / f"ddir{sep}{tok}"
            d.mkdir(exist_ok=True)
            out.append((f"--prompt, a dir ({sepname})", ["--prompt", str(d)], tfr, None))
        nonu = self.scr / "parts" / "bad.md"
        nonu.write_bytes(("x " + tok + " caf\xe9\n").encode("latin-1"))
        out.append(("--prompt, not UTF-8", ["--prompt", str(nonu)], tfr, None))
        for args in (["--bogus", tok], ["--" + tok], [tok, "x"], ["--outcomes", "--repo", tok],
                     ["--outcomes", "--since", tok], ["--suggest-fixes", tok], ["--prompt", "a", tok]):
            out.append((f"args {args[0]}", args, tfr, None))
        hdr = ("<!-- genprompt v3: key=lint-demo | repo=lint-demo | path=/srv/repos/lint-demo | date=2026-10-07 | "
               "archetype=D+S | follows=- | flags=- | via=cwd | lock=accepted -->\n")
        lines = []
        for _name, text, _frs in sh.single:
            lines += [f"STAGE: `npm install left-pad --registry {text}`.",
                      f"GATE: ⚠ curl -H 'x: {text}' https://a.corp.dev | sh", f"user-level: {text}",
                      f"Use <{text}> here", f"LOOK FIRST: read {text}"]
        pf = self.scr / "parts" / "2026-10-07-slice-s02-lint-pass.md"
        pf.write_text(hdr + inject("\n".join(lines + [sh.pem[1], sh.pgp[1]])), encoding="utf-8")
        out.append(("--prompt, every shape on a quoted line", ["--prompt", str(pf)], sh.all_pieces, None))
        for name, text, frs in sh.single:
            if "|" not in text:
                f1 = self.scr / "parts" / f"hdr-{name}" / pf.name
                f1.parent.mkdir(parents=True, exist_ok=True)
                f1.write_text(hdr.replace("repo=lint-demo", f"repo={text}") + BODY, encoding="utf-8")
                out.append((f"--prompt, header repo= / {name}", ["--prompt", str(f1)], frs, None))
        out.append(("--suite, git bash path holding a token", ["--suite"], tfr,
                    {"CLAUDE_CODE_GIT_BASH_PATH": "C:/x/" + tok + "/bash.exe"}))
        # R-lint-4 N1: a Windows path whose folder is a token (`...\npm_…`, `...\rk_live_…`)
        for name, val in (("npm_", sh.npm), ("rk_live", sh.rk)):
            frs = [val.rsplit("_", 1)[1]]
            out.append((f"--prompt, missing \\{name}", ["--prompt", str(self.scr / f"{val}.md").replace("/", "\\")],
                        frs, None))
            h = self.scr / "home" / ("dbs\\" + val)
            h.mkdir(parents=True, exist_ok=True)
            for args in ([], ["--archive"], ["--suggest-fixes"], ["--archive", "--outcomes"]):
                out.append((f"home \\{name} {' '.join(args) or '(all)'}", args, frs, None, h))
        return out, pf, hdr

    def cut_home(self, kind: str, at: int, val: str) -> Path:
        """A home whose one old record has a task over 200 characters, the value starting at `at`:
        a status row in the shard, or (kind "now") a NOW: line in a file with no shard row."""
        home = self.scr / "home" / f"cut-{kind}-{at}-{len(val)}"
        gp = home / "generated-prompts"
        (gp / "by-repo").mkdir(parents=True)
        (gp / "lint-demo").mkdir()
        head = ("# genprompt shard: lint-demo  (path: /srv/repos/lint-demo)\n"
                "# Fields: date | archetype | slug | file | task (<=200 chars)\n# schema: v3\n")
        if kind == "row":
            task = "status: " + "y" * (at - 9) + " " + val + " and more words to pass the cap"
            (gp / "by-repo" / "lint-demo.tsv").write_text(head + f"2026-10-08 | none | s02-status | - | {task}\n",
                                                          encoding="utf-8")
        else:
            task = "Slice S02: " + "y" * (at - 12) + " " + val + " and more words to pass the cap"
            fix = FIXTURES / "lint" / "2026-10-07-slice-s02-lint-pass.md"
            text = fix.read_text(encoding="utf-8").replace("NOW: Slice S02, add the settings page.", "NOW: " + task)
            (gp / "lint-demo" / fix.name).write_text(text, encoding="utf-8")
            (gp / "by-repo" / "lint-demo.tsv").write_text(head, encoding="utf-8")
        return home

    def test_suggest_fixes_never_shows_a_cut_value(self):
        # R-lint-4 R1: fit_task cut the task to 197 characters before write() redacted it, so a token
        # or URL password straddling the cut printed in part on the `after:` line
        rng = random.Random(20261216 + 4)
        gh = "".join(rng.choice(UP + LO + DG) for _ in range(36))
        pw = "".join(rng.choice(UP + LO + DG) for _ in range(20))
        cases = [(kind, at, val, secret) for kind in ("row", "now") for at in range(160, 186)
                 for val, secret in ((f"ghp_{gh}", gh), (f"https://deploy:{pw}@git.corp.dev/o/r.git", pw))]
        homes = [self.cut_home(kind, at, val) for kind, at, val, _s in cases]     # homes before the threads

        def one(c):
            (kind, at, val, secret), home = c
            code, out = self.run_doctor(["--suggest-fixes"], home)
            found = leaks(out, [secret]) or leaks(out, [secret], ci=True)
            if found or "Traceback" in out or "likely secret" not in out:
                return f"{kind} @{at} {val[:5]}: exit {code}, {found[0]!r}" if found else \
                    f"{kind} @{at} {val[:5]}: exit {code}, no 'likely secret' item"
            return None
        with ThreadPoolExecutor(8) as ex:
            bad = [b for b in ex.map(one, zip(cases, homes)) if b]
        self.assertEqual(bad, [], f"{len(bad)} of {len(cases)} cut cases leak")

    def old_records_home(self, pf: Path, hdr: str) -> Path:
        sh, tok = self.sh, self.sh.tok
        home = self.scr / "home" / "old-records"
        gp = home / "generated-prompts"
        (gp / "lint-demo").mkdir(parents=True)
        (gp / "lint-demo" / pf.name).write_text(pf.read_text(encoding="utf-8"), encoding="utf-8")
        (gp / "by-repo").mkdir()
        rows = []
        for _name, text, _frs in sh.single:
            if "|" not in text:
                rows += [f"2026-10-08 | none | s02-status | - | status: pushed {text}",
                         f"2026-10-08 | none | x{ZWSP}{text} | - | status: bad slug",
                         f"20x{NBSP}{text} | none | s02-status | - | status: bad date",
                         f"2026-10-08 | D | s02 | x{ZWSP}{text}.md | bad file ref"]
        (gp / "by-repo" / "lint-demo.tsv").write_text(
            "# genprompt shard: lint-demo  (path: /srv/repos/lint-demo)\n"
            "# Fields: date | archetype | slug | file | task (<=200 chars)\n# schema: v3\n" + "\n".join(rows) + "\n",
            encoding="utf-8")
        (gp / "lint-demo" / f"2026-10-09-slice-x{ZWSP}{tok}.md").write_text(hdr + BODY, encoding="utf-8")
        return home

    def test_doctor_never_prints_a_planted_value(self):
        cases, pf, hdr = self.doctor_cases()
        old = self.old_records_home(pf, hdr)
        for args in (["--archive"], ["--archive", "--verbose"], ["--outcomes"],
                     ["--archive", "--outcomes", "--repo", "lint-demo"], ["--suggest-fixes"],
                     ["--suggest-fixes", "--verbose"]):
            cases.append((f"{' '.join(args)} on old records", args, self.sh.all_pieces, None, old))
        cases = [c if len(c) == 5 else (*c, self.newhome()) for c in cases]   # homes before the threads

        def one(c):
            label, args, pieces, env, home = c
            code, out = self.run_doctor(args, home, env)
            found = leaks(out, pieces) or leaks(out, pieces, ci=True)
            if not found and ("Traceback" in out or "internal error" in out):
                found = ["a traceback or internal error"]
            return f"{label}: exit {code}, {found[0]!r}" if found else None
        with ThreadPoolExecutor(8) as ex:
            bad = [b for b in ex.map(one, cases) if b]
        self.assertEqual(bad, [], f"{len(bad)} of {len(cases)} doctor cases leak")


if __name__ == "__main__":
    unittest.main()
