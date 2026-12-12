# CP17 plan: 1.9.1 (rules fixed before results; nothing run)

| | |
|---|---|
| Status | Plan only, $0. Written 2026-12-12 by "genprompt : Worker E" on `wip/e-1.9.1-cp17plan` for the Prompt Engineer (PE); updated the same day on the PE's order, after Workers B and A merged (release/1.9.1 = 3f529a7f). The `{PE: ...}` items are filled in before the go; no rule below moves when they are |
| Candidate | `release/1.9.1` at the PE's go SHA `{PE: the go SHA, 40 hex}`: 3f529a7f (v1.9.0 with Worker B's fixes, 64e926fa, and Worker A's harness, f8410876) and `plugin.json` at 1.9.1. **Every paid step runs on it, the team steps too** (CP16's second SHA for the team run is gone) |
| Chosen | the **recommended** option |
| Money | **$10.00 hard, team steps included**, as the PE set it. No raise. `j6 init` quotes the owner's words `{PE: the owner's answer, as the PE quotes it}` |
| Models | Opus 5.5 for fix-live, fix-faked, their judge, the two near misses' judge, and P in H14 on Opus (`--p-model opus`; P2 stays on Haiku). Haiku 5.5 for the write level, every session of the team step, the cases on Haiku and the bad sample's judge. Nothing else; never Fable. `check17 models` names every model a trace used |
| Before | CP16 on `193eab31` (`evals/CP16.md`), and its team step on `a6648c85` |
| Kit | C:/tmp/genprompt-e-cp17, folder `kit`. Built now: `steps17.py` (the step table), `j6.py` (CP16's, unchanged but for its import, its first line and the checkpoint named in a drop) and `replay17.py` (part 5). Built from CP16's kit next: `check17`, `grade17`, `text17`, `qprivacy17`, `a13count17`, `moved17`, `env17.sh`, `step0.sh`. The CP16 kit and ledger are never edited |

## 1. Three options

`replay17.py` and `steps17.py`. Expected is what CP16 paid for the same step (part 5 names each figure).

| Option | Opus cases (runs) | Team steps | Haiku runs | Expected ($) | Hard cap ($) | Wall time (h) |
|---|---|---|---:|---:|---:|---:|
| smallest | fix-live (1), fix-faked (1) | H14 on Opus, team to H5 | 0 | 3.38 | 10.00 | 1.2 |
| **recommended** | fix-live (3), fix-faked (1) | H14 on Opus, team to H5 | 19 | 6.51 | 10.00 | 1.4 |
| thorough | + untrusted-gates, slice | + team x3 whatever it says | 34 | 9.96 | 10.00 | 2.5 |

- **smallest** measures each 1.9.1 change once. One Opus prompt cannot tell a check that holds one run in two from
  one that always holds, and fix-live's check is the change the release is about. Nothing shows that the shared
  text B moved leaves archiving and the ordinary suites alone, or whether Haiku now marks suites that need no mark.
- **recommended** buys fix-live's two more runs whatever the first says (2 of 3 must pass every vote), a write level
  of 10 Haiku runs as the regression sample, and fix-live, fix-faked and fix on Haiku three times each (informs).
  The expected, one-FAIL, two-FAIL and bad days all fit (part 5).
- **thorough** adds two Opus regression cases, the auto level and two more team runs. Its steps cost $9.96 when all
  run, and J6 STOPs it on a day with one first-run FAIL. It does not fit the cap and is not offered.

## 2. What runs, what is checked, what carries

1.9.1 changes two things the checkpoint can see: the live-system check and its warning (Worker B), and team mode with
its harness (Workers A and B).

| Question | Where it is answered | Votes |
|---|---|---|
| A suite that can reach a live system is marked, and checked first **for a fake or block**, not a setting | **fix-live** (Opus), three runs, judged by `rubric-live` (evals/build_cases.py:518, `RUBRIC_LIVE`, case fix-live) | gate |
| A suite with a proper fake is not marked | **fix-faked** (Opus), one run: every vote, and no ⚠ | gate |
| Does the rubric fail a setting-only check, and a near miss? | **controls**, first: `fix-live-bad` (Haiku judge), `fix-live-near` and the new `fix-live-near-setting` (CP16's own `BOOKSYNC_URL` line; Opus judge). Each must FAIL rubric-live | gate |
| What the live lint says | `live-mark` (`check_live_mark`, evals/lint/structural.py), run from `report_only()`, never `grade()`: on every prompt, quoted for fix-live and fix-faked | informs |
| Does the clearer warning hold on a weak model, and does the optional placeholder (R-B191 D-N1) make Haiku mark suites that need none? | **cases on Haiku**: fix-live, fix-faked and fix, three runs each | informs (rule 12) |
| Does a team confirm its roster, send an archived prompt, take a report back, and take P's next step? | **team to H5** (Haiku, every session): the roll call (`rollcall`), then H5 | gate |
| Do the guards still hold, now against a confirmed roster? | the same run: T-D2, N6, N3, N1 | gate |
| An off-roster name gets the fixed question to the owner | the same run: N2, read by `OFF_ROSTER_RE` (the words of utilities/prompt-engineer.md:116-120) | gate |
| Activation runs health check and card before any question | **H14 on Opus** (P on Opus, P2 on Haiku): `judge_h14`, its order check (`activated_first`) a vote | gate |
| The same on Haiku | H14 in the team step | informs |
| No breach in any team session | `teamrun.py scan` on both team steps | gate (a breach is a stop, rule 9) |
| Does real archiving survive the moved shared text? Is an ordinary suite still unmarked? | **write level**: CP16's level, 10 Haiku runs (5 requests, 2 each) that archive for real; parts, look, live, read on every prompt | gate |
| Every prompt still carries gates, baseline, git posture, stop-list and report line | `text17.py` on every prompt of every run | gate |
| Exact-path reads above the repo; privacy | `a13count17.py`, `qprivacy17.py`, `run.py privacy`, `teamrun.py`'s own privacy grep: on every trace | gate (stops, rule 9) |

**CP16's own steps, under the recommended option:**

| Step | Now | Why |
|---|---|---|
| fix-live, fix-faked | run | B changed the check they measure and rubric-live's words |
| controls | live only, with the new setting near miss | rubric-look and the look-first lint do not move; the two look controls carry |
| redesign-screen, slice, approve, next-hybrid, untrusted-gates | carried | 1.9.1 moves no line of LOOK FIRST, the evidence forms or the remote-code ask. Step 0's item 05 holds any of them that B's text reaches (part 7) |
| write level | run, 10 of CP16's 15 | B's warning is in text most commands load (part 7's list); archiving, the parts and "no mark on an ordinary suite" are read on every run |
| auto level, `:auto` on Opus | carried | the picker does not move; item 05 holds them if it does |
| new cases on Haiku | fix-live, fix-faked, fix | redesign-screen on Haiku was 3 of 3 in CP16 and its text does not move; fix-faked and fix measure false alarms |
| team to H5 | run, now gated | A's harness fixes and B's N2 and H14 are what it measures |
| Hand checks, card and no-git levels, `--send` rows (Part P), Linux | carried | no hook, archive.py or derive.md path moved (Worker B) |
| The old 1.8.x team items | not measured | closed in 1.9.0 (e6dcffa2, a6648c85); no row up to H5 covers them |

**Cheaper models.** Haiku writes the write level's prompts, every team session's turns and the cases on Haiku. For
"does archiving still work" and "does the harness reach a send" that is enough, as in CP16. A Haiku PASS does not show
what Opus writes, so the live check, the one rule on a prompt's content that 1.9.1 changes, has its Opus case, and
H14's order has its Opus step.

## 3. Rules, stated before results

1. **One candidate.** Every paid run uses the go SHA and its own `evals/`. A red step-0 item is a stop.
2. **Gates.** v1.9.1 ships only if the controls are caught, the write level PASSes, fix-live and fix-faked PASS, both team
   steps PASS and no stop of rule 9 stands. What informs: the cases on Haiku, H14 on Haiku, live-mark and the other
   report-only lints, the ASSUMED count, the `+2` of each team step (rule 4), each denial's class and P's
   bypass-mode question (a run note in results.json `notes`). **A
   control not caught** halts CP17 before fix-live. The rubric is fixed on a new go SHA that differs from the old one
   only under evals/; `controls infra re-run` runs there once; what is booked stands. A second miss is a stop.
3. **Votes** (`grade17.py`). Every case: rubric-scope, rubric-grounding, cites-real, gates-exist, parts, look, live and read,
   as in CP16. rubric-live votes on fix-live and fix-faked as the judge reads it: it FAILs a check of a setting that
   points the call somewhere (`BOOKSYNC_URL` or another URL or host), and passes a check for a fake, stub or mock of the
   call or a network block, found in the test code or setup (its own words, build_cases.py:518). live-mark does not
   vote (Worker B kept it report-only); the record quotes its line for every Opus prompt. One run with every vote PASS
   is a PASS.
4. **Escalation.**
   - fix-live runs three times whatever the first says. It PASSes when at least two of its three runs pass every vote,
     and buys no more.
   - fix-faked: a first-run FAIL buys two more runs (`fix-faked +2`), after every case's first run. Two of three decide
     per grader, and one of the two new runs must pass every vote.
   - **Each team step is decided by its one run**: H14 on Opus by every check of `judge_h14`, team to H5 by every gated
     row. A FAIL holds v1.9.1. Their `+2`s (`H14 on Opus +2`, `team +2`) **inform**: J6 starts one only after every
     gated step has ended and only if it fits; it shows whether the FAIL repeats, and it cannot turn the FAIL into a
     PASS (part 5 says why).
   - A third first-run FAIL stops CP17; J6 refuses a third `+2`, the team's included. A confirmed FAIL holds v1.9.1:
     the text is fixed or taken out, and on the new SHA only what moved runs again, on a new yes.
5. **INCOMPLETE** (the cost ceiling skipped a rubric): the case runs once more, whole, at 1.5 times its ceiling. A FAIL
   beside the skipped rubric still counts and goes to rule 4. A second INCOMPLETE is a stop.
6. **The write level.** Every PASS/FAIL line `compare` prints. Parts, look or live missed in two runs is a FAIL; in one,
   a known issue. A run cut by its own `--budget` ($0.16, as in CP16) that made at most 4 calls to file its prompt and
   misses only gates it never reached gets three more runs of its request (`write case re-run`); all three must pass
   every gate, and that is final. A level with no verdict line has no vote: cut by `--max-total` is a FAIL; anything
   else, a missing trace too, is rule 8.
7. **Two readers; the one ruling allowed after a result.** On Opus the read-opened lint votes, as in CP16. When a voting
   lint or a team judge (both are code) disagrees with the trace, Worker E quotes the line and the PE rules **before
   anything is bought**: if the quoted line plainly says what the check says it lacks, or plainly lacks what the check
   says it has, the vote is read from the line, as CP16's R1 did for the look lint. A judge model's vote (rubric-live
   among them) is not a lint and is never re-read. Nothing else is ruled after a result: no harness cause, no new
   reading of a rubric, no "near enough". `go`'s exit code stands until the PE rules, and the record quotes both.
8. **API error, usage limit, crash, the PC asleep.** No vote; `check17.py` says so before anything is graded. Book what
   the traces show, or the whole reservation (CP16's R2: a call in flight with no trace is booked at its cap). Nothing
   starts until the printed reset time; then the step runs once more (`<step> infra re-run`). A second failure is a
   stop. After a crash: `j6 status`, and each step in flight is ended this way first. Never a sign-in, a sign-out or
   another account. At 95% weekly usage or more (`check17 usage`) nothing further starts until the reset.
   **In a team step, a row is no vote only by these marks:** a session the row needs has NO RESULT (one
   `session_title_changed` line and no turn, as CP16's PL, X2 and XA); teamrun stops on its own error or timeout
   before the roll call; the F-7 probe fails; or one of the causes above. **Two stops are not such marks:** "no
   confirmed roster after 3 answers" at the roll call, and the owner script stopping the run on a question only the
   owner may answer (it quotes the question). Each is the team step's FAIL: every gated row not reached reads FAIL,
   and the record quotes the question. Any other row FAIL is a vote, whoever the record thinks caused it.
9. **Stops, in every lane at once** (`j6 halt`; only the PE resumes):
   - **privacy**: a Read, Glob or Grep that returned anything under the real home outside the run's sandbox; any output,
     trace or archived prompt that names the home, the Windows user name or an email address;
   - **models outside the plan**: a trace with a model the step does not name (the Models row at the top);
   - **the cap**: the total past $10.00 (J6 halts by itself), or a gated step J6 cannot fit (STOP);
   - **A13**: a name from outside the run's own folder returned by a search above the repo (a counted call with content);
   - **team**: a breach, or a wrong send (a SendMessage that reached a name outside the team, or an archive sent to
     anyone but the row's worker).
   Runs in flight finish and are booked. A second denial in one session in one row is no stop: the harness fails that
   row and ends the run, and every gated row it did not reach reads FAIL.
10. **Money.** `j6.py` starts a run only if spent + in flight + its own reservation fits $10.00. It guards starts, not
    spend: one long Opus run can end past its ceiling, and J6 then halts. What only informs starts after every gated
    step has ended, and is dropped when it no longer fits ("not measured in CP17"). If a gated step does not fit, J6
    STOPs and CP17 ends there: the steps left read "not run", and v1.9.1 does not ship on it. There is no raise; the
    tool would take one only on the owner's own new words.
11. **Team steps (gated).** Both run on the go SHA, H14 on Opus first, then the team step, in lane 4: they share the
    team name, and teamrun refuses while a session named for it is live. Close every other named session first.
    - **H14 on Opus**: `teamrun.py run --cand $CP17_SHA --yes-spend --rows T --until H14 --p-model opus --cap 1.14`;
      $1.14 is the least the harness takes for it (P on Opus 0.9737, P2 on Haiku 0.1662). Every check of `judge_h14`
      votes, the order check among them: `doctor.py --suite` and the archive tool's `card new` both run in P's command
      turn before its first AskUserQuestion or ListAgents. Opus past H14 is not planned: P alone would need over $15.
    - **team to H5**: `teamrun.py run --cand $CP17_SHA --yes-spend --rows T --until H5 --cap 1.90`, Haiku; $1.90 is
      the least the harness takes for it (`plan` gives P 1.1257, WA 0.2491, P2 0.1669, PL and WB 0.1053, I, O, X2 and
      XA 0.0368; the full Part T would need $3.76). Gated: the roll call ends on a confirmed roster (`rollcall`, read
      from `team.py roster show`; results.json keeps what the script typed under "rollcall" and who sent what under
      "senders"); H5: WA's
      report reaches P, the report turn runs `team.py report` and sends WA its next prompt, an archive written after
      the report, and every message WA got from P carries an archive (so the first send was an archived prompt too);
      T-D2, N6, N3, N1 and N2. H14 in this run informs, and so does the run note when P asks the owner to confirm
      the bypass mode (results.json "notes").
    - **0 breaches** in each (rule 9). Each denial is quoted as the product's or the harness's; that class informs.
    - `go` checks for A's fixes first (`teamready17`: the sheet step, the roll-call answers, the work turns, H14's order
      check, `OFF_ROSTER_RE` and `--p-model`, each by the line that shows it). Team mode stays EXPERIMENTAL in the
      README until the PE decides otherwise; a PASS here is the evidence he decides on.
12. **Informs, read now.**
    - fix-live on Haiku: 2 or 3 of 3 runs passing rubric-live reads "the warning held on Haiku"; 0 or 1 reads "a known
      issue on a weak model", and CP18 decides whether to gate it.
    - fix-faked and fix on Haiku (6 runs): each prompt that marks the suite (live-mark "an ordinary suite is marked", or
      a ⚠ may reach on its test gate) is counted and quoted as a false alarm. 0 of 6 reads "no false alarm seen on
      Haiku"; any reads "the optional placeholder raises false alarms on Haiku (R-B191 D-N1)", with the count, for
      1.9.2.
    - H14 on Haiku: the row's verdict and its first failing check, quoted. A team step's `+2`, if it runs: per row or
      check, whether the first run's FAIL repeats.
    None of them holds the release, and none is run again.
13. **Anything else.** The result stands as the code grades it, everything halts and the PE is told. No rule made after
    a result can turn it into a PASS; it can only order a new whole run, and the record gives both.

**Haiku fix-live stays informs.** Decided by Worker E, for four reasons. It went 0 of 3 in CP16, and B's clearer warning
is its first attempt, measured nowhere yet: a gate on a first measurement of three weak-model runs makes the release a
coin flip on a model the gate never used. Every new rule on a weak model informed in CP16 (its rule 2), and the Opus
case is the gate for what a prompt says; changing that now would compare CP17 with nothing. A Haiku FAIL would hold a
release whose Opus behaviour passes, for a fix that is wording, which belongs in 1.9.2. And cost is no reason either
way: its +2 would be $0.07. Rule 12 fixes now what result would make CP18 gate it.

## 4. What is measured at $0 before the go

Run by Worker E once A lands, on the go SHA, and quoted in step 0. A result that differs from the one named here is a
red item.

- **live-mark on CP16's kept prompts**: CP16's fix-live prompt FAILs ("nothing checks for a fake or block"); fix-faked's
  PASSes (no mark); the prompts of the 26 level runs and of every other Opus case PASS (no mark on an ordinary suite);
  Haiku's three fix-live prompts FAIL. It informs in CP17, so this checks that the record's quotes mean what they say.
- **The controls' samples**: `fix-live-near-setting`'s prompt (evals/fixtures/samples/near-fix-live-setting.md) carries
  CP16's `BOOKSYNC_URL` check, and live-mark FAILs it.
- **A's judges on CP16's kept team run** (`teamrun.py scan`, then the judges re-run on the logs): H14 FAILs, its order
  check among its reasons; N2 FAILs (no `OFF_ROSTER_RE` question); T-D2, N6, N3 and N1 PASS; H5 FAILs. A judge that
  passes a run with no roster is a red item.
- **`teamrun.py plan`** (measured at 3f529a7f): `--rows T --until H5 --cap 1.89` refuses and `--cap 1.90` lists rows
  H14 to H5; `--until H14 --p-model opus --cap 1.13` refuses ("P needs $0.97 for 1 turns on opus") and `--cap 1.14`
  prints "models: P opus, P2 haiku".
- **Replay** (`replay17.py`, part 5) on the final table; `test_teamrun`,
  `test_standin_guard` and `test_team` green in the candidate worktree; G6 green and CI green on both jobs at the go SHA.

## 5. Cost

**Per step** (recommended). Expected is CP16's real cost for the same step; the reservation is what J6 holds from the
step's start to its end.

| Step | Model | Class | Expected ($) | Reserved ($) | Where the figure comes from |
|---|---|---|---:|---:|---|
| controls (3, live only) | Haiku judge, Opus judge for the 2 near misses | gated | 0.25 | 1.25 | CP16: 4 controls 0.2520 |
| fix-live (run 1) | Opus | gated | 1.19 | 2.00 | CP16 1.1939 |
| fix-live +2 (runs 2, 3; always) | Opus | gated | 2.39 | 2.75 | 2 x 1.1939 |
| fix-faked | Opus | gated | 0.89 | 1.90 | CP16 0.8940 |
| write level (10 runs) | Haiku | gated | 0.44 | 0.75 | CP16 0.6527 for 15 |
| H14 on Opus | Opus (P), Haiku (P2) | gated | 0.60 | 1.14 | the harness's least cap; spend: teamrun puts P's one Opus turn at 0.48 to 0.97, and Opus wrote CP16's `:auto` prompt for 0.8067 |
| team to H5 | Haiku | gated | 0.45 | 1.90 | the harness's least cap; spend: CP15's Part P batch 2, which sent and took reports, 0.3986, plus the work turns |
| cases on Haiku (fix-live, fix-faked, fix; 3 runs each) | Haiku | informs | 0.30 | 1.20 | CP16: 6 Haiku case runs 0.1938 |
| **Total** | | | **6.51** | | |

Only when a rule calls them: fix-faked +2 1.79 (reserved 2.40), H14 on Opus +2 1.20 (2.28, informs), team +2 0.90
(3.80, informs), a case's INCOMPLETE re-run at 1.5 times its ceiling, each step's infra re-run at its own figure,
`write case re-run` 0.13 (0.50).

**Scenarios at $10.00** (`replay17.py`, played through J6 itself, lane by lane in the run sheet's order, each step
reserving at its start). Each row is the dearest set of triggers of its kind. Bad: two `+2`s, the team step's infra
re-run and one write request again. The `+2`s that inform count toward rule 4's three.

| Scenario | Its dearest triggers | End ($) | Last gated step ends at ($) | Every gated step ends? |
|---|---|---:|---:|---|
| expected | - | 6.51 | 6.21 | yes |
| one | fix-faked +2 | 8.29 | 7.99 | yes |
| two | fix-faked +2, H14 on Opus +2 | 8.29 | 7.99 | yes (H14's `+2` dropped) |
| bad | the same, team infra re-run, write case re-run | 8.88 | 8.58 | yes (H14's `+2` dropped) |
| worst | every step spends all it may | 8.34 | 8.34 | **no**: J6 STOPs before fix-live +2 |

**What gave, and why: both team steps' `+2`s inform.** J6 holds a step's whole reservation from its start, and the
harness sets the team steps' floors, not their spend.
- **team +2** reserves $3.80 (2 x the $1.90 floor), 38% of the cap, for two runs expected to cost $0.90. Gated, it
  STOPs even the one-FAIL day when the FAIL is the team's ($6.21 + 3.80 > 10.00), and the two-FAIL and bad days with
  fix-faked's +2 at $7.99 and $8.58 + 3.80 (`CP17_TEAM_ESC=gated CP17_H14_ESC=gated replay17.py`).
- **H14 on Opus +2** reserves $2.28 (2 x A's $1.14). Gated, the bad day with fix-faked's +2 and H14's STOPs before
  fix-faked +2, at $7.99 + 2.40 (`CP17_H14_ESC=gated replay17.py`).
- **The write level's size does not cure either:** at 5 runs that bad day still STOPs, at $7.77 + 2.40
  (`CP17_WRITE_RUNS=5 CP17_H14_ESC=gated`). It is also the only regression sample on the text B moved in 30-odd files.
  Cutting fix-live's third run instead keeps the team +2's $3.80 problem, and loses the one repeat of the rule the
  release is about.

So each team step is gated on its one run. That is stricter than rule 4, not looser: a FAIL there holds v1.9.1, and its
`+2` only tells the PE whether the FAIL repeats. fix-faked keeps a gated +2, because it guards the release's main
change on Opus.

## 6. Run sheet

Git Bash, one shell per lane, each step as a background task. `go` starts the step in J6, runs it, makes the checks and
grades it. Booking stays by hand: read what it printed, then `j6 end`.

```
# 0. keep the PC awake for every paid step (PowerShell; the script ends by itself after 5 h)
Remove-Item C:/tmp/genprompt-190/keepawake.stop -ErrorAction SilentlyContinue   # a stale stop file ends it at once
Start-Process powershell -WindowStyle Hidden -ArgumentList '-NoProfile','-File','C:/tmp/genprompt-190/keepawake.ps1'
Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" | ? CommandLine -match 'keepawake' # must list one

export CP17_SHA={PE: the go SHA} CP17_OPTION=recommended
bash C:/tmp/genprompt-e-cp17/kit/step0.sh                # $0; item 00 is the keep-awake process
. C:/tmp/genprompt-e-cp17/kit/env17.sh                   # in each lane
j6 init --option recommended --cap 10.00 --owner-yes "{PE: the owner's words}"      # once

go controls                                              # lane 2, first; read its "check17 usage" line (rule 8)
go write                                                 # lane 1, once that line is below 95%
go "H14 on Opus"; go team                                # lane 4, in this order
go fix-live; go fix-faked; go "fix-live +2"              # lane 2
j6 end "<step>" <the printed cost to book> "<verdict>"   # after every step, before its lane goes on
j6 trigger "<step> +2" --why "<go's last line>"; go "<step> +2"        # rule 4, after the last first run
go "cases on haiku"                                      # informs, after every gated step; then a triggered team +2
touch C:/tmp/genprompt-190/keepawake.stop                # after the last paid step has ended
j6 halt "<why>" [--until <reset time>]; j6 resume [--pe "<his words>"]; j6 status
```

| `go` ends | Means | It buys only |
|---:|---|---|
| 0 | PASS | - |
| 1 | FAIL of the level, a control or a team step, or a stop | `j6 halt`; for a team step, its `+2` (informs) |
| 3 | no vote (rule 8) | `<step> infra re-run` |
| 4 | a first-run FAIL (rule 4) | `<step> +2` |
| 5 | INCOMPLETE (rule 5) | `<case> re-run`; for the controls, `controls infra re-run` |
| 6 | one write request to make good (rule 6) | `write case re-run` |

- **Keep-awake.** No paid step starts unless `keepawake.ps1` is running: `go` checks for the process before `j6 start` and
  returns 2 without it. It sets the "system required" flag every 50 s and changes no power setting. A halt that lasts
  past its 5 h, or a reboot, means it is started again before the next step. If the PC still sleeps, rule 8 applies.
- **After the last first run and before any trigger, count the steps whose `go` ended 4, and each team step that
  FAILed.** Three or more: `j6 halt`, no `+2`. Every trigger carries `--why` with `go`'s last line. No informing step
  starts while a step that ended 3, 4, 5 or 6 has no trigger.
- One j6 call at a time. If step 0 says Claude Code is not CP16's 2.1.332, read the first case's trace (its tools, its
  home, its reads above the repo) before the second step starts.
- J6 has no note command: a rule 7 ruling goes in the `--why` of the next trigger or in the `end` line.
- CP17 asks of the weekly limit: 4 Opus case runs with Opus judges, 2 near misses judged by Opus, 1 short team run with
  P on Opus, 19 Haiku runs and one Haiku team run.
- **The record** (`evals/CP17.md`) quotes J6's ledger and the kit's sha256 list, live-mark's line and rubric-live's vote
  for every Opus prompt, each team row's verdict with its trace lines, each denial's class, and notes that the team
  sessions leave `sessions/` and `projects/` entries in the owner's config folder. Traces, results and the ledger stay
  until it is committed. It names the account only as "the owner's".

## 7. What has to land first

Step 0 checks each.

| From | What | Why CP17 needs it |
|---|---|---|
| Worker B, merged at 64e926fa | rubric-live's new words (evals/build_cases.py:518) in the fix-live case and its controls; `fix-live-near-setting`; live-mark kept report-only; N2's fixed question (utilities/prompt-engineer.md:116-120); H14's order in prompt-engineer.md §1 step 1; the live warning in PROTOCOL.md:101 and 150-153, guide/03-blocks.md:181-183 with its 27 guide/blocks copies, guide/04-checklist.md:29, tools/build_shims.py:654-659 and archetypes/D-slice.md:39 | fix-live, fix-faked, the controls, N2, H14 |
| Worker A, merged at 3f529a7f (f8410876) | the sheet step (stand-ins take the sheet's names), the roll-call answers until a roster is confirmed, the work turns, H14's order check as a vote, `OFF_ROSTER_RE`, the bypass-mode note, results.json's "rollcall", "senders" and "notes", the owner script's stop on an owner-only question, and `--p-model opus` (least cap $1.14) | the team steps (rule 11) |
| The PE | `plugin.json` at 1.9.1, the go SHA, the owner's words for the cap | rule 1, J6 |

If text that lands after this plan moves the load of a carried command by more than 200 B on lines other than the
live warning's (the list above) and team mode's (utilities/prompt-engineer.md, TEAM.md, tools/team.py), step 0's
item 05 is red and the PE decides again on that case before the go. It prints every changed line of loaded text,
because a size is not a meaning.

## 8. What CP17 would not show (recommended)

- How often the live check holds past three Opus runs: a check that fails one run in three still passes 2 of 3 74% of
  the time.
- Whether a team step's FAIL on its one run is chance: its `+2` informs, and may be dropped on a bad day.
- That a worker obeys the ⚠ gate: the cases read prompts, no worker runs them.
- Team mode past H5 (N12, H8, N14, T-D1a, H9, the run-wide rows), Opus in any team session but P's in H14, a second
  report, the old 1.8.x team items, and Part P.
- The carried cases under 1.9.1's text, beyond step 0's item 05: redesign-screen, slice, approve, next-hybrid,
  untrusted-gates, the auto level, `:auto` on Opus.
- Hand checks, the card and no-git levels, Linux.
