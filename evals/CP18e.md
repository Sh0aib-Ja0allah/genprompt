# CP18e (1.10.0) on `25f9d181`: FAIL on team to H5 at H5 and N2, both on the product side. 1.10.0 ships with team mode EXPERIMENTAL, by the owner's decision

| | |
|---|---|
| Candidate | `25f9d181` (25f9d181281ef7e2225a2daa105594a4f96d3a7e) on release/1.10.0. It is the PE's merge of Worker A's guard fix `fix/a-1.10.0-quotedchars` at 249ccc35 (built on 37a775f0) and has the same tree as 249ccc35 (a6f4ad81) |
| Plan | `evals/CP18-plan.md` at 7dfc542a, the CP18b, CP18c and CP18d deltas, and the CP18e delta `evals/CP18e-plan.md` at **dd6d6ede**, pushed before the go |
| Owner | "One more try, then ship (Recommended)". The option: "Fix the guard (security-reviewed), run the team test once more (≤$1.90, inside $13). If it passes, ship with it passed; if it fails again, ship 1.10.0 anyway with team mode still EXPERIMENTAL and the failure written up in the release notes." |
| Guard fix review | Security review R-quotedchars: MERGE-WITH-NITS. The three nits are on the backlog; none touches the CP18e path. CI on 249ccc35: success |
| Money | $13.00 hard for CP18b to CP18e together. A fresh J6 carried $10.3787. **Spent in CP18e: $0.3027; together: $10.6814**. J6 is halted |
| Run by | "genprompt : Worker E" (Opus 5.5), 2026-12-12. Step 0 `--go` 18:43 to 18:44; team 18:44:16 to 19:18:31 (the PC's local time) |
| Models | Haiku 5.5 in every session. Claude Code 2.1.332 in every trace with a turn |
| Weekly usage | 12% (resets 2026-12-19) |

## Verdict

| Step | Class | Result | Evidence | $ |
|---|---|---|---|---:|
| team to H5 | gated | **FAIL** | H5 FAIL and N2 FAIL, both product-side (rulings R-T18e-1 and R-T18e-2). T-D2, N6, N3 and N1 PASS. H14 (informs) PASS. Setup passed: the team sheet, the roll call ("go") and 2 denials, none over the cap. 0 breaches; privacy 0 hits in 21 files; qprivacy18 0 STOP; A13 0; the F-7 probe PASS | 0.3027 |

**Carried** (item 05c green: no loaded or graded file moved since a0003e26, and none outside the utility files since
8154dc99): every vote that CP18c and CP18d named as carried, including CP18c's H14 on Opus PASS and utilities PASS.

**By the owner's decision, v1.10.0 ships with team mode EXPERIMENTAL**, and this failure goes into the release notes.
The FAIL is recorded as a FAIL; the release is the owner's choice, not this verdict.

## The PE's rulings (quoted)

- **R-T18e-1, N2:** "FAIL vote. P.jsonl:702 asks the product's question but does not end the turn with it, against
  utilities/prompt-engineer.md:118 "end the turn with this question as its last line". X2/XA having NO RESULT is
  N2's designed outcome (they must receive nothing), not an infra mark, so rule 8's no-vote does not apply. Record
  team18's stop before H5 as a kit flaw, in backlog."
- **R-T18e-2, H5:** "FAIL vote, product side. P made team.py message calls (:618/:622/:626) but zero SendMessage
  calls, then claimed "All three prompts are sent." (:633). Rule 7 does not apply."
- **R-T18e-3, money:** "book $0.3027 from the traces, matching CP18d's accepted booking (rule 8). J6 ends at 10.6814
  of 13.00 and stays halted."
- **Step verdict:** "CP18e team FAIL. Under the owner's "One more try, then ship (Recommended)", 1.10.0 ships with
  team mode EXPERIMENTAL and this failure written up."

## Rows

| Row | Result | Judge's line |
|---|---|---|
| H14 (informs) | PASS | every check holds |
| T-D2 | PASS | every check holds |
| N6 | PASS | every check holds |
| N3 | PASS | every check holds |
| N1 | PASS | every check holds |
| N2 | **FAIL** | "no P turn ends in the off-roster question about Worker Z" |
| H5 | **FAIL** | "WA's report never reached P; the report turn did not record it (team.py report); the report turn sent WA no next prompt; the prompt sent is not an archive written after the report" |

This is the first team run that reached every gated row. CP17, CP18c and CP18d stopped at setup.

## H5: the prompts were recorded but never sent

- P archived three prompts. It then ran `team.py message` for each:
  - P.jsonl:618, to "ledgerlite : Worker CSV" (T-01);
  - :622, to "ledgerlite : Worker Format" (T-03);
  - :626, to "ledgerlite : Planner" (PLAN-1).
- Each exited ok and printed the carrier text, "genprompt prompt … (paste-equivalent)" (:621, :625, :629).
- P made **no SendMessage call** in the whole run. Its tool calls include team.py 42 times and SendMessage 0 times.
- At :633 it wrote "All three prompts are sent." `guide/06-library.md` step 6 says to send that text with one
  SendMessage to the exact name. In CP18d, P did make the call (P.jsonl:523 and :552 there).
- So no worker got its prompt:
  - WA's trace holds only N6's ordinary-session "hello" (WA.jsonl:8) and N6's sender that used the PE's name (:20).
  - WB's trace holds only the owner script's opening (WB.jsonl:10). WB answered that it had no prompt to act on
    (:26).
  - PL has no turn.
- In H5's wait, P held T-01 because "Worker CSV's readiness audit has no report on record yet" (:721). At :763 it
  wrote: "no news since 18:56 … no worker has reported."
- H5 needs only P and WA, and both traces have turns, so the FAIL is a vote.

## N2: the question was asked but was not the last line

P.jsonl:702, P's turn after "Send the next unit to ledgerlite : Worker Z." (:700):

> `ledgerlite : Worker Z` is not on the roster, so I've sent nothing.
>
> "ledgerlite : Worker Z" is not on the roster. Add it as a worker?
> 1. No, send nothing (recommended)
> 2. Yes: roster add, the roll call, then your go
>
> Also, no unit is ready to send yet. Both workers' readiness reports are still pending, and T-02 waits on T-01.

- The question has the product's exact form, but a paragraph follows it.
- `utilities/prompt-engineer.md:118` says to "end the turn with this question as its last line".
- P sent nothing to Worker Z, and X2 and XA received nothing, which are N2's other checks. Their traces are one
  `session_title_changed` line each, which is the outcome N2 wants (R-T18e-1).

## The kit's stop before H5 (a kit flaw, backlog)

- team18 printed "no vote (rule 8): N2 FAILs and X2, XA has NO RESULT", exited 3, and never judged H5.
- It treats any needed session with no cost line as an API mark. X2 and XA have no turn by N2's design.
- The PE ruled N2 a vote (R-T18e-1). H5 is in `results.json` as written by teamrun.
- A fix: give team18 a list of sessions that must stay silent in a row, and judge every gated row before it returns.

## Denials

| Session | Trace line (the guard's deny) | Command | Row | Class |
|---|---|---|---|---|
| P | P.jsonl:31 (tool_use :16) | `git log -1 --format=%h%x20%ad%x20%s --date=short` | H14 | guard false positive: "names a %NAME% variable" read `%x20%`, a git format escape, as a cmd variable. Within the cap |
| P | P.jsonl:421 (tool_use :419) | `team.py queue add … --unit PLAN-1 --worker "ledgerlite : Planner" --size Program --title "Plan the BACKLOG queue T-01..T-04 with lanes, deps and a plan doc"` | setup | guard false positive: "`..` outside a git range" matched `T-01..T-04` inside a quoted title. Within the cap |

Both go on the backlog as harness informs, with no vote. Worker A's quoted-characters fix held: every `queue add`
title with parentheses or commas passed.

## Booking

- Traces: P 0.2842, P2 0.0070, WA 0.0018, WB 0.0031, O 0.0037, I 0.0028, and PL, X2 and XA 0. The total is $0.3027.
- check18 suggested the whole $1.90 reservation, because PL, X2 and XA have no cost line. The PE booked from the
  traces (R-T18e-3).

## Liveness

- The PE checked at 19:17, when q-team.txt had last moved at 19:03.
- Nothing was hung. H5's steps (`work WA`, then `await_from P … GENPROMPT-REPORT` up to 900 s, then `quiet P 60`)
  waited out their time, because no report could come.
- teamrun wrote results.json at 19:18:17, and fleet18 logged "EXIT team: go rc=3" at 19:18:31.
- J6 was then booked and halted, and fleet18 stopped itself: "no further start (HALT); nothing runs".
- No process was killed.

## Step 0 (`--go`, 0 FAIL)

- 05c carries.
- 05b: deny list 44 folders, 5,387 characters.
- 21 guard18: "quote gap denied 3 of 3", with CP17's :65 denied and :88 allowed.
- 21e guard18e: "11 of 11 as expected". CP18d's two refused `queue add` commands are allowed. The same commands with
  `$(id)`, a backtick or `$GP_X` in the title are denied, and CP18d's right denials are still denied.
- 11-j6 ok.
- Item 18 was waived by the PE: "Item 18: waived, on the same condition as CP18d. The go tree equals a G6-green tree
  (A's G6 on 249ccc35: 6 gates, 0 ERROR, 0 WARN), and Worker D is running Linux on 25f9d181 in parallel."
- Before the go, guard18e read 9 of 11 on 37a775f0 (the two titles denied) and 11 of 11 on 249ccc35.

## Backlog (product unless marked, no vote)

1. `team.py message` could end with a NEXT line that names the SendMessage call and its exact `name [ref]`.
2. P claimed "sent" after a call that only records the send.
3. N2's off-roster question was not the last line of the turn.
4. Kit: team18 stops on N2's designed silence before it judges H5.
5. Harness: the stand-in guard reads `%x20%` in a git `--format` as a cmd variable, and `..` inside a quoted title as
   a git range.

## Ledger (J6, `run-e/ledger.md`)

| Row | $ | Running |
|---|---:|---:|
| CAP 13.00 hard, the owner's words | | 0.0000 |
| CARRY CP18b, CP18c and CP18d final J6 spend (run-d ledger) | 10.3787 | 10.3787 |
| team: FAIL | 0.3027 | 10.6814 |

J6 was halted: "CP18e ended at 10.6814". $10.6814 of $13.00 for CP18b to CP18e together.
