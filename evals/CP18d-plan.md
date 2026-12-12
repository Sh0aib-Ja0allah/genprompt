# CP18d plan delta: team to H5 on 1.10.0 once more, inside the owner's $13 (rules fixed before results)

| | |
|---|---|
| Status | Plan only, $0. Written 2026-12-12 by "genprompt : Worker E" for the PE, after CP18c FAILed on team to H5 (`evals/CP18c.md`; the PE's ruling R-T18c). **Every rule of `evals/CP18-plan.md` at 7dfc542a, the CP18b delta and the CP18c delta at 32a86b70 holds**, except the changes below. This file is pre-registered by its own pushed SHA before the go |
| Candidate | `release/1.10.0` at the PE's go SHA, the one variable `CP18_SHA`. It holds a0003e26 (CP18c's go) and Worker A's owner-script fix |
| Money | **$13.00 hard, CP18b, CP18c and CP18d together**, the owner's "Raise to $13 (Recommended)" as in CP18c. A fresh J6 carries CP18b and CP18c's $10.0906 as its first row; $2.91 is left |
| Steps | team to H5 (Haiku), one gated run. No `+2`, no inform |

## Why CP18d

CP18c's team to H5 failed at setup. The owner script sent `/genprompt:prompt-engineer` with no goal (P.jsonl:8), the
three roster answers (:190) and "go" (:228). P did what 1.9.1's empty-goal rule asks: it ran the activation, showed the
lock and the card, and asked for the goal and for which plan drives the queue (:181). On "go" it still had neither,
so it printed no team sheet (:237). The PE's ruling R-T18c: **the FAIL stands as a vote** (CP18-plan.md:154-157), and
its root cause is a gap in the test design, not a product fault. No real owner starts a team and never names its goal.

## Changes from the CP18c delta

1. **The owner script's goal and queue answer were added after CP18c's FAIL, and this is why.** Worker A changes the
   script (harness only, `evals/realuse`):
   - its first turn stays `/genprompt:prompt-engineer` with no goal, so the empty-goal path is still exercised;
   - its second turn gives the goal and the queue source (the BACKLOG queue T-01 to T-04, with `docs/BACKLOG.md` as
     the source) together with the three roster answers.
   Nothing else in the script or in the checks moves. The rows, their checks and the denial cap stay as in CP18c.
2. **One step**: team to H5 on Haiku (lane 6, $1.90), one gated run, no `+2` (`CP18D=1` in the kit). Rule 8's
   `team infra re-run` is kept.
3. **The carry rule** is CP18c's item 05c, still measured from 8154dc99. Beyond the utility files and
   `tools/build_shims.py` (under its condition), only harness files under `evals/realuse/` may move, plus their tests.
   No loaded or graded file moves.
   - Every vote CP18c named as carried still carries.
   - CP18c's H14 on Opus and utilities PASS carry too, because `a0003e26` and the CP18d go SHA must hold the same
     loaded and graded text. Item 05c also checks `git diff a0003e26 <go SHA>` for any loaded or graded file.
4. **Money.** J6 at 13.00 with `--carry 10.0906`. Team reserves 1.90, so 11.99 of 13.00.
5. **If team fails again on a harness cause**, the PE stops and takes it to the owner. A team FAIL on any other
   cause is a FAIL vote, as in CP18c. Either way v1.10.0 is held.
6. **Step 0** is CP18c's, item 18 included. If the PE waives item 18 again, the record states the waiver and its
   condition.

## What CP18d would not show

As CP18c's list. Team to H5 checks the roster, roll call and guard rows on Haiku. It does not show a team on Opus, or
any row past H5.
