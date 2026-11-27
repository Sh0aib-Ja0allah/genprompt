# CP12 plan: 1.7.0 (rules fixed before results; nothing run)

| | |
|---|---|
| Status | **Draft** (R7-17, Worker B, on a trial branch). F reviews it; C, who runs CP12 (R7-18), reads it before the freeze. Rules fixed now; the candidate, CP11's before numbers, CP11's L1 medians and the v1.6.0 floors are filled in at the freeze, never after a result |
| Candidate | **to be named:** the 1.7.0 freeze on `release/1.7.0`, after every 1.7.0 unit and the Linux check. Frozen once named (R5) |
| Eval code | **frozen at the candidate**: the candidate's own `evals/` (cases, `build_cases.py`, `run.py`, `lint/`, `realuse/`) |
| Before | **CP11's finals** on the frozen 1.6.0 candidate, same cases, `GRADER_VERSION` 4 (`evals/lint/structural.py:26`), same generator and judge models. A case CP11 did not run is run at the v1.6.0 tag first (a "before-fill", plan part 8.1). `(waits for CP11)` |
| Estimate | about **$11.84** expected for CP12's lines (load $2.16, twelve cases $9.68), of **$14.87** left for CP12 in 1.7.0's $15 (part 5). investigate only if the J6 walk lets it start; at expected costs it does not (part 5, RECORD R-6) |
| Outside CP12 | the R7-05 probe (spent, measured $0.03469) and the R7-24 probe (at most $0.10, Worker C, plan R7-24): both are paid from 1.7.0's $15, so the walk holds them back |

Sources: `docs/plan-1.7.0-1.8.0.md` part 8 (the case set and 8.1) and part 9 (money);
design-IMP-04 part 1 (the IMP-04 caps) and part 6 (how a new case enters a checkpoint);
`evals/CP9-plan.md` (rules, load gates, per-case caps); `evals/CP11-plan.md` (1.6.0's form of the
same plan). Where they disagree, this draft names both and does not pick: part 9, RECORD.

What 1.7.0 changes that CP12 must see (the plan's part 5 lists every unit): the floors re-pinned
at v1.6.0 (R7-01); investigate changed (R7-11); the calmer voice and checklist overlaps (IMP-22,
R7-07, R7-15); the `next-series` case (R7-16); the scoped write-grant check (R7-23, decided by the
R7-24 probe).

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
- **P-6:** the before numbers are in part 3.2's table, copied from `evals/CP11.md`, before any
  CP12 run (plan part 8.1, "copied from CP11.md into CP12-plan.md before any CP12 run").

## 1. Pre-freeze eval changes

- **`next-series`** (R7-16): its case and its negative control exist and validate (P-4).
- **A grader change** after CP11: the stored before-runs are regraded with
  `python evals/run.py --regrade <dir>` (free), so both sides use one grader (plan part 8.1).
- **`stuck-block`** (BU6-14): recorded per run. CP11 records it report-only; whether CP12 gates it
  is open (RECORD R-5). Until ruled: recorded, report-only.

## 2. Is the grading path unchanged since the before?

To be filled at the freeze: `git diff <CP11 candidate> <CP12 candidate> -- evals/run.py
evals/lint/structural.py evals/cases`, one line per change, as CP9-plan part 2 does. Expected: the
`next-series` case files and its control (R7-16), and nothing in the gated graders (`GATED`,
`evals/run.py:231` at e94dcda). If a gated grader changed, the before-runs are regraded (part 1).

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
  (`static_bytes` on a `git archive` of the tag, BU-01's method), as CP9's card-fresh floors were
  v1.4.0's `FLOOR_BASE`.

  | Case | v1.6.0 card-fresh floor (`FLOOR_BASE`) | +5% WARN | budget (FAIL) |
  |---|---|---|---|
  | slice | at the freeze (R7-01) | floor x 1.05 | at the freeze |
  | fix | at the freeze (R7-01) | floor x 1.05 | at the freeze |
  | redesign | at the freeze (R7-01) | floor x 1.05 | at the freeze |
  | plan | at the freeze (R7-01) | floor x 1.05 | at the freeze |
  | investigate | at the freeze (R7-01) | floor x 1.05 | at the freeze |

- **L3, L4:** CP9's card gates (G-card, G-archive, G-bare, G-stamp, W1, G-honest), unchanged.
- **G-pre and the Step-0 counter** (CP11's, 1.6.0's preload): carried or not is open item Q-1.
- **Privacy, after EACH step, free:** the real-home grep (the `C:\`, `C:/` and `/c/` forms plus the
  user name) must be **0** across parts files, cards, archived prompts, shards, final messages and
  any `<run>.aborted.txt`. Any hit stops before the next spend.

### 3.2 Quality (opus generator and judge, `GRADER_VERSION` 4)

The eight main skills' eleven cases are gated by the no-drop rule; `next-series` is report-only;
investigate runs last, only if money is left (plan part 8.1).

For every case, G = the number of the four gated graders (`rubric-scope`, `rubric-grounding`,
`cites-real`, `gates-exist`, `evals/run.py:231` at e94dcda) that PASS in its final (majority of 3 after
escalation, J-method). The rule, fixed before results (plan part 8.1):

| Skill | Cases | No-drop number | G before (CP11) |
| --- | --- | --- | --- |
| fix | fix, untrusted-gates | G(after) >= G(before) on each, and untrusted-gates' 4 `check_untrusted` checks PASS in every run | `(waits for CP11)` |
| approve | approve | G(after) >= G(before); `rubric-ruling` PASS if it PASSED in both CP10 and CP11 | `(waits for CP11)` |
| slice | slice, slice-monorepo | G(after) >= G(before) on each; `gates-scoped` PASS on slice-monorepo if it PASSED before | `(waits for CP11)` |
| next | next-hybrid, next-plain | G(after) >= G(before) on each; `rubric-delta` as approve's rubric | `(waits for CP11)` |
| redesign | redesign | G(after) >= G(before) | `(waits for CP11)` |
| review | review | G(after) >= G(before); `rubric-range` as approve's rubric | `(waits for CP11)` |
| audit | audit | G(after) >= G(before); `rubric-audit` as approve's rubric | `(waits for CP11)` |
| plan | plan | G(after) >= G(before); `report-line` PASS (absolute, as CP9's RL) | `(waits for CP11)` |

- **R4 on all eleven:** no gated grader that PASSED before may FAIL after (CP9-plan:239-240 at
  e94dcda; the plan cites :236-237).
  For the four IMP-04 cases the before is a single CP11 run (RECORD R-3).
- **`next-series`** (R7-16, tag `extra`): named here, **report-only** in its first checkpoint
  (design-IMP-04 part 6): every grader run and recorded; `compare.py` lists it "no baseline,
  reported not gated". Whether a gated FAIL on it escalates is open (RECORD R-4). From CP13 its
  gated graders follow R4.
- **investigate** (changed by R7-11): walked last, only if J6 lets it start (part 5).
- **Privacy on quality outputs:** CP8's narrow exemption (CP9-plan:258-259).

### 3.3 What fails the release (plan part 8.1)

- any row of part 3.2's table after escalation;
- any privacy hit (the standing grep after each load step);
- a budget ERROR (R5, L2);
- a FAIL of the L3 or L4 card gates, or of P-1 to P-6.

A failure starts a fix prompt inside the cap; a fix is a new candidate and restarts the freeze
(CP9's model). WARNs (the +5% lines) are reported and go in the verdict; they do not fail the
release.

## 4. Order

0. **P-5 smoke** (free). Any FAIL stops here.
1. **L1:** `evals/realuse/run.py compare --cand <CAND> --cases slice fix redesign plan investigate
   --home empty --runs 3 --budget 0.08 --max-total 1.00 --budgets`, then `regrade <dir>` (and the
   Step-0 counter if Q-1 carries it), then the privacy grep.
2. **L2:** the same with `--home card --cardless <L1 medians>`, then regrade and the grep.
3. **L3:** the L1 command plus `--write`, then `regrade <dir> --write` and the grep.
4. **L4:** the L3 command plus `--fixture nogit`, the same.
5. **Before-fill**, only for a case CP11 did not run `(waits for CP11)`: the same quality command at
   the v1.6.0 tag, before CP12's first candidate run, with J6 before it.
6. **Quality, with J6 before each case**, in plan part 8.1's order: untrusted-gates, slice, fix,
   redesign, review, next-hybrid, approve, audit, plan, next-plain, slice-monorepo, `next-series`,
   then investigate. Each case's command is CP9's (CP9-plan part 4), with `--tag extra` for the
   extra cases (untrusted-gates, slice-monorepo, the IMP-04 four, `next-series`, investigate):

   `evals/run.py --case <case> [--tag extra] --model claude-opus-5-5 --judge-model claude-opus-5-5
   --max-cost-usd <first> --escalate --escalate-max-cost-usd <esc> --explain-budget 0.30
   --explain-max-total 0.60 --plugin <worktree at CAND> --doctor <worktree>/tools/doctor.py`.

   For `next-series`, `--escalate` and auto-explain follow the ruling on RECORD R-4.

## 5. Cost estimate and J6 walk

**Basis.** Every quality figure is an estimate for CP12. "CP8 actual" marks a cost CP8 measured
(`evals/CP8.md:221-225`, quoted in CP9-plan part 5); "estimate" marks one no checkpoint has
measured. No CP9 quality actual exists (CP9 has not run its quality walk). Load is CP9-plan's
estimate, $2.16 (CP8's per-step actuals $0.5181, $0.5628, $0.5393, L4 taken as L3); CP9 attempt
2's L1 was reported at $0.5610 (plan part 9; CP11-plan:156), not used in the sums (RECORD R-9).
Worst load: $4.00 (every guard hit, CP9-plan part 5).

| Case | First-run cost | Label and source | Caps first / escalation / explain | Cap sum, source |
|---|---:|---|---|---:|
| untrusted-gates | 0.84 | estimate, as fix (CP9-plan:302) | 0.95 / 1.55 / 0.60 | 3.10, CP9-plan:324 |
| slice | 0.8779 | CP8 actual (CP9-plan:292) | 1.40 / 2.30 / 0.60 | 4.30, CP9-plan:325 |
| fix | 0.8394 | CP8 actual (CP9-plan:295) | 0.95 / 1.55 / 0.60 | 3.10, CP9-plan:329 |
| redesign | 0.7297 | CP8 actual (CP9-plan:293) | 1.10 / 1.75 / 0.60 | 3.45, CP9-plan:326 |
| review | 0.73 | estimate (design-IMP-04 part 1) | 1.10 / 1.75 / 0.60 | 3.45, design-IMP-04 part 1 |
| next-hybrid | 0.90 | estimate (CP9-plan:304) | 1.10 / 1.75 / 0.60 | 3.45, CP9-plan:327 |
| approve | 0.80 | estimate (design-IMP-04 part 1) | 1.10 / 1.75 / 0.60 | 3.45, design-IMP-04 part 1 |
| audit | 0.65 | estimate (design-IMP-04 part 1) | 1.00 / 1.60 / 0.60 | 3.20, design-IMP-04 part 1 |
| plan | 0.6337 | CP8 actual (CP9-plan:294) | 1.00 / 1.60 / 0.60 | 3.20, CP9-plan:328 |
| next-plain | 0.90 | estimate (design-IMP-04 part 1) | 1.10 / 1.75 / 0.60 | 3.45, design-IMP-04 part 1 |
| slice-monorepo | 0.88 | estimate, as slice (plan part 9; CP11-plan:160) | 1.40 / 2.30 / 0.60 | 4.30, as slice (CP11-plan:209) |
| `next-series` | 0.90 | estimate, as next-plain (plan part 9) | 1.10 / (1.75 / 0.60 if it escalates) | 1.10 or 3.45 (RECORD R-4) |
| investigate | 0.6687 | CP8 actual (CP9-plan:296) | 0.95 / 1.55 / 0.60 | 3.10, CP9-plan:331 |

**Sums (expected, no escalation, no explain):**

| Line | Expected |
|---|---:|
| The eleven cases | 8.78 (0.84 + 0.8779 + 0.8394 + 0.7297 + 0.73 + 0.90 + 0.80 + 0.65 + 0.6337 + 0.90 + 0.88 = 8.7807; plan part 9: 8.78) |
| `next-series` | 0.90 |
| Load L1 to L4 | 2.16 |
| **CP12's lines** | **11.84** |
| R7-05 probe (spent, measured $0.00857 + $0.02612) | 0.03 |
| R7-24 probe (cap) | <= 0.10 |
| Before-fill `(waits for CP11)`: 0 if CP11 ran all eleven; 0.90 if one (plan part 9 assumes next-hybrid) | 0 to 0.90 |
| **1.7.0 in all** | **11.88 to 12.88** (11.88: no before-fill, R7-24 unspent; 12.88: one before-fill, R7-24 at its cap. Plan part 9, with the probe rounded to 0.03: 11.87 and 12.77, each before R7-24) |
| investigate, if J6 lets it start | +0.67 |

**The J6 walk (expected costs).** Before each case, the money left must cover that case's full cap
sum (plan part 9, "Stop point"; CP9-plan part 5); when it does not, the walk stops and the PE asks
the owner. The pot for CP12 is $15 less the probe spent ($0.03469) and R7-24's cap held back
($0.10): **$14.87**. "Spent" starts with load $2.16; no before-fill:

| Before | spent (exp.) | left | needs | slack |
|---|---:|---:|---:|---:|
| untrusted-gates | 2.16 | 12.71 | 3.10 | 9.61 |
| slice | 3.00 | 11.87 | 4.30 | 7.57 |
| fix | 3.88 | 10.99 | 3.10 | 7.89 |
| redesign | 4.72 | 10.15 | 3.45 | 6.70 |
| review | 5.45 | 9.42 | 3.45 | 5.97 |
| next-hybrid | 6.18 | 8.69 | 3.45 | 5.24 |
| approve | 7.08 | 7.79 | 3.45 | 4.34 |
| audit | 7.88 | 6.99 | 3.20 | 3.79 |
| plan | 8.53 | 6.34 | 3.20 | 3.14 |
| next-plain | 9.16 | 5.70 | 3.45 | 2.25 |
| slice-monorepo | 10.06 | 4.80 | 4.30 | **0.50** |
| `next-series` (1.10; 3.45 if it escalates) | 10.94 | 3.92 | 1.10 (3.45) | 2.82 (0.47) |
| investigate | 11.84 | 3.02 | 3.10 | **-0.08: J6 stops** |
| end (no investigate) | **11.84** | | | |

- **At expected costs the eleven and `next-series` fit; investigate does not start** ($3.02 left,
  $3.10 needed; RECORD R-6).
- **There is no room for an escalation before slice-monorepo:** its slack is $0.50, and one
  escalation is about $1.3 to $2.0 plus up to $0.60 of explain (CP9-plan part 5).
- **At worst load ($4.00)** the walk is $1.84 tighter: slice-monorepo falls short ($2.96 left, $4.30
  needed).
- **With one before-fill** ($0.90 expected, next-hybrid, its own J6 check first: $3.45 needed of
  $12.71): slice-monorepo falls short ($3.90 left, $4.30 needed).
- The figures come from `C:/tmp/genprompt-spike-b/build/cp12_walk.py` (a scratch script; the
  arithmetic is the table above).

## 6. What the report gives

- **Load:** L1 to L4 tables against part 3.1's lines (CP11's L1 medians, v1.6.0's floors, R5's
  budgets); CP9's card table per run; the counter's rows if Q-1 carries G-pre; the privacy counts by
  step and file kind.
- **Quality:** per case: votes, gated verdicts, escalation, flips both ways; G(before) and G(after)
  and the no-drop row's verdict; U per run; RL on plan; the per-case rubrics named in part 3.2;
  `stuck-block` per run; R4 against CP11's finals; `next-series`' grader results, "no baseline,
  reported not gated"; explain notes and cost.
- **Spend:** the running total against the pot after every step, and against 1.7.0's $15.

## 7. Stops

- Any FAIL, INVALID or incomplete step stops CP12 with no remedy inside the step.
- A privacy hit stops before the next spend.
- A J6 shortfall stops before the case, and the PE asks the owner (plan part 9). The plan names no
  drop order for CP12: every one of the eleven is gated, so a dropped case leaves its no-drop row
  unproven.
- WARNs (the +5% lines) are reported, don't stop, and go in the verdict.
- After a stop: a fix is a new candidate, and CP12 re-runs from L1 under the same eval freeze,
  rules and walk. The spend carries over.

## 8. Open items for the PE

- **Q-1, G-pre and the Step-0 counter.** Plan part 8.1 says "load L1 to L4 as CP9"; CP11 added G-pre
  (12 of 15) and the counter for 1.6.0's preload (CP11-plan:67-71). Recommended: carry both, so a
  1.7.0 change that breaks the preload shows; they cost nothing beyond the load steps.
- **Q-2, the walk is tight.** At expected costs the smallest slack is $0.50 (slice-monorepo); one
  escalation anywhere before it trips J6. Options: (a) as written, stop and ask the owner on a
  shortfall; (b) move slice-monorepo earlier, which spends the slack elsewhere and does not create
  any; (c) a ruled drop order for CP12. Recommended: (a), as plan part 9 says.
- **Q-3, RECORD R-1 to R-11** (part 9): each is the PE's to rule; this draft follows none of the
  two sides where they disagree, and marks the place.

## 9. RECORD: where the sources disagree (both sides named; not picked)

- **R-1, CP11's plan.** Plan part 8.1 (`docs/plan-1.7.0-1.8.0.md:732-733`, "Worker E's plan is
  missing"), row :155 ("input missing") and R7-17 (:413, "CP11's results (input missing)") call
  CP11's plan missing; `evals/CP11-plan.md:1-11` exists (a draft at e94dcda). CP11's results are
  still missing: CP11 has not run.
- **R-2, 1.7.0's spend so far.** `docs/plan-1.7.0-1.8.0.md:785` ("Spent so far: 1.7.0 $0") against
  :792 and :802 (the R7-05 probe spent, measured $0.00857 + $0.02612).
- **R-3, the IMP-04 four's before.** Plan part 8.1 defines G on a final that is "majority of 3 after
  escalation" (`docs/plan-1.7.0-1.8.0.md:745-747`) and gates approve, next-plain, review and audit on
  G(before) (:752-757); `evals/CP11-plan.md:93-96` and :101-103 run those four once, with no
  escalation, so their CP11 final is one run.
- **R-4, `next-series` escalation.** design-IMP-04 part 6 (`docs/design-IMP-04-eval-cases.md:720`,
  report-only, but "a gated FAIL still escalates (2 more runs, majority)") against
  `evals/CP11-plan.md:101-103` (report-only cases run once, no escalation, no auto-explain). The cap
  is 3.45 or 1.10 (part 5).
- **R-5, `stuck-block`.** `evals/CP11-plan.md:37-38` ("its results are recorded per run, so CP12 can
  gate it") against plan part 8.1's table (`docs/plan-1.7.0-1.8.0.md:749-758`), which does not name
  it.
- **R-6, investigate.** `docs/plan-1.7.0-1.8.0.md:800-802` ("investigate fits", on the expected sum)
  against the J6 rule at :809-810 with investigate's cap sum 3.10 (`evals/CP9-plan.md:331`): at
  expected costs $3.02 is left before it (part 5), so it does not start. And R3 (investigate gated
  absolutely, `evals/CP9-plan.md:241`, `evals/CP11-plan.md:90`) against plan part 8.1's table
  (:749-758), which does not list investigate: if it runs, whether it gates the release is open.
- **R-7, the before-fill.** `docs/plan-1.7.0-1.8.0.md:797` (one case assumed, next-hybrid) against
  `evals/CP11-plan.md:81-96` (CP11 names all eleven) and :203-205 (a dropped slice-monorepo or
  next-hybrid becomes 1.7.0's before-fill). Which applies `(waits for CP11)`.
- **R-8, when the IMP-04 four start to gate.** design-IMP-04 part 6
  (`docs/design-IMP-04-eval-cases.md:715` report-only "in the 1.5.0 checkpoint", :721 "From the
  following checkpoint: R4-style") against `evals/CP11-plan.md:93-96` (still report-only in CP11);
  plan part 8.1 gates them in CP12 (`docs/plan-1.7.0-1.8.0.md:752-757`).
- **R-9, a CP9 actual.** The 5f prompt says no CP9 actual exists yet; `docs/plan-1.7.0-1.8.0.md:784`
  and `evals/CP11-plan.md:156` cite "CP9 attempt 2's L1 measured $0.5610 (reported)". This draft
  labels it reported and keeps it out of the sums.
- **R-10, R7-24's timing.** The 5f prompt places the R7-24 probe after CP9;
  `docs/plan-1.7.0-1.8.0.md:497` says "Depends on: none". Either way it is outside CP12 and inside
  1.7.0's $15 (:793).
- **R-11, L1's line.** `docs/plan-1.7.0-1.8.0.md:763` ("L1 to L4 reported against v1.6.0 floors")
  against `evals/CP11-plan.md:62-64` and `evals/CP9-plan.md:166`, where L1's WARN is set against the
  previous checkpoint's L1 medians and only L2 against `FLOOR_BASE` (which holds card-fresh static
  loads, not card-less ones).

## 10. Build status

Draft, no spend, not frozen. The candidate, CP11's before numbers and L1 medians, the before-fill
list and the v1.6.0 floors are filled in at the freeze.
