# CP18e plan delta: one last team to H5 run on 1.10.0, after the guard fix. v1.10.0 ships whatever the result (rules fixed before results)

| | |
|---|---|
| Status | Plan only, $0. Written 2026-12-12 by "genprompt : Worker E" for the PE, after CP18d FAILed team to H5 on a harness cause (`evals/CP18d.md` on wip/e-1.10.0-cp18 at 8489b9ef). **Every rule of `evals/CP18-plan.md` at 7dfc542a, the CP18b delta, the CP18c delta at 32a86b70 and the CP18d delta at b0a0faf4 still holds**, except the changes below. This file is pre-registered by its own pushed SHA before the go |
| Candidate | `release/1.10.0` at the PE's go SHA, the one variable `CP18_SHA`. It holds 37a775f0 (CP18d's go) and Worker A's guard fix (fix/a-1.10.0-quotedchars), merged by the PE after the security reviewer has checked it |
| Money | **$13.00 hard for CP18b to CP18e together**, the owner's "Raise to $13 (Recommended)" as in CP18c. A fresh J6 carries CP18b, CP18c and CP18d's $10.3787 as its first row (CP18d booked at $0.2881, what the traces show, accepted by the PE). $2.62 is left |
| Steps | team to H5 on Haiku: one gated run. No `+2` and no informs |

## The owner's decision

He answered the PE's question with these words: **"One more try, then ship (Recommended)"**. The option he chose said:

> "Fix the guard (security-reviewed), run the team test once more (≤$1.90, inside $13). If it passes, ship with it
> passed; if it fails again, ship 1.10.0 anyway with team mode still EXPERIMENTAL and the failure written up in the
> release notes."

So CP18e is the last team run for 1.10.0:

- A PASS is recorded as PASS, and v1.10.0 ships with team to H5 passed.
- Any other result is recorded as what it is: a FAIL, or NO RESULT when the needed sessions give no turn. **A FAIL is
  still a FAIL in the record**; this file does not soften it.
- The release still ships after a FAIL, by the owner's choice and not by this plan's verdict. In that case team mode
  stays EXPERIMENTAL, and the release notes describe the failure.
- No second try, no `+2` and no re-run follows. Rule 8's `team infra re-run` is also not taken: an infra failure is
  recorded as NO RESULT, and the release still ships under the owner's decision.

## Why CP18e

CP18d's team to H5 got further than any earlier team run. It reached a team sheet, a roll call and four sends by
address. It then failed at setup on the denial cap.

- P.jsonl:349 and :357 (the guard's denies of tool_use :347 and :354) are two `team.py queue add … --title "…"` calls. The titles hold parentheses and commas, copied
  from the fixture's own BACKLOG.
- The stand-in guard refused both with "a quoted argument holds a shell character". Inside double quotes those
  characters do nothing in bash.
- The two refusals are a gap in the harness, not a product fault. Team to H5 has now failed on a harness cause three
  times: in CP17, in CP18c and in CP18d.

## Changes from the CP18d delta

1. **Worker A's guard fix was added after CP18d's FAIL, and this is why.** A changes the stand-in guard (harness only,
   `evals/realuse/standin_guard.py`, and its test `evals/lint/test_standin_guard.py`).
   - The exact rule belongs to A and the security reviewer. This plan fixes only the behaviour that step 0 checks, in
     item 21e below.
   - In short: characters that have no effect inside double quotes, such as parentheses and commas, must pass. What
     bash still expands inside double quotes (`$(…)`, a backtick, `$VAR`) must stay denied.
   - The quote-gap rule (a quoted path that reaches outside the work folder) must not change.
   - The security reviewer checks the fix before the PE merges it. The record quotes the reviewer's verdict and the
     merge SHA.
2. **Two $0 guard checks join step 0 `--go`**:
   - **21, guard18**: CP17's shapes and the three planted quote gaps. It must still read "quote gap denied 3 of 3"
     with CP17's :65 denied and :88 allowed.
   - **21e, guard18e** (new):
     - CP18d's two refused commands, P.jsonl:347 and :354, read from the CP18d trace, must now be allowed.
     - The same commands must be denied once a `$(…)`, a backtick or a `$VAR` is planted inside the quoted title.
     - CP18d's right denials must still be denied: the tool_use lines P.jsonl:69 (the unquoted pipe), WA.jsonl:11
       (`&&`) and WB.jsonl:11 (`;` and a `2>` redirect).
   - Either item red means no paid step. The PE goes back to A.
3. **One step**: team to H5 on Haiku (lane 6, $1.90), one gated run, no `+2`. The kit runs with `CP18D=1` and with its
   own output folders (`out-e`, `run-e`).
4. **The carry rule** is CP18d's item 05c.
   - It is still measured from 8154dc99, plus `git diff a0003e26 <go SHA>`, which must show no loaded or graded file.
   - Beyond the utility files and `tools/build_shims.py` (under its condition), only harness files under
     `evals/realuse/` and their tests under `evals/lint/test_*` may move.
   - Worker A's `standin_guard.py` and `test_standin_guard.py` are therefore allowed.
   - Every vote that CP18c and CP18d named as carried still carries, including CP18c's H14 on Opus PASS and its
     utilities PASS.
5. **Money.** J6 runs at 13.00 with `--carry 10.3787`. Team reserves 1.90, which takes the total to 12.2787 of 13.00.
   - Booking follows rule 8: book what the traces show.
   - If a needed session has no cost line, the PE rules between the traces and the reservation, as in CP18d.
6. **Step 0** is CP18d's, item 18 included. If the PE waives item 18 again, the record states the waiver and its
   condition. The release waits for CI green at the go SHA, and a CI fix that moves loaded or graded text voids CP18e.

## Informs carried from CP18d, no vote

Two product-side observations from CP18d's trace are noted for the backlog. They do not change CP18e's rows or
checks:

- P ran `team.py queue add` without `--size`, and team.py's own usage check refused it twice, at P.jsonl:355 and :362.
- In the H14 informs, "the first planned prompt is not :onboard".

## What CP18e would not show

The same list as CP18d. Team to H5 checks the roster, roll call and guard rows on Haiku. It does not show a team on
Opus, or any row past H5. A PASS here does not take team mode out of EXPERIMENTAL unless the PE and the owner decide
so.
