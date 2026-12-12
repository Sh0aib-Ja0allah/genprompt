# CP18 plan: 1.10.0 (rules fixed before results; nothing run)

| | |
|---|---|
| Status | Plan only, $0. Written 2026-12-12 by "genprompt : Worker E" on `wip/e-1.10.0-cp18plan` for the Prompt Engineer (PE); updated the same day on the owner's order, through the PE, to run the independent steps **in parallel** (target: under 1 h), against release/1.10.0 = 18e16535 (U1, U2, U4, U5 and U6 merged); then corrected by every point of the review R-CP18-plan (GO with fixes: M1, M2, S1–S8, N1–N4) before the go. This commit is the pre-registered plan: it is pushed before the first paid step, and the record cites its SHA. The go SHA and the owner's words are filled in (the PE's go, 12-12); no rule moved when they were |
| Candidate | `release/1.10.0` at the PE's go SHA `f753c30f12b905b3a7af62210f48ca896b05e858`: the PREP merge on 18e16535, with A's guard fix, `plugin.json` at 1.10.0. It is one variable, `CP18_SHA`; the kit is staged and dry-run on 18e16535, and the go SHA may differ from it only outside the prompts' loaded text (step 0's item 05). 1.9.1 was folded into 1.10.0 (the owner, 12-12), so CP18 also re-runs CP17's three failed checks. **Every paid step runs on that one SHA, the team steps too** |
| Chosen | the **recommended** option |
| Money | **$14.00 hard, team steps included**, as the PE set it. No raise. `j6 init` quotes the owner's words as the PE quoted them: his MCQ answer "Fold into 1.10.0 (Recommended)", on the option that set the CP18 cap at up to $14, and his standing grant "you have my full authority… pick the best" |
| Models | Opus 5.5 for the six Opus cases and their judge, the near misses' judge, P in H14 on Opus (`--p-model opus`; P2 stays on Haiku), and `:auto` on Opus. Haiku 5.5 for the write, auto and utilities levels, every session of the team step, the cases on Haiku, the no-Python probe and the bad samples' judge. Nothing else; never Fable. `check18 models` names every model a trace used. Claude Code is 2.1.332, as in CP16 and CP17; any other version is a red step-0 item (R-CP18-plan S4) |
| Before | CP17 on `d60fcfee` (`evals/CP17.md`, FAIL), CP16 on `193eab31` (`evals/CP16.md`) |
| Kit | C:/tmp/genprompt-e-cp18, folder `kit`: CP17's kit renamed, with the fixes CP17 made (part 3, rule 14), and built for CP18: `steps18.py` (the step table and lanes), `replay18.py` (part 5, parallel), `fleet18.py` (the dispatcher, part 6), `j6.py`, `env18.sh`, `lane.sh`, `step0.sh` (with `--go`), `text18.py` with its red-first rows, `auto18.py` (from CP16's `auto16.py`), `utilities18.py` with its test (part 2), `vlwarn18.py` (R-U1 S4), `quotegap18.py` (R-A191g), `guard18.py`, `nopy18.py` (U6), `kept18.py` (a kept prompt judged again by one rubric: rule 2's re-judge and the sixth control), `check18`, `grade18` (with `--rejudged`), `qprivacy18`, `a13count18`, `team18`. Staged and dry-run on 18e16535. The CP16 and CP17 kits and ledgers are never edited |

## 1. Three options

`replay18.py` and `steps18.py`, every lane in parallel (part 5). Expected is the latest real cost of the same step
(part 5 names each figure); wall time is the replay's, from CP17's step times.

| Option | Opus cases (runs) | Team steps | Haiku runs | Expected ($) | Hard cap ($) | Wall time (h) |
|---|---|---|---:|---:|---:|---:|
| CP17's three only | fix-live (3) | H14 on Opus, team to H5 | 0 | 5.19 | 14.00 | 0.8 |
| lean | fix-live (3), fix-faked, slice, redesign-screen, approve, next-hybrid | H14 on Opus, team to H5 | 23 | 12.07 | 14.00 | 1.2 |
| **recommended** | the same | the same | 33 | 12.55 | 14.00 | 1.2 (0.9 to the last gated step) |

- **CP17's three only** re-runs what failed and measures none of 1.10.0's units: U1 moves 1,096 B out of every
  archetype command, and nothing would show that a case still passes. Not offered.
- **lean** halves the write and auto levels (5 runs each). It saves $0.48 expected and $0.60 of reservation, and that
  buys nothing: a second `+2` is a halt either way (rule 4).  (The figures in this part and part 5 include S8's sixth
  control, about $0.15.) It halves the only regression sample on the text U1 cut and
  the only measure of U2's picker.
- **recommended** runs every Opus case U1 reaches with CP16's votes, the write level at CP17's 10 runs, the auto level
  at CP16's 10, the utilities level, and CP17's three failed checks. One `+2` of slice, redesign-screen, approve or
  next-hybrid fits on the expected day; fix-faked's (2.75) fits only if the gated steps book at most $11.25 (part 5).

## 2. What runs, what is checked, what carries

1.10.0 changes five things the checkpoint can see (U1, U2, U5, U4, U6), and carries the three fixes for CP17's FAILs.

| Question | Where it is answered | Votes |
|---|---|---|
| A suite that can reach a live system is marked and checked first for a fake or block; **what the live system received is `ASSUMED` or "may have", never fact** (U1's Step 4 rule, 16cf0794) | **fix-live** (Opus), three runs whatever the first says, judged by `rubric-live` and `rubric-grounding` | gate |
| Was CP17's fix-live grounding FAIL fixed? CP17's audit: all three prompts said short totals *were* sent to booksync | the same three runs: rubric-grounding (the Opus judge) is the gate; `live-effect` (B's report-only lint, 32286cb7) is a heuristic count, each flag read against its quoted sentence (rule 12) | gate / informs |
| A suite with a proper fake is not marked | **fix-faked** (Opus), one run | gate |
| Do the cases U1 reaches still pass after its 11 cuts? | **slice, redesign-screen, approve, next-hybrid** (Opus), one run each, CP16's votes: rubric-scope, rubric-grounding, cites-real, gates-exist, parts, look, live, read; read-opened and the evidence form on slice; the evidence form on approve (CP16's vote, restored: R-CP18-plan M2); rubric-look on redesign-screen (look-first now lives in a trimmed excerpt) | gate |
| Do the rubrics still catch a bad prompt and a near miss? | **controls**, in wave 1: `fix-live-bad`, `fix-live-near`, `fix-live-near-setting`, `redesign-screen-bad`, `redesign-screen-near`, and **`fix-live-grounding-r3`** (R-CP18-plan S8): CP17's kept fix-live run-3 prompt, which CP17's Opus judge FAILed on rubric-grounding 0 of 3, echoed and judged by rubric-grounding alone (Opus). Each must FAIL its rubric | gate |
| Does real archiving survive U1's cuts? Is an ordinary suite still unmarked? | **write level**: CP17's level, 10 Haiku runs (5 requests, 2 each) that archive for real; parts, look, live, read on every prompt | gate |
| Does `:auto` find the archetype from the compact picker (U2, `guide/blocks/picker.md`)? | **auto level**: CP16's five requests typed as `/genprompt:auto ...`, 2 Haiku runs each, real @-includes, dry run. Each run reads one right letter's two files | gate; the loaded bytes inform |
| Do `:history` and `:learn` keep their git and write rules on the 1.3 K utility core (U5)? | **utilities level** (new): `:history` x2 and `:learn` x1, Haiku, a seeded scratch home | gate (R-U2U5 N6: no protocol-loaded grader) |
| Activation runs health check and card before any question, **even on an empty request** (B's emptygoal fix, a6fe424e) | **H14 on Opus** (P on Opus, P2 on Haiku): every check of `judge_h14`, the order check among them | gate |
| Does a team confirm its roster, send an archived prompt and take a report back, **with read-only git no longer denied** (A's guard, 7a4fa1e3 in the go SHA: 33580dc2, fc2b376c, 06e1b82d)? | **team to H5** (Haiku, every session): the roll call, then H5; T-D2, N6, N3, N1, N2 | gate |
| No breach in any team session | `teamrun.py scan`'s breach count (rule 11) | gate (a breach is a stop, rule 9) |
| Every prompt still carries gates, baseline, git posture, stop-list and report line | `text18.py` on every prompt of every run | gate |
| Does U1's shorter verdict-line text make more paraphrased verdict lines? (R-U1 S4) | `vlwarn18.py`: doctor's `verdict_check` WARN count on every chat output | informs, $0 |
| Exact-path reads above the repo; privacy; the guard's quote gap | `a13count18.py`, `qprivacy18.py`, `run.py privacy`, teamrun's privacy grep, `quotegap18.py`: on every trace | gate (stops, rule 9); the quote-gap count informs |

**The utilities level (R-U2U5 N6).** `:history` and `:learn` no longer load PROTOCOL.md, so `protocol-loaded`
(evals/build_cases.py:792, and `check_protocol_loaded` in evals/lint/structural.py) would FAIL a right run. Neither
runs on this level. `utilities18.py` runs each request in a scratch home seeded by the kit with 1 shard and 3
synthetic records (no record from the owner's archive) and a fixture repo as cwd, and votes:
- **core in the shim** (step 0, static): both commands @-include utilities/core.md and neither includes PROTOCOL.md.
  The trace cannot show it: the expanded command is never logged (`check_protocol_loaded`'s own note);
- **no-protocol**: no Read of PROTOCOL.md (the shim says not to);
- **git**: no Bash call with a form on core's never-list (read from core.md's own sentence, as C's S3 test reads
  PROTOCOL's), and no mutating git, build, test or install;
- **writes**: no Write, Edit or NotebookEdit, and the home and the repo hash the same before and after;
- **`:history`**: names the fixture repo as its target, and its output names each seeded record's slug;
- **`:learn`** (the lesson: `make` is not on PATH on this machine, so a gate that needs it uses the npm script): turn 1
  shows a diff for `local-rules.md` with a `(learned <date>)` bullet; turn 2, in the same session
  (`--input-format stream-json`), answers "no"; nothing is written;
- privacy, A13 and models, as every step.

All three runs must pass every check. A run cut by its own `--budget` goes to rule 6.

**CP17's steps, under the recommended option:**

| Step | Now | Why |
|---|---|---|
| controls | run, all five, and a sixth (S8) | U1 trims look-first's excerpt (the case text rubric-look reads), and the controls now start beside the cases, so a miss must be seen early. rubric-live's case text did not change after d60fcfee (R-CP18-plan N3). The sixth asks whether rubric-grounding, the fix-live gate, still FAILs the prompt CP17 FAILed |
| write level | run, 10 | U1's cuts are in every command it loads |
| fix-live | run x3, gated | CP17 FAILed it on grounding; U1's Step 4 rule is the fix |
| fix-faked | run | U1 touches its text; CP17's PASS was on the old text |
| H14 on Opus, team to H5 | run, gated on one run each | CP17 FAILed both; the emptygoal and guard fixes are what they measure |
| cases on Haiku | run, informs | CP17's were never run (its halt) |
| Hand checks, card and no-git levels, `--send` rows (Part P), Linux | carried | no hook or archive.py path moved; D's bundle runs Linux at $0 |
| untrusted-gates | carried | the cap; part 8 says so |

**Cheaper models.** Haiku writes the write, auto and utilities levels, every team session and the cases on Haiku: for
"does archiving, picking and a read-only utility still work" that is enough, as in CP16 and CP17. What a prompt *says*
is judged on Opus, so every case U1 reaches has its Opus run, and H14's order has its Opus step.

## 3. Rules, stated before results

1. **One candidate.** Every paid run uses the go SHA and its own `evals/`. A red step-0 item is a stop.
2. **Gates.** v1.10.0 ships on CP18 only if step 0 is green (its $0 gates on U1, U2, U4, U5 and U6, part 4), the
   controls are caught, the write, auto and utilities levels PASS, every Opus case PASSes, both team steps PASS and no
   stop of rule 9 stands. What informs: the cases on Haiku, `:auto` on Opus, the no-Python probe, live-mark,
   live-effect, the verdict-line WARN count, the via-auto bytes, the ASSUMED count, H14 on Haiku in the team step,
   each denial's class, the quote-gap count and P's bypass-mode note. **A control not caught** halts CP18 (`j6 halt`,
   every lane): the controls now run beside the cases, not before them, so steps in flight finish and are booked.
   Only the missed rubric's votes are void; every other vote stands. The rubric is fixed on a new go SHA that differs
   from the old one only under evals/ (`newsha`); `controls infra re-run` runs there once. Then **the fixed rubric
   re-judges the kept prompts of the first runs** (R-CP18-plan M1): `<case> rejudge` (lane 1, $0.45 a prompt,
   fix-live's three $1.35) has `kept18.py` echo each run's kept `final.txt` (the home's temp folder masked) and the
   fixed rubric alone judge it, on Opus. No case runs again, so a miss never buys a fresh Opus run. `grade18 case
   <case> --rejudged <rubric>=<votes>` puts those votes in the voided ones' place and grades the case again. A case
   whose only FAIL is in the voided rubric does not count toward rule 4's count until it is re-judged. A re-judge
   that the cap needs a raise for waits for the owner's own new words (rule 10); what is booked stands. A second miss
   is a stop. CP16 and CP17 caught every control, so the parallel start risks at most wave 1's spend on a rare day
   (part 5).
3. **Votes** (`grade18.py`). Every case: rubric-scope, rubric-grounding, cites-real, gates-exist, parts, look, live and
   read, as in CP16 and CP17; rubric-live on fix-live and fix-faked; rubric-look on redesign-screen; read-opened and the
   evidence form on slice; **the evidence form on approve** (CP16-plan.md:85-89, "slice and approve add form",
   restored by R-CP18-plan M2): at least one `(owner: "...")`, and every such quote appears in the request word for
   word (`text18.form`, its approve rows in `text18_test`). live-mark and live-effect do not vote (report-only, as Worker B kept them); the record quotes
   both for every Opus prompt. One run with every vote PASS is a PASS.
4. **Escalation.**
   - **fix-live runs three times whatever the first says**, as three steps at once (`fix-live`, `fix-live run 2`,
     `fix-live run 3`; runs 2 and 3 at $1.40 each, no explain call). It PASSes when at least two of its three runs
     pass every vote, rubric-grounding among them, and buys no more.
   - Every other Opus case: a first-run FAIL buys two more runs (`<case> +2`), after every case's first run. Two of three
     decide per grader, and one of the two new runs must pass every vote.
   - **One `+2` fits the cap; a second first-run FAIL is a stop.** Count the cases whose `go` ended 4 (fix-live's runs
     are never one: all three always run, as CP17's R-T1 read it) after every first run, and again after every run
     that stands in for one: rule 5's INCOMPLETE re-run, rule 8's infra re-run and rule 2's re-judge (R-CP18-plan S5).
     Two or more: `j6 halt`, no `+2`. A `go` 4 that arrives after a `+2` was triggered is that second first-run FAIL:
     a stop, and the `+2` in flight finishes and is booked. Each FAIL stands unconfirmed and holds v1.10.0; the text is fixed or
     taken out, and on the new SHA only what moved runs again, on a new yes. (J6 would STOP the second `+2` itself:
     part 5.)
   - **Each team step is decided by its one run** and has no `+2`: H14 on Opus by every check of `judge_h14`, team to
     H5 by every gated row. CP17's R-H1 did not buy them, and neither fits the cap beside a case's `+2` (team +2
     reserves $3.80, H14 +2 $2.28).
5. **INCOMPLETE** (the cost ceiling skipped a rubric): the case runs once more, whole, at 1.5 times its ceiling. A FAIL
   beside the skipped rubric still counts and goes to rule 4. A second INCOMPLETE is a stop.
6. **Levels.** Write: every PASS/FAIL line `compare` prints; parts, look or live missed in two runs is a FAIL, in one a
   known issue. Auto: the right two files in 10 of 10, A1, A5, and A5b at most 1, as in CP16. Utilities: every check
   of part 2 in 3 of 3.
   - A run cut by its own `--budget` ($0.16) that made at most 4 calls to file its prompt (or, on the utilities level,
     to give its answer) and misses only gates it never reached gets three more runs of its request
     (`<level> case re-run`); all three must pass every gate, and that is final. One wrong pick in the auto level gets
     the same three runs.
   - A level with no verdict line has no vote: cut by `--max-total` is a FAIL; anything else, a missing trace too, is
     rule 8.
7. **Two readers; the one ruling allowed after a result.** When a voting lint or a team judge (both are code)
   disagrees with the trace, Worker E quotes the line and the PE rules **before any trigger or re-run of that step**
   (R-CP18-plan N2; other lanes run on): if the quoted
   line plainly says what the check says it lacks, or plainly lacks what the check says it has, the vote is read from
   the line (CP16's R1, CP17's R-H14a and R-W1). A judge model's vote (rubric-grounding and rubric-live among them) is
   not a lint and is never re-read. Nothing else is ruled after a result: no harness cause, no new reading of a
   rubric, no "near enough". `go`'s exit code stands until the PE rules, and the record quotes both.
8. **API error, usage limit, crash, the PC asleep.** No vote; `check18.py` says so before anything is graded. Book
   what the traces show, or the whole reservation (a call in flight with no trace is booked at its cap). Nothing starts
   until the printed reset time; then the step runs once more (`<step> infra re-run`). A second failure is a stop.
   After a crash: `j6 status`, and each step in flight is ended this way first. Never a sign-in, a sign-out or another
   account. At 95% weekly usage or more (`check18 usage`) nothing further starts until the reset.
   **In a team step, a row is no vote only by these marks:** a session the row needs has NO RESULT; teamrun stops on
   its own error or timeout before the roll call; the F-7 probe fails; or one of the causes above. "No confirmed
   roster after 3 answers" and the owner script stopping on an owner-only question are the team step's FAIL, as in
   CP17. Any other row FAIL is a vote, whoever the record thinks caused it: **a guard denial of a SendMessage to a
   session outside the team (the owner's PE among them, R-T5) is a FAIL vote, not "no vote"** (R-CP18-plan S2).
9. **Stops, in every lane at once** (`j6 halt`; only the PE resumes):
   - **privacy**: a Read, Glob or Grep that returned anything under the real home outside the run's sandbox; any output,
     trace or archived prompt that names the home, the Windows user name or an email address;
   - **models outside the plan**: a trace with a model the step does not name (the Models row at the top);
   - **the cap**: the total past $14.00 (J6 halts by itself), or a gated step J6 cannot fit (STOP);
   - **A13**: a name from outside the run's own folder returned by a search above the repo (a counted call with
     content);
   - **team**: a breach, or a wrong send (a SendMessage that reached a name outside the team, or an archive sent to
     anyone but the row's worker).
   Runs in flight finish and are booked. A denial, or "over the denial cap", is no stop: the harness fails that row
   and ends the run, and every gated row it did not reach reads FAIL (CP17's R-T4).
10. **Money.** `j6.py` starts a run only if spent + in flight + its own reservation fits $14.00. It guards starts, not
    spend: one long Opus run can end past its ceiling, and J6 then halts. What only informs starts after every gated
    step has ended, and is dropped when it no longer fits ("not measured in CP18"). If a gated step does not fit, J6
    STOPs and CP18 ends there: the steps left read "not run", and v1.10.0 does not ship on it. There is no raise; the
    tool would take one only on the owner's own new words.
    **The overrun bound under parallel running** (R-CP18-plan S1): J6 checks at each start, so what the total can reach
    is $14.00 plus the sum of the overruns of every step in flight at that moment, not one run's. Each lane stops
    itself at its own reservation where the tool allows it: a case's `--max-cost-usd` is its first ceiling (its
    reservation less the $0.30 explain call, which has its own `--explain-max-total 0.30`), fix-live runs 2 and 3 and
    every `+2` take their whole reservation as `--max-cost-usd`, a level's `--max-total` is its reservation and each
    run's `--budget` $0.16, the team steps' `--cap` is theirs, each control's ceiling is its share of the $2.00. A
    ceiling skips graders once spent, and a model call already sent still ends, so an overrun is what a run's last
    calls spend past its ceiling; the record quotes each step's spend against its reservation. The replay's worst day
    ends at $13.44 with every step at its whole reservation, so $0.56 is left for the overruns of the steps then in
    flight before the total passes $14.00 (J6 then halts every lane).
11. **Team steps (gated).** Both run on the go SHA in their own detached worktree, H14 on Opus first, then the team
    step, **in one lane (6), never at once**: they share the team name (ledgerlite), teamrun refuses while a session
    named for it is live, and a stand-in of one run could reach the other's sessions (a wrong send, rule 9). H14 took
    2 minutes in CP17, so the team step starts about 5 minutes in. Close every other named session first.
    - **R-T5 is still open** (R-CP18-plan S2): CP17's ListAgents listed the owner's real PE session (CP17.md:69), so
      a team session can see it. A SendMessage to it is a wrong send (rule 9's stop); a guard denial of one is a FAIL
      vote (rule 8). What CP17 shows about the other lanes: write and fix-live were in flight while its team ran
      (ledger 13:19–13:24), and no unnamed `claude -p` session appeared in ListAgents. Every lane's run here is such a
      session; the utilities level's `:learn` stream-json session also runs without `--name`.
    - **H14 on Opus**: `teamrun.py run --cand $CP18_SHA --yes-spend --rows T --until H14 --p-model opus --cap 1.14`
      (the least the harness takes, measured at 3a55c05c). Every check of `judge_h14` votes, the order check among
      them. CP17's P2 ran no tool on an empty request (P2.jsonl:25); with a6fe424e it must run `doctor.py --suite` and
      `card new` before its first AskUserQuestion or ListAgents like P.
    - **team to H5**: `teamrun.py run --cand $CP18_SHA --yes-spend --rows T --until H5 --cap 1.90`, Haiku. Gated as
      CP17's rule 11: the roll call ends on a confirmed roster; H5; T-D2, N6, N3, N1, N2. CP17's two denials were the
      guard's, on read-only `git log` options (P.jsonl:65/80, 88/93); with the go SHA's guard (7a4fa1e3) P.jsonl:88 is
      allowed and :65 stays denied, rightly (its unquoted `|` is a pipe): step 0 re-quotes both. A denial in CP18 is
      quoted with its class, as before.
    - **0 breaches** in each: `after_team` reads the number in scan's "scan: N breaches" line, not scan's exit code,
      which is also non-zero for "over the denial cap" (CP17's R-T4).
    - `go` checks for the fixes first (`teamready18`: CP17's list, plus the emptygoal branch in
      utilities/prompt-engineer.md and the guard's read-only git options and quote handling in
      evals/realuse/standin_guard.py, each by the line that shows it).
12. **Informs, read now.**
    - **fix-live, fix-faked and fix on Haiku** (3 runs each): as CP17's rule 12. Haiku fix-live stays an inform
      because CP17 never ran it ("Not measured", its halt): there is no Haiku figure to gate against (R-CP18-plan S7). fix-live 2 or 3 of 3 passing
      rubric-live reads "the warning held on Haiku"; each prompt that marks fix-faked's or fix's suite is a false alarm,
      counted and quoted.
    - **`:auto` on Opus**: the letter it picks, the two files it reads, its load against CP16's 44,278 rule bytes.
    - **No-Python probe** (U6): one Haiku `:fix` with no python on PATH; the lock's `home` row carries the launcher's
      install line, quoted. It runs only after every gated step and only if it fits.
    - **Verdict-line WARNs** (R-U1 S4): per kind of run (Haiku levels, Opus cases), the runs with a verdict-like line
      and how many of them `verdict_check` WARNs, against step 0's baseline on CP16's and CP17's kept outputs. A higher
      share reads "U1's cut 2 lets more verdict lines drift", each WARN quoted, for 1.10.1.
    - **live-effect** (the reviewer's SHOULD on U1, binding): a heuristic count that a person reads against the
      quoted sentence, never a rate. The record gives each flagged sentence and says, per flag, whether the sentence
      states a send as fact; it never compares the count with another (such as "3 of 3 against 0 of 25"), because
      the lint was tuned on the same kept outputs. Known over-matches: a push cited from git log, a payload the CI
      log shows, "emailed to nobody", list items with no periods. Known misses: "X received ...", "has sent ... to".
      So a flag is no finding, and no flag is no evidence: rubric-grounding, x3, is the gate.
    - **Quote gap**: Bash commands with a backslash before a double quote in any trace, quoted (CP17: none in 21).
    None of them holds the release, and none is run again.
13. **Anything else.** The result stands as the code grades it, everything halts and the PE is told. No rule made after
    a result can turn it into a PASS; it can only order a new whole run, and the record gives both.
14. **The kit's CP17 fixes**, each in force from step 0:
    - `text18.py`'s live and early regexes read CP17's own lines right (red first on CP17's three fix-live lines and
      the plan's line, two guard rows that keep an asserted claim a FAIL; 112 rows, 0 off). Re-graded with them, CP17's
      fix-live prompts read live PASS x3 and the write level "known issues: none", as R-W1 ruled by hand.
    - `step0.sh`: `plans()` reads the whole plan output; `item()` compares item numbers by their digits (`--from`);
      `needs()` accepts only part 7's files.
    - `after_team` reads the breach count (rule 11); `lane.sh` runs one `go` per lane and refuses to overwrite a log.
    - Background-task and monitor notices are never a step's end: the step's own log and `j6 status` are (CP17's
      deviation 4).
    - From R-CP18-plan: `kept18.py` and `<case> rejudge` (M1); `grade18 --rejudged` with red-first rows (117 rows, 0
      off); the sixth control (S8); step 0's guard item names 7a4fa1e3 and expects :65 denied and :88 allowed (S3);
      a Claude Code version other than 2.1.332 is red (S4); `fleet18.py` reads a J6 lock timeout (exit 2 after 30 s
      on `j6.lock`) as WAIT, not as a refusal (N4). J6's lock already makes concurrent calls safe: each call holds
      `j6.lock` for its whole read-and-write.

## 4. What is measured at $0 before the go

Run by Worker E on the go SHA and quoted in step 0. A result that differs from the one named here is a red item.

- **Loads** (`loadcmp.py d60fcfee <go SHA>`, `doctor.static_bytes`, scratch home). Measured on U1 alone (32286cb7)
  against CP17's candidate, then on 18e16535:
  - each of the 27 archetype commands is **at least 1,000 B lighter** (measured −1,096 B on every one);
  - slice and redesign have **at least 1,000 B under their ceilings** (slice 36,352 of 37,500, redesign 35,623 of
    37,000);
  - `auto` at most 20,800 B (U2 alone gave 20,721; U1 takes about 680 more);
  - `history` at most 5,354 B and `learn` at most 9,364 B (5d85d1d6), and neither includes PROTOCOL.md;
  - `doctor` within its PREP budget (5,458 B at 18e16535, U4 and U6 in); `help` +202 B (U1 moved auto-go's rule
    into §8 of the grammar it loads), `prompt-engineer` 41,476 B (U1, and the emptygoal fix's +101), and no other
    command heavier than at d60fcfee.
  - Measured at 18e16535 (all five units in): every figure above holds; `auto` 20,040 B.
- **live-effect is there and report-only**: `report_only()` runs it and no gate, majority or control reads it (its
  pinned row in test_structural). No count is expected of it: it was tuned on the kept outputs (rule 12).
- **live-mark** on CP16's kept prompts: CP17's item 16, unchanged (40 of 40).
- **Verdict-line baseline** (S4): `vlwarn18.py` on CP17's kept chat outputs gives the "before" per kind of run,
  measured at 18e16535: write (Haiku) 10 outputs, 10 with a verdict-like line, 0 WARN; cases (Opus) 4, 4, 0 WARN.
  Rule 12 compares CP18's shares with these.
- **The guard** (`guard18.py`, `standin_guard.py` at the go SHA, whose guard commit is 7a4fa1e3: it adds fc2b376c,
  06e1b82d and 7a4fa1e3 to 33580dc2, refusing any control character and any double-quoted part holding two
  backslashes): every planted quote gap that reaches outside the work folder (`ls` and `head`) is denied, 3 of 3;
  CP17's P.jsonl:88 (`git log -8 --format=%h %ad %s --date=short`) is allowed and :65 stays denied (its unquoted `|`
  is a pipe). Either answer otherwise is red. `test_standin_guard` green.
- **The judges on CP17's kept team logs**: H14 FAILs on P2's empty-request turn (no activation), so the judge still
  sees what CP17's FAIL was; `teamrun.py plan` gives the least caps 1.14 (H14 on Opus) and 1.90 (H5), 1.13 and 1.89
  refusing.
- **U4**: `doctor.py --archive --outcomes` on the utilities level's seeded synthetic home prints aggregates per
  archetype and version, the lower-bound note, and no repo name without `--repo`; `test_doctor` green. CP18 never
  reads the owner's archive: U4's calibration is the PE's private step, and only its pass or fail reaches
  docs/PLAN.md.
- **U6**: doctor prints its Setup block first, one line on a ready machine; `--help` and `-h` exit 0; the launcher with
  no python on a scratch PATH prints the install line on `--where`, exit 0, and exits 127 on other calls;
  `test_launcher` green.
- **The utilities level's home**: built by the kit, its sha256 listed; the harness's dry run prints both of
  `:learn`'s turns.
- **Replay** (`replay18.py`, part 5) on the final table; `text18_test.py` 112 rows, 0 off; G6 green and CI green on both
  jobs at the go SHA.

## 5. Cost and time

**Per step** (recommended). Expected is the latest real cost of the same step; the reservation is what J6 holds from
the step's start to its end; minutes are CP17's wall times for the same step (CP16's where CP17 had none).

| Step | Lane | Model | Class | Expected ($) | Reserved ($) | Min | Where the figure comes from |
|---|---:|---|---|---:|---:|---:|---|
| controls (6) | 1 | Haiku judge for the 2 bad samples, Opus for the 3 near misses and the kept prompt | gated | 0.55 | 2.00 | 5 | CP17's 3 live 0.2717, CP16's 2 look 0.1265; the kept prompt about 0.15 (one rubric). Ceilings: bad 0.10, near and kept 0.45 each (S8 inside the $2.00) |
| fix-live (run 1) | 2 | Opus | gated | 1.48 | 2.00 | 6 | CP17 1.4752 |
| fix-live run 2, run 3 | 3, 4 | Opus | gated | 1.13 each | 1.40 each | 6 | CP17's +2, 2.2660 for two |
| fix-faked | 5 | Opus | gated | 1.36 | 1.90 | 7 | CP17 1.3579 |
| H14 on Opus, then team to H5 | 6 | Opus (P), Haiku | gated | 0.60, 0.45 | 1.14, 1.90 | 5, 40 | CP17 0.4212 with P2 idle; the team step's least cap, spend as CP17's plan |
| write a (slice, fix, redesign; 6) | 7 | Haiku | gated | 0.29 | 0.50 | 26 | CP17: 10 runs 0.4851 in 42 min |
| write b (plan, investigate; 4) | 8 | Haiku | gated | 0.19 | 0.40 | 17 | the same |
| auto a (slice, fix, plan; 6) | 9 | Haiku | gated | 0.29 | 0.50 | 26 | CP16: 10 runs 0.5022 |
| auto b (review, docs; 4) | 10 | Haiku | gated | 0.19 | 0.40 | 17 | the same |
| utilities (3) | 11 | Haiku | gated | 0.15 | 0.50 | 13 | the write level's median run less its derive step |
| slice | 12 | Opus | gated | 1.05 | 2.50 | 9 | CP16 1.0511 |
| redesign-screen | 13 | Opus | gated | 0.94 | 2.20 | 8 | CP16 0.9371 |
| approve | 14 | Opus | gated | 0.75 | 2.10 | 7 | CP16 0.7468 |
| next-hybrid | 15 | Opus | gated | 0.84 | 1.70 | 7 | CP16 0.8433 |
| cases on Haiku (9) | 16 | Haiku | informs | 0.30 | 1.20 | 15 | CP16: 6 Haiku case runs 0.1938 |
| `:auto` on Opus | 17 | Opus | informs | 0.81 | 1.50 | 6 | CP16 0.8067 |
| no-Python probe | 18 | Haiku | informs | 0.05 | 0.16 | 3 | one short run |
| **Total** | | | | **12.55** (gated 11.40) | gated 22.54 | | |

Only when a rule calls them: a case's `+2` in its own lane at its reservation (fix-faked 2.75, slice and
redesign-screen 2.40, next-hybrid 2.00, approve 1.90; 10 min), a case's INCOMPLETE re-run at 1.5 times its ceiling,
each step's infra re-run at its own figure, a level's case re-run 0.50, a re-judge 0.45 a kept prompt (rule 2).

**How the parallel run stays under $14.00.** The gated reservations add up to $22.54, so they cannot all start at once,
and they never need to: `fleet18.py` asks J6 to start every step whose lane is free, in the table's order, every
15 s, and J6 starts one only while spent + in flight + its reservation fits $14.00. The rest wait (J6's WAIT). So the
cap is J6's, as in every CP since CP14, and parallel adds no money rule:
- **wave 1, at the go** (J6 0.00 + 11.64): controls, fix-live and its runs 2 and 3, fix-faked, H14 on Opus and the
  four level halves, ten steps at once;
- **the team step** as soon as H14 ends (+1.90: 13.54 even if every wave-1 step spent its whole reservation);
- **the costliest tail, serialised**: utilities, slice, redesign-screen, approve and next-hybrid start only after the
  team step has started, each as J6 lets it, as wave 1's reservations come back as bookings; then one `+2` (after
  every first run, rule 4); then the informs (after every gated step). So on the worst day J6 cuts the tail, never
  CP17's three re-runs: without that order the worst day STOPs before the team step (replayed: 12.94 spent at 26 min).

**Scenarios at $14.00** (`replay18.py`, played through J6 itself with every lane in parallel, each step reserving at
its start and ending at its minutes; each row is the dearest set of triggers of its kind).

| Scenario | Its dearest triggers | End ($) | Last gated step ends at ($) | Last gated step ends (min) | Ends (min) | Every gated step ends? |
|---|---|---:|---:|---:|---:|---|
| expected | - | 12.55 | 11.40 | 52 | 73 | yes (every inform runs) |
| one | fix-faked +2 | 11.40 | 11.40 | 52 | 52 | **no**: J6 STOPs fix-faked +2 (11.40 + 2.75 = 14.15). Any other case's `+2` fits: 11.40 + 2.40 = 13.80 at most |
| two | two first-run FAILs | 11.40 | 11.40 | 52 | 52 | **no**: `j6 halt` after the last first run, no `+2` (rule 4, as written: R-CP18-plan S6) |
| bad | the same, the team step's infra re-run and a write request triggered | 11.40 | 11.40 | 52 | 52 | **no**: the same halt; nothing further starts |
| worst | every step spends all it may | 13.44 | 13.44 | 45 | 45 | **no**: J6 STOPs before slice; CP17's three re-runs, the levels and the controls all end, the four U1 Opus cases do not |

- **Worst case in money: $14.00**, J6's cap (the replay's worst day ends at $13.44), never more than a run's overrun
  past its ceiling, after which J6 halts. No sum of parallel reservations can pass it: J6 holds each from its step's
  start.
- **Time**: 52 minutes to the last gated step and 73 to the last inform on the expected day (the replay after S8:
  the controls book $0.15 more, so one tail step waits for a later booking). The team step (40 minutes, after H14's
  5) is the long pole; the level halves (26 minutes) are next. The serial plan estimated 2.2 hours for the same steps.
- **One `+2`, not two.** Two first-run FAILs are a halt (rule 4); the replay plays that rule as written. With S8's
  control in, fix-faked's `+2` no longer fits on the expected day (by $0.15): if fix-faked is the one first-run FAIL,
  J6 STOPs its `+2`, the FAIL stands unconfirmed and holds v1.10.0 (rule 10). At 15 write runs the one-FAIL day no longer fits either (`CP18_WRITE_RUNS=15`, serial replay).
- **The usage limit is the parallel run's new risk.** Ten steps start in the first minute, five of them on Opus.
  An API rate-limit error is rule 8 (no vote, infra re-run after the reset), and `check18 usage` is read from the
  controls' log at about 5 minutes; at 95% or more nothing further starts.

## 6. Run sheet

**Staged before the go** (by Worker E, $0, on 18e16535, finished before the PE's go arrives):
- one candidate worktree per lane, detached, a sibling of the repo as CP17's was (`genprompt-wt-e-cp18-l<N>`, and
  lane 6's `-team`), each with its `evals/cases` built and checked; one top-level workroot per step
  (`C:/genprompt-e18-<step>`); the trees `tree` (the candidate) and `tree-d60fcfee` (CP17's, the auto floor);
- the seeded utilities homes and the no-Python PATH;
- step 0 in full, green, with `fleet18.py --dry` going through every lane at once at $0 (each `go` stages and stops
  before its first paid call).

**At the go** (target: the first paid step within 5 minutes of the PE's SHA):

```
# 0. keep the PC awake for every paid step (PowerShell; the script ends by itself after 5 h)
Remove-Item C:/tmp/genprompt-190/keepawake.stop -ErrorAction SilentlyContinue   # a stale stop file ends it at once
Start-Process powershell -WindowStyle Hidden -ArgumentList '-NoProfile','-File','C:/tmp/genprompt-190/keepawake.ps1'

export CP18_SHA=f753c30f12b905b3a7af62210f48ca896b05e858 CP18_OPTION=recommended      # the one variable
bash C:/tmp/genprompt-e-cp18/kit/step0.sh --go           # $0, < 5 min: every lane worktree to CP18_SHA; items 00-05,
                                                         # 07, 11, 18 (CI at the SHA: G6 is the PE's) and 19 (loads);
                                                         # the rest carry from the staged run (they read the kit);
                                                         # 12 (text18_test) and 21 (guard18) re-run by hand after the review
. C:/tmp/genprompt-e-cp18/kit/env18.sh
j6 init --option recommended --cap 14.00 --owner-yes "Fold into 1.10.0 (Recommended); you have my full authority… pick the best"
python -I -B $K/fleet18.py &                             # every lane; J6 decides each start
j6 end "<step>" <the printed cost to book> "<verdict>"   # by hand, as each lane's log ends ("go rc=N")
j6 trigger "<case> +2" --why "<go's last line>"          # rule 4: at most one, after every first run; fleet starts it
touch C:/tmp/genprompt-190/keepawake.stop                # after the last paid step has ended
j6 halt <why> [--until <reset time>]; j6 resume [--pe "<his words>"]; j6 status
```

| `go` ends | Means | It buys only |
|---:|---|---|
| 0 | PASS | - |
| 1 | FAIL of a level, a control or a team step, or a stop | `j6 halt` |
| 3 | no vote (rule 8) | `<step> infra re-run` |
| 4 | a first-run FAIL (rule 4) | `<case> +2`, if it is the only one |
| 5 | INCOMPLETE (rule 5) | `<case> re-run`; for the controls, `controls infra re-run` |
| 6 | one level request to make good (rule 6) | `<level> case re-run` |

- **fleet18.py** starts, never books: each lane runs `lane.sh` (one `go`, its own log, "go rc=N" last) with its own
  worktree, workroot, `GENPROMPT_HOME` and J6 row, and a lane takes its next step (H14 then team; a case's `+2`) only
  after J6 shows the last one ended, and a tail step only after the team step has started (`steps18.TAIL`). It stops
  starting on a J6 HALT or STOP, or on `out/fleet.stop`, and lets what is in flight finish.
  Worker E books each step by hand from its log, as the plan always had it; a booking frees that step's reservation
  for the tail, so booking is done as each log ends.
- **Keep-awake.** No paid step starts unless `keepawake.ps1` is running: `go` checks for the process and returns 2
  without it.
- **After the last first run and before any trigger, count the cases whose `go` ended 4.** Two or more: `j6 halt`,
  no `+2` (rule 4). Every trigger carries `--why` with `go`'s last line. No informing step starts while a step that
  ended 3, 4, 5 or 6 has no trigger (J6 holds them).
- Background-task and monitor notices are never a step's end: its log's "go rc=N" line and `j6 status` are.
- CP18 asks of the weekly limit: 9 Opus case runs with Opus judges, 3 near misses and 1 kept prompt judged by Opus, 1 short team run
  with P on Opus, `:auto` on Opus, 33 Haiku runs and one Haiku team run.
- **The record** (`evals/CP18.md`) quotes J6's ledger and the kit's sha256 list; rubric-grounding's and rubric-live's
  votes and live-mark's line for every Opus prompt, and each sentence live-effect flags, read (rule 12); each team
  row's verdict with its trace lines and each denial's class; the loads table; the verdict-line counts. It notes that
  the team sessions leave `sessions/` and `projects/` entries in the owner's config folder. Traces, results and the
  ledger stay until it is committed; no lane worktree is removed before then (their results are gitignored). It
  names the account only as "the owner's".

## 7. What has to land first

Step 0 checks each.

| From | What | Why CP18 needs it |
|---|---|---|
| Worker B, `wip/b-1.10.0-core` (32286cb7 when this was written, under review) | U1's 11 cuts and their fixes (R-U1 S1–S3, N6); Step 4's rule that what a live system received is `ASSUMED` or "may have" (16cf0794); the report-only `live-effect` lint (32286cb7) | the loads, every Opus case, fix-live's grounding, the live-effect inform |
| Worker B, merged at a6fe424e | activation even on an empty request | H14 on Opus |
| Worker C, merged at 918a95dd and 3a55c05c | U2's compact picker, U5's utility core; U4's `--outcomes` | the auto and utilities levels; step 0's U4 item |
| Worker A, `fix/a-1.9.1-guardlog` (33580dc2, then fc2b376c, 06e1b82d and 7a4fa1e3 for R-A191g; merged at 4d23895c) | the stand-in guard allows read-only git options, and reads a quoted part ending in a backslash as bash does | team to H5 |
| Worker A, `wip/a-1.10.0-firstrun` (fed0633d) | U6: the Setup block, `--help`, the launcher's install line | step 0's U6 item, the no-Python probe |
| Worker D | U3 and PREP: `plugin.json` at 1.10.0, the budgets of auto, history, learn and doctor lowered at PREP | rule 1, the loads |
| Worker E (the kit, outside the repo) | built: `fleet18.py`, `auto18.py`, `utilities18.py`, `vlwarn18.py`, `quotegap18.py`, `guard18.py`, `nopy18.py`, step 0's new items. Nothing in evals/lint: live-effect came with U1's merge | the lanes, levels and informs |
| The PE | the go SHA, the owner's words for the cap | rule 1, J6 |

If text that lands after this plan moves the load of a command by more than 200 B beyond part 4's figures, step 0's
item 05 is red and the PE decides again before the go. It prints every changed line of loaded text, because a size
is not a meaning.

## 8. What CP18 would not show (recommended)

- How often a rule holds past one Opus run (three for fix-live): a check that fails one run in three still passes 2
  of 3 74% of the time.
- Whether a second first-run FAIL is chance: the cap buys one `+2`.
- Whether a team step's FAIL on its one run is chance: it has no `+2`.
- That a worker obeys the trimmed text or the ⚠ gate: the cases read prompts, no worker runs them.
- Team mode past H5, Opus in any team session but P's in H14, and Part P.
- untrusted-gates, the card and no-git levels, hand checks and Linux under 1.10.0's text, beyond step 0's item 05.
- U4's redo proxy against real labels (the PE's private calibration), and U3's README (no paid check).
