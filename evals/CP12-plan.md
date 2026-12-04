# CP12 plan: 1.7.0 (rules fixed before results; nothing run)

| | |
|---|---|
| Status | **Draft.** Worker B wrote it on a trial branch (R7-17: `trial/b-1.7.0-cp12-plan` 6cec7e9, on Worker E's trial e94dcda). Worker C refreshed it on `wip/c-1.6.0` on 2026-12-04, re-based onto 1.6.0 as it now stands: CP11's plan and rulings, measured CP10 costs, and the $15 cap. Rules fixed now; the candidate, CP11's before numbers, CP11's L1 medians and the v1.6.0 floors are filled in at the freeze, never after a result |
| Candidate | **to be named:** the 1.7.0 freeze on `release/1.7.0`, after every 1.7.0 unit and the Linux check. Frozen once named (R5) |
| Eval code | **frozen at the candidate**: the candidate's own `evals/` (cases, `build_cases.py`, `run.py`, `lint/`, `realuse/`) |
| Before | **CP11's finals** on the frozen 1.6.0 candidate, with the same cases, `GRADER_VERSION` 4 (`evals/lint/structural.py:26`) and the same generator and judge models. A case CP11 did not run is run at the v1.6.0 tag first (a "before-fill", plan part 8.1). slice-monorepo and next-hybrid are before-fills by ruling (CP11's Q-7). The CP11 tail (approve, review, next-plain) drops at expected costs (CP11 plan part 5), so Q-4 below asks how those befores are paid. `(waits for CP11)` |
| Estimate | about **$13.90 to $14.06** for 1.7.0 if Q-4's recommendation is ruled (the CP12 lines, the two ruled before-fills and the two probes). That leaves **$1.10 to $0.94** of $15. As plan part 8.1 is written (before-fill every case CP11 did not run), it is **$16.47 to $17.54**, over the cap (part 5) |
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
which CP11's tail would have shown, are first seen in CP12 if the tail drops.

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
| approve | approve | G(after) >= G(before); `rubric-ruling` PASS if it PASSED in both CP10 and CP11 | CP11's tail if it ran; else Q-4 |
| slice | slice, slice-monorepo | G(after) >= G(before) on each; `gates-scoped` PASS on slice-monorepo if it PASSED before | slice: CP11; slice-monorepo: before-fill (Q-7) |
| next | next-hybrid, next-plain | G(after) >= G(before) on each; `rubric-delta` as approve's rubric | next-hybrid: before-fill (Q-7); next-plain: CP11's tail if it ran; else Q-4 |
| redesign | redesign | G(after) >= G(before) | CP11 |
| review | review | G(after) >= G(before); `rubric-range` as approve's rubric | CP11's tail if it ran; else Q-4 |
| audit | audit | G(after) >= G(before); `rubric-audit` as approve's rubric | CP11's graded 3 runs (CP11's Q-4); before-fill if CP11 dropped it |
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

## 4. Order

0. **P-5 smoke and P-7** (free). Any FAIL stops here.
1. **L1:** `evals/realuse/run.py compare --cand <CAND> --cases slice fix redesign plan investigate
   --home empty --runs 3 --budget 0.08 --max-total 1.00 --budgets`, then `regrade <dir>` (and the
   Step-0 counter if Q-1 carries it), then the privacy grep.
2. **L2:** the same with `--home card --cardless <L1 medians>`, then regrade and the grep.
3. **L3:** the L1 command plus `--write`, then `regrade <dir> --write` and the grep.
4. **L4:** the L3 command plus `--fixture nogit`, the same.
5. **Before-fill**, with J6 before each, at the v1.6.0 tag and before CP12's first quality run:
   slice-monorepo and next-hybrid (CP11's Q-7, ruled), then any case CP11 dropped (its tail, or
   audit at CP11's high end), unless Q-4 rules otherwise. The same quality command as step 6, with
   `--plugin` set to a worktree at v1.6.0.
6. **Quality, with J6 before each case**, in plan part 8.1's order except one move (Q-2):
   untrusted-gates, slice, **slice-monorepo**, fix, redesign, review, next-hybrid, approve, audit,
   plan, next-plain, `next-series`, then investigate. Each case's command is CP9's (CP9-plan part
   4), with `--tag extra` for the extra cases (untrusted-gates, slice-monorepo, the IMP-04 four,
   `next-series`, investigate):

   `evals/run.py --case <case> [--tag extra] --model claude-opus-5-5 --judge-model claude-opus-5-5
   --max-cost-usd <first> --escalate --escalate-max-cost-usd <esc> --explain-budget 0.30
   --explain-max-total 0.60 --plugin <worktree at CAND> --doctor <worktree>/tools/doctor.py`.

   For `next-series`: `--max-cost-usd 1.10 --no-auto-explain`, no `--escalate` (part 3.2).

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

| Part | Line | Expected ($) | Label |
|---|---|---:|---|
| 3.1 | Load L1 to L4 | 2.16 to 2.22 | reported (CP9 plan) to measured (CP10) |
| 3.2 | The eleven cases, first runs | 9.11 | 9 measured (CP10), 2 estimates |
| 3.2 | `next-series`, one run | 0.82 | estimate (as next-plain, CP10) |
| 4 step 5 | Before-fill: slice-monorepo, next-hybrid (CP11's Q-7) | 1.78 | estimates |
| 4 step 5 | Before-fill: cases CP11 drops (tail $2.57; audit $0.91 at CP11's high end) | 0.00 to 3.48 | measured (CP10), per case; 0.00 if Q-4 rules CP10's runs as the before |
| outside | The R7-05 probe | 0.03 | measured (reported) |
| outside | The R7-24 probe | 0.00 to 0.10 | cap |
| | **1.7.0 in all** | **13.90 to 17.54** | |
| | **Remainder of $15** | **1.10 to −2.54** | |
| | investigate, if J6 lets it start | +0.69 | measured (CP10); not in the total |

- **With Q-4 as recommended** (no before-fill for the cases CP11 drops): $13.90 to $14.06, a
  remainder of $1.10 to $0.94.
- **As plan part 8.1 is written** (fill every case CP11 did not run): at CP11's expected outcome
  (the tail drops, audit runs) it is $16.47 to $16.63. That is $1.47 to $1.63 over the cap, so it
  is the owner's money question, not the PE's.
- The sum holds no escalation. One escalation (caps $1.55 to $2.30) trips J6 near the end of the
  walk: the PE then asks the owner (plan part 9, "Stop point").

**The J6 walk (expected costs, Q-4 as recommended).** "spent" starts with load $2.16. "left" is
of the pot: $15 less the R7-05 probe ($0.03469) and R7-24's cap held back ($0.10) = **$14.87**.
"needs" is the step's cap sum. The order is part 4's: slice-monorepo moved up to follow slice
(Q-2):

| Before | spent (exp.) | left | needs | slack |
|---|---:|---:|---:|---:|
| before-fill slice-monorepo | 2.16 | 12.71 | 4.30 | 8.41 |
| before-fill next-hybrid | 3.04 | 11.83 | 3.45 | 8.38 |
| untrusted-gates | 3.94 | 10.93 | 3.10 | 7.83 |
| slice | 4.73 | 10.14 | 4.30 | 5.84 |
| slice-monorepo | 5.50 | 9.37 | 4.30 | 5.07 |
| fix | 6.38 | 8.49 | 3.10 | 5.39 |
| redesign | 6.98 | 7.89 | 3.45 | 4.44 |
| review | 7.79 | 7.08 | 3.45 | 3.63 |
| next-hybrid | 8.80 | 6.07 | 3.45 | 2.62 |
| approve | 9.70 | 5.17 | 3.45 | 1.72 |
| audit | 10.45 | 4.42 | 3.20 | 1.22 |
| plan | 11.36 | 3.51 | 3.20 | 0.31 |
| next-plain | 12.23 | 2.64, **3.64 with the +$1** | 3.45 | −0.81, **0.19 with the +$1** |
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

## 6. What the report gives

- **Load:** L1 to L4 tables against part 3.1's lines (CP11's L1 medians, v1.6.0's floors, R5's
  budgets); CP9's card table per run; the counter's rows if Q-1 carries G-pre; the privacy counts by
  step and file kind.
- **Before-fill:** each before-fill run's grader results and G, with its cost.
- **Quality:** per case: votes, gated verdicts, escalation, flips both ways; G(before), its source
  (CP11, before-fill, or a Q-4 before) and G(after), and the no-drop row's verdict; U per run; RL on
  plan; the per-case rubrics named in part 3.2; `stuck-block` per run; R4 against the before;
  `next-series`' grader results, "no baseline, reported not gated"; explain notes and cost.
- **Spend:** the running total against the pot after every step, and against 1.7.0's $15.

## 7. Stops

- Any FAIL, INVALID or incomplete step stops CP12 with no remedy inside the step.
- A privacy hit stops before the next spend.
- A J6 shortfall stops before the case, and the PE asks the owner (plan part 9), except where
  the +$1 covers a step that only its cap stops. The plan names no drop order for CP12: every one
  of the eleven is gated, so a dropped case leaves its no-drop row unproven.
- WARNs (the +5% lines) are reported, don't stop, and go in the verdict.
- After a stop: a fix is a new candidate, and CP12 re-runs from L1 under the same eval freeze,
  rules and walk. The spend carries over.

## 8. Open items for the PE

- **Q-1, G-pre and the Step-0 counter.** Plan part 8.1 says "load L1 to L4 as CP9"; CP11 added G-pre
  (12 of 15) and the counter for 1.6.0's preload (CP11-plan part 3.1). Recommended: carry both, so a
  1.7.0 change that breaks the preload shows; they cost nothing beyond the load steps.
- **Q-2, the order.** Recommended: slice-monorepo right after slice, as part 4 and part 5 show. It
  turns a $1.60 shortfall (the owner's question) into one +$1 at next-plain. The other ways:
  (a) plan part 8.1's order as written, then stop and ask the owner at slice-monorepo; (c) a ruled
  drop order for CP12.
- **Q-3, RECORD R-2 to R-11** (part 9): each is the PE's to rule; this draft follows neither side
  where they disagree, and marks the place.
- **Q-4, the before for a case CP11 drops** (approve, review and next-plain at CP11's expected
  costs; audit too at CP11's high end). Recommended: the case's CP10 final (one report-only run on
  the 1.5.0 candidate) is its before. That is the same fallback CP11's own header uses for R4
  ("where CP10 holds no final for a case, CP9's"). It costs $0 and keeps 1.7.0 inside $15. The cost:
  G(before) is then from 1.5.0, so the no-drop row compares 1.5.0 with 1.7.0. The other way: plan
  part 8.1 as written, a before-fill at v1.6.0 for each ($0.75 to $1.01 a case, measured in CP10;
  $2.57 for the three, $3.48 with audit). That passes $15 by $1.47 to $2.54, and only the owner can
  approve it.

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
  CP11 drops by J6 are Q-4.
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
list and the v1.6.0 floors are filled in at the freeze.
