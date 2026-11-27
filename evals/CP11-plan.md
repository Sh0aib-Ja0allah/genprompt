# CP11 plan: 1.6.0 (rules fixed before results; nothing run)

| | |
|---|---|
| Status | **Draft** (BU6-09). Rules fixed now; the candidate, the reference medians and the floors are filled in at the freeze, never after a result |
| Candidate | **to be named:** the 1.6.0 freeze on `release/1.6.0`, after every AFTER unit and the Linux check (BU6-25). Frozen once named (R5) |
| Eval code | **frozen at the candidate**: the candidate's own `evals/` (cases, `build_cases.py`, `run.py`, `lint/`, `realuse/`) |
| Reference | **CP10's finals** on the 1.5.0 candidate for R4; where CP10 holds no final for a case, CP9's; where neither does, CP8's on bcb1e05 (P6-15 of the 1.6.0 build plan) |
| Estimate | about **$11.91 to $12.65** expected for CP11's lines, **$12.06 to $12.85** with the IMP-07 probe, of **$14.10** left in 1.6.0's $15 (§5) |
| Outside CP11 | nothing: the hand-run checks (part 3.4) and the IMP-07 probe (part 3.3) are CP11 steps, so their cost sits in the same walk |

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

## 1. Pre-freeze eval changes

- **`stuck-block`** (BU6-14, `evals/lint/structural.py`): report-only in CP11. It never fails a
  case here; its results are recorded per run, so CP12 can gate it.
- **The Step-0 counter** (BU6-03, `evals/realuse/step0.py`): run on every L1 and L2 folder; it
  writes `<run>.aborted.txt` beside any aborted run.
- **GRADER_VERSION stays 4** (`evals/lint/structural.py:26`), the generator and judge models stay
  CP9's, so CP11's finals are 1.7.0's "before" (`docs` plan for 1.7.0, Q-1, and D-7, D-17).

## 2. Is the grading path unchanged since the reference?

To be filled at the freeze: `git diff <reference freeze> <candidate> -- evals/run.py
evals/lint/structural.py evals/cases` with one line per change, as CP9-plan §2 does. Expected
changes: the `stuck-block` check (report-only) and nothing in the gated graders (`GATED`,
`evals/run.py:204`).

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
  forms plus the user name) must be **0** across parts files, cards, archived prompts, shards,
  final messages (lock and notes included) **and every `<run>.aborted.txt`** the counter wrote
  (the PE's ruling on aborted text, PLAN.md section 24.5). Any hit stops before the next spend.

### 3.2 Quality (opus generator and judge, GRADER_VERSION 4)

The eleven eight-skill cases 1.7.0 needs as its baseline, plus investigate (R3):

| Case | Tag | Role in CP11 | Escalation |
|---|---|---|---|
| untrusted-gates | extra | gated absolutely (U) | yes |
| slice | baseline | gated, R4 | yes |
| redesign | baseline | gated, R4 | yes |
| plan | baseline | gated, R4, RL | yes |
| fix | baseline | gated, R4 | yes |
| investigate | extra | gated, R3 and R4 | yes |
| slice-monorepo | extra | graded, recorded for 1.7.0; not blocking (no reference final) | yes (so its final is a majority verdict) |
| next-hybrid | baseline | graded, recorded for 1.7.0; not blocking | yes |
| approve | extra (IMP-04) | report-only, walked last | **no**: one run, `--no-auto-explain` |
| next-plain | extra (IMP-04) | report-only, walked last | **no**: one run, `--no-auto-explain` |
| review | extra (IMP-04) | report-only, walked last | **no**: one run, `--no-auto-explain` |
| audit | extra (IMP-04) | report-only, walked last | **no**: one run, `--no-auto-explain` |

- **R4** on slice, fix, redesign, plan and investigate against the reference (header table).
- **`stuck-block`** recorded for every code-writing output (slice, slice-monorepo, fix, redesign,
  untrusted-gates, investigate's hand-off excluded: read-only), report-only.
- **Report-only cases** run once, with no escalation and no auto-explain (`--no-auto-explain`),
  because escalation exists to settle a gated verdict and these gate nothing in CP11; their cap is
  the first-run cap only.
- **Privacy on quality outputs:** CP8's narrow exemption (`evals/CP9-plan.md:258-259`).

### 3.3 The IMP-07 probe (haiku, one session, `--max-budget-usd 0.08` per turn)

From `docs` design note IMP-07, part 6: in the fix fixture, with the candidate as `--plugin-dir`,
session persistence on:
1. `/genprompt:fix <the fix case's request> --dry-run` (no `--go`): the lock is printed and the
   run waits;
2. `--resume` with `go`: it composes; the dry-run header says `lock=accepted`;
3. `--resume` with a second `/genprompt:fix` request on the same repo, `--dry-run`: the lock is
   printed, the run goes on without waiting, and the header says `lock=seen`;
4. `--resume` with a third request plus `--wait`: the run waits.

PASS when 3 continues with `lock=seen` and 4 waits. Cost about $0.15 (estimate), cap $0.20 in all.
A worker may run it. A FAIL is a fix prompt inside the cap.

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

Haiku wherever a session's model is free to choose. Estimate $0.30 to $1.00 in all, cap $1.00.
A hand-run FAIL is a fix prompt; a check that cannot be run is recorded with its reason.

## 4. Order

0. **P-5 smoke** (free). Any FAIL stops here.
1. **L1:** `evals/realuse/run.py compare --cand <CAND> --cases slice fix redesign plan investigate
   --home empty --runs 3 --budget 0.08 --max-total 1.00 --budgets`, then `regrade <dir>`, then
   `python evals/realuse/step0.py <dir>`, then the privacy grep.
2. **L2:** the same with `--home card --cardless <L1 medians>`, the counter and the grep.
3. **L3:** the L1 command plus `--write`, then `regrade <dir> --write`, the counter and the grep.
4. **L4:** the L3 command plus `--fixture nogit`, the same.
5. **The IMP-07 probe** (part 3.3).
6. **Quality, with J6 before each case**, in this order: untrusted-gates, slice, redesign, plan,
   fix, investigate, slice-monorepo, next-hybrid, then the IMP-04 four: approve, next-plain,
   review, audit. Each case's command is CP9's (`evals/CP9-plan.md` §4), with `--tag extra` for
   the extra cases and, for the IMP-04 four, no `--escalate` and `--no-auto-explain` (an
   `--explain-budget` of 0 only caps the explain call at $0.00; `--no-auto-explain` stops it,
   `evals/run.py:444-448`).
7. **Hand-run checks** (part 3.4), then the record.

## 5. Cost estimate and J6 walk

**Basis** (labels as in the 1.6.0 build plan):
- load L1 to L4 $2.16 (CP9 plan, reported); CP9 attempt 2's L1 measured $0.5610 (PLAN.md log
  14:58, reported), so $2.16 to $2.20;
- quality: CP8 measured slice $0.8779, redesign $0.7297, plan $0.6337, fix $0.8394, investigate
  $0.6687 (`evals/CP8.md:221-225`); estimates: untrusted-gates $0.84 (as fix), slice-monorepo
  $0.88 (as slice), next-hybrid $0.90 (CP9 plan), approve $0.80, review $0.73, audit $0.65,
  next-plain $0.90 (design-IMP-04 §1, estimates); in all $9.45;
- the IMP-07 probe about $0.15 (estimate), cap $0.20; hand-run checks $0.30 to $1.00, cap $1.00.

| Line | Expected |
|---|---:|
| Load L1 to L4 | 2.16 to 2.20 |
| Quality, the lean six | 4.59 |
| Quality, slice-monorepo and next-hybrid | 1.78 |
| Quality, the IMP-04 four (report-only) | 3.08 |
| Hand-run checks | 0.30 to 1.00 |
| **CP11's lines** | **11.91 to 12.65** |
| The IMP-07 probe | 0.15 to 0.20 |
| **With the probe** | **12.06 to 12.85** |

**Of $14.10 left** (1.6.0's $15 less $0.90 spent: the launcher spike $0.67, BU6-01 $0.14799,
BU6-08 $0.08176). The sum holds no escalation: one escalation can use most of the $1.25 to $2.04
of slack, and two cannot both fit.

**The J6 walk (expected costs).** $1.20 is held back for the probe and the hand-run checks (their
caps). "Needs" is the case's cap sum (first / escalation / explain, CP9's caps; the IMP-04 four
need only their first-run cap):

| Before | spent (exp.) | left for cases | needs | slack |
|---|---:|---:|---:|---:|
| untrusted-gates | 2.31 | 10.59 | 3.10 | 7.49 |
| slice | 3.15 | 9.75 | 4.30 | 5.45 |
| redesign | 4.03 | 8.87 | 3.45 | 5.42 |
| plan | 4.76 | 8.14 | 3.20 | 4.94 |
| fix | 5.39 | 7.51 | 3.10 | 4.41 |
| investigate | 6.23 | 6.67 | 3.10 | 3.57 |
| slice-monorepo | 6.90 | 6.00 | 4.30 | 1.70 |
| next-hybrid | 7.78 | 5.12 | 3.45 | 1.67 |
| approve | 8.68 | 4.22 | 1.10 | 3.12 |
| next-plain | 9.48 | 3.42 | 1.10 | 2.32 |
| review | 10.38 | 2.52 | 1.10 | 1.42 |
| audit | 11.11 | 1.79 | 1.00 | 0.79 |
| end | **11.76** | | | |

("spent" starts with load $2.16 and the probe $0.15.)

- **At expected costs every case fits.** At CP9's worst load ($4.00 with every guard hit) the walk
  is $1.84 tighter: slice-monorepo then falls short.
- **The rule when a case falls short (the ruled drop order):** the IMP-04 extras are dropped first;
  a dropped slice-monorepo or next-hybrid becomes 1.7.0's "before-fill", paid from 1.7.0's $15
  (`docs` plan for 1.7.0, :631-632). **The owner is asked only if the load steps plus the lean six
  would pass $15**; at $6.75 to $6.79 expected (and $8.59 at worst load) they do not.
- **The PE's CP11 ruling (18:05):** the four IMP-04 cases run with their first-run cap only: no
  escalation, no auto-explain. If the walk still falls short, they drop in the planned order.
- Per-case caps: CP9's table (`evals/CP9-plan.md` §5); slice-monorepo takes slice's (4.30); the
  IMP-04 four take design-IMP-04 §1's first-run caps (approve 1.10, review 1.10, audit 1.00,
  next-plain 1.10).

## 6. What the report gives

- **Load:** L1 to L4 tables against the lines of part 3.1; the card table per run (as CP9); the
  counter's rows (where calls, card first, aborted) and G-pre per step; the privacy counts by step
  and file kind, aborted text included.
- **IMP-07:** the four turns' lock lines and `lock` values.
- **Quality:** per case: votes, gated verdicts, escalation, flips both ways; U per run; RL on plan;
  `stuck-block` per run; R4 against the reference; the report-only cases' grader results;
  explain notes and cost.
- **Hand-run:** each check PASS, FAIL or not run, with its reason.
- **Spend:** the running total against $14.10 after every step.

## 7. Stops

- Any FAIL, INVALID or incomplete step stops CP11 with no remedy inside the step.
- A privacy hit stops before the next spend.
- A J6 shortfall applies the drop order of §5, and stops for the owner only on the lean set.
- WARNs (the +5% lines) are reported, don't stop, and go in the verdict.
- After a stop: a fix is a new candidate, and CP11 re-runs from L1 under the same eval freeze,
  rules and walk. The spend carries over.

## 8. Open items for the PE

- **Q-1, G-pre's threshold.** 12 of 15 per step, FAIL below. Recommended as written: a preload that
  saves no call ships its bytes for nothing; 12 leaves room for the model's run-to-run variance
  the spike saw (design-BU6-01 §2).
- **Q-2, escalation for slice-monorepo and next-hybrid.** Recommended: yes, so 1.7.0's before is a
  majority verdict; they still block nothing in CP11.
- **Q-3, check 4's method** (part 3.4). Recommended as written; if no PowerShell-only session can be
  made on this PC, the check is recorded "not run" with that reason.

## 9. Build status

Draft, no spend, not frozen. The candidate, CP10's medians and the v1.5.0 floors are filled in at
the freeze.
