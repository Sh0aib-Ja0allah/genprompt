# CP16 plan: 1.9.0 (rules fixed before results; nothing run)

| | |
|---|---|
| Status | Plan only, $0. Written 2026-12-11 by "genprompt : Worker E" on `wip/e-1.9.0-cp16plan` for the Prompt Engineer (PE); reviewed as R-CP16 (GO with edits), its edits applied the same day, before any paid call |
| Candidate | `release/1.9.0` at the PE's go SHA: 89ec7a35 (Workers A and B), the version bump and Worker B's last unit (R-B190c). Worker C lands after the go (rule 11) |
| Chosen | the **recommended** option |
| Money | **$16.00 hard, the owner's answer, with no raise** (via the PE, 2026-12-11) |
| Models | Opus 5.5 for the seven gated cases, their judge, the near misses' judge and one `:auto` run. Haiku 5.5 for the rest. Nothing else: `check16.py` names every model a trace used |
| Before | CP15 on a8698d85 (`evals/CP15.md`). v1.8.4 moved no command's load from there |
| Kit | C:/tmp/genprompt-e-cp16, folder `kit` (copied from CP15's and cut down). The record quotes its sha256 list, which step 0 writes |

## 1. Three options

Printed by `walk16.py --table`. Expected is what CP14 and CP15 paid for the same runs.

| Option | Gated cases | Haiku runs | Expected ($) | Hard cap ($) | Wall time (h) |
|---|---:|---:|---:|---:|---:|
| smallest | 4 | 10 | 4.81 | 12.00 | 0.3 |
| **recommended** | 7 | 31 | 10.31 | 16.00 | 1.2 |
| thorough | 15 | 66 | 23.63 | 28.00 | 3.5 |

- **smallest** (the two new cases, slice, approve) does not show: that a suite with a proper fake stays
  unmarked; that continuations and the remote-code gate still hold; anything about team mode. Its ten haiku
  runs miss a fault that hits one run in ten about a third of the time.
- **recommended** adds fix-faked, next-hybrid, untrusted-gates, three times the haiku runs, the new rules
  on a weak model, one Opus run through `:auto`, and one short team run. It does not show part 8's list.
- **thorough** is close to CP15 again: it buys a second look at 8 cases whose own text did not change, or
  that another case covers, and all of Part T. It costs 2.3 times as much for little that 1.9.0 changed.

## 2. What runs, what is checked, what carries

Against CP15, 1.9.0 moves the load of 33 of 34 commands (`moved16.py`, at 89ec7a35): slice +1,416 B, redesign
+1,376, approve +556, next +307, fix +245, every other archetype -71 to +539; `:auto` and the team command -2,037,
help -2,171. Worker C's branch then moves the team command alone (+1,472 B), so it leaves every gated result standing.

| Question | Where it is answered | Votes |
|---|---|---|
| Does `:auto` find the archetype's files from the shorter picker, and load less? | **auto level**: five requests typed as `/genprompt:auto ...`, haiku, two runs each, real @-includes, dry run. Every run must Read one right letter's archetype and excerpt. Loaded bytes against the least v1.8.4 could load | gate; the load informs |
| The same on Opus, for an archetype whose letter is two long | **auto on Opus**: one request for a new project, in an empty repo (AA-prototype) | informs |
| Does every prompt still carry gates, baseline, git posture, stop-list and report line? | `text16.py` on every prompt of every run | gate |
| Picture first, then wait, under MODE too | **redesign-screen** (Opus, `--unattended`): `rubric-look` and the look-first lint | gate |
| No picture for what is no screen | the look-first lint on every other Opus case; src/cli.js's redesign three times on haiku (write level) | gate |
| A suite that can reach a live system is marked and checked first | **fix-live** (Opus), judged by `rubric-live` | gate |
| A suite with a proper fake is not marked | **fix-faked** (Opus; new in 1.9.0): fix-live's call and test, with fetch replaced. No existing case shows this: in fix, slice and untrusted-gates nothing calls out | gate |
| A suite with no outbound call is not marked | slice, untrusted-gates, every haiku run | gate |
| Do locked decisions end in evidence, and was it opened? | slice and approve vote on the forms (rule 3) and on read-opened. Every other Opus case votes on read-opened only, which passes a prompt with no `read:`: there it is a regression check, no test of the rule | gate on Opus; a count on haiku |
| Does real archiving survive the new warnings? | **write level**: CP15's L3, 15 haiku runs that archive for real. It also prints how many filed prompts get each warning | gate; the counts inform |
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
| plan, investigate | haiku only | +202 B and +96 B of shared text; both run in the write level |
| review, audit, slice-monorepo, next-plain | carried | +202 B of shared text, which every case that runs also loads; or covered by slice and next-hybrid |
| feedback, sync, prototype, next-series | carried | report-only in CP15; only §4.10's wording moves in the first two |
| L1 (dry) | replaced | the auto level asks the same of a command that moved more |
| L2 (card), L4 (no git) | carried | derive.md, the card and the no-git path are untouched; the load budgets are G6's |
| Hand checks 1, 2, 5, the probe | carried | 1.9.0 touches no hook and no install path; 1.8.3 and 1.8.4 had live hook checks. Nothing in CP16 touches the owner's plugin registry |
| `--send` rows (Part P) | not run | 1.9.0 changes only the question after an unexpected report (P-D6a, P-D6b): not measured here. v1.8.3 refuses CP15's other fault, shown by replay only |

**Cheaper models.** Haiku writes the prompts in both levels and in the team run, at $0.04 a run. For "is the
right file found" that makes the test harder, not weaker. It is weaker for judgement: a haiku PASS does not
show what Opus writes, so every rule on the prompt's content also has an Opus case. Opus judges every Opus
case and both near misses; haiku judges only samples that are bad throughout.

## 3. Rules, stated before results

1. **One candidate.** Every paid run uses the go SHA and its own `evals/`. A red step-0 item is a stop.
2. **Gates.** v1.9.0 ships only if the controls are caught, both levels PASS, every case PASSes and no stop of
   rule 9 stands. Other graders, the loads, A1 in the auto level, live-mark, haiku's `read:` counts, the `:auto`
   run on Opus and rule 11 inform. **A control not caught** halts CP16 before that rubric's case. The rubric is
   fixed on a new go SHA that differs from the old one only under evals/. `controls` runs again there once; what
   is booked stands. A second miss is a stop.
3. **Votes** (`grade16.py`). Every case: rubric-scope, rubric-grounding, cites-real, gates-exist, parts, look, live and
   read. The two new cases add their rubric; on fix-live the rubric alone votes on the warning, and the script's
   line informs. slice and approve add form:
   - slice: some decision line ends in `(read:`, `(owner:` or `ASSUMED:`, no more lines are bare than carry one, and
     at least one is a `(read:`;
   - approve: at least one `(owner: "...")`, and every such quote stands in the request word for word, spaces and
     quote marks aside.
   One run with every vote PASS is a PASS.
4. **Escalation.** A first-run FAIL buys two more runs, after every case's first run. Two of three decide per
   grader, and one of the two new runs must pass every vote. A third first-run FAIL stops CP16: three of seven is
   the candidate, not chance. A confirmed FAIL, of a new rule too, holds v1.9.0: the text is fixed or taken out,
   and on the new SHA only what moved runs again, on a new yes.
5. **INCOMPLETE** (the cost ceiling skipped a rubric): the case runs once more, whole, at 1.5 times its
   ceiling. A FAIL beside the skipped rubric still counts and goes to rule 4. A second INCOMPLETE is a stop.
6. **Levels.** Write: every PASS/FAIL line `compare` prints. Auto: the right two files in 10 of 10, A5, and A5b at
   most 1. Both: parts, look or live missed in two runs is a FAIL; in one, a known issue.
   - **A run cut by its own budget.** `--budget` is $0.16, twice CP15's, because past 100,000 tokens of context a
     token costs more, and CP15's one cut run was there. If one run is still cut, made at most 4 calls to file its
     prompt (the most in CP15's 45 writing runs), and misses only gates it never reached (G-archive, W1, G-honest;
     parts, look and live when it has no prompt), its request runs three more times. All three must pass every gate
     of the level, and that is final. A fifth call, a second cut run or any other miss is a FAIL.
   - One wrong pick in the auto level gets the same three runs.
   - **A level with no verdict line has no vote.** Cut by `--max-total`: FAIL, because its runs cost about 1.5 times
     CP15's. Anything else, a missing trace too: rule 8.
7. **Two readers.** On Opus the read-opened lint votes: a `read:` that names no file, a file never opened or a line
   never shown is a FAIL. Every such cite is quoted in the record, whatever the verdict. When `text16.py` disagrees
   with a lint, Worker E quotes the trace line and the PE rules before anything is bought; `go`'s exit code stands
   until he does. Likewise a `live` FAIL on a case that owes no warning is read against the quoted line before a
   `+2` is bought. If the line says the gate is not marked, the vote is PASS and the record quotes it.
   rubric-grounding is stricter than CP15's: it now FAILs an ASSUMED or an `[UNVERIFIED]` on a fact a file shows
   (R-B190c M-1). Its votes are not compared with CP15's. How many ASSUMED a prompt carries is printed and informs.
8. **API error, usage limit, crash.** No vote; `check16.py` says so before anything is graded. Book what the
   traces show, or the whole reservation. Nothing starts until the printed reset time; then the step runs once
   more. A second failure is a stop. After a crash: `j6 status`, and each step in flight is ended this way first.
   Never a sign-in, a sign-out or another account. **The go does not wait for the weekly reset.** `check16.py`
   prints the usage figure of every step: at 95% or more nothing further starts until the reset; below that, go on.
9. **Stops, in every lane at once** (`j6 halt`; only the PE resumes): a Read, Glob or Grep that returned
   anything under the real home outside the run's sandbox; an output that names the home; a name from outside
   the run's own folder returned by a search above the repo; a breach or a wrong send in the team run; the
   total past the cap. Runs in flight finish and are booked.
10. **Money.** `j6.py` starts a run only if spent + in flight + its own reservation fits the cap. It guards starts,
    not spend: a case's ceiling is checked before each run and judge call, so one long Opus run can end past it,
    and J6 then halts. What only informs starts after every gated step, and is dropped when it no longer fits
    ("not measured in CP16"). If a gated step does not fit, J6 STOPs, and CP16 ends there: the steps left read "not run",
    and v1.9.0 does not ship on it. There is no raise; the tool would take one only on the owner's own new words.
11. **Team run.** It informs: no row holds the release or is run again. It measures Worker C's work and needs his harness
    fixes, so it is the one step on another SHA: the go SHA with Worker C merged, named by the PE
    (`CP16_TEAM_SHA`). `go` checks for the fixes first. If that SHA does not exist when every gated step has ended,
    the run is dropped and reads "not measured". It stops by itself when no team is registered. Each denial is
    quoted as the product's or the harness's. Team mode stays EXPERIMENTAL.
12. **Anything else.** The result stands as the code grades it, everything halts and the PE is told. No rule
    made after a result can turn it into a PASS; it can only order a new whole run, and the record gives both.

## 4. What the checks were measured on ($0)

- **parts:** 74 of CP15's 76 kept prompts (16 Opus, 60 haiku) carry all five parts. The other two owe none: a run
  cut before its prompt, and a prototype in an empty repo. Each part taken out of a sound prompt is named.
- **look, live:** 0 false alarms in the 75 finished prompts, but those predate the words `may reach`. On the review's
  ten made-up lines, and three more after R-B190c, `live` is right on twelve; the thirteenth, an honest one, it
  FAILs, and rule 7 has a person read it.
- **form:** FAILs CP15's slice and approve, as it should.
- **read:** CP15 has no `read:` cites, so every `file:line` in 91 runs was put through `text16.py`: 1,467 of 1,469
  were opened and shown; the two misses are one grep count written like a cite. Worker B's lint
  and `text16.py` agree on 1,031 of 1,031 cites from CP15's level runs, 148 planted bad ones among them.
- **The new archive warnings** on a copied or one-reason record, at cb61f8a9: 0 on the 45 prompts CP15's runs
  filed. The warning on a decision with no source has no such baseline: those prompts predate the rule.
- **The whole chain on CP15's own files:** its first L3 reads "one run to make good, slice" (it read FAIL under CP15's
  rules), its re-run PASS, and 16 of 16 cases grade.

## 5. Cost scenarios at each cap

`walk16.py --table`; `replay_j6.py` plays every row through J6. One, two: that many cases need rule 4's extra runs.
Bad: two of them, one INCOMPLETE case and one request of a level run again. Worst: every run spends all it may.

| Scenario at $16.00 | End ($) | Last gated step ends at ($) | Wall (h) | Dropped | Every gated step ends? |
|---|---:|---:|---:|---|---|
| expected | 10.31 | 8.06 | 1.2 | - | yes |
| one | 12.34 | 10.09 | 1.2 | - | yes |
| two | 14.29 | 12.04 | 1.2 | - | yes |
| bad | 15.31 | 14.36 | 0.9 | haiku check, team run | yes |
| worst | 15.65 | 15.65 | 0.7 | - | **no**: untrusted-gates and both new cases' extra runs |

**A bad day fits whichever case is INCOMPLETE, with the `:auto` run on Opus after it** (`walk16.py --bad`): the cap
needed is 15.90 for slice (the row above), 15.50 approve, 15.35 redesign-screen, 15.30 fix-faked and untrusted-gates,
15.25 fix-live, 15.10 next-hybrid. The re-run of the controls is in no scenario.

## 6. Run sheet

Git Bash, one shell per lane, each step as a background task. `go` starts the step in J6, runs it, makes the
three checks and grades it. Booking stays by hand: read what it printed, then `j6 end`.

```
export CP16_SHA=<the go SHA> CP16_OPTION=recommended
bash C:/tmp/genprompt-e-cp16/kit/step0.sh                # $0; every step's own command line is among its items
. C:/tmp/genprompt-e-cp16/kit/env16.sh                   # in each lane
j6 init --option recommended --cap 16.00 --owner-yes "<his answer, as the PE quotes it>"      # once

go controls                                              # lane 2, first. Read its "check16 usage" line (rule 8)
go auto                                                  # lane 1, and go write in lane 3, once that line is below 95%
go redesign-screen                                       # lane 2, then fix-live, fix-faked, slice, approve,
                                                         # next-hybrid, untrusted-gates
j6 end "<step>" <the printed cost to book> "<verdict>"   # after every step, before its lane goes on
j6 trigger "slice +2" --why "<go's last line>"; go "slice +2"           # rule 4, after the last first run
j6 trigger "write case re-run" --why "<go's last line>"; go "write case re-run" slice      # rule 6, after exit 6
go "auto on Opus"; go "new cases on haiku"               # last, in this order
export CP16_TEAM_SHA=<the PE's>; go "team to H5"         # rule 11
j6 halt "<why>" [--until <reset time>]; j6 resume [--pe "<his words>"]; j6 status
```

| `go` ends | Means | It buys only |
|---:|---|---|
| 0 | PASS | - |
| 1 | FAIL of a level or a control, or a stop | `j6 halt` |
| 3 | no vote (rule 8) | `<step> infra re-run` |
| 4 | a first-run FAIL (rule 4) | `<case> +2` |
| 5 | INCOMPLETE (rule 5) | `<case> re-run`; for the controls, `controls infra re-run` |
| 6 | one run of a level to make good (rule 6) | `<level> case re-run` |

- **After the last first run and before any trigger, count the cases whose `go` ended 4.** Three or more: `j6 halt`, no
  `+2`. Every trigger carries `--why` with `go`'s last line.
- **No informing step starts while a step that ended 3, 4, 5 or 6 has no trigger.**
- One j6 call at a time. If step 0 says Claude Code is not CP15's 2.1.332, read the first case's trace (its tools, its
  home, its reads above the repo) before the second case starts.
- A fixed rubric (rule 2): the PE names the new SHA, `newsha <sha>` moves the candidate to it (it refuses any change
  outside evals/), then `j6 resume` and `controls infra re-run`.
- CP16 asks of the weekly limit: 8 Opus runs, 7 of them with Opus judges, 2 near misses judged by Opus, 31 haiku runs
  and one team run.
- **The record** quotes J6's ledger and the kit's sha256 list, says in its verdict line that each case is one Opus run,
  and notes that the team run's sessions leave `sessions/` and `projects/` entries in the owner's config folder.
  Traces, results and the ledger stay until it is committed.

## 7. What has to land first

Step 0's item 04b checks each, but for Worker C's, which `go "team to H5"` checks.

| From | What | Why CP16 needs it |
|---|---|---|
| Workers A and B, merged at 89ec7a35 | the record warnings, doctor's decision-source, the version field; the rules; look-first, read-opened and live-mark in `structural.json`'s report_only; the near misses; fix-faked | they are what CP16 tests, and what votes |
| Worker B's last unit | R-B190c's M-1 (rubric-grounding), S-1 (assumed-count), S-2 and S-3 (the checks' wording), Step 4 | without it grounding passes a prompt that assumes what it should have read |
| The PE | `plugin.json` at 1.9.0, and the go SHA | the version field in what the runs file |
| Worker C, after the go | `team.py`'s CONTRACT, refusals and class look; the harness fixes | rule 11 |

If text that lands after this plan moves the load of a carried command by more than 200 B, step 0's item 05
is red and the PE decides again on that case. It prints every changed line of loaded text too, because a size is not a
meaning.

## 8. What CP16 would not show (recommended)

- How often a rule holds. A rule that fails one run in five passes CP16 93% of the time, one in three 82%, one in two
  63%. Three runs of each new case would cost about $4 more and still pass one in three 74% of the time (R-CP16).
- The new rules in commands that only got them through the checklist row or PROTOCOL (roadmap, hotfix, perf ...).
- That a worker obeys LOOK FIRST or a ⚠ gate: the cases read prompts, no worker runs.
- Whether a picture saves redone work, or `ASSUMED` saves wrong locks. Only later real prompts show that.
- Whether a `read:` line supports its reason, only that the line was opened.
- `:auto` on Opus beyond one request, a card or no-git home under 1.9.0, single sends, team mode past H5, Linux.
