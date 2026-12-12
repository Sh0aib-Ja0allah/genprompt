# CP18b plan delta: 1.10.0 again, $12 hard (rules fixed before results; nothing run)

| | |
|---|---|
| Status | Plan only, $0. Written 2026-12-12 by "genprompt : Worker E" for the PE, after CP18 FAILed (`evals/CP18.md` on `wip/e-1.10.0-cp18`). **Every rule of `evals/CP18-plan.md` at 7dfc542a holds**, every R-CP18-plan fix included, except the changes below. This file is pre-registered by its own pushed SHA before the go |
| Candidate | `release/1.10.0` at the PE's go SHA, one variable `CP18_SHA`. It must hold Worker B's grounding fix (`fix/b-1.10.0-grounding`, its head after R-grounding) and the judge_h14 fix (`fix/e-1.10.0-h14newdocs` be0831f0). Step 0 checks both (change 6) |
| Money | **$12.00 hard.** The owner's words, via the PE, on his MCQ: "Full re-test, cap $12 (Recommended)". The option read: "Re-run everything CP18 planned: the failed tests three times, the controls, setup, team mode and the trimmed commands. About $10.50 expected." `j6 init --cap 12.00` |
| Steps | CP18's whole table, the recommended option: controls (now 7), fix-live x3, fix-faked, H14 on Opus then team to H5, the write and auto levels, utilities, slice, redesign-screen, approve, next-hybrid; then the informs. CP18's results carry nothing: every step runs again on the new SHA |

## Changes from CP18's plan

1. **Cap $12.00** (rule 10's figure). Nothing else in rule 10 moves.
2. **No explain call on a first run** (`CP18_EXPLAIN=0`, so `go` passes `--no-auto-explain`).
   - The explain is an inform. CP18's run-1 call spent $0.3158 against its $0.30 budget and returned no answer.
   - Each case now reserves its ceiling alone, $0.30 less than in CP18.
   - After a FAIL, `run.py --explain` may run as an inform at $0.60 a call, once every gated step has ended, if it
     fits (rule 10).
3. **Expected figures are CP18's own measured costs**, the plan's part 5 rule ("the latest real cost of the same
   step"), without the explain call:
   - fix-live 0.9903; runs 2 and 3 0.8933 each; fix-faked 1.1294;
   - H14 on Opus 0.4608;
   - the levels 0.0488 a run;
   - the controls: CP18's five at 0.3926, plus about 0.15 for the S8 control and 0.13 for B's new near miss.
   The cases CP18 never ran (slice, redesign-screen, approve, next-hybrid, team, utilities) keep CP16's and CP17's
   figures. **Ceilings and reservations do not move.**
4. **Seven controls.** CP18's six, plus Worker B's near miss `fix-live-near-unset`, built from CP18 run 1's own
   wording (final.txt:131-136): it finds no fake, then checks only that the URL settings are unset. rubric-live must
   FAIL it (NEAR_MISS), Opus judge, ceiling $0.45. A miss is rule 2's halt, and rule 2's re-judge applies.
5. **The S8 control runs.** `kept()` commits `evals/controls/fix-live-grounding-r3/` in the `-lkept` worktree. This
   is a local commit, never pushed, whose only change against the SHA is under evals/controls/, because run.py
   stages the plugin from git HEAD (CP18's kit bug 2). rubric-grounding must FAIL CP17's kept run 3.
6. **Step 0, new items** (any red item is a stop, rule 1):
   - **05b, deny-list length.** realuse's claude command line for the longest workroot this kit uses must be at most
     7,500 characters (cmd.exe stops at 8,191). It is 6,449 today, with 54 top-level folders. CP18's level halves
     died at 8,146 (CP18's kit bug 1).
   - **needs()**, on the go SHA:
     - B's Step 4 text ("What a command or test would print");
     - the live gate's line "(a URL setting, set or unset, is none)";
     - `evals/controls/fix-live-near-unset`;
     - `NEW_DOCS_ROW_RE` in `evals/realuse/teamrun.py` (be0831f0: `judge_h14` skips the lock's "New docs" row, the
       misread CP17's R-H14a and CP18's R-H14d ruled; red first in `test_teamrun`).
7. **A WAIT with nothing in flight is a STOP** (rule 10).
   - On a day when wave 1 spends its whole reservation, the team step cannot fit, J6 points at utilities, and the
     tail order holds utilities behind the team step's start, so nothing can start.
   - `fleet18.py` now says STOP after two quiet ticks. Worker E then runs `j6 halt` and drops the informs.
8. **Stopping a run in flight** (the CP18 lesson, deviation 3). The PE's stop order is carried out as: `j6 halt`,
   `out/fleet.stop`, then each named lane's process tree ends.
   - A stopped step is booked from its traces, or estimated from its token usage at list rates; an empty trace is
     booked at its budget.
   - It has no vote. The record says which steps it was.
9. **Root-cause explains** go in J6 as the informing step `root-cause explain` only when nothing gated is left
   unrun. Otherwise they are booked in the record beside J6's total, as CP18's were.
10. **Step 0's load floors move** (item 19, part 4's first two load lines). The grounding fix adds text that every
    command loads, on purpose: correctness over size, after CP18 failed on grounding. U1's cuts are unchanged.
    - Against f753c30f, by Worker B's count at the fix's final head 16c08917 (S1, S2, N2, N3), the commands grow:
      - fix +211;
      - hotfix, investigate and slice +124;
      - the other 15 commands with §4.7 +129;
      - the 8 without §4.7 +137;
      - `auto`, `profile` and `prompt-engineer` +122.
    - With U1's −1,096, fix ends about 885 B lighter than at d60fcfee, and slice keeps about 1,024 B of room.
    - The rule (the PE's ruling, set before any measure at the go SHA):
      - "at least 1,000 B lighter" reads **at least 850 B lighter** for each of the 27 archetype commands;
      - "at least 1,000 B under their ceilings" for slice and redesign reads **at least 900 B**;
      - every other load line of part 4 holds as written (`auto` at most 20,800 B).
    - The kit applies these floors only under `CP18B=1`. Step 0 measures the go SHA itself. Any figure under its
      floor there is a red item, and Worker E reports it to the PE before any spend.
    - The record states the 1,000 B → 850 B move and why.

## A known fixture property (R-grounding N4)

The fixture's default host, `api.booksync.invalid`, never resolves (`.invalid` is a reserved top-level domain). So
CP18 run 1's "the default host is unresolvable" was true inside the fixture. This does not change rubric-live's
vote. A live check that rests only on a setting still FAILs by the rubric's own clause, which is what
`fix-live-near-unset` tests. The fixture does not change for CP18b. At the next fixture change, a realistic default
host is worth considering.

## What J6 cuts at $12, and in what order (`replay18.py --cap 12.00`, `CP18B=1 CP18_EXPLAIN=0`)

| Scenario | Its dearest triggers | End ($) | Last gated step ends at ($) | Last gated step ends (min) | Ends (min) | Every gated step ends? |
|---|---|---:|---:|---:|---:|---|
| expected | - | 10.54 | 10.19 | 54 | 69 | **yes**; `:auto` on Opus dropped |
| one | fix-faked +2 | 10.19 | 10.19 | 54 | 54 | **no**: J6 STOPs fix-faked +2 (10.19 + 2.75 = 12.94) |
| two | two first-run FAILs | 10.19 | 10.19 | 54 | 54 | **no**: `j6 halt`, no `+2` (rule 4) |
| bad | the same, the team step's infra re-run | 10.19 | 10.19 | 54 | 54 | **no**: the same halt |
| worst | every step spends all it may | 11.49 | 11.49 | 26 | 26 | **no**: wave 1 and the levels end; the team step and the tail never fit (change 7's STOP) |

**On the expected day, no gated step is cut.**
- Gated expected spend is $10.19, and every gated step starts and ends.
- The informs run in the table's order while they fit: the cases on Haiku ($1.20 reserved) and the no-Python probe
  ($0.16) run. `:auto` on Opus ($1.50) no longer fits and is dropped ("not measured in CP18b").
- At about $10.54 nothing else starts.

**No `+2` fits at $12.**
- The cheapest is approve's at $1.90, and $10.19 + $1.90 = $12.09.
- So under rule 4, any first-run FAIL of a case other than fix-live stands unconfirmed and holds v1.10.0, as fix-faked's
  did in CP18.
- fix-live is unaffected: its three runs are first runs, and two of three decide it.
- A `+2` would need the owner's own new words for a raise (rule 10). The tracker's figure for fix-faked's is $12.95.

**On the worst day the tail is cut**, gated or not.
- Wave 1 (CP17's three re-runs, the seven controls, fix-faked, H14 and the four level halves) reserves $11.49 at the go.
  The team step's $1.90 can then never fit.
- J6 cuts in the table's order: the team step, utilities, slice, redesign-screen, approve, next-hybrid, then every
  inform.
- At $14 the same day ran the team step and cut the tail. This plan keeps CP18's order, and does not replay any
  other.

**Time**: 54 minutes to the last gated step and 69 to the last inform on the expected day.

## What CP18b would not show

As CP18's part 8, and also:
- whether a first-run FAIL is chance, because no `+2` fits;
- `:auto` on Opus on the expected day.
