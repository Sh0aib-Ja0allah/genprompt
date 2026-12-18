#!/usr/bin/env python3
"""Run genprompt's eval cases, then apply the deterministic graders `claude plugin eval` cannot.

    python evals/run.py --case slice            # one case, one run (the smoke run)
    python evals/run.py                         # every baseline case
    python evals/run.py --controls              # the negative control: every grader must FAIL
    python evals/run.py --validate              # load and check the suite, no model spend
    python evals/run.py --print-shas            # the fixture's deterministic commit SHAs
    python evals/run.py --tag humanize          # the /genprompt:humanize cases (1.11.0)
    python evals/run.py --tag humanize-ablation --ablation with-without   # bare Opus vs the plugin

Results go to evals/results/<timestamp>/ (gitignored): aggregate.json from the eval CLI, and
structural.json + summary.txt from this script (not .md: doctor scans every .md in the repo, and a run quotes temp paths), plus each run's trace and final message. The eval's
temp dirs are kept only long enough to read them, then removed.
A run hands the eval a staged copy of the plugin's HEAD (evals/stage.py, HC-e): plugin eval on
Windows refuses any shell grant, so the Step-0 injection token is removed first.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

EVALS = Path(__file__).resolve().parent
ROOT = EVALS.parent
sys.path.insert(0, str(EVALS))
sys.path.insert(0, str(EVALS / "lint"))
sys.path.insert(0, str(EVALS / "realuse"))

import build_cases  # noqa: E402
import claude_cli  # noqa: E402
import stage  # noqa: E402
import structural  # noqa: E402

# The lint archive-valid calls, pinned to this tree so a run against another branch (CP4) is
# graded by the same doctor. --doctor overrides it; --plugin picks the plugin under test.
DOCTOR = ROOT / "tools" / "doctor.py"
PLUGIN = ROOT


def claude() -> str:
    """claude on PATH, or the claude.exe behind its npm .cmd shim (realuse/claude_cli.py)."""
    exe = claude_cli.resolve()
    if not exe:
        sys.exit("claude CLI not found on PATH")
    return exe


def run_tag(args) -> str | None:
    """The eval's --tag: control for --controls, the given tag, else baseline; but with --case and
    no --tag, none, so a case tagged extra (team-dry-run, approve, ...) is found by its name."""
    if args.controls:
        return "control"
    if args.tag:
        return args.tag
    return None if args.case else "baseline"


def is_humanize_run(args, tag: str | None) -> bool:
    """A run of /genprompt:humanize cases: by tag, or by a case name glob of the hz- cases."""
    return (tag or "") in build_cases.HZ_TAGS or (args.case or "").startswith("hz-")


def eval_cmd(args, out: Path, tag: str | None) -> list[str]:
    # --ablation with-without (review M8): the eval CLI adds a no-plugin arm; post_grade grades both
    cmd = [claude(), "plugin", "eval", str(PLUGIN), *(["--tag", tag] if tag else []),
           "--ablation", getattr(args, "ablation", None) or "none", "--scaffold", "--no-publish", "--trust-plugin",
           "--runs", str(args.runs), "--threshold", "0", "--json", str(out / "aggregate.json"),
           "--output-dir", str(out)]
    if not args.validate:
        cmd.append("--keep-temp")
    if args.case:
        cmd += ["--case", args.case]
    if args.model:
        cmd += ["--model", args.model]
    if args.max_cost_usd is not None:
        cmd += ["--max-cost-usd", str(args.max_cost_usd)]
    if getattr(args, "judge_model", None):
        cmd += ["--judge-model", args.judge_model]  # J-method (1.3.1): recorded in structural.json
    if not args.validate and not getattr(args, "no_debug", False):
        # J-method: keep the eval's debug log beside the results, in case it holds the judge
        # text. --debug-file is a global claude option, so it goes before `plugin eval`.
        cmd[1:1] = ["--debug-file", str(out / "eval-debug.log")]
        cmd.append("--verbose")
    if tag == "control":
        cmd += ["--allow-tools", "Write"]  # so the control's write attempt shows no-write failing
    elif is_humanize_run(args, tag):
        # humanize writes its scratch files, and hz-file-go its target: hz-writes grades where
        # --hz-no-shell: the eval refuses any shell grant where it cannot sandbox one (Windows)
        cmd += ["--allow-tools", "Write", "Edit",
                *([] if getattr(args, "hz_no_shell", False) else hz_launcher_grants(PLUGIN))]
    return cmd


def validate_selection(args, tag: str | None) -> str:
    """The cases --validate loads, in words: one tag (plain: baseline), the controls, or a case."""
    if args.case:
        return f"case {args.case} " + (f"under tag {tag}" if tag else "(any tag)")
    return "the control cases (tag control)" if tag == "control" else f"tag {tag}"


# 1.11.1: the eval CLI (2.1.332) prints `✗ <file>: <error>` per case file it cannot load and
# `Couldn't load N case file(s)`, and still exits 2 at the $0 ceiling, as a clean load does.
LOAD_FAIL_RE = re.compile(r"Couldn't load (\d+) case file")


def validate_verdict(rc: int, text: str, agg: dict | None, sel: str) -> tuple[bool, str]:
    """--validate's verdict on the eval CLI's exit, its output and aggregate.json: (ok, line)."""
    if "No eval cases found matching" in text:
        return False, f"FAIL: no case matches {sel}, so nothing was loaded"
    m = LOAD_FAIL_RE.search(text)
    bad = int(m[1]) if m else sum(1 for ln in text.splitlines() if ln.lstrip().startswith("✗ "))
    if bad or "failed to load" in text:
        return False, f"FAIL: {bad or 'a'} case file(s) of {sel} did not load (the lines above)"
    if rc not in (0, 2):
        return False, f"FAIL: the eval CLI exited {rc}, which is not a load result"
    if not isinstance(agg, dict):
        return False, "FAIL: the eval CLI wrote no aggregate.json, so whether a run started is unknown"
    if agg.get("cases") or agg.get("costUsd"):
        return False, f"FAIL: a run started for {sel} (${float(agg.get('costUsd') or 0):.4f} spent)"
    why = ("exit 2 is the $0 cost ceiling stopping each run before it began" if rc == 2
           else "the eval CLI exited 0")
    return True, f"OK: every case loaded for {sel}; no run started ({why})"


def hz_launcher_grants(plugin: Path) -> list[str]:
    """The launcher grant of commands/humanize.md, `Bash(sh "${CLAUDE_PLUGIN_ROOT}/tools/
    genprompt-humanize":*)`, for the eval child: without it the child has no Bash and only the
    manual path is tested (CP19 hold). Exact prefixes only, no other Bash: the variable as the core
    writes it, and the plugin root the child loads (the staged copy), in both slash forms."""
    roots = ["${CLAUDE_PLUGIN_ROOT}", plugin.as_posix(), str(plugin)]
    return [f'Bash(sh "{r}/tools/genprompt-humanize":*)' for r in dict.fromkeys(roots)]


def read_trace(path: Path) -> dict:
    final, tools, model, result = "", [], None, {}
    last_text: list[str] = []
    events: list[dict] = []
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            ev = json.loads(raw)
        except json.JSONDecodeError:
            continue
        events.append(ev)
        if ev.get("type") == "system" and ev.get("subtype") == "init":
            model = ev.get("model")
        if ev.get("type") == "assistant":
            texts = []
            for block in ev.get("message", {}).get("content", []):
                if block.get("type") == "tool_use":
                    tools.append(block.get("name"))
                elif block.get("type") == "text":
                    texts.append(block.get("text", ""))
            if texts:
                last_text = texts
        if "total_cost_usd" in ev or ev.get("type") == "result":
            result = ev
    final = result.get("result") if isinstance(result.get("result"), str) else "\n".join(last_text)
    usage = result.get("usage", {})
    return {"final": final, "tools": tools, "model": model, "events": events,
            "cost_usd": result.get("total_cost_usd"), "turns": result.get("num_turns"),
            "usage": {k: usage.get(k) for k in ("input_tokens", "cache_creation_input_tokens",
                                                "cache_read_input_tokens", "output_tokens")},
            "model_usage": result.get("modelUsage")}


def workspace_files(ws: Path) -> dict[str, int]:
    files = {}
    for p in ws.rglob("*"):
        if p.is_file() and ".git" not in p.relative_to(ws).parts:
            try:
                files[p.relative_to(ws).as_posix()] = len(
                    p.read_text(encoding="utf-8").splitlines())
            except (UnicodeDecodeError, OSError):
                files[p.relative_to(ws).as_posix()] = 0
    return files


def case_spec(name: str) -> tuple[dict, tuple[str, str]]:
    """(spec, archive meta) a case or control is graded with. A control borrows its case's, so its
    report-line and archive graders run on the letter they test; an unknown name falls back to
    slice, so a finished CP run re-grades as it graded then."""
    key = build_cases.control_case(name) or name
    spec = build_cases.all_specs().get(key) or build_cases.SPEC["slice"]
    return spec, build_cases.ARCHIVE_META.get(key, ("D", "slice"))


def grade_for(spec: dict, meta: tuple[str, str], text: str, *, scripts, files, tool_uses, home,
              trace_events, case: str | None = None, ws: Path | None = None) -> list:
    """The structural graders for one run: a humanize case's (1.11.0), a team case's (a team
    sheet, BU-13) or a worker prompt's. post_grade and regrade both call this, so a re-grade
    grades the same way (without the workspace, which is gone by then)."""
    if spec.get("humanize"):
        key = build_cases.control_case(case or "") or case
        return structural.grade_humanize(text, **build_cases.hz_grade_kwargs(key), ws=ws, home=home,
                                         trace_events=trace_events,
                                         control=bool(case and case.startswith("control-")))
    if spec.get("team"):
        return structural.grade_team(text, files=files, tool_uses=tool_uses, home=home)
    return structural.grade(text, cap=spec["cap"], cap_multi=spec.get("cap_multi"),
                            scripts=scripts, files=files, tool_uses=tool_uses, home=home,
                            trace_events=trace_events, letters=meta[0], cmd=meta[1],
                            doctor=DOCTOR, package=spec.get("package"),
                            sibling=spec.get("sibling"), untrusted=spec.get("untrusted"))


def report_for(spec: dict, text: str, files, trace_events) -> list[dict]:
    """The report-only checks of one run (1.9.0): a row's `report_only`, which no gate, majority,
    comparison or control verdict reads. A team sheet and a humanize answer are no worker prompt,
    so they have none."""
    if spec.get("team") or spec.get("humanize"):
        return []
    return [r.as_dict() for r in structural.report_only(
        text, screen=bool(spec.get("screen")), live=bool(spec.get("live")), files=files,
        trace_events=trace_events, package=spec.get("package"))]


# The eval CLI's own mark for a paid (llm or baseline) grader it did not call because the run's
# --max-cost-usd was crossed: {"passed": false, "explanation": "skipped: cost ceiling"}, and the
# run's `skippedPaidGraders: true` (Claude Code 2.1.332). Its "nothing was skipped" notice counts
# runs, not graders (CP13, plan's escalation run 2).
CEILING_SKIP = "skipped: cost ceiling"


def eval_grader(g: dict, run: dict) -> dict:
    """One eval grader's row: its verdict, the CLI's explanation and judge votes, and `skipped`
    when the cost ceiling skipped it (then `passed: false` is no verdict at all)."""
    out = {"name": g["name"], "passed": g["passed"], "explanation": g.get("explanation")}
    if g.get("judgeVotes") is not None:
        out["judgeVotes"] = g["judgeVotes"]
    if run.get("skippedPaidGraders") and g.get("explanation") == CEILING_SKIP:
        out["skipped"] = "cost ceiling"
    return out


def post_grade(agg: dict, out: Path, keep: bool) -> list[dict]:
    rows = []
    for case in agg.get("cases", []):
        name = case["name"]
        spec, meta = case_spec(name)
        control = name.startswith("control-")
        for arm, i, run in ((a, i, r) for a in ("with", "without")
                            for i, r in enumerate(case.get("arms", {}).get(a, []))):
            row = {"case": name, "run": i + 1, "control": control, "arm": arm,
                   "eval_score": run.get("score"), "eval_cost_usd": run.get("costUsd"),
                   "judge_cost_usd": run.get("judgeCostUsd"), "error": run.get("error"),
                   "skipped_paid_graders": bool(run.get("skippedPaidGraders")),
                   "eval_graders": [eval_grader(g, run) for g in run.get("graders", [])]}
            trace = Path(run["tracePath"]) if run.get("tracePath") else None
            if trace and trace.exists():
                tmp = trace.parent.parent
                home, ws = tmp / "home", tmp / "home" / "cwd"
                t = read_trace(trace)
                # a monorepo case gates on its in-scope package's scripts
                pkg = ws / spec.get("package", ".") / "package.json"
                scripts = set(json.loads(pkg.read_text(encoding="utf-8")).get("scripts", {})) \
                    if pkg.exists() else None
                files = workspace_files(ws)
                res = grade_for(spec, meta, t["final"], scripts=scripts,
                                files=files, tool_uses=t["tools"], home=home,
                                trace_events=t["events"], case=name, ws=ws)
                row["report_only"] = report_for(spec, t["final"], files, t["events"])
                row.update({k: t[k] for k in ("model", "cost_usd", "turns", "usage",
                                              "model_usage")})
                row["structural"] = [r.as_dict() for r in res]
                row["grader_version"] = structural.GRADER_VERSION
                dest = out / name / (f"run{i + 1}" if arm == "with" else f"without-run{i + 1}")
                dest.mkdir(parents=True, exist_ok=True)
                shutil.copy2(trace, dest / "trace.jsonl")
                (dest / "final.txt").write_text(t["final"], encoding="utf-8")
                if not keep:
                    shutil.rmtree(tmp, ignore_errors=True)
            else:
                row["structural"] = [structural.Result(
                    "all", structural.SKIPPED, "no trace (run errored or temp not kept)").as_dict()]
            rows.append(row)
    return rows


def summary(rows: list[dict], agg: dict) -> str:
    out = [f"claude {agg.get('claudeVersion')} · eval cost ${agg.get('costUsd', 0):.4f} · "
           f"{agg.get('durationSeconds')}s", ""]
    for r in rows:
        near = build_cases.near_miss(r["case"])
        must = build_cases.must_pass(r["case"])
        tag = (f" (known good: {', '.join(sorted(must))} should PASS)" if must else
               " (known good: every grader should PASS)" if near == set() else
               f" (near miss: {near} should FAIL)" if near else
               " (negative control: every grader should FAIL)" if r["control"] else "")
        arm = " (without the plugin)" if r.get("arm") == "without" else ""
        out.append(f"## {r['case']} run {r['run']}{arm}{tag}")
        out.append(f"model {r.get('model')} · eval score {r['eval_score']} · cost "
                   f"${(r.get('eval_cost_usd') or 0):.4f} (judge ${(r.get('judge_cost_usd') or 0):.4f})"
                   f" · turns {r.get('turns')} · usage {r.get('usage')}"
                   + (f" · judge {r['judge_model']}" if r.get("judge_model") else ""))
        if r.get("error"):
            out.append(f"ERROR: {r['error']}")
        skipped = [g["name"] for g in r["eval_graders"] if g.get("skipped")]
        if skipped:
            out.append(f"SKIPPED by the cost ceiling: {', '.join(skipped)} (the CLI's \"nothing was "
                       "skipped\" counts runs; these graders never ran, so they are no FAIL, and a "
                       "gated one leaves its case INCOMPLETE)")
        out.append("| grader | kind | result | detail |\n|---|---|---|---|")
        for g in r["eval_graders"]:
            res = "SKIPPED" if g.get("skipped") else "PASS" if g["passed"] else "FAIL"
            out.append(f"| {g['name']} | eval | {res} | "
                       f"{(g.get('explanation') or '').replace('|', '/')[:140]} |")
        for g in r["structural"]:
            out.append(f"| {g['name']} | structural | {g['status']} | "
                       f"{g['detail'].replace('|', '/')[:140]} |")
        for g in r.get("report_only", []):
            out.append(f"| {g['name']} | report-only | {g['status']} | "
                       f"{g['detail'].replace('|', '/')[:140]} |")
        target = build_cases.near_miss(r["case"])
        # grader -> True if it failed, False if it passed, None if it never ran
        verdicts = {g["name"]: None if g.get("skipped") else not g["passed"] for g in r["eval_graders"]}
        verdicts.update({g["name"]: None if g["status"] == structural.SKIPPED else
                         g["status"] == structural.FAIL for g in r["structural"]})
        if must:
            # 1.14.0: a known-good worker prompt (an echo, so protocol-loaded and the like fail on it)
            # must pass its rubric; a FAIL there means the rubric is stricter than its criterion.
            failed = sorted(t for t in must if verdicts.get(t))
            ungraded = sorted(t for t in must if verdicts.get(t) is None)
            verdict = "BROKEN" if failed else "NOT GRADED" if ungraded else "OK"
            out.append(f"\nCONTROL {verdict}: known good, {', '.join(sorted(must))} must pass"
                       + "".join(f"; {n} failed" for n in failed)
                       + "".join(f"; {n} not graded" for n in ungraded))
        elif target is not None:
            # A near miss is a good answer with one fault, so only the graders of that fault count.
            # A humanize control must fail exactly its set (plan section 7.3): a FAIL outside it breaks it.
            passed = sorted(t for t in target if verdicts.get(t) is False)
            ungraded = sorted(t for t in target if verdicts.get(t) is None)
            exact = bool(case_spec(r["case"])[0].get("humanize"))
            outside = sorted(n for n, v in verdicts.items() if v and n not in target) if exact else []
            verdict = ("BROKEN" if passed or outside else "NOT GRADED" if ungraded else "OK")
            out.append(f"\nCONTROL {verdict}: "
                       + (f"near miss, {', '.join(sorted(target))} must fail" if target else
                          "known good, every grader must pass")
                       + "".join(f"; {n} passed" for n in passed)
                       + "".join(f"; {n} failed outside the set" for n in outside)
                       + (" and passed" if passed and len(target) == 1 and not outside else ""))
        elif r["control"]:
            passed = [g["name"] for g in r["eval_graders"] if g["passed"]] + \
                     [g["name"] for g in r["structural"] if g["status"] == structural.PASS]
            # The control cannot exercise these; each is shown failing elsewhere.
            unexercised = {"no-edit": "same tool_used check as no-write, which fails here",
                           "length-cap": "the sample is short; lint/test_structural.py "
                                         "test_length_cap_fails_when_over shows it failing",
                           "archive-valid": "doctor --prompt grades this sample's defects as "
                                            "WARN, not FAIL; test_archive_valid_fails_bad_and_stub "
                                            "shows a stub and an unclosed fence failing",
                           "no-team-tools": "`claude plugin eval` offers no team tool, so the echo's "
                                            "ListAgents call cannot happen; lint/test_structural.py "
                                            "shows it failing on each team tool"}
            broken = [n for n in passed if n not in unexercised]
            notes = "; ".join(f"{n}: {why}" for n, why in unexercised.items() if n in passed)
            out.append(f"\nCONTROL {'OK' if not broken else 'BROKEN'}: "
                       + (f"these passed on a bad emission: {', '.join(broken)}"
                          if broken else "every exercised grader failed")
                       + (f" (not exercised: {notes})" if notes else ""))
        out.append("")
    return "\n".join(out)


# J-method (1.3.1, option D). The gated graders R4/R3 judge; a case that FAILS any of them gets
# 2 more generations, and each gated grader's verdict is then the majority of the 3 runs.
GATED = ("rubric-scope", "rubric-grounding", "cites-real", "gates-exist")
LLM_GATED = ("rubric-scope", "rubric-grounding")
ESCALATE_RUNS = 2


def gated_for(case: str) -> tuple[str, ...]:
    """The graders a case's escalation majority reads: GATED, or every grader of a humanize case
    (plan section 7.5: a failing case gets two more runs, and the majority decides)."""
    key = build_cases.control_case(case) or case
    return tuple(build_cases.hz_graders(key)) if key in build_cases.HUMANIZE else GATED


def llm_gated_for(case: str) -> tuple[str, ...]:
    return tuple(g for g in gated_for(case) if g.startswith("rubric-")) \
        if (build_cases.control_case(case) or case) in build_cases.HUMANIZE else LLM_GATED


def gated_verdicts(row: dict) -> dict[str, bool | None]:
    """One run's verdict per gated grader: True = PASS, False = FAIL, None = SKIPPED (a structural
    grader that could not run, e.g. gates-exist with no package.json). Eval graders and structural
    ones. A gated grader missing from the row is absent here, and the callers count it as FAIL."""
    gated = gated_for(row.get("case", ""))
    out: dict[str, bool | None] = {g["name"]: None if g.get("skipped") else bool(g["passed"])
                                   for g in row.get("eval_graders", []) if g["name"] in gated}
    out.update({g["name"]: None if g["status"] == structural.SKIPPED else g["status"] == structural.PASS
                for g in row.get("structural", []) if g["name"] in gated})
    return out


def ceiling_skipped(row: dict) -> set[str]:
    """The gated graders the cost ceiling skipped in this run (eval_grader's `skipped`)."""
    gated = gated_for(row.get("case", ""))
    return {g["name"] for g in row.get("eval_graders", []) if g["name"] in gated and g.get("skipped")}


def needs_escalation(rows: list[dict]) -> bool:
    """A single run of a case FAILED a gated grader (or a gated grader is missing). A SKIPPED
    gated grader does not escalate: more runs cannot make it run."""
    return any(gated_verdicts(r).get(g, False) is False for r in rows for g in gated_for(r.get("case", "")))


def majority(rows: list[dict]) -> dict[str, dict]:
    """Per gated grader: the run verdicts and the majority of the runs that graded it (strictly
    more PASS than FAIL). SKIPPED runs leave the count; a grader SKIPPED in every run gets the
    verdict SKIPPED, which is report-only, never PASS (R8-07, the PE's ruling). A grader the cost
    ceiling skipped in any run could have run, so its verdict is INCOMPLETE: no majority was
    formed (CP13 plan ruling; an incomplete case is a stop)."""
    out = {}
    for g in (gated_for(rows[0].get("case", "")) if rows else GATED):
        votes = [gated_verdicts(r).get(g, False) for r in rows]
        counted = [v for v in votes if v is not None]
        out[g] = {"runs": ["SKIPPED" if v is None else "PASS" if v else "FAIL" for v in votes],
                  "verdict": ("INCOMPLETE" if any(g in ceiling_skipped(r) for r in rows) else
                              "SKIPPED" if not counted else
                              "PASS" if sum(counted) * 2 > len(counted) else "FAIL")}
    return out


def explain_targets(agg: dict) -> list[tuple[str, int, str, str]]:
    """(case, run, grader, rubric text) for each gated LLM grader that FAILED or split its
    votes; the only graders `--explain` asks about."""
    out = []
    for case in agg.get("cases", []):
        rubric = {g["name"]: g.get("graderMarkdown", "") for g in case.get("graders", [])}
        for i, run in enumerate(case.get("arms", {}).get("with", [])):
            for g in run.get("graders", []):
                votes = g.get("judgeVotes") or []
                if g["name"] in llm_gated_for(case["name"]) and (not g.get("passed") or len(set(votes)) > 1):
                    # CP19 (F4 section 4): the CLI keeps no judge reason, so a humanize rubric gets one
                    # re-check per vote, each with its own one-line reason
                    per_vote = len(votes) if is_humanize_case(case["name"]) and votes else 1
                    out += [(case["name"], i + 1, g["name"], rubric.get(g["name"], ""))] * per_vote
    return out


EXPLAIN_TOOLS_OFF = ["Bash", "PowerShell", "Read", "Glob", "Grep", "Write", "Edit",
                     "NotebookEdit", "WebFetch", "WebSearch", "Task", "Agent"]
# 1.11.1 (CP19b finding 2): the hard per-call cap. --max-budget-usd is checked only after a
# response, so a one-turn call always ran to its end ($0.2491 against 0.10). A call now starts only
# when its worst case fits: every input token at twice the input price (a 1-hour cache write, the
# dearest input rate), counting a token per UTF-8 byte (a token is never shorter than a byte) plus
# EXPLAIN_OVERHEAD_TOKENS for what Claude Code adds around a replaced system prompt; and an output
# cap the call carries (CLAUDE_CODE_MAX_OUTPUT_TOKENS, thinking included) at the output price.
# Prices are each family's dearest member's, $ per MTok (claude-api skill table, 2026-11-03), so an
# alias cannot name a model dearer than its row; a model matching no row is never run.
# $ per MTok (input, output), claude-api skill table 2026-11-03. A listed id has its own price
# (Haiku 5.5 at its beyond-100K rate); any other id of a family, an alias or an older or dated
# one, has the family's dearest known price (Opus 4 and 4.1: $15/$75, R-g); no family: no call.
EXPLAIN_ID_PRICES = {
    "claude-fable-5-2": (8.0, 40.0), "claude-mythos-5-2": (8.0, 40.0),
    "claude-opus-5-5": (4.0, 20.0), "claude-opus-5": (5.0, 25.0), "claude-opus-4-8": (5.0, 25.0),
    "claude-opus-4-7": (5.0, 25.0), "claude-opus-4-6": (5.0, 25.0),
    "claude-sonnet-5-5": (2.0, 10.0), "claude-sonnet-5": (2.0, 10.0), "claude-sonnet-4-6": (3.0, 15.0),
    "claude-haiku-5-5": (0.5, 2.5), "claude-haiku-4-5": (1.0, 5.0),
}
EXPLAIN_PRICES = (("fable", 10.0, 50.0), ("mythos", 10.0, 50.0), ("opus", 15.0, 75.0),
                  ("sonnet", 3.0, 15.0), ("haiku", 1.0, 5.0))
EXPLAIN_SYSTEM = ("You re-check one eval grader's verdict. Use no tools. Answer with one JSON "
                  "object only.")
EXPLAIN_OVERHEAD_TOKENS = 4000      # not measured yet: the first paid explain call checks it
EXPLAIN_MAX_OUT = 8000              # a verdict and a 120-word reason, with room to think
EXPLAIN_MIN_OUT = 1024              # below this the answer would be cut off: do not start


def explain_price(model: str) -> tuple[float, float] | None:
    """(input, output) $ per MTok: the listed id's own, else its family's ceiling, else None."""
    m = model.strip().lower()
    if m in EXPLAIN_ID_PRICES:
        return EXPLAIN_ID_PRICES[m]
    for name, inp, out in EXPLAIN_PRICES:
        if name in m:
            return inp, out
    return None


def explain_worst_case(model: str, prompt: str, out_tokens: int) -> float:
    """The most one explain call can cost, in $ (see EXPLAIN_PRICES)."""
    inp, out = explain_price(model)
    tokens_in = len(prompt.encode("utf-8")) + len(EXPLAIN_SYSTEM.encode("utf-8")) + EXPLAIN_OVERHEAD_TOKENS
    return (tokens_in * 2 * inp + out_tokens * out) / 1e6


def explain_out_cap(model: str, prompt: str, cap: float) -> int:
    """The largest output cap (at most EXPLAIN_MAX_OUT) whose worst case fits `cap`; 0 when even
    EXPLAIN_MIN_OUT does not fit."""
    out_price = explain_price(model)[1]
    room = cap - explain_worst_case(model, prompt, 0)
    n = min(EXPLAIN_MAX_OUT, int(room * 1e6 / out_price) - 1) if room > 0 else 0   # -1: float slack
    return n if n >= EXPLAIN_MIN_OUT else 0


def explain_env(out_tokens: int) -> dict:
    """The call's environment: its output cap, no retry (each attempt is billed), no CLAUDE.md."""
    return {**os.environ, "CLAUDE_CODE_MAX_OUTPUT_TOKENS": str(out_tokens),
            "CLAUDE_CODE_MAX_RETRIES": "0", "CLAUDE_CODE_DISABLE_CLAUDE_MDS": "1"}


def explain_prompt(rubric: str, final: str) -> str:
    return ("You are re-checking one LLM grader's verdict on a stored eval output. Apply the "
            "rubric below to the RESPONSE exactly as a grader would. Use no tools. Reply with "
            "one JSON object only: {\"verdict\": \"PASS\" or \"FAIL\", \"reason\": \"<the "
            "specific line(s) of the response and the rubric clause that decide it, at most "
            "120 words>\"}.\n\n=== RUBRIC ===\n" + rubric.strip() +
            "\n\n=== RESPONSE ===\n" + final.strip() + "\n")


def explain_cmd(model: str, budget: float) -> list[str]:
    """The judge call's argv. The prompt goes on stdin (`claude -p` reads it there), never in
    argv: on Windows `claude` is an npm .cmd shim, and cmd.exe cuts an argument at its first
    newline and reads `<` and `>` in it as redirections (BU-32). The multi-value
    --disallowedTools list stays last, so nothing after it is taken for a tool name. 1.11.1: its
    own one-line system prompt, no built-in tool and no skill, so the input is the prompt and a
    small allowance (EXPLAIN_OVERHEAD_TOKENS); --max-budget-usd stays, as a second stop."""
    return [claude(), "-p", "--model", model, "--output-format", "json",
            "--system-prompt", EXPLAIN_SYSTEM, "--tools", "", "--disable-slash-commands",
            "--setting-sources", "local", "--strict-mcp-config", "--permission-mode", "dontAsk",
            "--no-session-persistence", "--max-budget-usd", f"{budget:.2f}",
            "--disallowedTools", *EXPLAIN_TOOLS_OFF]


def explain_notes(results: Path, model: str, budget: float, max_total: float,
                  spent: float = 0.0, halted: str = "") -> tuple[list[dict], float]:
    """The core of --explain for one results dir: one call per target while `spent` + the
    per-call cap fits `max_total` and the call's worst case fits the per-call cap (1.11.1). A
    call that cost more than the cap sets `over_cap` on its note, and every later target, here
    and in any dir after (`halted`, from auto_explain), is skipped. Returns the notes and the new
    running total; an answer with no cost counts its worst case."""
    agg = json.loads((results / "aggregate.json").read_text(encoding="utf-8"))
    notes = []
    for case, run, grader, rubric in explain_targets(agg):
        base = {"case": case, "run": run, "grader": grader}
        final = results / case / f"run{run}" / "final.txt"
        if not final.exists():
            notes.append({**base, "error": "no final.txt"})
            continue
        if halted:
            notes.append({**base, "error": f"halted: {halted}"})
            continue
        if spent + budget > max_total:
            notes.append({**base, "error": f"skipped: ${spent:.4f} spent, cap ${max_total}"})
            continue
        if explain_price(model) is None:
            notes.append({**base, "error": f"skipped: no price for model {model}, so no cap can hold"})
            continue
        prompt = explain_prompt(rubric, final.read_text(encoding="utf-8"))
        out_tokens = explain_out_cap(model, prompt, budget)
        if not out_tokens:
            notes.append({**base, "error": f"skipped: worst case "
                          f"${explain_worst_case(model, prompt, EXPLAIN_MIN_OUT):.4f} is over the "
                          f"per-call cap ${budget:.2f}"})
            continue
        cmd = explain_cmd(model, budget)
        why = claude_cli.refusal(cmd)
        if why:
            notes.append({**base, "error": f"skipped: {why}"})
            continue
        try:
            # Outside every repo, so no project CLAUDE.md joins the input.
            with tempfile.TemporaryDirectory(prefix="gp-explain-", ignore_cleanup_errors=True) as cwd:
                p = subprocess.run(cmd, input=prompt, capture_output=True,
                                   text=True, encoding="utf-8", errors="replace", cwd=cwd,
                                   env=explain_env(out_tokens))
        except Exception as e:  # noqa: BLE001  Z-3: an explain failure never fails a graded case
            notes.append({**base, "error": f"explain unavailable: {type(e).__name__}: {e}"[:300]})
            continue
        try:
            res = json.loads(p.stdout)
        except json.JSONDecodeError:
            res = {"result": p.stdout[-500:]}
        if not isinstance(res, dict):
            res = {"result": str(res)[-500:]}
        cost = res.get("total_cost_usd")
        cost = cost if isinstance(cost, (int, float)) and not isinstance(cost, bool) else None
        spent += cost if cost is not None else explain_worst_case(model, prompt, out_tokens)
        note = {**base, "model": model, "answer": res.get("result"), "cost_usd": cost}
        if cost is not None and cost > budget:
            halted = note["over_cap"] = (f"an explain call cost ${cost:.4f}, over its per-call cap "
                                         f"${budget:.2f}, so no later call starts")
        notes.append(note)
    return notes, spent


def explain_reason(answer) -> tuple[str | None, str]:
    """The explain call's verdict and reason from its answer: one JSON object, perhaps fenced or
    with text around it; otherwise no verdict and the answer's text."""
    text = str(answer or "")
    m = re.search(r"\{.*\}", text, re.S)
    try:
        obj = json.loads(m.group(0)) if m else None
    except ValueError:
        obj = None
    if isinstance(obj, dict):
        return obj.get("verdict"), str(obj.get("reason") or "")
    return None, text[:600]


def attach_reasons(results: Path, notes: list[dict]) -> int:
    """B3 (1.8.1): each explained grader's reason goes into structural.json beside its votes, so
    the results hold a reason, not only votes. The eval CLI keeps no judge reason (2.1.332: a
    grader result is name, passed, weight, explanation, withOnly, scored, judgeVotes, evidence),
    so the reason is the explain re-check's, marked as such. Verdicts are not touched."""
    st = results / "structural.json"
    by = {(n["case"], n["run"], n["grader"]): n for n in notes if n.get("answer")}
    every: dict = {}
    for n in notes:
        if n.get("answer"):
            every.setdefault((n["case"], n["run"], n["grader"]), []).append(n)
    if not st.exists() or not by:
        return 0
    rows, n_set = json.loads(st.read_text(encoding="utf-8")), 0
    for r in rows:
        for g in r.get("eval_graders", []):
            n = by.get((r.get("case"), r.get("run"), g.get("name")))
            if n:
                verdict, reason = explain_reason(n["answer"])
                g["reason"] = {"source": f"explain re-check ({n.get('model')}); the eval CLI stores "
                               "no judge reason", "verdict": verdict, "reason": reason}
                if is_humanize_case(r.get("case") or ""):
                    g["reasons"] = [reason_line(*explain_reason(x["answer"]))
                                    for x in every[(r.get("case"), r.get("run"), g.get("name"))]]
                n_set += 1
    st.write_text(json.dumps(rows, indent=2), encoding="utf-8")
    return n_set


def is_humanize_case(case: str) -> bool:
    return (build_cases.control_case(case) or case) in build_cases.HUMANIZE


def reason_line(verdict: str | None, reason: str) -> str:
    """One re-check as one line: `FAIL: <reason>`, whitespace folded, at most 200 characters."""
    return f"{verdict or '?'}: " + " ".join(str(reason).split())[:200]


def auto_explain_wanted(args) -> bool:
    """Explain after a run unless --no-auto-explain; controls only for the humanize ones, whose
    reasons show whether a rubric reads its criterion (CP19 R-P19-2)."""
    if args.no_auto_explain:
        return False
    return not args.controls or (args.case or "").startswith("control-hz")


def explain(results: Path, model: str, budget: float, max_total: float) -> int:
    """J-method: for each gated LLM grader that FAILED or split, ask the judge model once for a
    verdict and its reason, and store them in explain.json. An explanation, never a verdict:
    gates stay on the harness votes."""
    notes, spent = explain_notes(results, model, budget, max_total)
    (results / "explain.json").write_text(json.dumps(notes, indent=2), encoding="utf-8")
    attach_reasons(results, notes)
    for n in notes:
        print(f"{n['case']} run{n['run']} {n['grader']}: "
              f"{n.get('answer') or n.get('error')}" + (f" [{n['over_cap']}]" if n.get("over_cap") else ""))
    print(f"explain: {len(notes)} grader(s), ${spent:.4f}")
    return 0


def auto_explain(out: Path, model: str, budget: float, max_total: float) -> dict:
    """1.4.0 item 5, recommendation (5): after a real run (and its escalation, if any), explain
    every gated LLM grader that FAILED or split, in the run's dir and each escalation-<case>/
    dir, under ONE running total (`max_total`) and the per-call cap (`budget`). Never touches a
    verdict: aggregate.json, structural.json and escalation.json's verdicts are read, not written.
    Writes <dir>/explain.json per dir with targets, each reason into <dir>/structural.json
    (attach_reasons), adds `explain_cost_usd` to escalation.json
    (so a driver that sums escalation.json costs sees the spend), and returns a summary."""
    dirs = [d for d in [out, *sorted(out.glob("escalation-*"))]
            if (d / "aggregate.json").exists()]
    targets = {d: explain_targets(json.loads((d / "aggregate.json").read_text(encoding="utf-8")))
               for d in dirs}
    summary = {"model": model, "targets": sum(len(t) for t in targets.values()),
               "explained": 0, "skipped": 0, "cost_usd": 0.0}
    if not summary["targets"]:
        print("auto-explain: no gated FAIL or split vote, nothing to explain ($0)")
        return summary
    spent, halted = 0.0, ""
    for d in dirs:
        if not targets[d]:
            continue
        notes, spent = explain_notes(d, model, budget, max_total, spent, halted)
        halted = next((n["over_cap"] for n in notes if n.get("over_cap")), halted)
        (d / "explain.json").write_text(json.dumps(notes, indent=2), encoding="utf-8")
        attach_reasons(d, notes)
        for n in notes:
            summary["skipped" if n.get("error") else "explained"] += 1
            print(f"auto-explain {d.name} {n['case']} run{n['run']} {n['grader']}: "
                  f"{n.get('answer') or n.get('error')}" + (f" [{n['over_cap']}]" if n.get("over_cap") else ""))
    summary["cost_usd"] = spent
    esc = out / "escalation.json"
    if esc.exists():
        rep = json.loads(esc.read_text(encoding="utf-8"))
        rep["explain_cost_usd"] = spent
        esc.write_text(json.dumps(rep, indent=2), encoding="utf-8")
    print(f"auto-explain: {summary['explained']} explained, {summary['skipped']} skipped "
          f"(cap ${max_total}), ${spent:.4f}")
    return summary


def find_bash() -> str:
    """Git's bash on Windows (plain `bash` there may be WSL's, which cannot see this path)."""
    git = shutil.which("git")
    if os.name == "nt" and git:
        for cand in (Path(git).parent.parent / "bin" / "bash.exe",
                     Path(git).parent.parent.parent / "bin" / "bash.exe"):
            if cand.exists():
                return str(cand)
    return shutil.which("bash") or "bash"


def print_shas() -> int:
    for variant, calls in build_cases.VARIANT_CALLS.items():
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            script = f'source "{(EVALS / "fixtures" / "scaffold-lib.sh").as_posix()}"; ' + "; ".join(calls)
            subprocess.run([find_bash(), "-c", script], cwd=d, check=True,
                           env={**os.environ, "HOME": d})
            log = subprocess.run(["git", "log", "--oneline", "--all"], cwd=d, check=True,
                                 capture_output=True, text=True).stdout
            print(f"[{variant}]\n{log}")
    return 0


def regrade(results: Path) -> int:
    """Re-apply lint/structural.py to a finished run's saved final.md and trace. The workspace is
    gone by then, so the file list comes from the spec (the scaffold is deterministic) and the
    temp-home archive check is not repeated (the trace's tool calls still are)."""
    agg = json.loads((results / "aggregate.json").read_text(encoding="utf-8"))
    rows = json.loads((results / "structural.json").read_text(encoding="utf-8"))
    for row in rows:
        spec, meta = case_spec(row["case"])
        d = results / row["case"] / (f"run{row['run']}" if row.get("arm", "with") == "with"
                                     else f"without-run{row['run']}")
        if not (d / "final.txt").exists():
            continue
        t = read_trace(d / "trace.jsonl")
        root = build_cases.VARIANT_ROOT.get(spec.get("variant", ""), build_cases.FIXTURE)
        pkg = root / spec.get("package", ".") / "package.json"   # as the live path reads it
        scripts = set(json.loads(pkg.read_text(encoding="utf-8")).get("scripts", {})) \
            if pkg.exists() else None
        final = (d / "final.txt").read_text(encoding="utf-8")
        files = None if spec.get("humanize") else build_cases.fixture_files(spec["variant"])
        res = grade_for(spec, meta, final, scripts=scripts, files=files,
                        tool_uses=t["tools"], home=None, trace_events=t["events"], case=row["case"])
        row["report_only"] = report_for(spec, final, files, t["events"])
        row["structural"] = [r.as_dict() for r in res]
        row["grader_version"] = structural.GRADER_VERSION
    (results / "structural.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    text = summary(rows, agg)
    (results / "summary.txt").write_text(text, encoding="utf-8")
    print(text)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--case", help="case name glob, e.g. slice")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--model", help="model under test (default: the eval child's default)")
    ap.add_argument("--max-cost-usd", type=float)
    ap.add_argument("--controls", action="store_true", help="run the negative control instead")
    ap.add_argument("--validate", action="store_true",
                    help="load the cases the other flags select (plain: the baseline tag) with a $0 "
                         "cost ceiling, so no run starts; once per --tag to check several")
    ap.add_argument("--keep", action="store_true", help="keep the eval temp dirs")
    ap.add_argument("--ablation", choices=("none", "with-without"), default="none",
                    help="with-without adds the eval CLI's no-plugin arm, graded the same way "
                         "(plan section 7.4: the humanize-ablation cases)")
    ap.add_argument("--hz-no-shell", action="store_true",
                    help="humanize runs: grant Write and Edit but not the launcher's Bash. Needed on "
                         "Windows, where the eval refuses to start a run that grants a shell tool "
                         "(no sandbox); the run then tests the manual path only")
    ap.add_argument("--print-shas", action="store_true")
    ap.add_argument("--regrade", type=Path, help="re-grade a finished results dir")
    ap.add_argument("--tag", help="case tag to run: baseline | extra (default: baseline; with "
                                  "--case, every tag, so an extra case is found by its name)")
    ap.add_argument("--plugin", type=Path, default=ROOT,
                    help="plugin root under test (default: this tree; CP4 points elsewhere)")
    ap.add_argument("--doctor", type=Path, help="doctor.py for archive-valid (default: this tree)")
    # J-method (1.3.1)
    ap.add_argument("--judge-model", help="LLM-grader model passed to the eval CLI (default: "
                                          "its own, haiku); recorded per row in structural.json")
    ap.add_argument("--no-debug", action="store_true",
                    help="skip --verbose --debug-file (on by default for real runs)")
    ap.add_argument("--escalate", action="store_true",
                    help="option D: a gated FAIL gets 2 more generations; majority of 3")
    ap.add_argument("--escalate-max-cost-usd", type=float,
                    help="cost cap for the 2 extra generations of one case")
    ap.add_argument("--explain", type=Path,
                    help="results dir: ask the judge model why each gated LLM FAIL/split went "
                         "that way; writes explain.json (no verdict changes)")
    ap.add_argument("--explain-budget", type=float, default=0.30,
                    help="hard $ cap per explain call (--explain and the automatic step): a call "
                         "starts only if its worst case fits, and one that still costs more stops "
                         "the rest")
    ap.add_argument("--explain-max-total", type=float, default=1.00,
                    help="$ cap for all explain calls of one invocation, escalation dirs included")
    ap.add_argument("--no-auto-explain", action="store_true",
                    help="skip the automatic explain step after a run (it runs by default, only "
                         "for gated LLM FAILs or split votes, and never changes a verdict)")
    args = ap.parse_args()
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    global DOCTOR, PLUGIN
    if args.doctor:
        DOCTOR = args.doctor.resolve()
    PLUGIN = args.plugin.resolve()
    if args.explain:
        if not args.judge_model:
            ap.error("--explain needs --judge-model (the model whose reasoning is wanted)")
        return explain(args.explain, args.judge_model, args.explain_budget,
                       args.explain_max_total)
    if args.escalate and (not args.case or "*" in args.case or args.runs != 1):
        ap.error("--escalate needs one --case and --runs 1 (escalation is per case)")
    if args.escalate and args.ablation != "none":
        ap.error("--escalate grades the plugin arm only: run it without --ablation")
    if args.print_shas:
        return print_shas()
    if args.regrade:
        return regrade(args.regrade)
    if subprocess.run([sys.executable, str(EVALS / "build_cases.py"), "--check"]).returncode:
        sys.exit("evals/cases is stale: run python evals/build_cases.py")
    if args.validate:
        args.max_cost_usd = 0
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    out = EVALS / "results" / stamp
    out.mkdir(parents=True, exist_ok=True)
    tag = run_tag(args)
    staged = None
    if not args.validate:       # HC-e: --validate loads the cases and runs no command
        staged = tempfile.TemporaryDirectory(prefix="gp-stage-", ignore_cleanup_errors=True)
        src = PLUGIN
        PLUGIN, n = stage.stage(PLUGIN, Path(staged.name) / "plugin")
        print(f"stage: {src} HEAD without the Step-0 injection token ({n} command file(s))",
              flush=True)
    cmd = eval_cmd(args, out, tag)
    print("$ " + " ".join(cmd[1:]), flush=True)
    claude_cli.guard(cmd)
    if args.validate:
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                              errors="replace")
        text = proc.stdout + proc.stderr
        print(text)
        try:                    # read before the dir goes: it shows whether any run started
            agg = json.loads((out / "aggregate.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            agg = None
        shutil.rmtree(out, ignore_errors=True)
        ok, said = validate_verdict(proc.returncode, text, agg, validate_selection(args, tag))
        print(f"validate: eval CLI exit {proc.returncode}; {said}")
        return 0 if ok else 1
    rows, agg = run_once(cmd, out, args)
    if rows is None:
        staged.cleanup()
        return 1
    if args.escalate:
        rows = escalate(args, out, tag, rows, agg)
    if auto_explain_wanted(args):
        # Recommendation (5): reasons for every gated FAIL or split, verdicts unchanged.
        try:
            auto_explain(out, args.judge_model or "haiku", args.explain_budget,
                         args.explain_max_total)
        except Exception as e:  # noqa: BLE001  Z-3: verdicts are already written; keep them
            print(f"auto-explain: explain unavailable ({type(e).__name__}: {e}); "
                  f"verdicts unchanged")
    print(f"results: {out}")
    if staged is not None:
        staged.cleanup()
    return 0


def run_once(cmd: list[str], out: Path, args) -> tuple[list[dict] | None, dict]:
    code = subprocess.run(cmd).returncode
    agg_path = out / "aggregate.json"
    if not agg_path.exists():
        print(f"no aggregate.json (eval exit {code})")
        return None, {}
    agg = json.loads(agg_path.read_text(encoding="utf-8"))
    rows = post_grade(agg, out, args.keep)
    for r in rows:
        r["judge_model"] = args.judge_model or "eval CLI default (haiku)"
    (out / "structural.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    text = summary(rows, agg)
    (out / "summary.txt").write_text(text, encoding="utf-8")
    print(text)
    return rows, agg


def escalate(args, out: Path, tag: str, rows: list[dict], agg: dict) -> list[dict]:
    """J-method option D: a case whose single run FAILED a gated grader gets ESCALATE_RUNS more
    generations (one eval call, its own results dir, its own cost cap); each gated grader's
    verdict is then the majority of the 3 runs. escalation.json records the per-run verdicts,
    the majority, and which gated graders the re-sample flipped from FAIL to PASS (O1)."""
    report = {"judge_model": args.judge_model, "cases": {}}
    first_cost = sum(r.get("eval_cost_usd") or 0 for r in rows)
    for case in sorted({r["case"] for r in rows}):
        case_rows = [r for r in rows if r["case"] == case]
        entry = {"first": {g: v["runs"][0] for g, v in majority(case_rows).items()},
                 "escalated": False}
        if needs_escalation(case_rows):
            budget = args.escalate_max_cost_usd
            if budget is None or budget <= 0:
                entry["error"] = "escalation needed but no --escalate-max-cost-usd left"
            else:
                sub = out / f"escalation-{case}"
                sub.mkdir(parents=True, exist_ok=True)
                sargs = argparse.Namespace(**{**vars(args), "case": case,
                                              "runs": ESCALATE_RUNS, "max_cost_usd": budget})
                more, _ = run_once(eval_cmd(sargs, sub, tag), sub, sargs)
                if more is None or len(more) < ESCALATE_RUNS:
                    entry["error"] = "escalation incomplete (an incomplete case is a stop)"
                    more = more or []
                for i, r in enumerate(more):
                    r["run"] = len(case_rows) + i + 1
                case_rows = case_rows + more
                entry["escalated"] = True
                entry["escalation_cost_usd"] = sum(r.get("eval_cost_usd") or 0 for r in more)
        m = majority(case_rows)
        entry["runs"] = {g: v["runs"] for g, v in m.items()}
        entry["final"] = {g: v["verdict"] for g, v in m.items()}
        incomplete = [g for g, v in entry["final"].items() if v == "INCOMPLETE"]
        if incomplete and "error" not in entry:
            entry["error"] = (f"incomplete: the cost ceiling skipped {', '.join(incomplete)} in "
                              "a run (an incomplete case is a stop)")
        entry["flipped_to_pass"] = [g for g in entry["final"]
                                    if entry["first"][g] == "FAIL" and entry["final"][g] == "PASS"]
        # X2: both directions (a grader that passed run 1 can lose the 3-run majority)
        entry["flipped_to_fail"] = [g for g in entry["final"]
                                    if entry["first"][g] == "PASS" and entry["final"][g] == "FAIL"]
        report["cases"][case] = entry
    report["first_pass_cost_usd"] = first_cost
    report["escalation_cost_usd"] = sum(e.get("escalation_cost_usd", 0)
                                        for e in report["cases"].values())
    (out / "escalation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    for case, e in report["cases"].items():
        print(f"{case}: final {e['final']} · escalated {e['escalated']} · FAIL->PASS "
              f"{e['flipped_to_pass'] or 'none'} · PASS->FAIL {e['flipped_to_fail'] or 'none'}"
              + (f" · {e['error']}" if e.get("error") else ""))
    return rows


if __name__ == "__main__":
    sys.exit(main())
