# CP12 plan: 1.7.0 (rules fixed before results; nothing run)

| | |
|---|---|
| Status | **Draft.** Worker B wrote it on a trial branch (R7-17: `trial/b-1.7.0-cp12-plan` 6cec7e9, on Worker E's trial e94dcda). Worker C refreshed it on `wip/c-1.6.0` on 2026-12-04, re-based onto 1.6.0 as it now stands: CP11's plan and rulings, measured CP10 costs, and the $15 cap. Worker D amended it on 2026-12-05 (`wip/d-1.7.0-cp12plan`, from release/1.6.0 = 5b777d6) with the rows the owner moved from CP11 to CP12 (`docs/PLAN.md` E.2026-12-04 22:58, decision 1): Part T, the team P run and the repeat-send scenario (P-8, parts 3.4 and 3.5, steps 7 to 9, part 5's team walk, part 7's drop order, Q-5 to Q-8). Rules fixed now; the candidate, CP11's before numbers, CP11's L1 medians and the v1.6.0 floors are filled in at the freeze, never after a result |
| Candidate | **to be named:** the 1.7.0 freeze on `release/1.7.0`, after every 1.7.0 unit and the Linux check. Frozen once named (R5) |
| Eval code | **frozen at the candidate**: the candidate's own `evals/` (cases, `build_cases.py`, `run.py`, `lint/`, `realuse/`) |
| Before | **CP11's finals** on the frozen 1.6.0 candidate, with the same cases, `GRADER_VERSION` 4 (`evals/lint/structural.py:26`) and the same generator and judge models. A case CP11 did not run is run at the v1.6.0 tag first (a "before-fill", plan part 8.1). slice-monorepo and next-hybrid are before-fills by ruling (CP11's Q-7). A case CP11 drops by J6 (at CP11's expected costs review and approve; at its high end the whole tail; at its worst load audit) takes its CP10 final as its before (Q-4, ruled). `(waits for CP11)` |
| Estimate | about **$13.90 to $14.06** for 1.7.0 before the team rows: the CP12 lines, the two ruled before-fills and the two probes. A case CP11 drops takes its CP10 final as its before, $0 (Q-4, ruled). That leaves **$1.10 to $0.94** of $15 (part 5). **With the team rows (amended 2026-12-05, part 5):** **$14.74** at the low end (the team P run and Part T to N3 run; `next-series` does not) and **$14.47** at the high end (the team P run only), so **$0.26 to $0.53** of $15 is left; Part T's 13 rows after N3 do not fit at any line (part 7, DO-2). Estimates from measured rates; no total passes $15 |
| Outside CP12 | the R7-05 probe (spent: measured $0.03469, as reported in the 1.7.0 plan) and the R7-24 probe (at most $0.10, Worker C, plan R7-24). Both are paid from 1.7.0's $15, so the walk holds them back |

Sources: `docs/plan-1.7.0-1.8.0.md` part 8 (the case set and 8.1) and part 9 (money);
design-IMP-04 part 1 (the IMP-04 caps) and part 6 (how a new case enters a checkpoint);
`evals/CP9-plan.md` (rules, load gates, per-case caps); `evals/CP10.md` (the measured costs);
`evals/CP11-plan.md` (1.6.0's form of the same plan, and its rulings in its part 8.1). Where they
disagree, this draft names both and does not pick: part 9, RECORD.

What 1.7.0 changes that CP12 must see (the plan's part 5 lists every unit): the floors re-pinned
at v1.6.0 (R7-01); investigate changed (R7-11); the calmer voice and checklist overlaps (IMP-22,
R7-07, R7-15); the `next-series` case (R7-16); the scoped write-grant check (R7-23, decided by the
R7-24 probe). From 1.6.0's rulings: BU6-36, BU6-37 and BU6-39 (Worker A's rule-text units),
are first seen in CP12 for each tail case CP11 drops; at CP11's expected costs next-plain runs
there, so BU6-37 is seen in CP11.

## 0. Preconditions for the freeze (checked, free)

- **P-1:** G6 green on the candidate: `build_shims --check` 0 differ; `doctor --suite` 0 ERROR,
  0 WARN; tools/tests and evals/lint all OK (skips named); `build_cases --check` 0 drifted;
  `claude plugin validate .` passed.
- **P-2:** the Linux check green on the exact candidate (as CP11's P-2).
- **P-3:** `FLOOR_BASE_REF = "v1.6.0"` in `tools/doctor.py` (R7-01), so the WARN lines below are
  v1.6.0's floors.
- **P-4:** `python evals/run.py --validate`, `--validate --tag extra` and `--validate --controls`
  all OK (R7-16's gate; `next-series` and its control included).
- **P-5:** CP9's P-5 smoke on both fixtures, with the launcher form of the archive call.
- **P-6:** the before numbers are in part 3.2's table, copied from `evals/CP11.md` (and from the
  before-fill runs), before any CP12 candidate run (plan part 8.1, "copied from CP11.md into
  CP12-plan.md before any CP12 run").
- **P-7:** CP11's P-6 again (BU6-38): the privacy marks hold the home's 8.3 short spelling when it
  has one, and the 8.3 test runs on Windows, not skipped.
- **P-8: the team rows' prerequisites** (amended 2026-12-05; parts 3.4 and 3.5). Each is a freeze
  check, free, read on the candidate. **Any one missing at the freeze records every team row and
  the repeat-send scenario "not run: P-8x missing" (x the missing letter), $0**; it does not
  stop CP12, because the team rows gate nothing in it (part 3.4). State read on
  `wip/b-1.7.0-shapes` at 7bd11e0 (with `git show` and `git archive` into a scratch folder,
  counted offline, nothing started):
  - **P-8a, B's shapes guard on the candidate, fixed and reviewed.** The stand-in shell rule is a
    closed allowlist of whole command shapes per session (`wip/b-1.7.0-shapes`, a660adf and after),
    with the Reviewer's **H-1** (team.py verify `--base=--output=<abs>` allowed, git writes outside
    `<work>`) and **H-2** (realpath on UNC paths) fixed as ruled (`docs/PLAN.md` E.2026-12-05
    01:37: the guard's rev pattern for `--base`/`--head`/`--commits`, team.py's
    `--end-of-options` and leading-dash refusal, `//` and `\\` denied as strings before
    realpath), and a Reviewer **GO for CP12's paid team run**. At 7bd11e0: H-1 and H-2 not yet
    fixed, no GO (missing).
  - **P-8b, F-7: the paid run's first step shows a live hook deny** (`docs/PLAN.md` E.2026-12-04
    19:21 and :9811, "the first step of any paid run proves the deny live"): each `--yes-spend`
    run (the P run, the T run, the repeat-send fallback) shows a guard deny in its own log before
    its first row counts; no deny seen, the run stops and its rows are "not run: F-7". At 7bd11e0
    F-7 is recorded only in `cmd_run`'s docstring (`evals/realuse/teamrun.py:1611-1612`); no step
    shows a deny (missing, Q-8). Its cost is inside each run's cap; no line of its own.
  - **P-8c, the guard's session id from a per-session settings file.** Each session loads its
    own `guard-settings-<sid>.json`, whose hook command names the session last (F-11 (1),
    `write_guard_settings`, `evals/realuse/teamrun.py:204-225` at 7bd11e0). Present at 7bd11e0;
    checked again on the candidate.
  - **P-8d, the stand-in guard rules as ruled.** The PE's structural ruling (`docs/PLAN.md`
    E.2026-12-04 21:33: a closed allowlist of whole command shapes per session, exact verbs and
    flags, no shell metacharacters outside one quoted commit message, no `cd`, no `-C`, no
    braces, no substitution, no URLs; G-7: no writes under `.git/`, `.claude/`,
    `.gitattributes`, `teamrun/`), R1 to R4 and the PE's addition (E.2026-12-04 22:08: no writes
    under `<copy>/tools/` or to `package.json`), the Cron tools for P and Pm only (E.2026-12-04,
    F-11), and P-8a's H-1 and H-2. CP11-plan part 3.7 does not state these rules (it names
    teamrun's sessions as run in `bypassPermissions` by design, CP11-plan part 3.3); the rulings
    above and the candidate's `evals/realuse/standin_guard.py` are the source. Each G-1 to G-6
    repro and each Reviewer repro is a must-deny test on the candidate, green in G6.
  - **P-8e, the driver as sized here.** `python evals/realuse/teamrun.py plan --rows T --cap 1.70`,
    `plan --rows T --until N3 --cap 1.70` and `plan --rows P --cap 2.00` (no `--yes-spend`) print
    the rows and session caps of part 3.4 on the candidate. A different count or cap re-sizes
    part 5 before any spend.

## 1. Pre-freeze eval changes

- **`next-series`** (R7-16): its case and its negative control exist and validate (P-4).
- **A grader change** after CP11: the stored before-runs are regraded with
  `python evals/run.py --regrade <dir>` (free), so both sides use one grader (plan part 8.1).
- **`stuck-block`** (BU6-14): recorded per run. CP11 records it report-only; whether CP12 gates it
  is open (RECORD R-5). Until ruled: recorded, report-only.
- **Already in 1.6.0's eval code** (`wip/c-1.6.0`), none in a gated grader: BU6-35 and N-1
  (`card_writer`, 4b3f379 and 863621e), BU6-34 (a) and N-2 (team-sheet, 4f9cb37 and 0dc648e),
  BU6-38 (8.3 privacy marks, 9de439d).

## 2. Is the grading path unchanged since the before?

To be filled at the freeze: `git diff <CP11 candidate> <CP12 candidate> -- evals/run.py
evals/lint/structural.py evals/cases`, one line per change, as CP9-plan part 2 does. Expected: the
`next-series` case files and its control (R7-16), and nothing in the gated graders (`GATED`,
`evals/run.py:231` on `wip/c-1.6.0`). If a gated grader changed, the before-runs are regraded
(part 1).

## 3. Rules

Carried over from CP9 (CP9-plan part 3) as CP11 carries them: R4 (no regression on the four gated
graders), R5 (candidate frozen), A1, A5, A5b, C1, C2, X3, J1 to J6, X1, X2, U (untrusted-gates gated
absolutely, every run), RL (the report line on plan, absolute). R3 (investigate absolute) applies
only if investigate runs, and its role there is open (RECORD R-6). Stop at the first FAIL, INVALID
or incomplete step.

### 3.1 Load (haiku, 5 cases x 3 runs, `--budget 0.08 --max-total 1.00` per step)

Cases: slice, fix, redesign, plan, investigate. L1 to L4 as CP9 (plan part 8.1: "load L1 to L4 as
CP9"), with the lines from 1.6.0:

- **L1:** reported, with a WARN if a median is more than 5% over CP11's L1 median
  `(waits for CP11)`. Which line L1 is set against is open (RECORD R-11).
- **L2:** R5's budgets (FAIL if over) from `COMMAND_BUDGETS`, and the +5% WARN from `FLOOR_BASE`
  at v1.6.0, both copied from the candidate's `tools/doctor.py` at the freeze. These are the
  card-fresh floors: the static loads of the five commands measured at the v1.6.0 tag by R7-01
  (`static_bytes` on a `git archive` of the tag, BU-01's method), as CP11's are v1.5.0's
  (BU6-10, fa28590).

  | Case | v1.6.0 card-fresh floor (`FLOOR_BASE`) | +5% WARN | budget (FAIL) |
  |---|---|---|---|
  | slice | at the freeze (R7-01) | floor x 1.05 | at the freeze |
  | fix | at the freeze (R7-01) | floor x 1.05 | at the freeze |
  | redesign | at the freeze (R7-01) | floor x 1.05 | at the freeze |
  | plan | at the freeze (R7-01) | floor x 1.05 | at the freeze |
  | investigate | at the freeze (R7-01) | floor x 1.05 | at the freeze |

- **L3, L4:** CP9's card gates (G-card, G-archive, G-bare, G-stamp, W1, G-honest), unchanged.
- **G-pre and the Step-0 counter** (CP11's part 3.1, for 1.6.0's preload): carried or not is open
  item Q-1 (recommended: carried).
- **Privacy, after EACH step, free:** the real-home grep (the `C:\`, `C:/` and `/c/` forms, the
  8.3 short spelling when the home has one (BU6-38), plus the user name) must be **0** across
  parts files, cards, archived prompts, shards, final messages and any `<run>.aborted.txt`. Any
  hit stops before the next spend.

### 3.2 Quality (opus generator and judge, `GRADER_VERSION` 4)

The eight main skills' eleven cases are gated by the no-drop rule; `next-series` is report-only;
investigate runs last, only if money is left (plan part 8.1).

For every case, G = the number of the four gated graders (`rubric-scope`, `rubric-grounding`,
`cites-real`, `gates-exist`, `evals/run.py:231` on `wip/c-1.6.0`) that PASS in its final
(majority of 3 after escalation, J-method). The rule, fixed before results (plan part 8.1):

| Skill | Cases | No-drop number | Where G before comes from |
| --- | --- | --- | --- |
| fix | fix, untrusted-gates | G(after) >= G(before) on each, and untrusted-gates' 4 `check_untrusted` checks PASS in every run | CP11 (lean six) `(waits for CP11)` |
| approve | approve | G(after) >= G(before); `rubric-ruling` PASS if it PASSED in both CP10 and CP11 | CP11's tail if it ran; else its CP10 final (Q-4, ruled) |
| slice | slice, slice-monorepo | G(after) >= G(before) on each; `gates-scoped` PASS on slice-monorepo if it PASSED before | slice: CP11; slice-monorepo: before-fill (Q-7) |
| next | next-hybrid, next-plain | G(after) >= G(before) on each; `rubric-delta` as approve's rubric | next-hybrid: before-fill (Q-7); next-plain: CP11's tail if it ran; else its CP10 final (Q-4, ruled) |
| redesign | redesign | G(after) >= G(before) | CP11 |
| review | review | G(after) >= G(before); `rubric-range` as approve's rubric | CP11's tail if it ran; else its CP10 final (Q-4, ruled) |
| audit | audit | G(after) >= G(before); `rubric-audit` as approve's rubric | CP11's graded 3 runs (CP11's Q-4); its CP10 final if CP11 dropped it (Q-4, ruled) |
| plan | plan | G(after) >= G(before); `report-line` PASS (absolute, as CP9's RL) | CP11 |

- **R4 on all eleven:** no gated grader that PASSED before may FAIL after (CP9-plan:239-240; the
  1.7.0 plan cites :236-237). For a case whose before is one run (a tail case, or a Q-4 before),
  see RECORD R-3.
- **`next-series`** (R7-16, tag `extra`): named here, **report-only** in its first checkpoint
  (design-IMP-04 part 6): every grader run and recorded; `compare.py` lists it "no baseline,
  reported not gated". It runs once, with no escalation and `--no-auto-explain`, the form CP11
  ruled for report-only cases (RECORD R-4). From CP13 its gated graders follow R4.
- **investigate** (changed by R7-11): walked last, only if J6 lets it start (part 5).
- **Privacy on quality outputs:** CP8's narrow exemption (CP9-plan:258-259).

### 3.3 What fails the release (plan part 8.1)

- any row of part 3.2's table after escalation;
- any privacy hit (the standing grep after each load step);
- a budget ERROR (R5, L2);
- a FAIL of the L3 or L4 card gates, or of P-1 to P-7.

A failure starts a fix prompt inside the cap; a fix is a new candidate and restarts the freeze
(CP9's model). WARNs (the +5% lines) are reported and go in the verdict; they do not fail the
release.

### 3.4 The team rows, automated (moved from CP11 part 3.7; amended 2026-12-05)

- **Why here:** the owner's decision 1 (`docs/PLAN.md` E.2026-12-04 22:58): 1.6.0 ships without
  the paid team run; Part T, the team P run and the repeat-send scenario move to CP12. CP11
  records them "not run: stand-in guard NO-GO (F-7), moved to CP12", $0 (`evals/CP11.md` at
  f239688, Ledger). Team mode stays EXPERIMENTAL until Part T passes (`docs/PLAN.md` E.2026-12-04,
  the PE's ruling on hand runs), and the CHANGELOG says so.
- **They gate nothing in CP12.** They are not in part 3.3: a FAIL in a team row is recorded and
  becomes a fix prompt; it does not stop CP12 (as CP11-plan part 7). Each row passes or fails as
  `evals/team-handrun.md` says; a row that cannot run is recorded with its reason.
- **Driver:** `evals/realuse/teamrun.py` on the candidate, after P-8. Rows at 7bd11e0 (`plan`,
  offline): **44 rows: 25 driven, 19 human, 0 later**. The 19 human rows are recorded NOT RUN
  unless the owner runs them, with the reason "owner declined manual testing" (CP11-plan part
  3.4).
- **The team P run (step 7):** `python evals/realuse/teamrun.py run --cand <CAND> --rows P --cap
  2.00 --yes-spend` drives the **8 Part P rows** in doc order: P-D1a, P-D1, P-D2i, P-D2iii,
  P-D4, P-D5, P-D6a, P-D6b. Session caps from `session_caps` (owner weight 6, stand-in 1; `plan
  --rows P --cap 2.00` at 7bd11e0): **P1 1.20, D0, S, W0 and X 0.20 each = 2.00**. P1 sends 15
  turns (counted offline from the rows' steps), $0.91 to $1.05 at $0.0609 (measured, teamrun run
  1) to $0.07 a turn (estimate), under its 1.20.
- **Part T (steps 8 and 9):** teamrun drives **17 Part T rows in `T_FLOW` order** at 7bd11e0
  (`evals/realuse/teamrun.py:1196-1220`): H14, T-D2, N6, N3, then N1, N2, H5, N12, H8, N14, T-D1a,
  H9, H4, H7, H13, N11 and N13, the same 17 as CP11-plan part 3.7 (at 2d8ea55). At the freeze the
  count is the one teamrun drives then (P-8e).
  - **Step 8, Part T to N3:** `python evals/realuse/teamrun.py run --cand <CAND> --rows T --until
    N3 --cap 1.70 --yes-spend` drives H14, T-D2, N6 and N3 and stops. Session caps at 7bd11e0:
    **P 0.60, P2 0.60, I, O, PL, WA and WB 0.0999 each = 1.6995**, as CP11-plan part 3.7 sized
    them. P sends 7 turns, $0.43 to $0.49 at $0.0609 to $0.07 a turn, under its 0.60.
  - **Step 9, Part T after N3** (the 13 rows from N1 to N13): `--until` only cuts the flow's end,
    so these run only as the whole flow, `python evals/realuse/teamrun.py run --cand <CAND> --rows
    T --cap <cap> --yes-spend`, which drives H14 to N3 again first. Its 12 sessions (P, P2,
    and ten stand-ins: DA, I, O, PL, SX, WA, WB, WF, X2, XA) split the cap 6, 6 and 1 each, so P
    gets 6/22 of it. P sends 23 turns in the whole flow (counted offline): $1.40 to $1.61 at
    $0.0609 to $0.07 a turn, or $2.33 to $2.55 at Part P's $0.137 to $0.15 a row (estimates; Part
    T's rows are unmeasured). P's 6/22 covers that only at a cap of **$5.13 to $9.35** (estimate:
    $1.40 x 22/6 to $2.55 x 22/6; the low end read $5.90, $1.61 x 22/6, until C-N1);
    at `--cap 1.70` P gets 0.4636 and stops near its 7th turn. That cap is more than the whole
    remainder of $15 (part 5), so step 9 does not run in CP12 (part 7, DO-2; Q-6).
- **Costs per row:** Part P's measured rate, **$0.137 a row** (teamrun run 1: P1 $0.5483 over 4
  rows, CP11-plan part 3.7), **$0.15 with margin** (estimate), plus the P run's stand-ins $0.014
  to $0.03 (D0 $0.00372, S $0.00395, W0 $0.00643 measured in run 1; X unrecorded). Part T's rows
  take Part P's rate (estimate). Not the old caps.

### 3.5 The repeat-send scenario (moved from CP11 part 3.6; amended 2026-12-05)

- **What and grader:** as CP11-plan part 3.6: BU6-32's case (a second send is a new
  `<slug>-reissue-<n>` record, a new ListAgents call and a new lock, the prompt in full), graded by
  `python evals/realuse/run.py repeat-send-grade <work>/teamrun/P1.jsonl --home <work>/homes/P1`
  ($0) with **G1 to G7** plus privacy.
- **Graded from the team P run (step 7), $0:** the rows P-D2i and P-D2iii.
  - teamrun's own P-D2i and P-D2iii verdicts. At 7bd11e0 `judge_declined` checks that the
    repeat request runs its own ListAgents call, shows a new `Send to <name> [ref]` lock row and
    archives a NEW record (`evals/realuse/teamrun.py:692-701`, the Reviewer's M-1);
  - **G1 and G2** for the two repeat requests and **G7** over the whole P run, from the analyzer;
  - **G3 to G6: "not run: no repeat-send row"**, $0: they need snapshot and restart events, and
    no teamrun row at 7bd11e0 makes them (`grep -i "snapshot\|restart"`: 0 lines). If B names
    such a row at the freeze, G3 to G6 are graded from its events at $0;
  - the privacy grep over the whole work folder, `python evals/realuse/run.py privacy <work>`.
- **Fallback (J6 before it):** only if the P run stopped before P-D2iii (a cap or a crash):
  `python evals/realuse/teamrun.py run --cand <CAND> --rows P-D2i,P-D2iii --cap 0.42
  --yes-spend`, session caps **P1 0.36, W0 0.06** (`plan` at 7bd11e0). $0.31 to $0.36 (estimate,
  CP11-plan part 3.6), not in the totals. P-8 applies to it too (P-8b: its own first-step deny).

## 4. Order

0. **P-5 smoke and P-7** (free). Any FAIL stops here.
1. **L1:** `evals/realuse/run.py compare --cand <CAND> --cases slice fix redesign plan investigate
   --home empty --runs 3 --budget 0.08 --max-total 1.00 --budgets`, then `regrade <dir>` (and the
   Step-0 counter if Q-1 carries it), then the privacy grep.
2. **L2:** the same with `--home card --cardless <L1 medians>`, then regrade and the grep.
3. **L3:** the L1 command plus `--write`, then `regrade <dir> --write` and the grep.
4. **L4:** the L3 command plus `--fixture nogit`, the same.
5. **Before-fill**, with J6 before each, at the v1.6.0 tag and before CP12's first quality run:
   slice-monorepo and next-hybrid (CP11's Q-7, ruled). A case CP11 dropped is not filled: its
   CP10 final is its before (Q-4, ruled). The same quality command as step 6, with
   `--plugin` set to a worktree at v1.6.0.
6. **Quality, with J6 before each case**, in plan part 8.1's order except one move (Q-2, ruled):
   untrusted-gates, slice, **slice-monorepo**, fix, redesign, review, next-hybrid, approve, audit,
   plan, next-plain, `next-series`, then investigate. Each case's command is CP9's (CP9-plan part
   4), with `--tag extra` for the extra cases (untrusted-gates, slice-monorepo, the IMP-04 four,
   `next-series`, investigate):

   `evals/run.py --case <case> [--tag extra] --model claude-opus-5-5 --judge-model claude-opus-5-5
   --max-cost-usd <first> --escalate --escalate-max-cost-usd <esc> --explain-budget 0.30
   --explain-max-total 0.60 --plugin <worktree at CAND> --doctor <worktree>/tools/doctor.py`.

   For `next-series`: `--max-cost-usd 1.10 --no-auto-explain`, no `--escalate` (part 3.2).

   **Amended 2026-12-05 (ruled, Q-5):** `next-series` and investigate leave step 6 and run
   after step 9, so the team rows come right after next-plain, the last gated case. In step 6's
   order as written, `next-series` spends its $0.82 first and J6 then stops the team P run
   ($1.00 left, $1.11 expected): part 5's team walk.
7. **The team P run** (part 3.4), J6 before it, after P-8: P-8b's live deny first, then the 8
   Part P rows; then **the repeat-send scenario graded from it** (part 3.5, $0). The fallback run
   only if the P run stopped before P-D2iii, J6 before it.
8. **Part T to N3** (part 3.4), J6 before it, P-8b's live deny first.
9. **Part T after N3** (part 3.4): not run in CP12 (part 7, DO-2), recorded "not run: J6". Then,
   `next-series` and investigate (Q-5, ruled), each with J6 before it.

## 5. Cost estimate and J6 walk

**Basis** (every number labelled: "measured" is a recorded cost, "reported" is copied from a
record, "estimate" is neither):
- **Load L1 to L4:** $2.16 (CP9 plan, reported) to $2.2210 (CP10 attempt 4, measured,
  `evals/CP10.md:27-30`). Worst load: $4.00 (every guard hit, CP9-plan part 5).
- **Quality, first runs:** nine of the eleven were measured in CP10 attempt 4
  (`evals/CP10.md:31-40`): untrusted-gates $0.7928, slice $0.7697, fix $0.5978, redesign $0.8132,
  review $1.0088, approve $0.7453, audit $0.9108, plan $0.8736, next-plain $0.8177. Two are
  estimates: next-hybrid $0.90 (CP9 plan) and slice-monorepo $0.88 (as slice, the 1.7.0 plan part
  9). B's draft used CP8 actuals and design-IMP-04 estimates here ($8.78 in all); the CP10
  measurements replace them.
- **`next-series`:** $0.82 (estimate, as next-plain's CP10 measured run); cap $1.10, one run.
- **investigate:** $0.6913 (measured, CP10), only if J6 lets it start.
- **The probes:** R7-05 spent $0.00857 + $0.02612 = $0.03469 (measured, reported in the 1.7.0 plan
  part 9); R7-24 at most $0.10 (its cap, ruled by the PE on 2026-11-27).
- **Caps:** CP9's table (`evals/CP9-plan.md:324-331`); slice-monorepo as slice (4.30); the IMP-04
  four at design-IMP-04 part 1's sums (approve, review, next-plain 3.45; audit 3.20).
- **The team rows (amended 2026-12-05, part 3.4):** $0.137 a row (measured, teamrun run 1) to
  $0.15 (estimate, with margin); the P run's stand-ins $0.014 to $0.03 (estimate on run 1's
  measured stand-ins). So the P run is **$1.11 to $1.23**, cap 2.00; Part T to N3 **$0.55 to
  $0.60**, cap 1.70; the repeat-send scenario $0.00 (graded from the P run), its fallback $0.31 to
  $0.36, cap 0.42, not in the totals. CP11's measured spend ($0.6112, L1 only, `evals/CP11.md` at
  f239688) is 1.6.0's and does not touch this pot.

The table and the walk right below are the walk **before the team rows** (2026-12-04). The team
rows' table and walk follow them (amended 2026-12-05) and replace their totals.

| Part | Line | Expected ($) | Label |
|---|---|---:|---|
| 3.1 | Load L1 to L4 | 2.16 to 2.22 | reported (CP9 plan) to measured (CP10) |
| 3.2 | The eleven cases, first runs | 9.11 | 9 measured (CP10), 2 estimates |
| 3.2 | `next-series`, one run | 0.82 | estimate (as next-plain, CP10) |
| 4 step 5 | Before-fill: slice-monorepo, next-hybrid (CP11's Q-7) | 1.78 | estimates |
| 4 step 5 | Before-fill: cases CP11 drops | 0.00 | ruled (Q-4): their CP10 final is the before |
| outside | The R7-05 probe | 0.03 | measured (reported) |
| outside | The R7-24 probe | 0.00 to 0.10 | cap |
| | **1.7.0 in all** | **13.90 to 14.06** | |
| | **Remainder of $15** | **1.10 to 0.94** | |
| | investigate, if J6 lets it start | +0.69 | measured (CP10); not in the total |

- **Q-4 ruled (the PE, 2026-12-04):** no before-fill for the cases CP11 drops, so 1.7.0 is
  $13.90 to $14.06. Plan part 8.1 as written would have cost $2.57 to $3.48 more (CP10
  measured), $1.47 to $2.54 over the cap.
- The sum holds no escalation. One escalation (caps $1.55 to $2.30) trips J6 near the end of the
  walk: the PE then asks the owner (plan part 9, "Stop point").

**The J6 walk (expected costs, Q-4 as ruled).** "spent" starts with load $2.16. "left" is
of the pot: $15 less the R7-05 probe ($0.03469) and R7-24's cap held back ($0.10) = **$14.87**.
"needs" is the step's cap sum. The order is part 4's: slice-monorepo moved up to follow slice
(Q-2, ruled):

| Before | spent (exp.) | left | needs | slack |
|---|---:|---:|---:|---:|
| before-fill slice-monorepo | 2.16 | 12.71 | 4.30 | 8.41 |
| before-fill next-hybrid | 3.04 | 11.83 | 3.45 | 8.38 |
| untrusted-gates | 3.94 | 10.93 | 3.10 | 7.83 |
| slice | 4.73 | 10.13 | 4.30 | 5.83 |
| slice-monorepo | 5.50 | 9.36 | 4.30 | 5.06 |
| fix | 6.38 | 8.48 | 3.10 | 5.38 |
| redesign | 6.98 | 7.89 | 3.45 | 4.44 |
| review | 7.79 | 7.07 | 3.45 | 3.62 |
| next-hybrid | 8.80 | 6.06 | 3.45 | 2.61 |
| approve | 9.70 | 5.16 | 3.45 | 1.71 |
| audit | 10.45 | 4.42 | 3.20 | 1.22 |
| plan | 11.36 | 3.51 | 3.20 | 0.31 |
| next-plain | 12.23 | 2.63, **3.63 with the +$1** | 3.45 | −0.82, **0.18 with the +$1** |
| `next-series` | 13.05 | 2.82 | 1.10 | 1.72 |
| investigate | 13.87 | 2.00 | 3.10 | **−1.10: J6 stops** |
| end (no investigate) | **13.87** | | | |

- **At expected costs the eleven and `next-series` fit,** with the +$1 used once, at next-plain,
  where the cap alone stops a case whose expected $0.82 fits. investigate does not start (RECORD
  R-6). 1.7.0 then ends near $13.87 + $0.03 + up to $0.10 = **$13.90 to $14.00 of $15**.
- **In plan part 8.1's order** (slice-monorepo eleventh) the same walk stops before
  slice-monorepo: $2.70 left, $4.30 needed. That is $1.60 short, more than the +$1, so the PE
  would ask the owner. Moving slice-monorepo up is what lets the walk finish. What binds is the
  last gated case's cap less its expected cost: 3.42 for slice-monorepo, against 2.63 for
  next-plain.
- **At worst load ($4.00)** the walk is $1.84 tighter: the +$1 goes at approve, and the walk
  stops at plan ($2.67 left, $3.20 needed). The PE asks the owner.
- Script: `C:/tmp/genprompt-c-bu635/triage/cp12walk.py` (scratch; the arithmetic is the table).
  Every figure is the exact sum rounded once to the cent (C-N2, the Reviewer: the walk had
  rounded step by step, so next-plain read 2.64 here and 2.63 in the team walk; 2.63 is right).
- **`--max-cost-usd` is not a hard cap** (CP11's Reviewer N-2): the eval CLI checks it before
  each run launches, so an invocation can overrun it by at most the runs in flight, one at
  concurrency 1 (CP7: $1.0107 on a $1.00 cap, `evals/CP7.md:351-353`). At expected costs
  $0.94 to $1.10 is left of $15, which covers CP7's $0.0107 overrun. With the +$1 it is $1.94
  to $2.10 of $16, which covers a whole run too (at most $1.0088, measured in CP10).

**The team rows: cost per row (amended 2026-12-05).** The running total is 1.7.0's against $15,
from the walk's end of the gated eleven (next-plain): **$13.08** at the low end (load 2.16,
$0.137 a row, stand-ins $0.014, R7-24 $0.00) and **$13.24** at the high end (load 2.22, $0.15 a
row, stand-ins $0.03, R7-24 $0.10), R7-05's $0.03 in both. "cap" is the run's `--cap`, split by
`session_caps` (part 3.4). A row that does not run adds nothing. Script:
`C:/tmp/genprompt-d-w34/cp12_team_table.py` (scratch; the arithmetic is the table).

| Step | Row | Estimate ($) | Run cap ($) | Running total, low | Running total, high |
|---|---|---:|---:|---:|---:|
| 7 | P-D1a | 0.137 to 0.15 | 2.00 (P run) | 13.22 | 13.39 |
| 7 | P-D1 | 0.137 to 0.15 | (P run) | 13.36 | 13.54 |
| 7 | P-D2i (repeat-send request 1) | 0.137 to 0.15 | (P run) | 13.50 | 13.69 |
| 7 | P-D2iii (repeat-send request 2) | 0.137 to 0.15 | (P run) | 13.63 | 13.84 |
| 7 | P-D4 | 0.137 to 0.15 | (P run) | 13.77 | 13.99 |
| 7 | P-D5 | 0.137 to 0.15 | (P run) | 13.91 | 14.14 |
| 7 | P-D6a | 0.137 to 0.15 | (P run) | 14.04 | 14.29 |
| 7 | P-D6b | 0.137 to 0.15 | (P run) | 14.18 | 14.44 |
| 7 | the P run's stand-ins (D0, S, W0, X) | 0.014 to 0.03 | (P run) | 14.19 | 14.47 |
| 7 | repeat-send, graded (G1, G2, G7; G3 to G6 not run) | 0.00 | none ($0 analyzer) | 14.19 | 14.47 |
| 7 | repeat-send fallback (only if the P run stopped early) | 0.31 to 0.36 | 0.42 | not counted | not counted |
| 8 | H14 | 0.137 | 1.70 (T to N3) | 14.33 | not run: J6 |
| 8 | T-D2 | 0.137 | (T to N3) | 14.47 | not run: J6 |
| 8 | N6 | 0.137 | (T to N3) | 14.61 | not run: J6 |
| 8 | N3 | 0.137 | (T to N3) | 14.74 | not run: J6 |
| 9 | N1, N2, H5, N12, H8, N14, T-D1a, H9, H4, H7, H13, N11, N13 (13 rows) | 1.78 to 1.95 | 5.13 to 9.35 needed (part 3.4) | not run: J6 | not run: J6 |
| after 9 | `next-series` (order ruled, Q-5) | 0.82 | 1.10 | not run: J6 | not run: J6 |
| after 9 | investigate | 0.69 | 3.10 | not run: J6 | not run: J6 |
| | **1.7.0 in all** | | | **14.74** | **14.47** |
| | **Left of $15** | | | **0.26** | **0.53** |

**The J6 walk with the team rows (amended 2026-12-05; part 4's order, Q-5 as ruled).**
The rule is part 5's, as the walk above applies it: a step runs if "left" (of the pot $14.87)
covers its cap sum; if only its cap stops a step whose expected cost fits in "left", the +$1
covers it, and the +$1 is one dollar for the whole release, opened once (at next-plain here).
After that, a step needs its expected cost inside "left" and its cap inside "left" plus $1. The
expected totals never pass $15; the +$1 only lets a cap pass $15, up to $16. Script:
`C:/tmp/genprompt-d-w34/cp12walk_team.py` (scratch).

| Before | spent (exp.) | left | needs | expected fits? | verdict |
|---|---:|---:|---:|---|---|
| next-plain (rows above as in the walk before) | 12.23 | 2.63 | 3.45 | yes (0.82) | runs, the +$1 opened |
| the team P run (step 7) | 13.05 | 1.82 | 2.00 | yes (1.11) | runs (cap inside 1.82 + 1) |
| Part T to N3 (step 8) | 14.16 | 0.71 | 1.70 | yes (0.55) | runs, slack $0.01 (1.71 against 1.70) |
| Part T after N3 (step 9) | 14.71 | 0.16 | 5.13 or more | no | **not run: J6** |
| `next-series` | 14.71 | 0.16 | 1.10 | no (0.82) | **not run: J6** |
| investigate | 14.71 | 0.16 | 3.10 | no (0.69) | **not run: J6** |
| end | **14.71** | | | | 1.7.0 **$14.74 to $14.84 of $15** (R7-24 $0 to $0.10) |

- **At the high end** (load 2.22, $0.15 a row, stand-ins $0.03): the P run runs (spent 13.11,
  left 1.76, $1.23 fits); Part T to N3 does not (left 0.53, expected 0.60), nor do step 9,
  `next-series` and investigate. 1.7.0 ends near **$14.47 of $15** (R7-24 at its cap).
- **In step 6's order as written** (`next-series` before the team rows): `next-series` runs
  (spent 13.05, left 1.82, cap 1.10); then the P run does not (left 1.00, expected 1.11), so the
  repeat-send scenario is not graded either; Part T to N3 runs (left 1.00, expected 0.55, cap
  inside 2.00). So Q-5's move is what lets the P run and the repeat-send scenario run.
- **At worst load ($4.00)** the walk stops at plan (above) and the PE asks the owner; the team
  rows wait for that answer.
- **One escalation in the gated eleven** ($1.55 to $2.30 of cap, expected about one more run)
  takes the team rows' room first: they come after the eleven (part 7, the drop order).
- **teamrun's caps are per session** (`--max-budget-usd`), checked by the CLI: run 1's P1 cost
  $0.59435 on its $0.594 cap (measured, CP11-plan part 3.7), $0.00035 over: a session stops at
  its cap within cents, and the cap, not the row, is what stopped it.

## 6. What the report gives

- **Load:** L1 to L4 tables against part 3.1's lines (CP11's L1 medians, v1.6.0's floors, R5's
  budgets); CP9's card table per run; the counter's rows if Q-1 carries G-pre; the privacy counts by
  step and file kind.
- **Before-fill:** each before-fill run's grader results and G, with its cost.
- **Quality:** per case: votes, gated verdicts, escalation, flips both ways; G(before), its source
  (CP11, before-fill, or a Q-4 before) and G(after), and the no-drop row's verdict; U per run; RL on
  plan; the per-case rubrics named in part 3.2; `stuck-block` per run; R4 against the before;
  `next-series`' grader results, "no baseline, reported not gated"; explain notes and cost.
- **P-8 (amended 2026-12-05):** each of P-8a to P-8e present or missing at the freeze, with the
  commit or line it was read at; each run's first-step deny (P-8b) quoted from its log.
- **Team rows (part 3.4):** each automated row PASS, FAIL or not run, with its reason (P-8, J6, a
  cap or a crash); the human rows listed NOT RUN unless the owner ran them; each run's per-session
  costs against its session caps.
- **Repeat-send (part 3.5):** teamrun's P-D2i and P-D2iii verdicts; G1 and G2 for the two repeat
  requests and G7, from the analyzer over `P1.jsonl`; G3 to G6 from B's repeat-send row if one is
  named at the freeze, else "not run: no repeat-send row"; the privacy grep over `<work>`.
- **Spend:** the running total against the pot after every step, and against 1.7.0's $15.

## 7. Stops

- Any FAIL, INVALID or incomplete step stops CP12 with no remedy inside the step.
- A privacy hit stops before the next spend.
- A J6 shortfall stops before the case, and the PE asks the owner (plan part 9), except where
  the +$1 covers a step that only its cap stops. The plan names no drop order for CP12: every one
  of the eleven is gated, so a dropped case leaves its no-drop row unproven.
- **The drop order for what gates nothing (amended 2026-12-05).** The eleven gated cases and the
  two ruled before-fills keep the rule above: no drop order, the owner is asked. Everything after
  them gates nothing in CP12 and moves out in this order, first to last, each recorded "not run:
  J6", $0. PLAN rules a drop order only for CP11 (CP11's Q-7: the tail first, then audit; a J6
  shortfall at the team rows or the repeat-send scenario moves them to the next release, "not run:
  J6"). For CP12 the order below is **ruled** (Q-5 and Q-6, the PE, 2026-12-05):
  - **DO-1, investigate** (as walked: J6 stops it in every walk of part 5; RECORD R-6), because
    its cap sum (3.10) is more than any walk leaves, and whether it gates is open.
  - **DO-2, Part T after N3** (step 9, 13 rows), ruled, because its whole-flow run needs a cap
    of $5.13 to $9.35 (estimate, part 3.4) for P alone to reach N13, against at most $1.82 left
    before the team rows: it does not fit even with every other non-gated line dropped. It goes to
    the next checkpoint (Q-6).
  - **DO-3, `next-series`**, ruled, because it is report-only in its first checkpoint (part 3.2:
    it gates nothing and builds CP13's baseline), while the team rows are the rows the owner moved
    into CP12 (E.2026-12-04 22:58). Moving it after step 9 (Q-5) is what lets the P run start.
  - **DO-4, Part T to N3** (step 8), ruled, because its rows are unmeasured (Part P's rate is
    borrowed) and they grade no repeat-send line; at the high end J6 already stops it.
  - **DO-5, the team P run and the repeat-send scenario graded from it** (step 7), ruled, last,
    because one run gives both: 8 Part P rows and G1, G2 and G7 at $0.
- **P-8 missing at the freeze** records every team row and the repeat-send scenario "not run:
  P-8x missing", $0, and does not stop CP12. **No live deny in a run's first step**
  (P-8b) stops that run before its first row, recorded "not run: F-7".
- **A FAIL in a team row or the repeat-send scenario** is recorded and becomes a fix prompt; it
  does not stop CP12 (as CP11-plan part 7). A guard breach in a run (teamrun's "STOPPED at once",
  every session killed) counts as a privacy hit and stops before the next spend (ruled, Q-5).
- WARNs (the +5% lines) are reported, don't stop, and go in the verdict.
- After a stop: a fix is a new candidate, and CP12 re-runs from L1 under the same eval freeze,
  rules and walk. The spend carries over.

## 8. Open items for the PE

- **Q-1, G-pre and the Step-0 counter.** Plan part 8.1 says "load L1 to L4 as CP9"; CP11 added G-pre
  (12 of 15) and the counter for 1.6.0's preload (CP11-plan part 3.1). Recommended: carry both, so a
  1.7.0 change that breaks the preload shows; they cost nothing beyond the load steps.
- **Q-2, the order: ruled** (the PE, 2026-12-04): slice-monorepo runs right after slice (part 4,
  part 5).
- **Q-3, RECORD R-2 to R-11** (part 9): each is the PE's to rule; this draft follows neither side
  where they disagree, and marks the place.
- **Q-4, the before for a case CP11 drops: ruled** (the PE, 2026-12-04): its CP10 final (one
  report-only run on the 1.5.0 candidate) is its before, at $0, and 1.7.0 stays inside $15.
  The cost: for such a case the no-drop row compares 1.5.0 with 1.7.0 (RECORD R-3).
- **Q-5, the order and drop order of the non-gated lines: ANSWERED, YES as written** (the PE,
  2026-12-05, on eebf939): the order, DO-1 to DO-5, and a guard breach counted as a privacy hit.
  What was proposed: the team P run (with the repeat-send scenario graded from it) and Part T to N3
  right after next-plain; `next-series` and investigate after them (part 4, steps 7 to 9); the drop
  order DO-1 to DO-5 and a guard breach counted as a privacy hit (part 7). Recommended: as written.
  It is what lets the P run start inside $15 at every cost line but worst load; in step 6's order as
  written the P run does not start (part 5). The cost: `next-series` does not run at any line, so
  its first report-only run moves to CP13.
- **Q-6, where the rows CP12 cannot run go: ANSWERED, YES** (the PE, 2026-12-05, on eebf939): they
  go to CP13, and team mode stays EXPERIMENTAL in 1.7.0; no money over the cap. What was asked: Part
  T after N3 (13 rows) at every line, Part T to N3 at the high end. Recommended: the next checkpoint
  (CP13, 1.8.0), "not run: J6" here, with team mode still EXPERIMENTAL in 1.7.0 and the CHANGELOG
  saying so (Part T has not passed). Note for CP13: the whole flow needs a cap of $5.13 to $9.35
  under today's weights (part 3.4), so it needs room planned in CP13 from the start, or Q-7's
  change, or a money answer from the owner.
- **Q-7, `session_caps` weights P2 as an owner: ANSWERED, YES** (the PE, 2026-12-05, on eebf939):
  Worker B weights P2 by its turns, red first, in B's next batch. What was asked: P2 sends 1 turn in
  Part T (H14's damaged plugin) but takes weight 6, as P does: 0.60 of step 8's 1.70 and 6/22 of a
  whole-flow cap. Weighting P2 by its turns (B's code, red first) would make step 8's cap about 1.20
  (estimate: P 0.60, P2 0.10, five stand-ins 0.0999), widening step 8's low-end slack from $0.01 to
  about $0.51; at the high end step 8 still does not start (its expected $0.60 is more than the
  $0.53 left). Recommended: yes, before the freeze, if B has room; else the plan stands as written.
- **Q-8, F-7's live-deny step (P-8b): ANSWERED, YES** (the PE, 2026-12-05, on eebf939): Worker B
  adds an F-7 first-step deny probe in `cmd_run`, red first, in B's next batch. What was asked: at
  7bd11e0 teamrun records F-7 only in a docstring (`evals/realuse/teamrun.py:1611-1612`): no run
  step shows a guard deny before the rows count. Recommended: B adds it, red first, as the first
  step of `cmd_run` for every `--yes-spend` run (a stand-in asked for one call the guard must deny;
  the deny read from that session's log; no deny, the run stops before its first row), inside each
  run's cap. Any paid check of it outside CP12 is paid from 1.7.0's $15 and re-walks part 5 before
  CP12 starts.

## 9. RECORD: where the sources disagree (both sides named; not picked)

- **R-1, CP11's plan: resolved.** The 1.7.0 plan (`docs/plan-1.7.0-1.8.0.md:732-733`, :155,
  :413) calls CP11's plan missing. `evals/CP11-plan.md` exists, revised on 2026-12-04 with the PE's
  rulings. CP11's results are still missing: CP11 has not run.
- **R-2, 1.7.0's spend so far.** `docs/plan-1.7.0-1.8.0.md:785` ("Spent so far: 1.7.0 $0") against
  :792 and :802 (the R7-05 probe spent, measured $0.00857 + $0.02612). This draft counts the probe
  (one pot per release, CP11's Q-5 ruling).
- **R-3, a one-run before.** Plan part 8.1 defines G on a final that is "majority of 3 after
  escalation" (`docs/plan-1.7.0-1.8.0.md:745-747`) and gates approve, next-plain, review and
  audit on G(before) (:752-757). CP11 gives audit a 3-run majority (its Q-4). But the tail
  cases, if they run, are one run with no escalation (CP11-plan part 3.2), and a Q-4 before
  (CP10) is one run too.
- **R-4, `next-series` escalation.** design-IMP-04 part 6 (`docs/design-IMP-04-eval-cases.md:720`,
  report-only, but "a gated FAIL still escalates (2 more runs, majority)") against CP11's ruled form
  for report-only cases (one run, no escalation, no auto-explain, CP11-plan part 3.2). This draft
  uses CP11's form (cap 1.10); escalating would make the cap 3.45 and the walk would not fit.
- **R-5, `stuck-block`.** CP11-plan part 1 ("its results are recorded per run, so CP12 can gate
  it") against plan part 8.1's table (`docs/plan-1.7.0-1.8.0.md:749-758`), which does not name it.
- **R-6, investigate.** `docs/plan-1.7.0-1.8.0.md:800-802` ("investigate fits", on the expected sum)
  against the J6 rule at :809-810 with investigate's cap sum 3.10 (`evals/CP9-plan.md:331`): at
  expected costs $2.00 is left before it (part 5), so it does not start. And R3 (investigate gated
  absolutely, `evals/CP9-plan.md:241`, CP11-plan part 3) against plan part 8.1's table (:749-758),
  which does not list investigate: if it runs, whether it gates the release is open.
- **R-7, the before-fill: settled in part, open in part.** `docs/plan-1.7.0-1.8.0.md:797` assumes
  one case (next-hybrid). CP11's Q-7 ruling makes it two: slice-monorepo and next-hybrid. The cases
  CP11 drops by J6 take their CP10 final (Q-4, ruled).
- **R-8, when the IMP-04 four start to gate.** design-IMP-04 part 6
  (`docs/design-IMP-04-eval-cases.md:715` report-only "in the 1.5.0 checkpoint", :721 "From the
  following checkpoint: R4-style") against CP11, where approve, review and next-plain stay
  report-only (the tail) and audit is graded but not blocking (CP11's Q-4). Plan part 8.1 gates all
  four in CP12 (`docs/plan-1.7.0-1.8.0.md:752-757`).
- **R-9, CP9 and CP10 actuals: resolved.** B's draft found no CP9 quality actual. CP10 attempt 4
  has since measured nine of the eleven cases (`evals/CP10.md:31-40`), and this draft uses those.
- **R-10, R7-24's timing.** The 5f prompt places the R7-24 probe after CP9;
  `docs/plan-1.7.0-1.8.0.md:497` says "Depends on: none". Either way it is outside CP12 and inside
  1.7.0's $15 (:793).
- **R-11, L1's line.** `docs/plan-1.7.0-1.8.0.md:763` ("L1 to L4 reported against v1.6.0 floors")
  against CP11-plan part 3.1 and `evals/CP9-plan.md:166`, where L1's WARN is set against the
  previous checkpoint's L1 medians and only L2 against `FLOOR_BASE` (which holds card-fresh static
  loads, not card-less ones).

## 10. Build status

Draft, no spend, not frozen. The candidate, CP11's before numbers and L1 medians, the before-fill
list and the v1.6.0 floors are filled in at the freeze. Amended 2026-12-05 with the team rows moved
from CP11 (P-8, parts 3.4 and 3.5, steps 7 to 9, part 5's team table and walk, part 7's drop order,
Q-5 to Q-8, all four answered YES by the PE on 2026-12-05); no spend: every count and cap here was
read offline (`teamrun.py plan`, no `--yes-spend`, on a scratch `git archive` of 7bd11e0). P-8a and
P-8b are missing at 7bd11e0.
