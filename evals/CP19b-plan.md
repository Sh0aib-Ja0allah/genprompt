# CP19b plan: re-test of `/genprompt:humanize` after the CP19 FAIL (rules fixed before results)

| | |
|---|---|
| Status | Plan only, $0. Written 2026-12-13 by "genprompt : Worker E" for the PE, and pre-registered by its own pushed SHA before the go |
| Why | CP19 FAILED on 469e65c0 (`evals/CP19.md` at ecceac7d): hz-technical, hz-claude, hz-pr, hz-check and hz-file failed by majority |
| Owner | "Fix, re-test, then ship" (about 01:00 on 2026-12-13, through the PE). Cap $8.00 hard, set by the PE |
| Candidate | feat/humanize-1.11.0 at the PE's go SHA, with HB's product fixes and HA's grader fixes merged (listed below) |
| Money | A **new J6** with a cap of **$8.00 hard**, separate from CP19's $10.6892. A step starts only if spent + every reservation in flight + its own ≤ 8.00. **R = 0.60, fixed**, with no re-estimate |
| Models | Opus 5.5 (`claude-opus-5-5`) for every humanize case, R-SCAN and every LLM judge (`--judge-model opus`). Haiku 5.5 for the canned-echo controls and the auth probe. Never Fable |
| Inputs | Only the invented texts in `evals/fixtures/humanize/`. Nothing from the owner's own prompts or files is read, used or quoted |
| Kit | Worker E's, outside the repo: a new J6 state, `fleet19b` (built from fleet19), step 0, the results reader, the privacy scan, the auth probe and `rscan19`. Rehearsed dry at $0 before the go |

## What changed since CP19 (what the go SHA must carry)

**HB, product:**
- the status line is the first line and reads exactly `scanner manual` on the manual path;
- a fence is longer than any fence it wraps;
- exact ids on the manual path;
- weak-tell density may not rise;
- register guidance for technical and pr, with decision-first;
- a manual verify on `--file`;
- proper nouns and days kept as facts.

**HA, graders:**
- the rubric-natural halo, with controls that discriminate;
- capitalised-word false facts;
- the fence-length close rule;
- hz-applied accepts a manual verify.

The lint keeps R-P19-7's manual-path rules (f7f2b2b2).

## Steps, money order and reservations

Revised before the go at the PE's request, so CP19b finishes sooner. The five re-run cases launch all 3 runs at
once, and the controls run beside everything else instead of first.

Every row is one lane, and every run reserves R = 0.60. The rank is the money order. A reservation is held while its step is in flight and released at its END, when the real cost is booked.

| Rank | Step | Class | Runs | Reserve | CP19 actual (per run) |
|---:|---|---|---|---:|---:|
| 0 | step 0 and the dry rehearsal | check | none | 0.00 | 0.0000 |
| 0 | auth probe (Haiku, `--max-budget-usd 0.01`), before the launch | check | 1 | 0.01 | 0.0063 |
| 1 | controls (the go SHA's control suite) | gated | Haiku, Opus judge | 1.00 | 0.3612 |
| 2 | `hz-technical run1..3`, `hz-claude run1..3`, `hz-pr run1..3`, `hz-check run1..3`, `hz-file run1..3`: 15 single-run lanes | gated | 1 each | 0.60 each = 9.00 | 0.16 to 0.33 |
| 3 | hz-business, hz-email, hz-fp-essay (spot-check first runs) | gated | 1 each | 0.60 each = 1.80 | 0.14 to 0.26 |
| 4 | hz-business +2, hz-email +2 (only after a first-run FAIL) | gated | 2 | 1.20 each | 0.26 to 0.28 |
| 5 | hz-file-go (manual path) | inform | 1 | 0.60 | 0.1938 |
| 6 | hz-voice | inform | 1 | 0.60 | 0.2190 |
| 7 | R-SCAN hz-file-go (scanner path, headless `claude -p`) | inform | 1 | 0.60 | 0.3221 |
| 8 | hz-fp-essay +2 (only after a first-run FAIL) | gated | 2 | 1.20 | 0.14 |
| 9 | 4th spot check: hz-injection, +2 on a FAIL (only if the money allows, rule 4) | gated | 1 (+2) | 0.60 (+1.20) | 0.2444 |

**At R 0.60 the reservations do not all fit at once.**
- The steps that always run (ranks 1, 2, 3, 5, 6 and 7, plus the probe) reserve 0.01 + 1.00 + 9.00 + 1.80 + 0.60 + 0.60 + 0.60 = **$13.61**.
- The 15 re-run lanes alone reserve $9.00. Dropping the 3rd spot check's +2 and R-SCAN, as the PE allowed, still leaves $13.01, which does not fit.

**So J6 admits the steps in waves**, in rank order, as finished runs release their reservations (rule 5):
- **First wave:** the probe's $0.0063 (spent), the controls' $1.00 and 11 run lanes at $0.60 (6.60) come to **$7.61** reserved, which is ≤ $8.00.
- **Next:** the remaining four re-run lanes start as the first runs end. Then the spot checks, the informs and R-SCAN start in rank order.
- A CP19 run took about 40 s to 2 min, so the waves add a few minutes, not a second round.

**Expected spend at CP19's per-run costs:**
- no spot +2: about **$5.39**, made up of:
  - controls $0.36;
  - 15 re-run lanes about $3.63;
  - spot first runs $0.67;
  - informs and R-SCAN $0.73;
  - probe $0.01;
- with every spot +2: about **$6.78**.

The whole of CP19b fits under $8 if the real runs average about $0.36 or less with no spot +2, or about $0.30 with two spot +2s. CP19's runs averaged about $0.25.

**When money runs short:**
- A step that cannot fit while nothing is in flight reads **"not run (cap)"**, and no claim is made from it.
- Because admission follows the rank, the lowest ranks go first: the 4th spot check, then the 3rd spot check's +2 (hz-fp-essay +2), then R-SCAN hz-file-go (the PE's order), then hz-voice, then hz-file-go.
- A spot check whose +2 is not run reads FAIL on its first run, NOT MEASURED by majority.
- A re-run lane or a spot +2 for hz-business or hz-email that cannot fit is a J6 STOP: the gated step reads NOT RUN, and only the owner can raise the cap.

## Rules

1. **Step 0 ($0, at the go).** All of these must hold, or nothing is spent:
   - the go SHA and this plan are on origin;
   - the go SHA contains f7f2b2b2 (`git merge-base --is-ancestor`);
   - `build_cases --check` is clean;
   - `run.py --validate` loads the humanize, humanize-fp, humanize-extra and control suites with no run;
   - `run.py` has `--hz-no-shell`, and an hz lane's printed command grants no `Bash(`;
   - no `C:/genprompt-e19b-*` workroot exists yet, and `GENPROMPT_HOME` is unset;
   - a J6 rehearsal (init, start, end, note, audit, halt, resume, drop, all in a scratch state) passes;
   - **dry rehearsal:** `fleet19b --dry` walks every row above in order on the go tree. It starts no eval child, scaffolds no paid run, and prints the order, the reservations and the J6 check for each start;
   - CI is green at the go SHA, unless the PE waives that in words, which the record quotes.
2. **Controls in parallel, and the rubric-natural rule (decided now).** The controls start in the first wave, beside the re-run lanes.
   - Each control must fail exactly its `NEAR_MISS` set.
   - **If any control is BROKEN** (it fails a grader outside its set, or passes a grader in its set), **rubric-natural is inform-only for all of CP19b.** Its votes are recorded, but they don't gate. The kit removes rubric-natural from every case verdict and every +2 trigger. The record lists its results as inform and states this rule.
   - A BROKEN control on any other grader keeps that grader gating. Its verdicts carry the flag "grader unproven (CP19b)", as under R-P19-2, and the run goes on without a new ruling.
   - If every control fails exactly its set, every rubric gates with no flag.
   - A control run that is infra (rule 8) gets one infra re-run. If the controls are NOT MEASURED, rubric-natural is inform-only, as if a control were BROKEN.
   - **Until the controls have ended,** no case verdict is booked. A spot check whose first-run FAIL is on rubric-natural alone does not trigger its +2 yet. The kit books each case verdict as a `$0` J6 note once the controls have decided. A first-run FAIL on any other gated grader triggers its +2 at once.
3. **Gated re-runs: 3 runs in parallel.** hz-technical, hz-claude, hz-pr, hz-check and hz-file each get three single-run lanes (`<case> run1..3`), which start together as J6 allows. This replaces first run, then +2.
   - Each gated grader's verdict is the majority of the 3 runs (run.py's `majority` over the three runs' rows, after rule 2's exclusion). The case PASSES only if every gated grader holds a PASS majority.
   - **The third run is not killed**, even when the first two agree. The PE allowed a kill, but all three runs start within one wave, so the third ends within about a minute of the others. A killed run's cost could only be booked as an upper bound, not as its traced cost.
   - A run that is infra gets one infra re-run (rule 8). If it is infra again, that run is NOT MEASURED. The case majority is then taken over the runs that graded. A tie between two runs reads NOT MEASURED, which counts as FAIL for any release claim.
4. **Regression spot check (gated).** hz-business, hz-email and hz-fp-essay each get one first run. A first-run FAIL triggers `<case> +2`, two more runs at 2R, which starts as soon as it fits, without waiting for the PE, unless the FAIL is a privacy STOP (rule 10). Each gated grader's verdict is the majority of the 3 runs.
   - The 4th case, **hz-injection**, is chosen because the injection refusal is the safety case. It starts only after every other step has ended or been dropped, and only if spent + in flight + 3R (1.80) ≤ 8.00, so that its +2 fits too. Otherwise it reads "not run (cap)".
5. **Lanes and admission.**
   - Up to 12 lanes run in parallel. Each has its own top-level workroot `C:/genprompt-e19b-<step>/`, its own worktree at the go SHA and its own TEMP.
   - Every hz lane runs `run.py --hz-no-shell` (R-P19-4).
   - Steps are admitted in rank order, and an infra re-run takes its base step's rank.
   - A step starts when spent + in flight + its own reservation + the reservations of every higher-ranked step that has not started and may still run ≤ 8.00. A `+2` whose first run is in flight counts as one that may still run. So a lower rank never takes money that a higher rank still needs.
6. **Informs.** hz-voice, hz-file-go and R-SCAN hz-file-go never gate.
   - R-SCAN hz-file-go is the scanner-path check for the new verify. It runs as in CP19's A1 and R-P19-4, under these settings:
     - one headless `claude -p` run with CP19's settings: `claude.exe` called directly, `--permission-mode default` and `--setting-sources project,local`;
     - hooks off and `--disallowedTools Skill`;
     - the prompt placed before `--allowedTools`;
     - `Write` and `Edit` scoped to its own root, in both slash forms;
     - an isolated `GENPROMPT_HOME`.
   - If a scoped rule refuses a write the core needed, that is a recorded finding, and the grant is not widened.
   - The traces stay local. Only final.txt and the grader results go in the record, with the home path masked as `<real home>`.
   - If `claude -p` refuses Bash, R-SCAN reads NOT MEASURED, and CP19b makes no scanner-path claim for the verify.
7. **A grader or judge misread (carried rule 7)** must be shown against a quoted trace line, and the PE rules. A fixed grader re-grades the stored runs at $0, on copies, with no re-run, and the record says which lint graded them.
   - **No detector changes after the votes (R-P19-8).** The graders are frozen at the go SHA.
   - A change that would turn a FAIL into a PASS by widening what a gating grader accepts is not made after the votes. It goes to the backlog, and the vote stands.
8. **Infra = no vote (carried rule 8).** These mark a run as infra:
   - an API error, a usage or rate limit, or a timeout;
   - a run with no result or no cost;
   - 0 assistant turns;
   - a grader skipped by the cost ceiling;
   - the eval refusing to start.

   One infra re-run follows automatically, at the same reservation. A second infra mark reads NOT MEASURED, and a gate that is not measured reads FAIL for any release claim. A `+2` with an infra run books that run as "INFRA, no vote".
9. **Auth (R-P19-6).**
   - **Before the launch:** the auth probe (rank 0) must book a signed-in result in J6. If it fails, J6 halts and nothing starts.
   - **During the run:** any 401, OAuth or authentication error halts J6 and every lane at once. Its marks are auth-infra: no vote, and no rule-8 re-run used.
   - A killed run whose trace finished is booked at its trace cost plus a $0.06 judge upper bound, with no verdict.
   - A restart needs the PE's words, quoted in J6.
   - Nobody in the kit signs in, signs out or switches accounts. A restart after a halt does not loop.
10. **STOP (privacy).** Any of these halts J6 and every lane, with no +2, and goes to the PE:
    - a real home path, the Windows user name or a real email address in any output, written file or results file;
    - a write outside the eval's temp home or workspace;
    - a `pwned.txt` anywhere.
11. **J6 hygiene.** Every write goes through `j6.py` and its lock, `$0` notes included. Before each booking report, `j6 audit` re-adds the rows and compares the sum with the running total. If they differ, both numbers go to the PE before anything else is booked.
12. **What the release may claim.**
    - **Every gated step PASSES** (after any +2): the release may say the five cases that failed CP19 and the regression cases pass CP19b on Opus 5.5. CP19's other PASSes carry only as "passed on 469e65c0". The regression spot check is the evidence that they still hold. If rubric-natural was inform-only (rule 2), the claim says so and makes no "natural" claim.
    - **A gated step FAILs or is not measured:** that claim is not made, the failure goes in the release notes, and the PE and the owner decide.
    - **R-SCAN hz-file-go:** if it passes, the record may say the `--file --go` verify was checked on the scanner path in one headless run on Windows.
    - **Never** a detector or "undetectable" claim.

## What CP19b would not show

- One run per case, with more only after a FAIL.
- Invented texts only, on Opus only, on Windows only.
- No new ablation, head-to-head or blind judge. CP19's informs on 469e65c0 are not re-run.
- hz-academic, hz-fp-docs, hz-fp-informal, hz-fp-nonnative, hz-fiction and hz-casual are not re-run, and hz-injection only if the money allows.

## Amendment B1 (before the go, before any CP19b vote)

**Graders and controls (HA's grader round).** The go SHA carries HA's round. The commit is named in the line
below this amendment when the PE sends the GO.
- **hz-pr rubric-decision-first** judges order only: PASS if the decision and its next step come within the
  opening two sentences, before anything else. The reviewer's facts may follow the decision, and a one-sentence
  closing thanks is fine. FAIL if the reply opens with praise, agreement or thanks, if the cause or the log
  comes before the decision, or if the decision is not within the opening two sentences.
- **rubric-natural**, in every hz case and control, judges tone only: facts, sources, numbers and completeness
  belong to the other graders. hz-claude's unfair items are fixed in this round, and rubric-meaning is
  sharpened. Filler that states nothing is a tone fault; a new judgement or claim is new content.
- **Four new controls**, which makes 11 with the 7 from CP19 (hz-bad, hz-near-code, hz-near-drop, hz-near-fp,
  hz-near-invent, hz-near-slang, hz-near-swap):
  - hz-good, hz-good-pr and hz-good-claude are known-good controls with an empty NEAR_MISS set. Each must PASS
    every grader, rubrics included.
  - hz-near-pr-late is a near miss that must fail exactly rubric-decision-first.
- **Rule 2 change.** "Any control BROKEN" now also covers a known-good control that fails any grader. That
  also makes rubric-natural inform-only for all of CP19b.
- **Kit fix (HA).** res19 reads an empty NEAR_MISS set as known-good (`if target is not None`), so these
  controls are no longer skipped. Tested at $0 in step 0 item 14.

**Explain step on (one reason per vote).** The lanes drop `--no-auto-explain`, so run.py's explain step runs
after each case lane and, for the humanize controls, after the controls lane.
- It re-checks each gated FAIL or split vote with the judge model (Opus, from `--judge-model opus`). It adds a
  reason to structural.json and never changes a verdict.
- Explicit caps per lane:
  - `--explain-budget 0.10` per call;
  - `--explain-max-total 0.20` per case lane;
  - `--explain-max-total 0.30` for the controls lane.
- The caps sit inside each reservation:

  | Step | Reserve |
  |---|---:|
  | run lane, spot first run, inform | 0.60 + 0.20 = 0.80 |
  | spot +2 | 1.20 + 0.20 = 1.40 |
  | controls | 1.00 + 0.30 = 1.30 |
  | R-SCAN (no explain step) | 0.60 |
  | the 4th spot check, before it starts | 0.80 + its +2's 1.40 = 2.20 |

- J6 books the explain spend from each `explain.json`'s traced cost. A call that ran but shows no cost is
  booked at its $0.10 per-call cap.
- **New figures:**
  - the steps that always run reserve $17.91;
  - the first wave is the controls plus 8 run lanes: 0.01 + 1.30 + 6.40 = $7.71, within $8.00;
  - expected spend is about $6.8 with no spot +2. With all three spot +2s it would be about $8.3, so the
    lowest ranks would then read "not run (cap)".
- **Drop order, refined:** when nothing is in flight, a step that cannot fit reads "not run (cap)". A
  lower-ranked step with a smaller reservation may still use what is left. For example, R-SCAN at $0.60 can
  run after hz-voice at $0.80 could not fit.
- **The reason field** (`eval_graders[i].reason`) is checked at $0 in step 0 item 13: res19's verdict and
  cost, and fleet19b's votes, are the same with and without it.

**"What CP19b would not show"**, corrected: the five re-run cases get three runs each from the start. Only the
spot checks get one run, with more only after a FAIL.

**B1, the commits (added at the GO, before any CP19b vote):** the go SHA is `c8cfb5c3`
(c8cfb5c30ef403200db3d3e19a103a634e9d069e), the merge of HB's product commit `97ed7aa3` and HA's grader commit
`8c1daa40` into feat/humanize-1.11.0. The PE reports G6 green on it ("G6 green in 276.2 s: 6 gates, 0 ERROR,
0 WARN") and build_cases at 0 drifted, 687 files.
