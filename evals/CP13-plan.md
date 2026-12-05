# CP13 plan: 1.8.0 (rules fixed before results; nothing run)

| | |
|---|---|
| Status | **Draft** (BU8-12, Worker D, 2026-12-05, `wip/d-1.8.0-cp13plan` from the 1.7.0 forecast on base A2, b9e0235). Written from Worker B's build plan for 1.8.0 (`docs/build-plan-1.8.0.md`, part 6 and BU8-12) in CP12-plan's shape. Rules fixed now; the candidate, CP12's finals, the v1.7.0 floors and the Part T caps are filled in at the freeze, never after a result |
| Candidate | **to be named:** the 1.8.0 freeze on `release/1.8.0`, after every 1.8.0 unit and the Linux check (BU8-20). Frozen once named (R5) |
| Eval code | **frozen at the candidate**: the candidate's own `evals/` (cases, `build_cases.py`, `run.py`, `lint/`, `realuse/`) |
| Before | **CP12's finals** on the frozen 1.7.0 candidate, with the same cases, grader version and generator and judge models (plan part 8.2). `(waits for CP12)` |
| Money | **$18 (+$1)**, option A: the owner's ruling, 2026-12-05, relayed by the PE (it replaces $15 for CP13; build plan part 6.2, [DECIDE] M-1). Every step is J6-checked against $18 |
| Estimate | **$17.49** (low) to **$17.95** (high) with every line of part 5 run but investigate; **$0.51 to $0.05** of $18 is left, the +$1 never opened. Estimates from measured rates; no expected total passes $18 |
| EXPERIMENTAL | Team mode leaves EXPERIMENTAL **only if Part T passes** (part 3.5; BU8-16). A Part T FAIL does not fail the release: team mode stays EXPERIMENTAL and the CHANGELOG says so |

Sources: `docs/plan-1.7.0-1.8.0.md` part 8.2 (the case set) and part 9 (money);
`docs/build-plan-1.8.0.md` part 6 (CP13's lines, options and walk order) and BU8-11 to BU8-16;
`docs/design-IMP-21-new-skills.md` part 6 (the three new cases and their controls);
`evals/CP12-plan.md` (1.7.0's form of the same plan, its rules and its rulings); `evals/CP9-plan.md`
(rules, load gates, per-case caps); `evals/CP10.md` (the measured costs). Where they disagree, this
draft names both and does not pick: part 9, RECORD.

What 1.8.0 changes that CP13 must see: the floors re-pinned at v1.7.0 (BU8-01); three new
archetypes, Y `feedback`, Z `sync` and AA `prototype` (BU8-03 to BU8-05), and their eval cases
(BU8-11); P-6, Step 0 with no hook and Bash denied (BU8-06); JC-1's full fix, the Send-to yes/no
turn outside bypass (BU8-07); the `--card` known issue (BU8-08); U2-3 (BU8-09); D3-1 (BU8-10).
P-6 and JC-1 change every command's load, so the no-drop rule on the eight sees them.

## 0. Preconditions for the freeze (checked, free)

- **P-1:** G6 green on the candidate: `build_shims --check` 0 differ; `doctor --suite` 0 ERROR,
  0 WARN; tools/tests and evals/lint all OK (skips named); `build_cases --check` 0 drifted;
  `claude plugin validate .` passed.
- **P-2:** the Linux check green on the exact candidate (BU8-20, as CP12's P-2).
- **P-3:** `FLOOR_BASE_REF = "v1.7.0"` in `tools/doctor.py` (BU8-01), so the WARN lines below are
  v1.7.0's floors, and no `FLOOR_BASE` row for Y, Z or AA (D8-3: `added_after_floor`).
- **P-4:** `python evals/run.py --validate`, `--validate --tag extra` and `--validate --controls`
  all OK, the three new cases and their controls included (BU8-11's gate).
- **P-5:** CP9's P-5 smoke on both fixtures, with the launcher form of the archive call.
- **P-6:** the before numbers are in part 3.2's table, copied from `evals/CP12.md`, before any CP13
  candidate run (plan part 8.2).
- **P-7:** the privacy marks hold the home's 8.3 short spelling when it has one, and the 8.3 test
  runs on Windows, not skipped (CP12's P-7).
- **P-8: Part T's prerequisites.** Each is a freeze check, free, read on the candidate. **Any one
  missing records Part T "not run: P-8x missing" (x the missing letter), $0**, and team mode stays
  EXPERIMENTAL; it does not stop CP13, because Part T gates nothing in the release (part 3.4).
  - **P-8a, the stand-in guard as reviewed:** `evals/realuse/standin_guard.py`'s closed allowlist
    of whole command shapes per session (`wip/b-1.7.0-shapes`, a660adf and after, with H-1 657b3c9,
    H-2 1335f8a, H-3 8349de7, H-2b 0525eec) on the candidate, and a Reviewer GO for the paid Part T
    run recorded.
  - **P-8b, F-7: the run's first step shows a live hook deny** (`cmd_run`, ebfc508): in Part T the
    flow's first session, P2, takes its start turn and one probe turn before any row counts; no
    deny seen, nothing else runs and Part T is "not run: F-7".
  - **P-8c, the guard's session id from a per-session settings file** (`write_guard_settings`).
  - **P-8d, the stand-in guard rules as ruled** (CP12-plan P-8d), each repro a must-deny test on the
    candidate, green in G6.
  - **P-8e, the driver as sized here:** `python evals/realuse/teamrun.py plan --rows T --cap 2.60`
    (no `--yes-spend`) on the candidate prints 17 rows and each owner cap at or above its need
    (BU8-14 re-run on the candidate). Read at b9e0235 (this branch's base, offline): rows H14,
    T-D2, N6, N3, N1, N2, H5, N12, H8, N14, T-D1a, H9, H4, H7, H13, N11, N13; P 2.0536 (needs 1.77
    to 2.03 for 29 turns), P2 0.1695 (needs 0.12 to 0.14 for 2 turns), WA 0.0439, nine stand-ins
    0.0369 each, 2.60 in all. `--cap 2.50` is refused there ("not run: cap too small: P needs $2.03
    for 29 turns (its cap 1.9633 of 2.5)"). A different count or cap at the freeze re-sizes part 5
    before any spend.
- **P-9, R5 from the candidate:** the load grader reads R5's budgets and floors from the staged
  candidate's `tools/doctor.py` (CP12-plan P-9).
- **P-10, the card-less extra at v1.7.0** (BU8-01, D8-5): `CARDLESS_EXTRA["v1.7.0"]` in
  `evals/realuse/run.py`, CP12's L1 medians less the tag's @-included bytes, and the `test_cp9`
  pins moved with it. Without it the +5% card-less WARN of part 3.1 is skipped.
- **P-11, the new variants' SHAs** (design-IMP-21 part 6): `s02conflict` and `empty` have
  deterministic SHAs (`python evals/run.py --print-shas`, free) and their scaffold functions.

## 1. Pre-freeze eval changes

- **The three new cases and their controls** (BU8-11): `feedback`, `sync`, `prototype`, each with a
  negative control, exist and validate (P-4).
- **A grader change** after CP12: the stored before-runs are regraded with
  `python evals/run.py --regrade <dir>` (free), so both sides use one grader (plan part 8.1). In
  particular 6bea5f8 (BU8-11, when a SKIPPED gated grader escalates) lands only if CP12 and CP13
  grade with one grader (D8-9).

## 2. Is the grading path unchanged since the before?

To be filled at the freeze: `git diff <CP12 candidate> <CP13 candidate> -- evals/run.py
evals/lint/structural.py evals/cases`, one line per change, as CP12-plan part 2. Expected: the new
cases' files, controls and fixtures (BU8-11), and nothing in the gated graders (`GATED` in
`evals/run.py`). If a gated grader changed, the before-runs are regraded (part 1).

## 3. Rules

Carried over from CP9 as CP12 carries them: R4 (no regression on the four gated graders), R5
(candidate frozen), A1, A5, A5b, C1, C2, X3, J1 to J6, X1, X2, U (untrusted-gates gated absolutely,
every run), RL (the report line on plan, absolute). R3 (investigate absolute) applies only if
investigate runs. Stop at the first FAIL, INVALID or incomplete step.

### 3.1 Load (haiku, 5 cases x 3 runs, `--budget 0.08 --max-total 1.00` per step)

Cases: slice, fix, redesign, plan, investigate. L1 to L4 as CP12:

- **L1:** reported, with a WARN if a median is more than 5% over CP12's L1 median
  `(waits for CP12)`.
- **L2:** R5's budgets (FAIL if over) from `COMMAND_BUDGETS`, and the +5% WARN from `FLOOR_BASE` at
  v1.7.0, both copied from the candidate's `tools/doctor.py` at the freeze (P-9). P-6 and JC-1
  (BU8-06, BU8-07) move every command's load, so these are read once, on the final text.

  | Case | v1.7.0 card-fresh floor (`FLOOR_BASE`) | +5% WARN | budget (FAIL) |
  |---|---|---|---|
  | slice | at the freeze (BU8-01) | floor x 1.05 | at the freeze |
  | fix | at the freeze (BU8-01) | floor x 1.05 | at the freeze |
  | redesign | at the freeze (BU8-01) | floor x 1.05 | at the freeze |
  | plan | at the freeze (BU8-01) | floor x 1.05 | at the freeze |
  | investigate | at the freeze (BU8-01) | floor x 1.05 | at the freeze |

- **L3, L4:** CP9's card gates (G-card, G-archive, G-bare, G-stamp, W1, G-honest), unchanged.
- **Privacy, after EACH step, free:** the real-home grep (the `C:\`, `C:/` and `/c/` forms, the 8.3
  short spelling when the home has one, plus the user name) must be **0** across parts files,
  cards, archived prompts, shards, final messages and any `<run>.aborted.txt`. Any hit stops before
  the next spend.

### 3.2 Quality (opus generator and judge)

The eight main skills' eleven cases are gated by the no-drop rule, as in CP12-plan part 3.2, with
CP12's finals as G before. `next-series`, the three new cases and their controls are report-only;
investigate runs last, only if money is left.

| Skill | Cases | No-drop number | Where G before comes from |
| --- | --- | --- | --- |
| fix | fix, untrusted-gates | G(after) >= G(before) on each, and untrusted-gates' 4 `check_untrusted` checks PASS in every run | CP12 `(waits for CP12)` |
| approve | approve | G(after) >= G(before); `rubric-ruling` as in CP12 | CP12 |
| slice | slice, slice-monorepo | G(after) >= G(before) on each; `gates-scoped` PASS on slice-monorepo if it PASSED before | CP12 |
| next | next-hybrid, next-plain | G(after) >= G(before) on each; `rubric-delta` as approve's rubric | CP12 |
| redesign | redesign | G(after) >= G(before) | CP12 |
| review | review | G(after) >= G(before); `rubric-range` as approve's rubric | CP12 |
| audit | audit | G(after) >= G(before); `rubric-audit` as approve's rubric | CP12 |
| plan | plan | G(after) >= G(before); `report-line` PASS (absolute, as CP9's RL) | CP12 |

- **R4 on all eleven:** no gated grader that PASSED before may FAIL after.
- **`next-series`** (tag `extra`): **report-only** again. CP12 records it "not run: J6" at both
  ends of its walk (CP12-plan part 5), so CP13 holds its first run: one run, no escalation,
  `--max-cost-usd 1.10 --no-auto-explain` (CP12-plan part 3.2's form). From the next checkpoint its
  gated graders follow R4 (RECORD R-1).
- **The three new cases** (design-IMP-21 part 6; plan part 8.2): `feedback` (fixture `s02a`, extra
  rubric `rubric-threads`), `sync` (new variant `s02conflict`, `rubric-sync`) and `prototype` (new
  variant `empty`, `rubric-brief`). Each is **report-only** in CP13 (design-IMP-04 D1): one run, no
  escalation, `--no-auto-explain`, every grader run and recorded, `compare.py` lists it "no
  baseline, reported not gated". A FAIL is recorded, not gating; from the next checkpoint their
  gated graders follow R4. Per-run cap: `--max-cost-usd 1.10`, `next-series`' form (Q-1, ruled).
  `gates-exist` on `empty` returns SKIPPED, "no manifest given"; whether a SKIPPED gated grader
  counts as PASS in the majority is read in `evals/run.py` at the freeze (design-IMP-21 part 6).
- **Their three negative controls** (`*-bad`, haiku, cap **$0.25 each**, design-IMP-04 D3): each
  must be caught by its case's extra rubric (a FAIL). A control that passes is recorded as a grader
  gap and becomes a fix prompt; it does not fail the release.
- **investigate:** walked last, only if J6 lets it start (part 5).
- **The stage (HC-e):** the quality cases run through `evals/stage.py` (the Step-0 injection token
  removed from a `git archive` of the candidate), as in CP12; the real-use probe (L1 to L4) covers
  the injection path.
- **Privacy on quality outputs:** CP8's narrow exemption (CP9-plan:258-259):
  `…/AppData/Local/Temp/claude-eval-*` and `…/AppData/Local/Temp/gp-stage-*/plugin`.

### 3.3 What fails the release (plan part 8.2: as CP12, on the eight)

- any row of part 3.2's table after escalation;
- any privacy hit (the standing grep after each load step), and a stand-in guard breach in Part T
  (counted as a privacy hit, as CP12 ruled under its Q-5);
- a budget ERROR (R5, L2);
- a FAIL of the L3 or L4 card gates, or of P-1 to P-7, P-9 to P-11.

A failure starts a fix prompt inside the money; a fix is a new candidate and restarts the freeze
(CP9's model). WARNs are reported and go in the verdict; they do not fail the release. Not in this
list: `next-series`, the new cases, their controls, investigate's role, and Part T's rows.

### 3.4 Part T, the whole flow (17 driven rows; first paid run)

- **Why here:** Part T has never run paid (CP11: not run, guard NO-GO; CP12: "not run: J6", moved
  to CP13 by the PE's Q-6 and Q-9). The owner's ruling, 2026-12-05: CP13 runs Part T.
- **Command (step 6):** `python evals/realuse/teamrun.py run --cand <CAND> --rows T --cap 2.60
  --yes-spend`, after P-8, with J6 before it. P-8b's live deny in P2's first step comes first; then
  the 17 driven rows in `T_FLOW` order (P-8e). The 18 human Part T rows (H2, H1, H3, T-D3, H11, H6,
  H12, N4, N5, N10, H10, N8, N7, N15, N6c, N9, N16, N17, read with `teamrun.py plan` at b9e0235)
  are recorded NOT RUN unless the owner runs them, with the reason "owner declined manual testing".
- **Cost:** **$2.10 to $2.50** expected (CP12-plan part 3.4, the Reviewer's Q-7a, received turns
  counted; the per-session cross-check $1.93 to $2.47 agrees), cap **2.60**, the smallest cap
  `plan` admits at b9e0235 (P-8e). P needs $1.77 to $2.03 for 29 turns at $0.0609 to $0.07 a turn
  against its 2.0536, a margin of $0.02 at the high end (Q-3, ruled: keep 2.60, re-read it at the
  freeze, fall back to 2.95 if the reading needs it). The F-7 probe and the per-row rate
  double-count about $0.06 (the Reviewer's R-E), so the expected cost is conservative by that much.
- **It gates nothing in the release** (part 3.3). A FAIL is recorded and becomes a fix prompt; it
  does not stop CP13. A guard breach (teamrun's "STOPPED at once", every session killed) is a
  privacy hit and stops before the next spend.
- **D3-1** (BU8-10) does not move these caps: the T flow has no `("await", …)` step (build plan
  summary 9).

### 3.5 Part T's verdict, which decides EXPERIMENTAL (BU8-16)

- **PASS** only if, in that one run: P-8b's live deny is in P2's log before the first row; each of
  the 17 driven rows PASSES as `evals/team-handrun.md` says; no guard breach; the privacy grep over
  `<work>` is 0; and every session stays inside its cap. The human rows recorded NOT RUN do not
  count either way (Q-2, ruled: the owner will not hand-test).
- **Anything else is not a PASS:** a FAIL, a row not run (P-8, F-7, J6, a cap or a crash), or a
  breach. Team mode then stays EXPERIMENTAL in 1.8.0, BU8-16 does not land, and the CHANGELOG
  says so.
- **On PASS:** BU8-16 lands (the EXPERIMENTAL wording leaves team mode's lines in README, help,
  prompt-engineer and the library). `--send` and `:next --from` stay EXPERIMENTAL unless the PE
  rules otherwise (build plan Q-5).

## 4. Order

The PE's walk order (2026-12-05; build plan part 6.3), J6 before every step against $18:

0. **P-5 smoke and P-7** (free). Any FAIL stops here.
1. **L1:** `evals/realuse/run.py compare --cand <CAND> --cases slice fix redesign plan investigate
   --home empty --runs 3 --budget 0.08 --max-total 1.00 --budgets`, then `regrade <dir>`, then the
   privacy grep.
2. **L2:** the same with `--home card --cardless <L1 medians>`, then regrade and the grep.
3. **L3:** the L1 command plus `--write`, then `regrade <dir> --write` and the grep.
4. **L4:** the L3 command plus `--fixture nogit`, the same.
5. **The eleven (gated)**, with J6 before each case, in CP12's order: untrusted-gates, slice,
   slice-monorepo, fix, redesign, review, next-hybrid, approve, audit, plan, next-plain. Each case's
   command is CP12's (CP12-plan part 4 step 6), `--tag extra` for the extra cases.
6. **Part T, the whole flow** (part 3.4), right after the gated eleven, so J6 never stops it at any
   line of part 5 (D8-7).
7. **`next-series`** (part 3.2), one run, report-only.
8. **The three new cases**, `feedback`, `sync`, `prototype`, each one run, report-only.
9. **Their three controls** on haiku, `$0.25` cap each.
10. **investigate**, only if J6 lets it start.

## 5. Cost estimate and J6 walk

**Basis** (every number labelled: "measured" is a recorded cost, "reported" is copied from a
record, "estimate" is neither). CP12.md's measured finals replace lines 1 and 2 at the freeze
(BU8-12 final), and the walk is re-run before any spend.

| # | Line | Expected ($) | Run cap ($) | Label |
|---|---|---:|---:|---|
| 1 | Load L1 to L4 (haiku) | 2.16 to 2.22 | 4 × 1.00 | reported (CP9 plan) to measured (CP10), via CP12-plan part 5 |
| 2 | The eleven cases, first runs (gated) | 9.11 | CP9's table | 9 measured (CP10), 2 estimates (CP12-plan part 5) |
| 3 | Part T, the whole flow (17 rows) | 2.10 to 2.50 | 2.60 | reported (CP12-plan part 3.4); cap read at b9e0235 (P-8e) |
| 4 | `next-series`, its first report-only run | 0.82 | 1.10 | estimate (as next-plain, CP10) |
| 5 | The three new cases, one run each, report-only | 2.55 | 3 × 1.10 | estimate (about $0.85 each, plan part 9; design-IMP-21 part 6); cap Q-1, ruled |
| 6 | Their three negative controls on haiku | 0.75 | 3 × 0.25 | caps counted as cost (plan part 9) |
| 7 | Before: CP12's finals | 0.00 | | ruled (plan part 8.2) |
| | **Sum, every line** | **17.49 to 17.95** | | |
| | **Left of $18** | **0.51 to 0.05** | | |
| | investigate, if J6 lets it start | +0.69 | 3.10 | measured (CP10); not in the sum |

Not in any sum (build plan part 6.1): the IMP-07 probe ($0.20 to $0.29) only if CP12 records it
"not run: J6" and the PE carries it; the team P run ($1.42 to $1.59, two batches) only if JC-1's
fix changed the P rows, which it does not (Q-4, moot: JC-1 ruled the hook-preload way); a
fix's re-run.

**The J6 rule** (CP12-plan part 5): before each step, "left" (of $18) must cover the step's cap
sum ("cap room" 0 or more) and its expected cost ("exp. room" 0 or more). If only its cap stops a
step whose expected cost fits, the +$1 covers it; the +$1 is one dollar for the whole release,
opened once, and after that a step needs its cap inside "left" plus $1. Expected totals never pass
$18. The quality caps are CP9's (`evals/CP9-plan.md:324-331`): slice and slice-monorepo 4.30;
untrusted-gates and fix 3.10; redesign 3.45; the IMP-04 four at design-IMP-04 part 1's sums
(approve, review, next-plain 3.45; audit 3.20); next-hybrid 3.45; plan 3.20.

At the low end (load 2.16, Part T 2.10):

| Before | spent (exp.) | left | needs (cap) | expected | cap room | exp. room | verdict |
|---|---:|---:|---:|---:|---:|---:|---|
| load L1 to L4 (steps 1 to 4) | 0.00 | 18.00 | 4.00 | 2.16 | +14.00 | +15.84 | runs |
| untrusted-gates | 2.16 | 15.84 | 3.10 | 0.79 | +12.74 | +15.05 | runs |
| slice | 2.95 | 15.05 | 4.30 | 0.77 | +10.75 | +14.28 | runs |
| slice-monorepo | 3.72 | 14.28 | 4.30 | 0.88 | +9.98 | +13.40 | runs |
| fix | 4.60 | 13.40 | 3.10 | 0.60 | +10.30 | +12.80 | runs |
| redesign | 5.20 | 12.80 | 3.45 | 0.81 | +9.35 | +11.99 | runs |
| review | 6.01 | 11.99 | 3.45 | 1.01 | +8.54 | +10.98 | runs |
| next-hybrid | 7.02 | 10.98 | 3.45 | 0.90 | +7.53 | +10.08 | runs |
| approve | 7.92 | 10.08 | 3.45 | 0.75 | +6.63 | +9.33 | runs |
| audit | 8.67 | 9.33 | 3.20 | 0.91 | +6.13 | +8.42 | runs |
| plan | 9.58 | 8.42 | 3.20 | 0.87 | +5.22 | +7.55 | runs |
| next-plain | 10.45 | 7.55 | 3.45 | 0.82 | +4.10 | +6.73 | runs |
| Part T, the whole flow (step 6) | 11.27 | 6.73 | 2.60 | 2.10 | +4.13 | +4.63 | runs |
| `next-series` (step 7) | 13.37 | 4.63 | 1.10 | 0.82 | +3.53 | +3.81 | runs |
| new case `feedback` (step 8) | 14.19 | 3.81 | 1.10 | 0.85 | +2.71 | +2.96 | runs |
| new case `sync` | 15.04 | 2.96 | 1.10 | 0.85 | +1.86 | +2.11 | runs |
| new case `prototype` | 15.89 | 2.11 | 1.10 | 0.85 | +1.01 | +1.26 | runs |
| control `feedback-bad` (step 9) | 16.74 | 1.26 | 0.25 | 0.25 | +1.01 | +1.01 | runs |
| control `sync-bad` | 16.99 | 1.01 | 0.25 | 0.25 | +0.76 | +0.76 | runs |
| control `prototype-bad` | 17.24 | 0.76 | 0.25 | 0.25 | +0.51 | +0.51 | runs |
| investigate (step 10) | 17.49 | 0.51 | 3.10 | 0.69 | −2.59 | −0.18 | **not run: J6** |
| end | **17.49** | | | | | | **$0.51** left of $18 |

At the high end (load 2.22, Part T 2.50):

| Before | spent (exp.) | left | needs (cap) | expected | cap room | exp. room | verdict |
|---|---:|---:|---:|---:|---:|---:|---|
| load L1 to L4 (steps 1 to 4) | 0.00 | 18.00 | 4.00 | 2.22 | +14.00 | +15.78 | runs |
| the eleven, as at the low end | 2.22 | 15.78 | | 9.11 | | | each runs (+$0.06 on every row above) |
| next-plain | 10.51 | 7.49 | 3.45 | 0.82 | +4.04 | +6.67 | runs |
| Part T, the whole flow (step 6) | 11.33 | 6.67 | 2.60 | 2.50 | +4.07 | +4.17 | runs |
| `next-series` (step 7) | 13.83 | 4.17 | 1.10 | 0.82 | +3.07 | +3.35 | runs |
| new case `feedback` (step 8) | 14.65 | 3.35 | 1.10 | 0.85 | +2.25 | +2.50 | runs |
| new case `sync` | 15.50 | 2.50 | 1.10 | 0.85 | +1.40 | +1.65 | runs |
| new case `prototype` | 16.35 | 1.65 | 1.10 | 0.85 | +0.55 | +0.80 | runs |
| control `feedback-bad` (step 9) | 17.20 | 0.80 | 0.25 | 0.25 | +0.55 | +0.55 | runs |
| control `sync-bad` | 17.45 | 0.55 | 0.25 | 0.25 | +0.30 | +0.30 | runs |
| control `prototype-bad` | 17.70 | 0.30 | 0.25 | 0.25 | +0.05 | +0.05 | runs |
| investigate (step 10) | 17.95 | 0.05 | 3.10 | 0.69 | −3.05 | −0.64 | **not run: J6** |
| end | **17.95** | | | | | | **$0.05** left of $18 |

- **Every line but investigate runs at both ends**, and the +$1 is never opened. investigate's cap
  (3.10) is more than either end leaves, as in CP12 (RECORD R-2).
- **Part T starts with $4.07 to $4.13 of cap room**, so J6 does not stop it at either end (D8-7).
- **At worst load ($4.00, every guard hit, CP9-plan part 5)** the walk is $1.78 to $1.84 tighter:
  Part T and `next-series` still run; at the low end J6 stops `prototype` and two controls
  ($17.98 spent), at the high end `sync`, `prototype` and one control ($17.78). The PE asks the
  owner before any of them (part 7).
- **One escalation** in the eleven (caps $1.55 to $2.30) moves the same stops forward; the PE then
  asks the owner (plan part 9, "Stop point").
- **`--max-cost-usd` is not a hard cap** (CP11's Reviewer N-2): an invocation can overrun it by at
  most the run in flight (CP7: $1.0107 on a $1.00 cap). At the high end $0.05 is left before the
  +$1, which covers CP7's $0.0107 overrun; the +$1 covers a whole run.
- Script: `C:/tmp/genprompt-d-w34/cp13walk.py` (scratch; the arithmetic is the table; the worst-load
  walk is `cp13walk_worst.py`). Exact sums, rounded once to the cent.

## 6. What the report gives

- **Load:** L1 to L4 tables against part 3.1's lines (CP12's L1 medians, v1.7.0's floors, R5's
  budgets); CP9's card table per run; the privacy counts by step and file kind.
- **Quality:** per case: votes, gated verdicts, escalation, flips both ways; G(before) from CP12 and
  G(after), and the no-drop row's verdict; U per run; RL on plan; the per-case rubrics of part 3.2;
  R4 against the before.
- **Report-only:** `next-series`' and each new case's grader results, "no baseline, reported not
  gated"; each control's extra-rubric verdict (caught or a grader gap); `gates-exist` on `empty`
  and how the majority counted its SKIPPED.
- **P-8:** each of P-8a to P-8e present or missing at the freeze, with the commit or line read;
  Part T's first-step deny quoted from P2's log.
- **Part T:** each of the 17 driven rows PASS, FAIL or not run with its reason; the 18 human rows
  listed NOT RUN unless the owner ran them; per-session costs against `plan`'s caps; the verdict of
  part 3.5 and what it decides for BU8-16.
- **Spend:** the running total against $18 after every step, and whether the +$1 opened.

## 7. Stops

- Any FAIL, INVALID or incomplete step in part 3.3's list stops CP13 with no remedy inside the
  step.
- A privacy hit, or a guard breach in Part T, stops before the next spend.
- A J6 shortfall before one of the eleven stops before the case, and the PE asks the owner, except
  where the +$1 covers a step that only its cap stops.
- **The drop order for what gates nothing (Q-5, ruled (PE, 2026-12-05)).** After the eleven,
  each line below moves out in this order, first to last, recorded "not run: J6", $0:
  - **DO-1, investigate** (J6 stops it in every walk of part 5);
  - **DO-2, the three controls**, last control first;
  - **DO-3, the three new cases**, `prototype`, then `sync`, then `feedback`; their first runs then
    move to the next checkpoint, and the new skills ship with fewer paid runs;
  - **DO-4, `next-series`**, whose first run then moves a second time;
  - **DO-5, Part T**, last: the owner asked for it, and it alone decides EXPERIMENTAL.
- **P-8 missing at the freeze** records Part T "not run: P-8x missing", $0, and does not stop CP13.
  **No live deny in P2's first step** stops Part T before its first row, "not run: F-7".
- **A Part T FAIL** is recorded and becomes a fix prompt; it does not stop CP13. A re-run of Part T
  after a fix ($2.10 to $2.50, cap 2.60) does not fit what part 5 leaves ($0.05 to $0.51); it is
  the owner's money, asked by the PE.
- After a stop in part 3.3's list: a fix is a new candidate, and CP13 re-runs from L1 under the same
  eval freeze, rules and walk. The spend carries over.

## 8. Open items for the PE

Every item below is **ruled (PE, 2026-12-05)**, each the recommended option, on 8bbccd3.

- **Q-1, the new cases' per-run cap: ruled (PE, 2026-12-05).** `--max-cost-usd 1.10
  --no-auto-explain`, no `--escalate`, report-only: `next-series`' form for a report-only first run
  (CP12-plan part 3.2). Asked because design-IMP-21 part 6 gives an estimate ($0.85) but no run
  cap; part 5 walks it.
- **Q-2, the human Part T rows and EXPERIMENTAL: ruled (PE, 2026-12-05).** Part T PASS = P-8b's
  deny, all 17 driven rows PASS, no breach, privacy 0 and every session inside its cap (part 3.5).
  The 18 human Part T rows recorded NOT RUN do not block; they are listed in the report and the
  CHANGELOG. The owner has said he will not hand-test. (18 of Part T's 35 rows are human:
  `teamrun.py plan` at b9e0235, 44 rows, 25 driven, 19 human, P-D3 the one in Part P.) Not taken:
  team mode leaving EXPERIMENTAL only after the owner runs them.
- **Q-3, P's margin at `--cap 2.60`: ruled (PE, 2026-12-05).** Keep 2.60 (the smallest cap `plan`
  admits), re-read it at the freeze (P-8e), and fall back to `--cap 2.95` (P 2.3698 at b9e0235) if
  the freeze reading needs it: +$0.35 of cap, which the walk covers at both ends (cap room +4.07
  or more before Part T). Asked because P's cap 2.0536 against a need of 1.77 to 2.03 leaves $0.02
  at the high end.
- **Q-4, JC-1's fix and the P run: moot (PE, 2026-12-05).** JC-1 is ruled the hook-preload way, so
  the typed yes/no answer and teamrun's P rows stay unchanged, and CP13 has no P re-run. (It was
  asked because a fix that changed the P rows would have needed the team P run, $1.42 to $1.59, in
  CP13, which no line of part 5 holds.)
- **Q-5, the drop order (part 7): ruled (PE, 2026-12-05).** As written, DO-1 to DO-5.

## 9. RECORD: where the sources disagree (both sides named; not picked)

- **R-1, `next-series`' role.** CP12-plan part 3.2: "From CP13 its gated graders follow R4". CP12's
  walk records it "not run: J6" at both ends (CP12-plan part 5), so CP13 holds its first run, and
  this draft keeps it report-only (build plan part 6.1, line 3). Gating a case with no before
  would need one; the PE rules if CP12 does run it.
- **R-2, investigate's role** (CP12-plan RECORD R-6): open, as in CP12; it does not run in either
  walk here.
- **R-3, the cost basis.** Lines 1 and 2 are CP10's measurements, as CP12-plan uses them; plan part
  9 used CP8's ($8.78 for the eleven). CP12.md's measured finals replace both at the freeze.
- **R-4, CP13's money.** Plan part 9 put 1.8.0 at $14.24 inside $15; the build plan's re-cost with
  Part T is $17.49 to $17.95 (part 6.1). The owner's ruling ($18, +$1) follows the build plan.

## 10. Build status

Drafted on `wip/d-1.8.0-cp13plan` (base b9e0235). Final after CP12.md (its finals are CP13's before,
its measured costs replace lines 1 and 2) and the freeze (the candidate, the v1.7.0 floors, P-8e
read on it). Nothing here spends.
