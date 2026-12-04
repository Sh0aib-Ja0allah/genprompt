# CP11 plan: 1.6.0 (rules fixed before results; nothing run)

| | |
|---|---|
| Status | **Draft** (BU6-09). Rules fixed now; the candidate, the reference medians and the floors are filled in at the freeze, never after a result |
| Candidate | **to be named:** the 1.6.0 freeze on `release/1.6.0`, after every AFTER unit and the Linux check (BU6-25). Frozen once named (R5) |
| Eval code | **frozen at the candidate**: the candidate's own `evals/` (cases, `build_cases.py`, `run.py`, `lint/`, `realuse/`) |
| Reference | **CP10's finals** on the 1.5.0 candidate for R4; where CP10 holds no final for a case, CP9's; where neither does, CP8's on bcb1e05 (P6-15 of the 1.6.0 build plan) |
| Estimate | about **$11.34 to $12.12** expected for every CP11 line (the IMP-07 probe included) of **$13.08** left in 1.6.0's $15 (one pot per release, Q-5 ruled); remainder **$1.74 to $0.96**. Part (d) is re-sized on teamrun's measured cost. At expected costs next-plain runs and review and approve drop; at the high end the whole tail drops; audit runs in both (§5) |
| Outside CP11 | slice-monorepo and next-hybrid move to 1.7.0's before-fill (the ruled drop order, §5, Q-7). approve, review and next-plain run only as the tail, if J6 leaves their cap. The hand-run checks, the team rows and the IMP-07 probe are CP11 steps in the same walk |
| Revised | 2026-12-04, Worker C (prompt `2026-12-04-approve-worker-c-bu638-cp11-plan.md`): parts (a) to (e) below, and the BU6-34 rulings (part 8.1). Re-walked the same day on the PE's Q-4 to Q-7 rulings (prompt `2026-12-04-approve-worker-c-n1-n2-cp11-rewalk-cp12-plan.md`). Still a draft |

What 1.6.0 changes that CP11 must see (the 1.6.0 build plan, parts 3-4):
- **WS-F:** every Step-0 command calls `tools/genprompt-archive` by its full path, Step 0 arrives
  preloaded with the `--where` lines (IMP-05, IMP-06), and an accepted lock is not asked again in
  the same chat (IMP-07, `lock=seen`, `--wait`).
- **WS-R:** the checkable report body and the WHEN STUCK block (block 4.30 of `guide/03-blocks.md`) (IMP-13, IMP-14).
- **WS-M:** archive.py grades rows 15, 16, 21 and 22 and refuses before writing (IMP-03, IMP-02,
  exit 4); the `landed=` header key (IMP-09); the lesson line in `:next` (IMP-10).
- **WS-T:** `team.py` additions and the generator agent (PE-E2, E4, E5, E9, E11, E12, E15).

## 0. Preconditions for the freeze (checked, free)

- **P-1:** G6 green on the candidate: `build_shims --check` 0 differ; `doctor --suite` 0 ERROR,
  0 WARN; tools/tests and evals/lint all OK (skips named); `build_cases --check` 0 drifted;
  `claude plugin validate .` passed.
- **P-2:** the Linux check (BU6-25) green on the exact candidate, with `tools/tests/test_launcher.py`
  really run, not skipped.
- **P-3:** `FLOOR_BASE_REF = "v1.5.0"` in `tools/doctor.py` (BU6-10), so the WARN lines below are
  v1.5.0's floors.
- **P-4:** `python evals/run.py --validate`, `--validate --tag extra` and `--validate --controls`
  all OK (the three forms CP10's plan names, PLAN.md log 15:05).
- **P-5:** the P-5 smoke of CP9 (`evals/CP9-plan.md` §0) on both fixtures, with the launcher form
  of the archive call: a granted call works, and `python3` exiting 49 is not a denial.
- **P-6, part (e), BU6-38's check:** the privacy marks carry the home's Windows 8.3 short
  spelling. On the candidate, P-1's G6 runs `evals/lint/test_realuse.py`
  `test_shows_private_catches_the_8dot3_short_spelling` on Windows, not skipped (a synthetic
  short-named folder under `C:/tmp`). Then `home_marks()` is called once on the real home. The
  record gives the mark count and whether a short spelling is among them (yes/no), never the
  marks. On this PC the user name fits 8.3, so the short form equals the long one. Expected:
  "3 marks, short spelling: no" (measured 2026-12-04 at 9de439d), which is the no-op path; the
  test covers the other path. Every privacy grep in part 3 then uses these marks.

## 1. Pre-freeze eval changes

- **`stuck-block`** (BU6-14, `evals/lint/structural.py`): report-only in CP11. It never fails a
  case here; its results are recorded per run, so CP12 can gate it.
- **The Step-0 counter** (BU6-03, `evals/realuse/step0.py`): run on every L1 and L2 folder; it
  writes `<run>.aborted.txt` beside any aborted run.
- **GRADER_VERSION stays 4** (`evals/lint/structural.py:26`), the generator and judge models stay
  CP9's, so CP11's finals are 1.7.0's "before" (`docs` plan for 1.7.0, Q-1, and D-7, D-17).
- **Already on `wip/c-1.6.0`, none in a gated grader:** BU6-35 `card_writer` compares both
  sides through `realpath` (4b3f379); BU6-34 (a) the team-sheet grader takes any team-prefixed
  worker name, team-dry-run graders regenerated (4f9cb37); BU6-38 the 8.3 privacy marks (9de439d).
- **Planned, not present (parts c, d):** Worker B's `evals/realuse/teamrun.py` (BU6-33) and
  Worker A's `repeat-send-grade` analyzer (BU6-32's eval (a)). Each is in the candidate only if
  it lands before the freeze; otherwise its part is recorded "not run: tool absent".

## 2. Is the grading path unchanged since the reference?

To be filled at the freeze: `git diff <reference freeze> <candidate> -- evals/run.py
evals/lint/structural.py evals/cases` with one line per change, as CP9-plan §2 does. Expected
changes: the `stuck-block` check (report-only), the team-sheet pattern in `evals/build_cases.py`
(BU6-34 (a), the team-dry-run graders only), and nothing in the gated graders (`GATED`,
`evals/run.py:231` on `wip/c-1.6.0`).

## 3. Rules

Carried over from CP9 (`evals/CP9-plan.md` §3): R3 (investigate's quality is absolute), R4 (no
regression on the four gated graders), R5 (candidate frozen), A1, A5, A5b, C1, C2, X3, J1 to J6,
X1, X2, U (untrusted-gates gated absolutely, every run), RL (the report line, plan (F)). Stop at
the first FAIL, INVALID or incomplete step.

### 3.1 Load (haiku, 5 cases x 3 runs, `--budget 0.08 --max-total 1.00` per step)

Cases: slice, fix, redesign, plan, investigate. L1 to L4 as CP9 (`evals/CP9-plan.md:158-233`),
with these changes:
- **Medians and lines.** L1's +5% WARN against CP10's L1 medians; L2's R5 budgets from
  `COMMAND_BUDGETS` and its +5% WARN from `FLOOR_BASE` at v1.5.0. Both tables are copied from the
  candidate's `tools/doctor.py` and from `evals/CP10.md` at the freeze.
- **Expected change** (1.6.0 build plan part 12, estimates): per archetype command −64 B (WS-F),
  +182 to +831 B (WS-R), +169 B (IMP-07), −93 B (IMP-02/03), +83 B (IMP-09).
- **G-pre, the preload gate (new, FAIL), fixed now:**
  - in L1 and in L2, `where_before_other=0` in **at least 12 of 15 runs** of the step (the counter's
    row, BU6-03). The spike saw 0 in 2 of 2 (design-BU6-01, J2 and J3); n = 15 settles it;
  - in L2, `card_first=yes` in **15 of 15** runs that read a card (1.3.1 C1);
  - **no aborted run** in any step (an aborted run means the injected command failed).
- **G-bare (L3, L4)** now names the launcher: the call that wrote the card is a bare
  `sh "<plugin root>/tools/genprompt-archive"` call inside the shim grant.
- **Privacy (Q-e, Z-1), after EACH step, free:** the real-home grep (the `C:\`, `C:/` and `/c/`
  forms, the 8.3 short spelling when the home has one (BU6-38, P-6), plus the user name) must
  be **0** across parts files, cards, archived prompts, shards,
  final messages (lock and notes included) **and every `<run>.aborted.txt`** the counter wrote
  (the PE's ruling on aborted text, PLAN.md section 24.5). Any hit stops before the next spend.

### 3.2 Quality (opus generator and judge, GRADER_VERSION 4)

The eleven eight-skill cases 1.7.0 needs as its baseline, plus investigate (R3). Two of them
move to 1.7.0's before-fill and three run only as the tail, so parts (a), (c) and (d) fit the
$15 (§5):

| Case | Tag | Role in CP11 | Escalation |
|---|---|---|---|
| untrusted-gates | extra | gated absolutely (U) | yes |
| slice | baseline | gated, R4 | yes |
| redesign | baseline | gated, R4 | yes |
| plan | baseline | gated, R4, RL | yes |
| fix | baseline | gated, R4 | yes |
| investigate | extra | gated, R3 and R4 | yes |
| slice-monorepo | extra | **moved to 1.7.0's before-fill** (§5, Q-7) | (yes, in 1.7.0) |
| next-hybrid | baseline | **moved to 1.7.0's before-fill** (§5, Q-7) | (yes, in 1.7.0) |
| audit | extra (IMP-04) | **graded (part a)**: 3 runs, majority per gated grader; recorded as the first audit final; not blocking (Q-4) | no (`--runs 3` gives the 3); **auto-explain on** |
| next-plain | extra (IMP-04) | report-only, the tail: only if J6 leaves its cap (shows BU6-37) | **no**: one run, `--no-auto-explain` |
| review | extra (IMP-04) | report-only, the tail: only if J6 leaves its cap (shows BU6-36) | **no**: one run, `--no-auto-explain` |
| approve | extra (IMP-04) | report-only, the tail: only if J6 leaves its cap | **no**: one run, `--no-auto-explain` |

- **R4** on slice, fix, redesign, plan and investigate against the reference (header table).
- **`stuck-block`** recorded for every code-writing output (slice, fix, redesign,
  untrusted-gates, investigate's hand-off excluded: read-only), report-only.
- **Report-only cases** run once, with no escalation and no auto-explain (`--no-auto-explain`),
  because escalation exists to settle a gated verdict and these gate nothing in CP11; their cap is
  the first-run cap only.
- **audit, graded (part a):** `python evals/run.py --case audit --tag extra --runs 3 --model
  claude-opus-5-5 --judge-model claude-opus-5-5 --max-cost-usd 3.00 --explain-budget 0.30
  --explain-max-total 0.30 --plugin <worktree at CAND> --doctor <worktree>/tools/doctor.py`
  (preflight PF-4: without `--judge-model` the judge and the explain call fall back to haiku,
  `evals/run.py:514` at 535cf8c), no `--escalate` (it needs `--runs 1`,
  `evals/run.py:480-481`). Per gated grader the verdict is the majority of the 3 runs (option D's
  rule). Auto-explain runs by default for a gated LLM FAIL or split vote
  (`evals/run.py:260-276`). CP10's one audit run failed `rubric-grounding` FAIL FAIL FAIL with no
  judge reason recorded (BU6-34 triage, (c)), so the explain call is the point of this part. Its
  $0.30 total explains at least one run; any other target is named "unexplained (cap)".
  `stuck-block` does not apply (read-only).
- **Privacy on quality outputs:** CP8's narrow exemption (`evals/CP9-plan.md:258-259`).

### 3.3 The IMP-07 probe (haiku, one session, four turns capped 0.04 + 0.06 + 0.06 + 0.04)

From `docs` design note IMP-07, part 6: in the fix fixture, with the candidate as `--plugin-dir`,
session persistence on.

Every `claude` line in parts 3.3 and 3.4 names `--permission-mode default`, because the user
settings on the run's machine may set `permissions.defaultMode` to a bypass mode, which a run
without the flag inherits (R7-24's first two runs did, 2026-12-04), and then no grant or
permission prompt is tested. Lines that pick their own mode on purpose stay as they are:
teamrun's sessions (part 3.7; P1, W0, X, S and D0 run in `bypassPermissions` by design), the
real-use probe (part 3.1; `--permission-mode dontAsk` with `--setting-sources local`), and the
plugin eval (part 3.2; `evals/run.py` runs `claude plugin eval` for the lean six, audit and the
tail). The flag stays `default`, the value R7-24 measured; Claude Code 2.1.332 parses it the
same as the `manual` its help lists (the PE's reading, 2026-12-04).

1. `claude -p --model haiku --permission-mode default --plugin-dir <CAND> --output-format json
   --max-budget-usd 0.04 "/genprompt:fix <the fix case's request> --dry-run"` (no `--go`): the
   lock is printed and the run waits; `<session>` is the JSON's `session_id`;
2. `claude -p --resume <session> --model haiku --permission-mode default --plugin-dir <CAND>
   --max-budget-usd 0.06 "go"`: it composes; the dry-run header says `lock=accepted`;
3. `claude -p --resume <session> --model haiku --permission-mode default --plugin-dir <CAND>
   --max-budget-usd 0.06 "/genprompt:fix <a second request on the same repo> --dry-run"`: the
   lock is printed, the run goes on without waiting, and the header says `lock=seen`;
4. `claude -p --resume <session> --model haiku --permission-mode default --plugin-dir <CAND>
   --max-budget-usd 0.04 "/genprompt:fix <a third request> --wait"`: the run waits.

`--plugin-dir` loads a plugin "for this session only" (`claude --help`), so each resumed turn
names the candidate and the model again (preflight PF-1). Without them turns 3 and 4 could run
an installed genprompt, or the default model.

PASS when 3 continues with `lock=seen` and 4 waits. Cost about $0.15 (estimate), cap **$0.20** in
all: the four flags sum to 0.04 + 0.06 + 0.06 + 0.04 = $0.20. The two composing turns (2 and 3)
get $0.06, above the most any CP10 haiku load run cost (measured: $0.0556, the highest of 60 L1
to L4 runs; 2 of the 60 were over $0.05). The two lock-only turns (1 and 4) get $0.04. A worker
may run it. A FAIL is a fix prompt inside the cap.

### 3.4 Hand-run checks (the 1.6.0 build plan, part 2.3)

| Check | What | Who | How |
|---|---|---|---|
| 1 | Installed plugin: `${CLAUDE_PLUGIN_ROOT}` is the cache path in the grant and the injection; after `claude plugin update`, the new path in both | **the PE only** | installs the candidate from the beta channel; a worker never installs |
| 2 | Interactive session, default mode: what a failing injection shows; whether it prompts | the owner opens the session; the PE drives | the no-Python stand-ins of design-BU6-01 §1 first on PATH, written in the `/c/...` form |
| 3 | POSIX host: `sh "<path>"`, a working `python3`, LF on checkout | a worker | BU6-25's Docker run (free) |
| 4 | Windows with no Git Bash | the PE | a session whose shell is PowerShell with no `sh` on PATH: today's Step 0 fallback must still run, and the injection's result is recorded (abort text or fallback) |
| 5 | The VS Code extension | the owner types; the PE records | one `:fix` request typed in the extension, with the injection |
| 6 | Behaviour at scale | a worker | G-pre in part 3.1 (L1 and L2, n = 15) |
| H7-1 | IMP-07 in a real chat | a worker | part 3.3, headless |

Haiku wherever a session's model is free to choose. A hand-run FAIL is a fix prompt; a check
that cannot be run is recorded with its reason.

Check 4 loads the candidate with `--plugin-dir '<CAND>'` (quoted, because PowerShell reserves
`<`). Its shell is Windows PowerShell 5.1, and three lines run in that one shell (Reviewer L-1).
Line 1 drops every PATH folder under the Git install (`\Git\`, so `Git\cmd` too) and clears
`CLAUDE_CODE_GIT_BASH_PATH` for that shell only; it keeps System32 and WindowsApps, whose
`bash.exe` is WSL's launcher, not Git Bash. Line 2 is the $0 pre-check, and it must print
nothing, or line 3 is not run. Claude Code 2.1.332 looks for Git Bash at two fixed paths,
`C:\Program Files\Git\bin\bash.exe` and `C:\Program Files (x86)\Git\bin\bash.exe`,
BEFORE PATH, and its shell is PowerShell only when neither exists (the PE's ruling, from the
installed `claude.exe`'s strings). So line 2 first prints either fixed path that exists, which is
recorded "not run: Git Bash at a fixed path", $0; then any `bash.exe` or `sh.exe` still on PATH
outside System32 and WindowsApps, which is recorded "not run: Git Bash still found". Line 3 is
the paid session, prompt first (`--allowedTools` and other list flags take a prompt placed after
them as a value). All three parse with 0 errors in PowerShell 5.1.26100.

```powershell
$env:PATH = ($env:PATH -split ';' | Where-Object { $_ -and $_ -notmatch '\\Git(\\|$)' }) -join ';'; Remove-Item Env:CLAUDE_CODE_GIT_BASH_PATH -ErrorAction SilentlyContinue
'C:\Program Files\Git\bin\bash.exe', 'C:\Program Files (x86)\Git\bin\bash.exe' | Where-Object { Test-Path $_ }; Get-Command bash.exe, sh.exe -All -ErrorAction SilentlyContinue | Where-Object { $_.Source -notmatch '\\(System32|WindowsApps)\\' } | Select-Object -ExpandProperty Source
claude -p "<the check's request>" --model haiku --permission-mode default --max-budget-usd 0.15 --plugin-dir '<CAND>'
```

Tried at $0 on this PC (lines 1 and 2 only): before line 1, `bash.exe` resolved only in System32
and WindowsApps; after it, line 2 printed nothing, System32 and WindowsApps stayed on PATH, and
`git.exe` was off PATH. But `C:\Program Files\Git\bin\bash.exe` exists on this PC
(`Test-Path`, $0), so **on this PC check 4 is "not run: Git Bash at a fixed path"**: clearing
`CLAUDE_CODE_GIT_BASH_PATH` and PATH does not hide it. It runs only on a machine with neither
fixed path. There it also shows whether Step 0's fallback needs `git`, and the record names the
shell the session reports.

**The owner declined manual testing** (PE ruling, `docs/PLAN.md` E.2026-12-04 14:51): hand-run
checks run automated where possible and are otherwise recorded as not run, and the CHANGELOG
says so. So checks **2 and 5**, which need the owner, are recorded **NOT RUN** unless the owner
runs them. Paid checks left: 1 and 4 (two short PE sessions). Estimate **$0.10 to $0.30** (new,
C's estimate; it was $0.30 to $1.00 with checks 2 and 5), cap **$0.30**: each check runs headless
as `claude -p "<the check's request>" --model haiku --permission-mode default --max-budget-usd
0.15` (2 x 0.15 = $0.30; check 4 as its line 3 above). If the PE runs either one interactively
instead, that check has no hard cap: $0.15 is then a stop rule only (the PE ends the session
when `/cost` shows $0.15). Check 2 tests default mode, so it also starts with
`--permission-mode default`: interactive as `claude --model haiku --permission-mode default
--plugin-dir '<CAND>'`, or headless as `claude -p "<the check's request>" --model haiku
--permission-mode default --max-budget-usd 0.15 --plugin-dir '<CAND>'`.

### 3.5 The line-length tally (part b): CP10's data, done now, $0

Every prompt-block line over 100 in CP10 attempt 4's recorded finals (RUN4, the eleven
`evals/results` dirs), plus attempt 2's untrusted-gates run. Lines come from the grader's own
extraction (`structural.prompt_block` at f125b8f). A line is **template** when its first 50
characters are shipped in `guide/`, `archetypes/` or `commands/`; otherwise it is **model**.
Script and output: `C:/tmp/genprompt-c-bu635/triage/lltally.py`, `lltally.txt` (home masked).

| Case | Block lines | Over 100 | Template (over by) | Model (over by) |
|---|---:|---:|---|---|
| untrusted-gates | 123 | 0 | none | none (attempt 2's run: 1, +1) |
| slice | 130 | 6 | 1 (+1) | 5 (+2, +4, +7, +9, +21) |
| redesign | 100 | 3 | 1 (+1) | 2 (+1, +1) |
| plan | 137 | 2 | 1 (+1) | 1 (+1) |
| fix | 106 | 2 | none | 2 (+1, +4) |
| investigate | 114 | 0 | none | none |
| review (report-only) | 99 | 1 | 1 (+43) | none |
| audit (report-only) | 97 | 2 | none | 2 (+1, +1) |
| approve, next-plain (report-only) | 86, 87 | 0 | none | none |

(team-dry-run is left out: its block is the one-line team sheet, not a worker prompt.)

Verdict, variance or rule defect:
- **Rule defect, new (recorded, not acted; Q-6, now BU6-39 for Worker A).** The VERIFY BEFORE
  STARTING line is 102 characters as shipped (`guide/03-blocks.md:306` on `wip/c-1.6.0`, built
  into each `guide/blocks/*.md`). Filled with a date it is 101, so every prompt that copies it
  verbatim fails. In CP10, slice, redesign and plan copied it; fix, investigate and
  untrusted-gates shortened it.
- **Rule defect, ruled:** review's §4.25 register header (+43) is BU6-36 (part 8.1).
- **Variance:** the other 12 lines over 100 (10 in the lean six, 2 in audit) are model-written
  prose, list items and wraps. 7 of them are over by 1 or 2; none comes from a template. The
  template fix alone turns no lean case green (each keeps a model line), so line-length stays
  reported, not gated, in CP11. CP11 tallies its finals with the same script, to compare.

### 3.6 The repeat-send scenario (part c)

- **What:** BU6-32's case. In one PE chat the same request is sent twice. The second send must be
  a new record (`<slug>-reissue-<n>`), call ListAgents again and show a new lock (an earlier
  `[ref]` is never a send target), and print the prompt in full (`guide/06-library.md` §10.6,
  §10.8 items 1 and 4, BU6-32's three sentences).
- **Driver:** Worker B's `evals/realuse/teamrun.py` (BU6-33). **Planned, not present:** it is
  being built red-first on `wip/b-1.6.0-teamrun` (`docs/PLAN.md` E.2026-12-04 15:45). The
  repeat-send case is a teamrun scenario, not a second driver (PE ruling, E.2026-12-04 16:05).
- **Grader:** Worker A's `repeat-send-grade` analyzer, $0, red first on a masked cut of the
  real transcript (E.2026-12-04 16:05). It has graders G1 to G7 plus privacy; part (c) grades
  G1, G2 and G7 from it (below), and G3 to G6 only from B's repeat-send row. Present on
  `release/1.6.0` since 535cf8c (`run.py repeat-send-grade [--home HOME] events`).
- **Run:** the team rows' `--rows P` run (part 3.7) drives P-D2i and P-D2iii, the repeat-send
  rows. teamrun's own verdicts for those rows (`judge_declined`) do not check that the second
  request calls ListAgents again, shows a new lock row, or makes a NEW record: a `--replace`
  re-archive passes them, which is F-HR-1 itself (Reviewer M-1). Worker B is adding the three
  checks to `judge_declined`. Until they land, part (c)'s verdict is:
  - teamrun's P-D2i and P-D2iii verdicts;
  - **G1 and G2** for the two repeat requests (the P-D2i and P-D2iii request turns, found by the
    driver lines' `text`), and **G7**, from `python evals/realuse/run.py repeat-send-grade
    <work>/teamrun/P1.jsonl --home <work>/homes/P1` ($0). P1's log holds every Part P request,
    so only the rows of those two requests count (run 1's log: 14 PASS, 17 FAIL, 6 N/A over all
    its requests, preflight PF-6). G7 is printed once per run (SendMessage calls against `yes`
    answers), so it is read over the whole P run;
  - **G3 to G6: "not run: no repeat-send row"**, $0. They need snapshot and restart events,
    which teamrun's per-session logs (`<work>/teamrun/<sid>.jsonl`) do not carry. If B names a
    repeat-send row with those events at the freeze, G3 to G6 are graded from that row's events
    file instead, at $0;
  - the privacy grep over the whole work folder, `python evals/realuse/run.py privacy <work>`
    (Reviewer M-2): it reads `homes/` (parts, cards, archives, shards) and each log's last
    `result`. Per-turn text is not covered: the grep does not read a log's earlier results or
    its assistant text until B's teamrun privacy check reads every result and assistant text.
    The analyzer's own privacy line counts raw stream events naming the real home in run 1's
    `P1.jsonl` (24 at 535cf8c; 7 in A's later count, all `archive.py`'s own check text; the grep
    found 0). With A's fix it is **0, measured at 1350463** (the Reviewer's recount). The line is
    recorded, not a verdict.

  A FAIL is a fix prompt, as for the IMP-07 probe.
- **Fallback:** only if the P run did not reach those two rows (it stopped on a cap or a crash,
  as teamrun run 1 did) is a separate run made, J6 before it: `python evals/realuse/teamrun.py
  run --cand <CAND> --rows P-D2i,P-D2iii --cap 0.42 --yes-spend`. Its session caps are P1 0.36
  and W0 0.06 (`session_caps`, dry-run offline at 27fd181).
- **Cost:** $0.00 expected (graded from the P run). The fallback run is estimated at $0.31 to
  $0.36: P1 sends 5 turns for the two rows, at run 1's measured $0.0609 a turn ($0.5483 over
  P1's turns 1 to 9) to $0.07 with margin (estimate). Its cap is $0.42 (preflight PF-2: at
  `--cap 0.30` P1 got 0.2571, below the 5 turns' $0.305 at the measured rate). If either tool is
  absent at the freeze, the part is recorded "not run: tool absent".

### 3.7 The team hand-run rows, automated (part d)

- **Rows:** `evals/team-handrun.md`. B's BU6-33 plan automates about **26 rows** with
  `teamrun.py`: long-lived `claude -p --input-format stream-json` sessions for the PE and the
  stand-ins, with the owner's turns sent on stdin (E.2026-12-04 15:45). Spike S-1 answered YES to
  all four questions: ListAgents visibility, idle message receipt, hooks in `-p`, and cron ticks
  in `-p`. It cost **$0.01772** (measured: `C:/tmp/genprompt-b-s1/S1-results.md`; under $0.0185
  with one unrecorded tick).
- **About 12 human rows stay** (B's list: H1, H2, P-D3, T-D3, N5 (open), N10, N16, N17, H3-WA, the
  step marks). They are recorded **NOT RUN** unless the owner runs them, with the reason "owner
  declined manual testing" (part 3.4). Team mode stays EXPERIMENTAL until Part T passes, and the
  CHANGELOG says so.
- **Run:** twice on the candidate, after the hand-run checks, with J6 before each:
  - `python evals/realuse/teamrun.py run --cand <CAND> --rows P --cap 2.00 --yes-spend` drives
    the 8 Part P rows. Its session caps are P1 1.20 and D0, S, W0 and X 0.20 each, summing to
    2.00 (`session_caps`, owner weight 6 to stand-in weight 1, computed offline).
  - `python evals/realuse/teamrun.py run --cand <CAND> --rows T --until N3 --cap 1.70
    --yes-spend` drives the T flow in `T_FLOW` order and stops after row N3 (the PE's ruling,
    2026-12-04). B's tip (`wip/b-1.6.0-teamrun` at 2d8ea55, read with `git show`) now drives
    **17** Part T rows, in `T_FLOW` order: H14, T-D2, N6, N3, then N1, N2, H5, N12, H8, N14,
    T-D1a, H9, H4, H7, H13, N11 and N13 (groups 2 to 4: 9e43d81, af7f798, 7f773b1). With them
    `--rows T` alone would take P past its cap. B's 13 rows after N3 run in CP11 only if J6 at
    the freeze shows the slack for them; otherwise they run in CP12. The Reviewer's "about 3.20
    to 3.50 of cap" was **for 8 rows; stale; re-derived at the freeze** for the rows then
    driven.
  - **The prefix to N3** (`T_FLOW`, `evals/realuse/teamrun.py:953-964` at b7f5006 and
    :1075-1086 at 2d8ea55, the same steps, read with `git show`): `("row", "H14")`, two `say`s
    to P (H2's answers, `go`), two `start`s (WA, WB), `("row", "T-D2")`, a `say` to P (`go`), a
    `start` (PL), a `say` to P (`go`), a `quiet`, `("row", "N6")`, `("row", "N3")`. So it
    drives **H14, T-D2, N6 and N3, in that order, and no other row**; `say`, `start` and `quiet`
    are not rows. The first row after N3 is N1 (:968 at b7f5006). Its sessions are the same seven
    (P, P2, WA, WB, PL, O, I) and P's turns the same seven (H14's one, :899; T-D2's two, :901;
    four flow `say`s; lines at b7f5006), so **no re-size**: every number below and in part 5
    stands on these four rows.
  - **`--until` has landed on B's branch** (`wip/b-1.6.0-teamrun` at 2d8ea55, "BU6-33 (5):
    --until drives the Part T flow up to a row, then stops"). B's report: `plan --rows T --until
    N3 --cap 1.70` prints rows H14, T-D2, N6 and N3, with P 0.6, P2 0.6 and five stand-ins at
    0.0999 (= 1.70), so the caps are the prefix's, as sized below. **The line is valid only if
    B's branch is on `release/1.6.0` at the freeze**; without it, the T run is recorded "not
    run: no --until", $0. At the freeze, that dry run (no `--yes-spend`) is repeated on the
    candidate and must print the same four rows and caps; if not, the run is re-sized before any
    spend.
  - For the 4 rows: session caps P and P2 0.60 each and five stand-ins
    (I, O, PL, WA, WB) 0.0999 each, summing to 1.6995 (dry-run offline at 25b641f). P sends 7
    turns in the T flow, in this order: H14's, H2's answers, the first `go`, T-D2's two, then
    the second and third `go`s (H3 steps 2 and 3); N6 and N3 send P nothing. That is $0.43 at
    run 1's measured $0.0609 a turn, $0.49 at $0.07, so the 0.60 cap leaves $0.11 to $0.17.
    At `--cap 1.20` P got 0.4235 and would stop at its 7th turn, the third `go`, before N6, so
    N6 and N3 would not run (preflight PF-3). `--cap 1.45` gave P 0.5117, $0.02 over the high
    end (Reviewer L-2), so the cap is 1.70.

  Each row passes or fails as `evals/team-handrun.md` says; a FAIL is a fix prompt, and an
  automated row that cannot run is recorded with its reason.
- **Sizing note (C-4, recorded; no row count changes now):** at the freeze, size this part to
  teamrun's driven rows, because the count is fixed only when teamrun's rows are frozen. The
  "about 26 rows" above is B's plan estimate. The PE reported 8 driven, 19 human and 17 later.
  `wip/b-1.6.0-teamrun` at 1ccdb48 (read with `git show`, counted offline) has 44 rows: 12
  driven, 19 human, 13 later. The 12 driven are the 8 Part P rows plus H14, N6, T-D2 and N3.
- **Re-sized cost (PE ruling, 2026-12-04, on Worker B's measured run).** teamrun run 1 (on
  7f44fa3, `--rows P --cap 0.99`, output `C:/tmp/genprompt-spike-b/build/teamrun-paid-1.txt`,
  session logs in its work folder) cost **$0.6084** (measured):
  - the haiku owner session P1 cost $0.59435. It hit its own cap of $0.594 at turn 10, after
    four Part P rows (P-D1a, P-D1, P-D2i and P-D2iii, turns 1 to 9, $0.5483);
  - the stand-ins cost D0 $0.00372, S $0.00395 and W0 $0.00643; X's cost was not recorded.

  So a row costs **$0.137** (measured: $0.5483 / 4), and about $0.15 with margin (estimate).
  For teamrun's 12 driven rows (8 Part P, 4 Part T: H14, N6, T-D2, N3; counted offline at
  e4b6ed2) the estimate is:
  - P run: 8 x 0.137 to 0.15 plus stand-ins $0.014 to $0.03, so **$1.11 to $1.23**;
  - T run: 4 x 0.137 to 0.15, so **$0.55 to $0.60**. Part T's rows are unmeasured; the rate
    is Part P's;
  - in all **$1.66 to $1.83** (estimate from a measured rate), caps **$2.00 + $1.70 = $3.70**.
    That replaces B's plan estimate of $2.45 to $3.40, cap $4.00.

  Per turn (preflight cross-check, estimate): P1 sends 15 turns in the P run, $0.91 to $1.05 at
  $0.0609 to $0.07 a turn, under its $1.20 cap; the T run is $0.52 to $0.61 (P 7 turns, P2 1,
  stand-ins about $0.03 to $0.05). Both agree with the per-row figures above, which stay. In run
  1 the cap was what stopped the session. If `teamrun.py` is absent at the freeze, every row is
  recorded "not run: tool absent". At the preflight (535cf8c) it was absent from
  `release/1.6.0`: it is on `wip/b-1.6.0-teamrun` (27fd181), so it must land before the freeze.

## 4. Order

0. **P-5 smoke and P-6** (free). Any FAIL stops here.
1. **L1:** `evals/realuse/run.py compare --cand <CAND> --cases slice fix redesign plan investigate
   --home empty --runs 3 --budget 0.08 --max-total 1.00 --budgets`, then `regrade <dir>`, then
   `python evals/realuse/step0.py <dir>`, then the privacy grep.
2. **L2:** the same with `--home card --cardless <L1 medians>`, the counter and the grep.
3. **L3:** the L1 command plus `--write`, then `regrade <dir> --write`, the counter and the grep.
4. **L4:** the L3 command plus `--fixture nogit`, the same.
5. **The IMP-07 probe** (part 3.3).
6. **Quality, the lean six, with J6 before each case**, in this order: untrusted-gates, slice,
   redesign, plan, fix, investigate. Each case's command is CP9's (`evals/CP9-plan.md` §4), with
   `--tag extra` for the extra cases: `python evals/run.py --case <case> [--tag extra] --model
   claude-opus-5-5 --judge-model claude-opus-5-5 --max-cost-usd <first> --escalate
   --escalate-max-cost-usd <esc> --explain-budget 0.30 --explain-max-total 0.60 --plugin
   <worktree at CAND> --doctor <worktree>/tools/doctor.py`. `<first>` and `<esc>` come from
   CP9's cap table (`evals/CP9-plan.md:324-331`). first + esc + 0.60 is the cap sum part 5
   walks: untrusted-gates 0.95 + 1.55, slice 1.40 + 2.30, redesign 1.10 + 1.75, plan
   1.00 + 1.60, fix 0.95 + 1.55, investigate 0.95 + 1.55.
7. **Hand-run checks** 1, 3 and 4 (part 3.4); 2 and 5 are recorded NOT RUN unless the owner runs
   them.
8. **The team rows** (part 3.7), then **the repeat-send scenario** (part 3.6), J6 before each.
9. **audit, graded** (part 3.2, part a), J6 before it with its cap sum (3.00 + 0.30).
10. **The tail**, each only if J6 leaves its first-run cap: next-plain, review, approve, each as
    `python evals/run.py --case <case> --tag extra --model claude-opus-5-5 --judge-model
    claude-opus-5-5 --max-cost-usd 1.10 --no-auto-explain --plugin <worktree at CAND> --doctor
    <worktree>/tools/doctor.py`, with no `--escalate` (an `--explain-budget` of 0 only caps the
    explain call at $0.00; `--no-auto-explain` stops it, `evals/run.py:465-467`). Then the
    record, with the line-length tally (part 3.5) of every final.

## 5. Cost estimate and J6 walk

**Basis** (every number labelled: "measured" is a recorded cost, "reported" is copied from a
record, "estimate" is neither):
- **The pot (Q-5, ruled: one pot per release).** 1.6.0's $15 less everything spent on 1.6.0 or
  approved for it, which comes to **$1.92**:
  - the launcher spike $0.67, BU6-01 $0.14799 and BU6-08 $0.08176 (reported, as in the earlier
    revision);
  - spike S-1 $0.01772 (measured, `C:/tmp/genprompt-b-s1/S1-results.md`);
  - Worker B's approved validation run, `teamrun.py run --rows P --cap 1.00 --yes-spend`, held
    at its cap of $1.00 (estimate, the PE's approval, 2026-12-04).

  Left for CP11: **$13.08**. The +$1 is used only if the cap alone would stop a step (the
  standing orders).
- **Load L1 to L4:** $2.16 (CP9 plan, reported) to $2.2210 (CP10 attempt 4, measured: L3
  $0.5468, L4 $0.5540, L1 $0.6005, L2 $0.5197, `evals/CP10.md:27-30`), so $2.16 to $2.22.
- **The lean six:** CP10 attempt 4, measured: untrusted-gates $0.7928, slice $0.7697, redesign
  $0.8132, plan $0.8736, fix $0.5978, investigate $0.6913, in all $4.5384
  (`evals/CP10.md:31-35`). The earlier revision's basis, CP8 measured, gave $4.59.
- **The IMP-07 probe:** $0.15 (estimate), cap $0.20 (unchanged).
- **Hand-run checks 1 and 4:** $0.10 to $0.30 (estimate, C's), cap $0.30 (part 3.4).
- **The team rows (d), re-sized:** $1.66 to $1.83 (estimate from teamrun run 1's measured
  $0.137 a row), caps $2.00 (P) + $1.70 (T) (part 3.7).
- **The repeat-send scenario (c):** $0.00, graded from the P run; the fallback run is $0.31 to
  $0.36, cap $0.42, only if the P run stops before its rows (part 3.6).
- **B's validation run so far:** run 1 cost $0.6084 (measured) of the $1.00 held in the pot;
  the pot keeps the $1.00 held as ruled.
- **audit, graded (a):** CP10 measured one run at $0.9108 (`evals/CP10.md:39`), so 3 runs are
  $2.73 (estimate from that measured run), cap $3.00. Explain: $0.00 to $0.30 (estimate: no
  explain call has been measured; every CP9 and CP10 auto-explain step was $0), cap $0.30.
- **The line-length tally (b) and P-6 (e):** $0, local scripts; (b) is already done (part 3.5).
- **The tail:** CP10 measured approve $0.7453, review $1.0088, next-plain $0.8177
  (`evals/CP10.md:37-40`); cap $1.10 each (design-IMP-04 §1). Not in the total: each runs only
  if J6 leaves its cap.
- **Moved out (Q-7, ruled):** slice-monorepo $0.88 and next-hybrid $0.90 (estimates, unchanged)
  go to 1.7.0's before-fill, paid from 1.7.0's $15.

| Part | Line | Expected ($) | Label |
|---|---|---:|---|
| 3.1 | Load L1 to L4 | 2.16 to 2.22 | reported (CP9 plan) to measured (CP10) |
| 3.2 | The lean six | 4.54 | measured (CP10) |
| 3.3 | The IMP-07 probe | 0.15 to 0.20 | estimate, to the cap |
| 3.4 | Hand-run checks 1 and 4 | 0.10 to 0.30 | estimate (C), to the cap |
| (d) 3.7 | The team rows, automated: P run + T run | 1.66 to 1.83 | estimate from a measured rate (teamrun run 1) |
| (c) 3.6 | The repeat-send scenario, graded from the P run | 0.00 | $0 analyzer (fallback run 0.31 to 0.36, cap 0.42, not in the total) |
| (a) 3.2 | audit, graded: 3 runs | 2.73 | estimate from one measured run (CP10) |
| (a) 3.2 | audit's explain | 0.00 to 0.30 | estimate (C), to the cap |
| (b) 3.5 | The line-length tally | 0.00 | done, local |
| (e) P-6 | BU6-38's check | 0.00 | free |
| | **CP11 in all** | **11.34 to 12.12** | |
| | **Remainder of $13.08** | **1.74 to 0.96** | |
| | The tail, only if J6 allows (next-plain, review, approve) | up to 2.57 | measured (CP10); not in the total |

The sum holds no escalation. One escalation (caps $1.55 to $2.30) uses the remainder: the tail
goes first, then audit, and the +$1 applies only where the cap alone would stop a step.

**The J6 walk (expected costs, the low end), re-walked on $13.08 with (d) re-sized.** "spent"
starts with load $2.16 and the probe $0.15. "left" is of $13.08. "needs" is the step's cap: a
case's cap sum (first / escalation / explain, CP9's caps), audit's 3.00 + 0.30, the tail's
first-run caps, and the other steps' caps. The +$1 is never used for the tail (the tail drops
first). Script and all three walks: `C:/tmp/genprompt-c-bu635/triage/cp11walk.py`, `cp11walk.txt`.
`--max-cost-usd` is not a hard cap (Reviewer N-2): the eval CLI checks it before each run
launches, so an invocation can overrun it by at most the runs in flight, one at concurrency 1
(CP7: $1.0107 on a $1.00 cap, `evals/CP7.md:351-353`). At expected costs the $0.92 left plus
the +$1 headroom ($1.92) covers one whole run (the largest CP10 run: review, $1.0088).

| Before | spent (exp.) | left | needs | slack |
|---|---:|---:|---:|---:|
| untrusted-gates | 2.31 | 10.77 | 3.10 | 7.67 |
| slice | 3.10 | 9.98 | 4.30 | 5.68 |
| redesign | 3.87 | 9.21 | 3.45 | 5.76 |
| plan | 4.69 | 8.39 | 3.20 | 5.19 |
| fix | 5.56 | 7.52 | 3.10 | 4.42 |
| investigate | 6.16 | 6.92 | 3.10 | 3.82 |
| hand-run checks | 6.85 | 6.23 | 0.30 | 5.93 |
| the team rows (d), P run | 6.95 | 6.13 | 2.00 | 4.13 |
| the team rows (d), T run | 8.06 | 5.02 | 1.70 | 3.32 |
| repeat-send (c), graded from the P run | 8.61 | 4.47 | 0.00 | 4.47 |
| audit (a) | 8.61 | 4.47 | 3.30 | 1.17 |
| next-plain (tail) | 11.34 | 1.74 | 1.10 | 0.64 |
| review (tail) | 12.16 | 0.92 | 1.10 | −0.18: not run (nor approve) |
| end | **12.16** | | | |

**What moves and what drops** (against the walk on B's plan estimate):
- **At expected costs:** every planned part (a) to (e) runs, and so does **next-plain** (moved
  in: it dropped before). So CP11 now shows BU6-37. review and approve still drop: $0.92 is left
  and each needs $1.10. CP11 ends near $12.16 + $1.92 = **$14.08 of $15**.
  - BU6-36 (review) still needs a free template-width check (Q-6's suggestion, not ruled).
  - review and approve take their CP10 final as CP12's before (CP12 Q-4, ruled).
- **At the high end of every line** (load 2.22, probe 0.20, checks 0.30, team rows 1.83, audit's
  explain 0.30), **audit now runs** ($3.99 left, 3.30 needed; it dropped before). The whole
  tail drops ($0.96 left). CP11 ends near $12.12 + $1.92 = $14.04 of $15.
- **At CP9's worst load** ($4.00, every guard hit) the lean six and both team runs fit. audit
  drops: $2.63 is left, below even its expected $2.73, so the +$1 does not apply. Then
  next-plain and review run and approve drops. The owner is not asked: the load plus the lean
  six is $8.54.
- **The drop order (Q-7, ruled):** the tail first, then audit. slice-monorepo and next-hybrid are
  already in 1.7.0's before-fill. A J6 shortfall at the team rows or the repeat-send scenario
  moves them to 1.7.0, recorded "not run: J6". **The owner is asked only if the load steps plus
  the lean six would pass $15**; at $6.70 to $6.76 expected ($8.54 at worst load) they do not.
- **The PE's CP11 ruling (18:05)** stands for the tail: first-run cap only, no escalation, no
  auto-explain. audit is the exception, graded with explain on (part a).
- Per-case caps: CP9's table (`evals/CP9-plan.md` §5); audit 3.00 for 3 runs (its first-run cap
  1.00 each, design-IMP-04 §1) plus explain 0.30; the tail takes design-IMP-04 §1's first-run
  caps (approve 1.10, review 1.10, next-plain 1.10).

## 6. What the report gives

- **Load:** L1 to L4 tables against the lines of part 3.1; the card table per run (as CP9); the
  counter's rows (where calls, card first, aborted) and G-pre per step; the privacy counts by step
  and file kind, aborted text included.
- **IMP-07:** the four turns' lock lines and `lock` values.
- **Quality:** per case: votes, gated verdicts, escalation, flips both ways; U per run; RL on plan;
  `stuck-block` per run; R4 against the reference; the report-only cases' grader results;
  explain notes and cost.
- **audit (part a):** the 3 runs' votes per gated grader, the majority verdicts, and the explain
  notes (or "unexplained (cap)") with their cost.
- **Line-length (part b):** part 3.5's table for CP11's finals, beside CP10's.
- **Repeat-send (part c):** teamrun's P-D2i and P-D2iii verdicts; G1 and G2 for the two repeat
  requests and G7, from the analyzer over `P1.jsonl`; G3 to G6 from B's repeat-send row if one
  is named at the freeze, else "not run: no repeat-send row"; the privacy grep over `<work>`,
  with per-turn text named as not covered.
- **Team rows (part d):** each automated row PASS, FAIL or not run, with its reason; the human
  rows listed as NOT RUN unless the owner ran them.
- **P-6 (part e):** the mark count and "short spelling: yes/no"; the 8.3 test run, not skipped.
- **Hand-run:** each check PASS, FAIL or not run, with its reason.
- **Spend:** the running total against $13.08 after every step, and 1.6.0's against $15.

## 7. Stops

- Any FAIL, INVALID or incomplete step stops CP11 with no remedy inside the step.
- A privacy hit stops before the next spend.
- A J6 shortfall applies the drop order of §5, and stops for the owner only on the lean set.
- A FAIL in a part that gates nothing in CP11 (audit's majority, a team row, the repeat-send
  scenario, a hand-run check) is recorded and becomes a fix prompt; it does not stop CP11 (Q-4).
- WARNs (the +5% lines) are reported, don't stop, and go in the verdict.
- After a stop: a fix is a new candidate, and CP11 re-runs from L1 under the same eval freeze,
  rules and walk. The spend carries over.

## 8. Open items for the PE

- **Q-1, G-pre's threshold.** 12 of 15 per step, FAIL below. Recommended as written: a preload that
  saves no call ships its bytes for nothing; 12 leaves room for the model's run-to-run variance
  the spike saw (design-BU6-01 §2).
- **Q-2, escalation for slice-monorepo and next-hybrid.** Recommended: yes, so 1.7.0's before is a
  majority verdict. Now in 1.7.0's before-fill while Q-7 stands; the recommendation carries there.
- **Q-3, check 4's method** (part 3.4). Recommended as written; if no PowerShell-only session can be
  made on this PC, the check is recorded "not run" with that reason.
- **Q-4 to Q-7: ruled** (the PE, prompt
  `2026-12-04-approve-worker-c-n1-n2-cp11-rewalk-cp12-plan.md`, release/1.6.0 = 29045dc); the
  rulings are in part 8.1.

### 8.1 Rulings recorded (PE, `docs/PLAN.md` E.2026-12-04 16:30, and the PE's prompt
`2026-12-04-approve-worker-c-n1-n2-cp11-rewalk-cp12-plan.md`; no rule file edited here)

- **Q-4, audit (part a):** graded, 3 runs with explain; recorded, **not blocking**.
- **Q-5, the pot:** one pot per release. $15 less everything spent on 1.6.0: $0.92 (S-1
  included) plus Worker B's approved validation run (`teamrun.py run --rows P`, up to $1.00).
  CP11 plans against **$13.08** (part 5, re-walked).
- **Q-6:** the VERIFY BEFORE STARTING line (102 characters as shipped, `guide/03-blocks.md:306`)
  goes to Worker A as **BU6-39**.
- **Q-7:** the drop order is accepted: the tail first, then audit; slice-monorepo and
  next-hybrid go to 1.7.0's before-fill.

- **BU6-34 and BU6-35 accepted.** BU6-35 is 4b3f379 and BU6-34 (a) is 4f9cb37, both on
  `wip/c-1.6.0`.
- **BU6-36 (Worker A):** review's §4.25 register header is 143 characters as shipped
  (`guide/03-blocks.md:335`). Fix: a header of at most 100, the severity scale moved to the Rules
  line, and the blocks rebuilt. It lands after the chain's BU6-13 (guide/03 is serial). CP11's
  review (the tail) shows it, if J6 reaches it; otherwise the free check of Q-6 does.
- **BU6-39 (Worker A):** the VERIFY BEFORE STARTING line, as Q-6 above (part 3.5's tally).
- **BU6-37 (Worker A):** the scope sentence in `J-next.md` (:46 "prefer the thorough option",
  :62 "label hybrids honestly") goes after "Derive the next step". **The ruling: a continuation
  keeps the running prompt's scope.** next-plain's case is right; the design note says plain J.
  It lands after the chain's BU6-19 (J-next.md is serial). CP11's next-plain (the tail's first
  case) shows its effect: at expected costs next-plain runs (part 5). At the high end the whole
  tail drops, and then CP12 shows it.
- **BU6-38 (Worker C):** 9de439d on `wip/c-1.6.0`: the 8.3 privacy marks, checked by P-6.
- **N-1 and N-2 (Worker C, the Reviewer's notes on BU6-35 and BU6-34):** 863621e
  (`card_writer` resolves before lower-casing) and 0dc648e (team-sheet anchored to a table
  row), on `wip/c-1.6.0`; neither touches a gated grader.

## 9. Build status

Draft, no spend, not frozen. The candidate, CP10's medians and the v1.5.0 floors are filled in at
the freeze. Revised 2026-12-04 (parts (a) to (e), part 8.1), then re-walked on $13.08 after the
PE's rulings (part 5), still $0.
