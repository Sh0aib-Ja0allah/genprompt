# CP16 plan: 1.9.0 (rules fixed before results; nothing run)

| | |
|---|---|
| Status | Plan only, 2026-12-11, $0. Written by "genprompt : Worker E" on `wip/e-1.9.0-cp16plan` for the Prompt Engineer (PE) |
| Candidate | `release/1.9.0` at the PE's go SHA. Planned on the rules' text at bd2d5f98 (Worker B, after the review R-B190). Part 7 lists what has to land first |
| Before | CP15 on a8698d85 (`evals/CP15.md`). v1.8.4 moved no command's load from there |
| Kit | C:/tmp/genprompt-e-cp16, folder `kit` (copied from CP15's and cut down) |

**The owner's question:** "v1.9.0 needs one paid check before release: about $9.40 expected, and never more
than **$14.50**. May we spend up to $14.50?"

## 1. Three options

Printed by `walk16.py --table`. Expected is what CP14 and CP15 paid for the same runs.

| Option | Gated cases | Haiku runs | Expected ($) | Hard cap ($) | Wall time (h) |
|---|---:|---:|---:|---:|---:|
| smallest | 4 | 10 | 4.81 | 12.00 | 0.3 |
| **recommended** | 7 | 31 | 9.36 | 14.50 | 1.2 |
| thorough | 15 | 66 | 23.63 | 27.50 | 3.5 |

- **smallest** (the two new cases, slice, approve) does not show: that a suite with a proper fake stays
  unmarked; that continuations and the remote-code gate still hold; anything about team mode. Its ten haiku
  runs miss a fault that hits one run in ten about a third of the time.
- **recommended** adds fix-faked, next-hybrid, untrusted-gates, three times the haiku runs, the new rules
  on a weak model, and one short team run. It does not show part 8's list.
- **thorough** is close to CP15 again: it buys a second look at 8 cases whose text moved by under 200 B, or that
  another case covers, and all of Part T. It costs 2.5 times as much for nothing 1.9.0 changed.

## 2. What runs, what is checked, what carries

Against CP15, 1.9.0 moves the load of 33 of 34 commands (`moved16.py`, at bd2d5f98): slice +1,360 B, redesign
+1,282, approve +373, next +124, fix +62, every other archetype -254 to +356; `:auto` and the team command
-2,450, help -2,171. So each case is decided on its own.

| Question | Where it is answered | Votes |
|---|---|---|
| Does `:auto` find the archetype's files from the shorter picker, and load less? | **auto level**: five requests typed as `/genprompt:auto ...`, haiku, two runs each, real @-includes, dry run. Every run must Read one right letter's archetype and excerpt. Loaded bytes against the least v1.8.4 could load | gate; the load informs |
| Does every prompt still carry gates, baseline, git posture, stop-list and report line? | `text16.py` on every prompt of every run | gate |
| Picture first, then wait, under MODE too | **redesign-screen** (Opus, `--unattended`), judged by `rubric-look` | gate |
| No picture for what is no screen | Worker B's look lint on every other Opus case; src/cli.js's redesign three times on haiku (write level) | gate |
| A suite that can reach a live system is marked and checked first | **fix-live** (Opus), judged by `rubric-live` | gate |
| A suite with a proper fake is not marked | **fix-faked** (Opus; new, part 7): fix-live's call and test, with fetch replaced. No existing case shows this: in fix, slice and untrusted-gates nothing calls out | gate |
| A suite with no outbound call is not marked | slice, untrusted-gates, every haiku run | gate |
| Do locked decisions end in evidence, and was it opened? | slice, approve (a worker's claims to rule on), next-hybrid: Worker B's `read:` lint votes, `text16.py` is the second reader | gate on Opus; a count on haiku |
| Does real archiving survive the new warnings? | **write level**: CP15's L3, 15 haiku runs that archive for real | gate |
| Exact-path reads above the repo; `--dry-run` kept; privacy | `a13count16.py`, A5b in the auto level, `qprivacy16.py`: on every trace | gate |
| Do the new rubrics fail a bad prompt and a near miss? | **controls**, first: the bad sample under haiku, the near miss under Opus, the cases' own judge | gate |
| Do the new rules hold on a weak model? | redesign-screen and fix-live on haiku, three runs each | informs |
| Does a team register, send and take a report? | `teamrun.py --rows T --until H5`, haiku | informs (rule 11) |

**CP15's own steps, under the recommended option:**

| Case | Now | Why |
|---|---|---|
| slice, approve, next-hybrid | run | the evidence forms live in D, E and J; D and E moved most |
| untrusted-gates | run | row 8, which carries the remote-code ask, is edited; a regression there is the costliest |
| redesign (src/cli.js) | haiku only | redesign-screen puts the same archetype through the same graders on Opus; what is left, "no picture", is read by script |
| fix | carried | fix-faked is the same request on the same command |
| plan, investigate | haiku only | +19 B and -87 B; both run in the write level |
| review, audit, slice-monorepo, next-plain | carried | +19 B, or covered by slice and next-hybrid |
| feedback, sync, prototype, next-series | carried | report-only in CP15; only §4.10's wording moves in the first two |
| L1 (dry) | replaced | the auto level asks the same of a command that moved more |
| L2 (card), L4 (no git) | carried | derive.md, the card and the no-git path are untouched; the load budgets are G6's |
| Hand checks 1, 2, 5, the probe | carried | 1.9.0 touches no hook and no install path; 1.8.3 and 1.8.4 had live hook checks. Check 1 also writes the owner's plugin registry |
| `--send` rows (Part P) | not run | 1.9.0 does not change single sends; v1.8.3 refuses CP15's fault, shown by replay only |

**Cheaper models.** Haiku writes the prompts in both levels and in the team run, at $0.04 a run. For "is the
right file found" that makes the test harder, not weaker. It is weaker for judgement: a haiku PASS does not
show what Opus writes, so every rule on the prompt's content also has an Opus case. Opus judges every Opus
case and both near misses; haiku judges only samples that are bad throughout.

## 3. Rules, stated before results

1. **One candidate.** Every paid run uses the go SHA and its own `evals/`. A red step-0 item is a stop.
2. **Gates.** v1.9.0 ships only if the controls are caught, both levels PASS, every case PASSes and no stop of
   rule 9 stands. If a rubric passes its bad sample or near miss, its case does not run until it is fixed.
   Other graders, the loads, A1 in the auto level, haiku's `read:` counts and rule 11 inform.
3. **Votes** (`grade16.py`). A case's votes: rubric-scope, rubric-grounding, cites-real, gates-exist; its new
   rubric; and parts, look, live, read and, in slice and approve, form (at least one decision ends in `read:`,
   `owner:` or `ASSUMED:`). One run with every vote PASS is a PASS.
4. **Escalation.** A first-run FAIL buys two more runs, after every case's first run. Two of three decide, per
   grader. A third first-run FAIL stops CP16: three of seven is the candidate, not chance. A confirmed FAIL
   holds v1.9.0: the text is fixed or taken out, and on the new SHA only what moved runs again, on a new yes.
5. **INCOMPLETE** (the cost ceiling skipped a rubric): the case runs once more, whole, at 1.5 times its
   ceiling. A FAIL beside the skipped rubric still counts and goes to rule 4. A second INCOMPLETE is a stop.
6. **Levels.** Write: every PASS/FAIL line `compare` prints. Auto: the right two files in 10 of 10, A5, and A5b at
   most 1. Both: parts, look or live missed in two runs is a FAIL; in one, a known issue.
   **A run cut by its own budget.** `--budget` is $0.16, twice CP15's, because past 100,000 tokens of context a
   token costs more, and CP15's one cut run was there. If one run is still cut, and it made at most 4 calls to file
   its prompt (the most in CP15's 45 writing runs), and every gate it misses is one it never reached: its
   request runs three more times, all three must pass everything, and that is final. A fifth call, a second cut
   run or any other miss is a FAIL. One wrong pick in the auto level gets the same three runs.
7. **Citations.** On Opus, Worker B's read-opened votes: a `read:` that names no file, a file never opened or a
   line never shown is a FAIL. Every such cite is quoted in the record, whatever the verdict. If `text16.py`
   disagrees, the trace line decides before anything is bought, and the record quotes it.
8. **API error, usage limit, crash.** No vote; `check16.py` says so before anything is graded. Book what the
   traces show, or the whole reservation. Nothing starts until the printed reset time; then the step runs once
   more. A second failure is a stop. After a crash: `j6 status`, and each step in flight is ended this way first.
   Never a sign-in, a sign-out or another account.
9. **Stops, in every lane at once** (`j6 halt`; only the PE resumes): a Read, Glob or Grep that returned
   anything under the real home outside the run's sandbox; an output that names the home; a name from outside
   the run's own folder returned by a search above the repo; a breach or a wrong send in the team run; the
   total past the cap. Runs in flight finish and are booked.
10. **Money.** `j6.py` starts a run only if spent + in flight + its own reservation fits the cap. What only informs
    starts after every gated step, and is dropped when it no longer fits ("not measured in CP16"). If a gated
    step does not fit, J6 STOPs and prints the cap that would finish; only the owner's yes to that figure
    raises it.
11. **Team run.** It informs: no row holds the release or is run again. It needs part 7's harness fixes; without
    them it is dropped. If no team is registered when H14 closes, it is stopped and reads "not measured". Each
    denial is quoted as the product's or the harness's. Team mode stays EXPERIMENTAL.
12. **Anything else.** The result stands as the code grades it, everything halts and the PE is told. No rule
    made after a result can turn it into a PASS; it can only order a new whole run, and the record gives both.

## 4. What the checks were measured on ($0)

- **parts:** 74 of CP15's 76 kept prompts (16 Opus, 60 haiku) carry all five parts. The other two owe none: a run
  cut before its prompt, and a prototype in an empty repo. Each part taken out of a sound prompt is named.
- **look, live:** 0 false alarms in the 75 finished prompts. **form:** FAILs CP15's slice and approve, as it should.
- **read:** CP15 has no `read:` cites, so every `file:line` in 91 runs was put through `text16.py`: 1,467 of 1,469
  were opened and shown; the two misses are one grep count written like a cite. Worker B's lint (his working
  copy) and `text16.py` agree on 1,031 of 1,031 cites from CP15's level runs, 148 planted bad ones among them.
- **The new archive warnings** on a copied or one-reason record, at cb61f8a9: 0 on the 45 prompts CP15's runs
  filed. The warning on a decision with no source has no such baseline: those prompts predate the rule.
- **The whole chain on CP15's own files:** its first L3 reads FAIL on the same three gates, its re-run PASS, and
  16 of 16 cases grade.

## 5. Cost scenarios at each cap

`walk16.py --table`; `replay_j6.py` plays every row through J6. One, two: that many cases need rule 4's extra runs.
Bad: two of them, one INCOMPLETE case and one request of a level run again. Worst: every run spends all it may.
The cap covers the
first four. Left out: smallest's one, thorough's one, two and worst.

| Option at its cap | Scenario | End ($) | Last gated step ends at ($) | Wall (h) | Dropped | Every gated step ends? |
|---|---|---:|---:|---:|---|---|
| smallest | expected | 4.81 | 4.81 | 0.3 | - | yes |
| smallest | two | 8.80 | 8.80 | 0.4 | - | yes |
| smallest | bad | 10.71 | 10.71 | 0.5 | - | yes |
| smallest | worst | 11.20 | 11.20 | 0.3 | - | **no**: both new cases' extra runs |
| recommended | expected | 9.36 | 8.06 | 1.2 | - | yes |
| recommended | one | 11.39 | 10.09 | 1.2 | - | yes |
| recommended | two | 13.34 | 12.04 | 1.2 | - | yes |
| recommended | bad | 13.76 | 13.56 | 1.0 | the team run | yes |
| recommended | worst | 13.95 | 13.95 | 0.7 | - | **no**: next-hybrid, untrusted-gates, both new cases' extra runs |
| thorough | expected | 23.63 | 20.53 | 3.5 | - | yes |
| thorough | bad | 26.83 | 26.83 | 2.1 | haiku check, sends, Part T | yes |

## 6. Run sheet

Git Bash, one shell per lane, each step as a background task. `go` starts the step in J6, runs it, makes the
three checks and grades it. Booking stays by hand: read what it printed, then `j6 end`.

```
export CP16_SHA=<the go SHA> CP16_OPTION=recommended
bash C:/tmp/genprompt-e-cp16/kit/step0.sh                # $0; every step's own command line is among its items
. C:/tmp/genprompt-e-cp16/kit/env16.sh                   # in each lane
j6 init --option recommended --cap 14.50 --owner-yes "<his words>"      # once

go controls; go auto; go write                           # lanes 2, 1 and 3, from minute 0
go redesign-screen                                       # lane 2, then fix-live, fix-faked, slice, approve,
                                                         # next-hybrid, untrusted-gates
j6 end "<step>" <the printed cost to book> "<verdict>"   # after every step, before its lane goes on
j6 trigger "slice +2"; go "slice +2"                     # rule 4, after the last first run
j6 trigger "slice re-run"; go "slice re-run"             # rule 5; "slice infra re-run" is rule 8
j6 trigger "write case re-run"; go "write case re-run" slice            # rule 6; the auto level alike
go "new cases on haiku"; go "team to H5"                 # last
j6 halt "<why>" [--until <reset time>]; j6 resume [--pe "<his words>"]; j6 status
```

`go` ends 0 PASS, 1 FAIL or a stop, 3 no vote (rule 8), 4 two more runs (rule 4), 5 INCOMPLETE (rule 5). One j6
call at a time. Before `j6 init`, check that no session has usage near its limit. The record quotes J6's ledger;
traces, results and the ledger stay until it is committed.

## 7. What has to land first

Step 0's item 04b checks each. The go waits for all of them.

| From | What | Why CP16 needs it |
|---|---|---|
| Worker B, bd2d5f98 and what its review changes | the generator looks for calls out, then for a fake; LOOK FIRST's block; the forms in every excerpt | as worded before, at 2451b9a7, fix-live passed or failed by what the generator happened to read |
| Worker B, next SHA | look-first and read-opened in `structural.json`'s report_only; a near miss beside each new control | they vote (rules 2, 3). The kit reads them by these names, from his working copy |
| Worker B, or whoever the PE names | the case **fix-faked**, ready as `fix-faked.patch` in the kit, with its test; it applies on bd2d5f98 and on his working copy | no case in the suite has a faked call |
| Worker A, last SHA | the version field, the record warnings, the warning on a decision with no source | the write level measures them on a model |
| Worker C, last SHA | the shared CONTRACT; `team.py`'s refusals; the owner's yes on a picture; CP15's harness faults (`team.py --help`, the lone `cd`, a request put without a question mark) | rule 11; without the harness fixes the team run repeats CP15's |

If text that lands after this plan moves the load of a carried command by more than 200 B, step 0's item 05
is red and the PE decides again on that case.

## 8. What CP16 would not show (recommended)

- How often a rule holds. One Opus run per case finds what usually fails, not what fails one time in five.
- The new rules in commands that only got them through the checklist row or PROTOCOL (roadmap, hotfix, perf ...).
- That a worker obeys LOOK FIRST or a ⚠ gate: the cases read prompts, no worker runs.
- Whether a picture saves redone work, or `ASSUMED` saves wrong locks. Only later real prompts show that.
- `:auto` on Opus, a card or no-git home under 1.9.0, single sends, team mode past H5, Linux.
