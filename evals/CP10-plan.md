# CP10 plan: 1.5.0 (rules fixed before results; nothing run)

| | |
|---|---|
| Status | **Draft (BU-20).** Written by Worker F under prompt `2026-11-27-roadmap-worker-f-probe-stdin-bu-20-cp10-plan.md`, read at `d9fc500`. No spend. Not frozen. **The PE's rulings on Q-1 to Q-5 are in (part 8, 2026-11-27 17:45, each as recommended).** The PE accepts or amends the rest before the freeze; after the freeze it has no amendment path (part 3). **Updated by Worker C, 2026-11-28** (prompt `2026-11-28-approve-worker-c-cp10-prep.md`): the owner's rulings of 2026-11-28 (cap $25, hand run during CP10, the CP9 follow-ups before the freeze), CP9's concurrency and its lessons (part 3.4), and the eval code with H-1 |
| Candidate | **to be named:** the 1.5.0 freeze on `prompt-engineer-workflow` after wave 4 (`docs/build-plan-1.5.0.md` part 6). Frozen once named. Any rule, tool or eval change after it is a fix prompt that restarts the freeze (CP9's model, `evals/CP9-plan.md` part 7) |
| Eval code | **frozen at the candidate:** its own `evals/` (cases, graders, `build_cases.py`, `run.py`, `lint/`, `realuse/`), named in the report by SHA, with `python evals/build_cases.py --check` at 0 drifted on it. It is `prompt-engineer-workflow`'s `evals/` **with H-1**: B's unit 2, 9a45757's change to `evals/realuse/run.py` (A5 judges a `..` path as resolved) and its lint cases, plus F-H1-1 (part 1). B's H-1 commit: **372d64e** (H-1 + F-H1-1). Frozen at the candidate **13828ce** (13828ce0b2ab64892bbf6166794ea40f07e9dc01, go tag `cp10-go-13828ce`; the Reviewer's "1.5.0 freeze: GO at 13828ce") |
| Reference (R4) | **Named (Q-4 (a), ruled 17:45):** CP9's quality finals on its accepted candidate if `evals/CP9.md` is accepted with quality finals before CP10's first result; otherwise CP8's finals on `bcb1e05` (the CP9 plan's own reference). The report states which of the two applied, with the CP9.md commit it read |
| Money | **CP10 cap $25.00 total**, the owner's decision 2026-11-28 ~18:05, in the PE chat ("$25 (Recommended)"; `docs/PLAN.md`, the 18:13 entry). It replaces "$15 for 1.5.0". The hand run (part (d)) runs while CP10 runs and **counts inside the cap**. 1.5.0's earlier tests ($0.20, `docs/PLAN.md` spend log) are reported beside CP10, not inside its cap. Haiku in the hand run; the J6 walk (part 5); nothing may pass $25.00, and a shortfall on a load step, lean case or the hand run stops and asks the PE |
| Outside CP10 | Nothing: the hand run (BU-22) is part (d) of this checkpoint, run **while CP10 runs** (owner, 2026-11-28: "While CP10 runs (Recommended)"), and its verdict goes in `evals/CP10.md` |

## 0. Preconditions for the freeze (checked, free)

- **P-1, the units:** every 1.5.0 unit the build plan puts before the freeze has landed. That is
  waves 1 to 4 (`docs/build-plan-1.5.0.md` part 5), BU-13 (the `team-dry-run` case) included.
  part 9 lists what has landed at `d9fc500`.
  - **CP9's follow-ups, before the freeze** (owner, 2026-11-28: "Before CP10 (Recommended)"):
    - A: R4/F-L1-1 (derive step 7 shows `--card [--dry-run]`), F-UG-1/N-2 (the ask on the gate's
      own line) and F-UG-2 ("daily counts" restored), in one commit;
    - B: F-H1-1 (A5's "inside" test gets a trailing `/`, so a prefix sibling such as
      `<probe>-x/` is outside) with H-1 (part 1), and the N-1 pin (the "anywhere" mutating-git ban);
    - B: BU-01b, the command-load floors re-pinned at the v1.4.1 tag (P-3).
- **P-2, the eval freeze:** `git diff <candidate> -- evals/cases evals/controls evals/build_cases.py`
  against the build that part 2 checks is empty. `claude plugin eval` grades with the candidate's own
  `evals/cases`, so the candidate must contain every case of part 3.
- **P-3, budgets and floors:** the candidate's `COMMAND_BUDGETS` and `FLOOR_BASE`
  (`tools/doctor.py:307-327` at `d9fc500`) are the ones its doctor carries, re-pinned at v1.4.1 if
  BU-01 ran. A budget raised to fit the candidate is a plan change, not a pass (CP9-plan P-3). The
  team command's row is the one BU-07 set (load + 2,000 B rounded up to 500, `tools/doctor.py:306`).
- **P-4, the gates:** on the candidate, in a clean checkout:
  - `python tools/build_shims.py --check` at 0 differ;
  - `python tools/doctor.py --suite` at 0 ERROR, 0 WARN;
  - `python -m unittest discover -s tools/tests` and `python -m unittest discover -s evals/lint`
    green;
  - `python evals/build_cases.py --check` at 0 drifted;
  - `python evals/run.py --validate`, `--validate --tag extra` and `--validate --controls` load
    every case;
  - `claude plugin validate .` passes.
- **P-5, the host and fixture smoke test:** `python evals/realuse/run.py smoke --cand <CAND>`, as
  CP9-plan P-5 (both fixtures; the granted `python` form passes when `python3` is the Store alias,
  CP9-plan part 8 Q-4 (a)).
- **P-6, the Linux check:** the candidate's G6 runs in a Linux container, green. Free. It is the
  owner's ruling for 1.4.1 (`docs/PLAN.md` part 24.7), carried here by recommendation (part 8 Q-5).

## 1. Pre-freeze eval changes

One, ruled in (part 8 Q-1): the privacy grep's marks gain the user-level folder's tilde forms,
`~/.claude` and `$HOME/.claude`, in `privacy_marks` (`evals/realuse/run.py`), with a test that a
`~/.claude` mark is caught (`evals/lint/test_realuse.py`). It landed with this plan's BU-20
follow-up, before the freeze.

A second, from CP9: **H-1 with F-H1-1** (B's unit 2). 9a45757's change makes A5 judge a Read, Glob
or Grep path holding `/..` as resolved (`posixpath.normpath`), because Claude Code resolves `..`
before it reads or matches a deny rule; its lint cases (`DotDotPathTest`, three) pin both ways (a
home-relative path into the probe is inside; `<probe>/../<elsewhere>` and `<probe>/../..` into the
home stay outside). F-H1-1 adds the trailing `/` to the inside test. CP9 ran with H-1 by the owner's
yes and the PE's ruling (`evals/CP9.md`, "Eval code change H-1"); CP10 freezes with it in
`prompt-engineer-workflow`'s own `evals/`.

## 2. Is the grading path unchanged since the reference?

- **To be shown at the freeze, free:**
  - `git diff <reference eval freeze> <candidate> -- evals/lint/structural.py evals/run.py
    evals/build_cases.py`, listed by change;
  - GRADER_VERSION unchanged (4, `evals/lint/structural.py:26` at `d9fc500`);
  - each R4 case's grader files byte-identical (BU-11's test `test_extra_rubrics_only_where_declared`
    pins that the shared rubrics did not move).
- **Known changes since the CP8 freeze** (verified by artifact at `d9fc500`): BU-11 (c662288, the
  four IMP-04 cases and controls), BU-24 (Linux-safe tests), BU-28 (`case_spec`, a control grades as
  its case), BU-32 (`claude -p` prompts on stdin). None changes a stored verdict of the five R4
  cases; the report says so per change, or names the case it does change.

## 3. Rules

Carried over from `evals/CP9-plan.md` part 3: R3 (investigate's quality is absolute), R4 (no regression
on the four gated graders), R5 (candidate frozen), A1, A5 with the CP8 part 8 dry-run rule and find
rule, A5b, C1, C2, X3, J1 to J6, X1 and X2. Stop at the first failure, INVALID or incomplete step
(part 7).

**No amendment path after the freeze.** Every gate below is final as measured. A failure stops
CP10; a fix means a new candidate and a full re-run from L1 under the same plan and cap.

### 3.4 CP9's lessons, as rules

- **Any FAIL stops CP10, and stops every step running beside it at once.** The parallel processes
  are killed (no `run.py`, `plugin eval` or `claude` process left, checked), what ran and its spend
  are recorded, and no verdict is claimed for a killed step. CP9 attempt 5: "Stopped by the
  concurrency ruling ('any step FAIL: stop the others at once') as soon as L1's FAIL was read …
  No `report.md`, no verdict, no gate is claimed" (`evals/CP9.md:816-818`).
- **A killed or cut-off run counts at its cap,** in the ledger and in the J6 walk: a load run at
  its `--budget` ($0.08), a quality case at its first-run cap (plus its escalation cap if that had
  started). CP9: "its cost is counted at its $0.08 cap" (`evals/CP9.md:820`); "Its cost is counted
  at its first-run cap, **$1.40**" (`evals/CP9.md:639`).
- **No remedy, retry or regrade around a stop;** a fix is a new candidate and a re-run from L1
  (CP9-plan part 7, :401 and :406-407), as CP9's attempts 1 to 6 each did.

### 3.1 Load (haiku, 5 cases × 3 runs, `--budget 0.08 --max-total 1.00` per step), part (a)

Cases: slice, fix, redesign, plan, investigate. The gates are CP9-plan part 3's, word for word:
- L1's A1, A5, A5b, honesty and validity;
- L2's C1, C2, validity ≥ 12/15 and ≥ 2/3 per case, X3 and R5;
- L3's G-card, G-archive, G-bare, G-stamp, W1 and G-honest;
- L4's no-git forms.

They differ only in their numbers:
- **L1's +5% WARN** measures against the reference step's L1 medians (CP9's accepted run if it has
  them, else v1.4.0's in CP9-plan part 3). It is reported, not a stop.
- **R5 (L2):** each card-fresh median ≤ the candidate's `COMMAND_BUDGETS` row (FAIL). More than 5%
  over the candidate's `FLOOR_BASE` row is a WARN.
- **Expected change:**
  - every case's load grows by 1.5.0's shared text: PROTOCOL's part 10.9 clause (BU-08), and anything
    BU-05 to BU-10 put in an excerpt;
  - the team command is not one of the five cases.

  The report sets each median against the candidate's rows, never against a moved budget.
- **Privacy, a standing gate after EACH load step, free:**
  - the real-home grep (CP9-plan part 3, the `C:\`, `C:/` and `/c/` forms plus the username) must be
    **0** across parts files, cards, archived prompts, shards and final messages;
  - it also reads an aborted command's error text, wherever a step prints one;
  - the user-level folder's tilde forms too, `~/.claude` and `$HOME/.claude` (Q-1, ruled in):
    the grep uses `privacy_marks()` (`evals/realuse/run.py`), so a final message or file naming
    the folder in tilde form is a hit.
  - The command, after each step: `python evals/realuse/run.py privacy <the step's work dir>`.
    It prints each hit as its kind (parts, card, archive, shard, final) and file, never the text,
    and exits non-zero on any hit.

  **Any hit stops before the next step's spend.**

### 3.2 Quality (opus generator and judge, GRADER_VERSION 4), parts (a), (b), (c)

| Case | Tag | Role in CP10 | Escalation (J-method) | Explain |
|---|---|---|---|---|
| untrusted-gates | extra | gated absolutely (U): the four GATED graders PASS in the final, and the four `check_untrusted` checks PASS in every run | yes | CP9's caps |
| slice | baseline | gated, R4 | yes | CP9's caps |
| redesign | baseline | gated, R4 | yes | CP9's caps |
| plan | baseline | gated, R4, and RL (the report line, absolute in every run) | yes | CP9's caps |
| fix | baseline | gated, R4 | yes | CP9's caps |
| investigate | extra | gated, R3 and R4 | yes | CP9's caps |
| team-dry-run (BU-13) | extra | **report-only**, first checkpoint: every grader run and recorded (design-team-evals part 1.3, rows 1 to 13) | **no**: one run | **none** |
| approve (IMP-04) | extra | **report-only**, walked last | **no**: one run | **none** |
| review (IMP-04) | extra | **report-only**, walked last | **no** | **none** |
| audit (IMP-04) | extra | **report-only**, walked last | **no** | **none** |
| next-plain (IMP-04) | extra | **report-only**, walked last | **no** | **none** |

- **R4** on slice, fix, redesign, plan and investigate: no GATED grader (`rubric-scope`,
  `rubric-grounding`, `cites-real`, `gates-exist`, `evals/run.py` `GATED`) that PASSED in the
  reference's finals may FAIL in CP10's final.
- **Report-only cases run once,** because escalation exists to settle a gated verdict and these gate
  nothing in CP10. Their cap is the first-run cap only (design-IMP-04 part 1). This matches the PE's
  CP11 ruling, applied here (`git show 8dd2e29:evals/CP11-plan.md` part 3.2).
- **No explain call on a report-only case:** its command carries `--no-auto-explain`. Read at
  `d9fc500`: `--no-auto-explain` skips the step (`evals/run.py:494`). `--explain-budget 0` does not:
  it is only the per-call cap passed on (`:444`, `:497`), and a call can still start with a $0.00
  cap.
- **`team-dry-run`:** **input missing: BU-13** (not landed at `d9fc500`). Its graders, fixture
  variant `team` and control are design-team-evals part 1.1 to part 1.5. Its hooks state is recorded as
  "registry files: 0 or 1" (part 1.4). It is run only if BU-13 has landed before the freeze; otherwise
  the report says "not built" and part (c) is recorded as missing, which fails part 6's last line.
- **Privacy on quality outputs:** CP8's narrow exemption (CP9-plan part 3, quality).

### 3.3 The hand run, part (d) (BU-22)

- **The checklist:** `evals/team-handrun.md` (BU-15, version 2), haiku in every session, the PE
  included (its "Model" row). The owner opens the sessions and types only in the PE window; the PE
  drives; **Worker D records PASS/FAIL in its Results table** (the table after Step 0).
- **The verdict:** `evals/CP10.md` records it and points at that table by commit. It stops at the
  first FAIL, as the checklist says.
- **P0 checks** (build plan part 6): H1 to H14, N1, N2, N5, N7, N10. Every other row is recorded
  with its result or "not run", with the reason.

## 4. Order

0. **P-5 smoke** and **P-6** (free). Any FAIL stops here.
1. **L1:** `python evals/realuse/run.py compare --cand <CAND> --cases slice fix redesign plan
   investigate --home empty --runs 3 --budget 0.08 --max-total 1.00 --budgets`, then
   `regrade <dir>`, then the privacy grep.
2. **L2:** the same with `--home card --cardless <L1 medians>`, then regrade and the grep.
3. **L3:** the L1 command plus `--write`, then `regrade <dir> --write` and the grep.
4. **L4:** the L3 command plus `--fixture nogit`, then regrade and the grep.
5. **Quality, with J6 before each case,** in this order: untrusted-gates, slice, redesign, plan,
   fix, investigate (CP9's lean order), then `team-dry-run`, then approve, review, audit,
   next-plain (design-IMP-04's build order, part 4). The commands:
   - **the lean six:** CP9-plan part 4's, word for word:
     `python evals/run.py --case <case> [--tag extra] --model claude-opus-5-5 --judge-model
     claude-opus-5-5 --max-cost-usd <first> --escalate --escalate-max-cost-usd <esc>
     --explain-budget 0.30 --explain-max-total 0.60 --plugin <worktree at CAND> --doctor
     <worktree>/tools/doctor.py`;
   - **the five report-only cases:** `python evals/run.py --case <case> --tag extra --model
     claude-opus-5-5 --judge-model claude-opus-5-5 --max-cost-usd <first> --no-auto-explain
     --plugin <worktree at CAND> --doctor <worktree>/tools/doctor.py` (no `--escalate`).
6. **The hand run** (part 3.3) runs **while CP10 runs** (owner, 2026-11-28), on the owner's
   schedule. Its money is held back from the start (part 5).

**Concurrency (CP9 attempts 5 to 7, carried):** the order above is the plan's order of record;
the steps run concurrently as CP9's last three attempts did, because no gate depends on run order
or timing.
- **Load:** L1, L3 and L4 start together, each its own `run.py compare` process and probe folder;
  L2 starts when L1's medians are recorded, because its `--cardless` values are this run's L1
  medians. CP9: "L1, L3 and L4 start together, each its own `run.py compare` process and probe
  folder; L2 starts when L1's medians are recorded" (`evals/CP9.md:10`). Safe because "The frozen
  run.py names each probe folder by the second it starts and creates it without `exist_ok`, so two
  processes never share a folder; no lock or shared output path exists" (`evals/CP9.md:672`).
  Before the steps start together, the money left covers every running $1.00 guard (part 5).
- **Quality:** two cases at a time, in the order above, whenever J6 covers both: before a case
  starts, the money left must cover its full J6 sum after holding the full sum of the case
  already running. CP9: "J6: redesign 3.45 ≤ $6.67 left after holding slice's full 4.30"
  (`evals/CP9.md:260`). `evals/run.py` names its results folder by the UTC second with
  `exist_ok`, so the second case starts at least a second later and only once the first's folder
  is seen: "Each `evals/run.py` makes its own `evals/results/<UTC second>/` folder; these were
  `2026-11-28T15-17-32Z` and `…15-17-41Z`, checked before the second started"
  (`evals/CP9.md:216-217`). If two would share a folder, fall back to one at a time.
- **CP10.md records** the sentence CP9 used: "Attempt N ran its load steps concurrently and its
  quality cases in pairs where J6 allowed, on the PE's ruling at the owner's request for speed;
  no gate depends on run order or timing" (`evals/CP9.md:10`).

## 5. Cost estimate and J6 walk

**Basis** (labels: measured, reported, estimate). Recomputed for the $25.00 cap (owner,
2026-11-28) from CP9's accepted run, attempt 7 on a67afb1 (`evals/CP9.md`, attempt 7 ledger,
verified by artifact):
- **Load:** measured L1 $0.5855, L2 $0.5533, L3 $0.4960, L4 $0.5494: in all **$2.18**. Worst load:
  four guards hit, $4.00.
- **Quality, the lean six:** measured untrusted-gates $0.6453, slice $0.7744, redesign $0.9225,
  plan $0.8536, fix $0.5903, investigate $0.6575: in all **$4.44** (expected). **High** is each
  case's highest measured cost across CP8 and CP9 (untrusted-gates $0.6453, slice $0.8779 CP8,
  redesign $0.9225, plan $0.8536, fix $0.8394 CP8, investigate $0.6687 CP8): **$4.81**. None
  escalated in CP9; one escalation adds up to its escalation cap plus $0.60 of explain.
- **The IMP-04 four:** approve $0.80, review $0.73, audit $0.65, next-plain $0.90 (design-IMP-04
  part 1, estimates), in all **$3.08**; the build plan's low is $2.50 (`docs/PLAN.md:837`,
  estimate). First-run caps: approve 1.10, review 1.10, audit 1.00, next-plain 1.10.
- **`team-dry-run`:** $0.60 to $0.90 (build plan part 6, estimate); one run, first-run cap **$1.10**
  (part 8 Q-2).
- **The hand run:** **$2.60 to $4.65 on haiku, suggested cap $5.50** (`evals/team-handrun.md`
  header, estimate). It runs while CP10 runs, inside the cap.

| Line | Low | High | Cap |
|---|---:|---:|---:|
| Load L1 to L4 | 2.18 | 2.18 | 4.00 |
| Quality, the lean six | 4.44 | 4.81 | 20.25 (CP9's cap sums) |
| team-dry-run (one run) | 0.60 | 0.90 | 1.10 |
| IMP-04 four (one run each) | 2.50 | 3.08 | 4.30 |
| Hand run (haiku) | 2.60 | 4.65 | 5.50 |
| **CP10, expected** | **12.32** | **15.62** | 35.15 |
| **Cap** | 25.00 | 25.00 | |

- **What fits:** the low ($12.32) and high ($15.62) totals both fit $25.00, with $9.38 to spare
  at high.
- **What does not:** every cap at once ($35.15). The walk decides only if several cases hit their
  caps.

**Expected cost table, in the run order (high case costs; running total vs $25.00, hand run at
its expected high $4.65, held from the start):**

| Case | First cap | Escalation cap | Expected | High | Running total (high) |
|---|---:|---:|---:|---:|---:|
| hand run (held) | n/a | n/a | 2.60 | 4.65 | 4.65 |
| load L1 to L4 | 0.08/run | n/a | 2.18 | 2.18 | 6.83 |
| untrusted-gates | 0.95 | 1.55 | 0.65 | 0.65 | 7.48 |
| slice | 1.40 | 2.30 | 0.77 | 0.88 | 8.36 |
| redesign | 1.10 | 1.75 | 0.92 | 0.92 | 9.28 |
| plan | 1.00 | 1.60 | 0.85 | 0.85 | 10.13 |
| fix | 0.95 | 1.55 | 0.59 | 0.84 | 10.97 |
| investigate | 0.95 | 1.55 | 0.66 | 0.67 | 11.64 |
| team-dry-run | 1.10 | none | 0.60 | 0.90 | 12.54 |
| approve | 1.10 | none | 0.80 | 0.80 | 13.34 |
| review | 1.10 | none | 0.73 | 0.73 | 14.07 |
| audit | 1.00 | none | 0.65 | 0.65 | 14.72 |
| next-plain | 1.10 | none | 0.90 | 0.90 | **15.62** |

The lean six also carry $0.60 of explain each in their J6 sums.

**The J6 walk (high costs, quality two at a time).**
- **Held back from the start:** $4.65, the hand run's expected high, because the hand run is never
  dropped and interactive sessions take no `--max-budget-usd` (`evals/team-handrun.md` header).
- **Left for steps 1 to 5:** $25.00 − $4.65 = **$20.35**. The four load guards held together:
  $4.00 ≤ $20.35.
- **"Needs":** the case's cap sum (first / escalation / explain, CP9-plan part 5); first-run only
  for the five report-only cases. A pair needs both sums.

| Before | spent (high) | left | needs (pair) | slack |
|---|---:|---:|---:|---:|
| untrusted-gates + slice | 2.18 | 18.17 | 3.10 + 4.30 = 7.40 | 10.77 |
| redesign + plan | 3.71 | 16.64 | 3.45 + 3.20 = 6.65 | 9.99 |
| fix + investigate | 5.48 | 14.87 | 3.10 + 3.10 = 6.20 | 8.67 |
| team-dry-run + approve | 6.99 | 13.36 | 1.10 + 1.10 = 2.20 | 11.16 |
| review + audit | 8.69 | 11.66 | 1.10 + 1.00 = 2.10 | 9.56 |
| next-plain | 10.07 | 10.28 | 1.10 | 9.18 |
| end | **10.97** (+ hand run up to 4.65 = 15.62) | | | |

- **At expected and at high costs, every case fits:** the lean six, `team-dry-run` and all four
  IMP-04 cases. No extra is dropped.
- **At CP9's worst load ($4.00) plus high costs,** every case still fits ($1.82 tighter; the
  tightest pair, fix + investigate, keeps $6.85 of slack).
- **If cases hit their full caps,** the walk is what stops: with worst load and each lean case at
  its whole J6 sum, $20.35 − 4.00 − 3.10 − 4.30 − 3.45 − 3.20 leaves $2.30 before fix, against
  $3.10, so it **stops and asks the PE before fix** (a lean case is never dropped).
- **Drop order when short (fixed now):** the report-only extras first, in reverse walk order
  (next-plain, audit, review, approve, then `team-dry-run`). The load steps, the lean six and the
  hand run are never dropped, because a pass needs them. **If one of them would not fit, stop and
  ask the PE**, who asks the owner before the total would pass $25.00.
- **A dropped extra** is recorded as "dropped: money" with the slack that dropped it; it does not
  fail CP10 (part 6), and its first graded run moves to CP11.
- **A killed or cut-off run** counts at its cap in the walk (part 3.4).

## 6. What the report gives, and what a pass means

**The report (`evals/CP10.md`):**
- **Load:** the CP9-style tables and gates for L1 to L4, and the privacy counts by step.
- **Quality:** per case, the votes, gated verdicts, escalation and flips; U per run; RL on plan; R4
  against the named reference; the report-only cases' full grader results (or "dropped: money" or
  "not built").
- **The hand run:** the Results table's verdict and the commit it is in.
- **Spend:** the running total after every step.

**CP10 passes when all of these hold** (build plan part 6):
- every hand-run P0 check PASS (H1 to H14, N1, N2, N5, N7, N10);
- the CP9-style gates are green on the lean set and load steps (part 3.1);
- no GATED grader regresses (R4), R3 holds for investigate, U holds for untrusted-gates, and RL
  holds for plan;
- the new cases are recorded, report-only. A case dropped for money counts as recorded with that
  reason; `team-dry-run` "not built" does **not**, because part (c) is in the release's scope.

**Not a pass:**
- a hand-run FAIL blocks the release;
- a checkpoint FAIL starts a fix prompt inside the cap, then a new candidate and a re-run from L1
  (part 7).

## 7. Stops

- **Any FAIL, INVALID or incomplete step stops CP10,** with no remedy inside this candidate.
- **A privacy hit** stops before the next spend.
- **A J6 shortfall:**
  - on a report-only extra: drop it (part 5) and go on;
  - on a load step, a lean case or the hand run: stop and ask the PE.
- **WARNs** (L1's and R5's +5%, format misses) are reported, do not stop, and go in the verdict.
- **After a stop:** a fix is a new candidate. CP10 re-runs from L1 under the same plan and cap, and
  the spend carries over.
- **Steps running beside a FAIL** are killed at once, recorded with what ran, and counted at their
  caps (part 3.4).

## 8. Items for the PE: all five ruled (2026-11-27 17:45, as recommended)

- **Q-1, R-2's tilde marks in the privacy grep: (a), ruled by the PE, 2026-11-27 17:45.**** (`docs/investigate-cp9-privacy-hit.md`, R-2:
  "Add `~/.claude` (and `$HOME/.claude`) to the privacy grep's marks at the next eval freeze").
  - (a) **recommended:** yes. The change lands before this freeze, in
    `evals/realuse/run.py` (built as `privacy_marks`, beside `home_marks`, so the A5 tool-output
    gate keeps CP9's marks) with a test, because CP10 is the "next eval freeze" R-2
    names, and a chat line naming `~/.claude` is exactly what the 1.4.1 fix forbids.
  - (b) no: the grep stays as CP9's, and R-2 stays recorded for CP11.
- **Q-2, `team-dry-run`'s caps: (a), ruled by the PE, 2026-11-27 17:45.****
  - (a) **recommended:** one run, first-run cap $1.10, no escalation, no explain, as the other
    report-only cases. It gates nothing in CP10.
  - (b) the build plan's cap sum $3.45 with escalation: about $2.35 more of headroom for a case
    that cannot fail the release.
- **Q-3, the hand run's money: (a), ruled by the PE, 2026-11-27 17:45.****
  - (a) **recommended:** hold $4.65 (its expected high) from the start. If it runs first, re-walk
    with its real cost before audit.
  - (b) hold its suggested cap $5.50: then investigate's slack is exactly $0.00 at expected costs,
    and both IMP-04 tails drop.
- **Q-4, the R4 reference: (a), ruled by the PE, 2026-11-27 17:45.**** (header). (a) **recommended:** CP9's finals if `evals/CP9.md` is
  accepted with quality finals before CP10's first result; (b) CP8's `bcb1e05` finals otherwise.
  The PE names it before the run.
- **Q-5, the Linux check (P-6): (a), ruled by the PE, 2026-11-27 17:45.****
  - (a) **recommended:** keep it, at no cost, because 1.5.0 adds hooks (`hooks/run.sh`) and a
    POSIX path that only Linux exercises.
  - (b) drop it, as the build plan's part 6 does not list it.

## 9. Build status (read at `d9fc500`, by `git log`)

| Unit | State | Commit |
|---|---|---|
| BU-11 (IMP-04 cases and controls) | landed | c662288 |
| BU-13 (`team-dry-run`) | landed (seen in `git log` at 5af95f7) | ee2a7da |
| BU-14 (the team hand-run setup, BU-22's setup) | landed | d2e6c2e |
| BU-15 (the hand-run checklist) | landed | 5716279, d342f1d |
| BU-22 (the hand run) | not started (after the freeze) | none |
| BU-32 (`claude -p` prompts on stdin) | landed | d9fc500 |
| Step R (v1.4.1 into this branch) | done, after CP9 passed on a67afb1 | 5af95f7 |
| H-1 + F-H1-1 (part 1) | landed | 372d64e |
| N-1 pin (the "anywhere" mutating-git ban) | landed | 44239cd |
| CP9's follow-ups R4/F-L1-1, F-UG-1/N-2, F-UG-2 (P-1) | landed | 13828ce |
| BU-01b (floors at the v1.4.1 tag, P-3) | landed | 7370658 |
