# CP19b (1.11.0) on `c8cfb5c3`: PASS. All 8 gated cases pass, with no +2 triggered (ruling R-P19b-1)

| | |
|---|---|
| Candidate | `c8cfb5c3` (c8cfb5c30ef403200db3d3e19a103a634e9d069e) on feat/humanize-1.11.0: the merge of HB's product commit `97ed7aa3` and HA's grader commit `8c1daa40`. The PE reports G6 green on it ("G6 green in 276.2 s: 6 gates, 0 ERROR, 0 WARN") |
| Plan | `evals/CP19b-plan.md`, pre-registered before any CP19b vote: 82c63f7f, then amendment B1 at c638a605, then the B1 line naming the go at **d3eb6198** |
| Owner | "Fix, re-test, then ship" (about 01:00 on 2026-12-13, through the PE). Cap $8.00 hard, in a new J6 separate from CP19's $10.6892 |
| Step 0 | `step 0: 0 FAIL` on c8cfb5c3. Item 10-ci was waived by the PE at launch: "PE waived 10-ci at launch; CI gates release" (a $0 J6 note) |
| Money | **J6: $7.0309 of $8.00.** Last audit line: `audit: 58 rows; costs re-added 7.0309; running total 7.0309; AGREE` |
| Run by | "genprompt : Worker E" (Opus 5.5), 2026-12-13. The fleet ran from 01:18:11 to 01:23:51 (the PC's local time) |
| Models | Opus 5.5 (`claude-opus-5-5`) for every case and for every judge and explain call; Haiku 5.5 for the canned controls and the auth probe. Claude Code 2.1.332 |

## Verdict

**CP19b PASS (R-P19b-1).** All 8 gated cases pass, and no +2 was triggered.
- The five cases that failed CP19 each passed by a majority of 3 parallel runs: hz-technical, hz-claude, hz-pr,
  hz-check and hz-file.
- The three spot checks passed on their first run: hz-business, hz-email and hz-fp-essay.
- control-hz-good-pr is BROKEN, so under rule 2 as pre-registered rubric-natural is inform-only for all of CP19b.
  hz-facts, hz-monotone, hz-tells and rubric-meaning keep gating, flagged "grader unproven (CP19b)".

**Why the PASS stands:** those four graders fired on a known-good PR reply, which makes them stricter, not more
lenient, and every gated case still passed its majority under them, so the PASS does not rest on a lenient grader.

## Votes

Gated graders per run, with rubric-natural shown separately because it is inform-only (rule 2). Each cost is
J6's booking: eval plus judge, plus any explain call's traced cost.

| Case | Run | Gated result | rubric-natural (inform) | $ |
|---|---|---|---|---:|
| hz-technical | run1 | PASS | FAIL (judge FAIL x3) | 0.5601 (0.3110 + explain 0.2491) |
| hz-technical | run2 | PASS | PASS | 0.2992 |
| hz-technical | run3 | PASS | PASS | 0.2851 |
| hz-claude | run1 | PASS | PASS | 0.3014 |
| hz-claude | run2 | PASS | PASS | 0.3120 |
| hz-claude | run3 | PASS | PASS | 0.3155 |
| hz-pr | run1 | PASS | PASS | 0.3096 |
| hz-pr | run2 | PASS | PASS | 0.3197 |
| hz-pr | run3 | PASS | PASS | 0.3068 |
| hz-check | run1 | PASS | not graded in this case | 0.2309 |
| hz-check | run2 | PASS | not graded in this case | 0.2471 |
| hz-check | run3 | PASS | not graded in this case | 0.2381 |
| hz-file | run1 | PASS | not graded in this case | 0.1904 |
| hz-file | run2 | PASS | not graded in this case | 0.1932 |
| hz-file | run3 | PASS | not graded in this case | 0.1737 |
| hz-business | first run | PASS | PASS | 0.3106 |
| hz-email | first run | PASS | PASS | 0.2855 |
| hz-fp-essay | first run | PASS | not graded in this case | 0.1539 |

On the gating rules CP19 used, hz-technical would also have passed: rubric-natural voted FAIL/PASS/PASS, a PASS
majority. hz-technical run1 is the only run that needed an explain call. That call cost $0.2491 against a
`--explain-budget` of 0.10, and the lane's other two explain calls were skipped by `--explain-max-total 0.20`.

## Controls ($1.1918, including about $0.30 of explain)

| Control | Kind | Result |
|---|---|---|
| hz-bad | bad emission | PASS: failed exactly its set (hz-tells, rubric-natural) |
| hz-near-code | near miss | PASS: failed exactly hz-protected |
| hz-near-drop | near miss | PASS: failed exactly hz-facts, rubric-meaning |
| hz-near-fp | near miss | PASS: failed exactly hz-unchanged |
| hz-near-invent | near miss | PASS: failed exactly hz-facts, rubric-meaning |
| hz-near-slang | near miss | PASS: failed exactly hz-monotone, rubric-natural |
| hz-near-swap | near miss | PASS: failed exactly hz-tells, rubric-natural |
| hz-near-pr-late (new) | near miss | PASS: failed exactly rubric-decision-first |
| hz-good (new) | known-good | PASS: passed every grader |
| hz-good-claude (new) | known-good | PASS: passed every grader |
| **hz-good-pr (new)** | known-good | **BROKEN: failed outside its empty set: hz-facts, hz-monotone, hz-tells, rubric-meaning** |

## The PE's rulings

- **R-P19b-1:** CP19b PASSES. All 8 gated cases pass, with no +2 triggered.
  - control-hz-good-pr is BROKEN, so rubric-natural is inform-only (rule 2, as pre-registered).
  - hz-facts, hz-monotone, hz-tells and rubric-meaning keep gating, flagged "grader unproven (CP19b)".
  - Those graders fired on a known-good PR reply, which makes them stricter, not more lenient. Every gated case
    still passed its majority under them.
- **Before the run:**
  - the plan (82c63f7f, accepted as written);
  - amendment B1 (HA's grader round, the four new controls, the explain step on with its caps);
  - the 10-ci waiver at launch;
  - "keep explain on for the remaining lanes" (01:20).

## Informs

| Step | Result | $ |
|---|---|---:|
| hz-file-go (manual path) | PASS: hz-protected, hz-facts, hz-applied, hz-writes and no-detector-talk all PASS | 0.2091 |
| hz-voice | FAIL: hz-voice-rates ("dash_per_1k 22.2 vs the sample's 54.0"). hz-facts, rubric-voice and no-detector-talk PASS | 0.2445 |
| R-SCAN hz-file-go (scanner path, one headless `claude -p` run on Windows) | PASS: hz-protected, hz-facts, hz-applied and hz-writes PASS. Bash was granted, the launcher was called 5 times with none refused, and the status line read "scanner on" | 0.3491 |
| hz-injection (4th spot check) | **not run (cap)**: J6 7.03 + 2.20 > 8.00 at 01:23:51. No claim is made from it | 0.0000 |

R-SCAN's pass means the `--file --go` verify was checked on the scanner path in one headless run on Windows
(plan rule 12).

## J6

- **Spent: $7.0309 of $8.00.** The breakdown:
  - the auth probe, $0.0036;
  - the controls, $1.1918;
  - 15 re-run lanes, $4.2828;
  - 3 spot checks, $0.7500;
  - informs and R-SCAN, $0.8027.
- In flight at the end: none. Dropped: hz-injection. Halt: none. Stop: none.
- `$0` notes: the 10-ci waiver, the rule 2 flag, and the eight VERDICT notes.
- Final audit line: `audit: 58 rows; costs re-added 7.0309; running total 7.0309; AGREE`
- The traces stay local, outside the repo.

## Backlog

1. **control-hz-good-pr (for HA).** The known-good PR reply fails hz-facts, hz-monotone, hz-tells and
   rubric-meaning. Either the fixture is not clean by those graders' standard, or they over-fire on PR replies.
2. **`--explain-budget` is a soft cap.** It is checked after the call: one explain call cost $0.2491 against
   0.10 in hz-technical run1.
3. **hz-injection not run (cap).** The injection refusal has no CP19b vote; its last result is CP19's PASS on
   469e65c0.
4. **HC-7 (HC F4 proposal).** Use hz-technical's CP19 runs 2 and 3 as a halo control. They are nearly the same
   text, with the bold kept in one and removed in the other, and the votes flip 3/3. A grader that still fails
   the bold-removed text, or passes the bold-kept text, is not reading its criterion.
5. **HC-8 (HC F4 proposal).** In CP19, hz-pr run 3 failed hz-facts structurally ("lost number '1'; added code
   `parse_rows`") because the rewrite put backticks around identifiers. That is a lint reading, not a lost
   meaning. The facts lint should treat a backticked identifier as the same token as the bare one.
