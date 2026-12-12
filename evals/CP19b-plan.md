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

Steps start in this order, as J6 allows. Each row's reservation is held while the step is in flight and released at its END, when its real cost is booked.

| # | Step | Class | Runs | Reserve | CP19 actual |
|---:|---|---|---|---:|---:|
| 0 | step 0 and the dry rehearsal | check | none | 0.00 | 0.0000 |
| 1 | auth probe (Haiku, `--max-budget-usd 0.01`) | check | 1 | 0.01 | 0.0063 |
| 2 | controls (the go SHA's control suite) | gated | Haiku, Opus judge | 1.00 | 0.3612 |
| 3 | hz-technical, hz-claude, hz-pr, hz-check, hz-file (first runs) | gated | 1 each | 0.60 each = 3.00 | 1.1870 |
| 4 | hz-business, hz-email, hz-fp-essay (regression first runs) | gated | 1 each | 0.60 each = 1.80 | 0.6660 |
| 5 | `<case> +2` (only after a first-run FAIL of a step 3 or 4 case) | gated | 2 | 1.20 each | 0.3315 to 0.6609 |
| 6 | R-SCAN hz-file-go (scanner path, headless `claude -p`) | inform | 1 | 0.60 | 0.3221 |
| 7 | hz-file-go (manual path) | inform | 1 | 0.60 | 0.1938 |
| 8 | hz-voice | inform | 1 | 0.60 | 0.2190 |
| 9 | 4th regression: hz-injection (only if the money allows, rule 4) | gated | 1, +2 on a FAIL | 0.60 (+1.20) | 0.2444 |

**Reservation total**, every step that always runs (rows 1 to 4 and 6 to 8): 0.01 + 1.00 + 3.00 + 1.80 + 0.60 + 0.60 + 0.60 = **$7.61**, which is ≤ $8.00.
- The +2s (row 5) and the 4th regression (row 9) are not in that total. They fit only as finished steps release their reservations: CP19's first runs cost $0.14 to $0.32 against a $0.60 reserve.
- **Expected at CP19's costs** (`CP19 actual` column):
  - no +2: about $2.96;
  - a +2 for all five re-run cases: about $5.39;
  - a +2 for all eight gated cases: about $6.8.
- Whatever cannot fit reads **"not run (cap)"**, and no claim is made from it. The cap is never raised without the owner.
- **Money order when money is tight:** gated first runs, then +2s, then R-SCAN hz-file-go, then hz-file-go, then hz-voice, then the 4th regression.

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
2. **Controls first, and the rubric-natural rule (decided now).** The controls run first and alone, after the auth probe. Nothing else starts until they have ended.
   - Each control must fail exactly its `NEAR_MISS` set.
   - **If any control is BROKEN** (it fails a grader outside its set, or passes a grader in its set), **rubric-natural is inform-only for all of CP19b.** The kit removes it from every gated verdict and from every +2 trigger before it reads a first run. The record lists its results as inform and states this rule.
   - A BROKEN control on any other grader keeps that grader gating. Its verdicts carry the flag "grader unproven (CP19b)", as under R-P19-2, and the run goes on without a new ruling.
   - If every control fails exactly its set, every rubric gates with no flag.
   - A control run that is infra (rule 8) gets one infra re-run. If the controls are NOT MEASURED, rubric-natural is inform-only, as if a control were BROKEN.
3. **Gated re-runs.** hz-technical, hz-claude, hz-pr, hz-check and hz-file each get a first run. A first-run FAIL triggers `<case> +2`: two more runs at 2R. The +2 starts as soon as it fits, without waiting for the PE, unless the FAIL is a privacy STOP (rule 9). Each gated grader's verdict is the majority of the 3 runs (run.py's `majority`, after rule 2's exclusion).
4. **Regression spot check (gated).** hz-business, hz-email and hz-fp-essay each get one first run, with a +2 on a FAIL, as in rule 3. They start after the controls, beside the re-runs.
   - The 4th case, **hz-injection**, is chosen because the injection refusal is the safety case. It starts only after every other step has ended or been dropped, and only if spent + in flight + 3R (1.80) ≤ 8.00, so that its +2 fits too. Otherwise it reads "not run (cap)".
5. **Lanes.**
   - Up to 10 lanes run in parallel, each with its own top-level workroot `C:/genprompt-e19b-<step>/`, its own worktree at the go SHA and its own TEMP.
   - Every hz lane runs `run.py --hz-no-shell` (R-P19-4).
   - A pending +2 goes ahead of every inform not yet started.
   - While a gated first run is unfinished, an inform starts only if it leaves 2R free for a +2.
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
   - **Before the launch:** the auth probe (row 1) must book a signed-in result in J6. If it fails, J6 halts and nothing starts.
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
