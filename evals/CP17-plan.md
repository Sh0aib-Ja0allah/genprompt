# CP17 plan: 1.9.1 (rules fixed before results; nothing run)

| | |
|---|---|
| Status | Plan only, $0. Written 2026-12-12 by "genprompt : Worker E" on `wip/e-1.9.1-cp17plan` for the Prompt Engineer (PE). Every `{A: ...}` and `{B: ...}` waits for Worker A's or Worker B's report; every `{PE: ...}` for the PE. The PE fills them in before the go, and no rule below moves when he does |
| Candidate | `release/1.9.1` at the PE's go SHA `{PE: the go SHA, 40 hex}`: v1.9.0 (fac7eb88) with Worker A's `wip/a-1.9.1-teamrun` and Worker B's `wip/b-1.9.1-fixes` merged, and `plugin.json` at 1.9.1. **Every paid step runs on it, the team steps too** (CP16's second SHA for the team run is gone) |
| Chosen | the **recommended** option |
| Money | **$10.00 hard, team steps included**, as the PE set it. No raise. `j6 init` quotes the owner's words `{PE: the owner's answer, as the PE quotes it}` |
| Models | Opus 5.5 for fix-live, fix-faked, their judge, the two near misses' judge and H14 on Opus. Haiku 5.5 for the write level, the team step (every session), fix-live on Haiku and the bad sample's judge. Nothing else; never Fable. `check17 models` names every model a trace used |
| Before | CP16 on `193eab31` (`evals/CP16.md`), and its team step on `a6648c85` |
| Kit | C:/tmp/genprompt-e-cp17, folder `kit`. Built now: `steps17.py` (the step table), `j6.py` (CP16's, unchanged but for its import, its first line and the checkpoint named in a drop) and `replay17.py` (part 5). Built from CP16's kit after A and B land: `check17`, `grade17`, `text17`, `qprivacy17`, `a13count17`, `moved17`, `env17.sh`, `step0.sh`. The CP16 kit and ledger are never edited |

## 1. Three options

`replay17.py` and `steps17.py`. Expected is what CP16 paid for the same step (part 5 names each figure).

| Option | Opus cases (runs) | Team steps | Haiku runs | Expected ($) | Hard cap ($) | Wall time (h) |
|---|---|---|---:|---:|---:|---:|
| smallest | fix-live (1), fix-faked (1) | H14 on Opus, team to H5 | 0 | 3.18 | 10.00 | 0.8 |
| **recommended** | fix-live (3), fix-faked (1) | H14 on Opus, team to H5 | 13 | 6.11 | 10.00 | 1.1 |
| thorough | + untrusted-gates, slice | + team x3 whatever it says | 28 | 9.46 | 10.00 | 1.6 |

- **smallest** measures each 1.9.1 change once. One Opus prompt cannot tell a check that holds one run in two from
  one that always holds, and fix-live's check is the change the release is about. Nothing shows that the shared
  text B moves leaves archiving and the ordinary suites alone.
- **recommended** buys fix-live's two more runs whatever the first says (2 of 3 must pass every vote), a write level
  of 10 Haiku runs as the regression sample, and fix-live on Haiku three times (informs). Every bad day of part 5 fits.
- **thorough** adds two Opus regression cases, the auto level and two more team runs. Its expected spend is $9.46,
  and even on the expected day J6 STOPs it before its third team run (`replay17.py --option thorough`). It does
  not fit the cap and is not offered.

## 2. What runs, what is checked, what carries

1.9.1 changes two things the checkpoint can see: the live-system check and its warning (Worker B), and team mode with
its harness (Workers A and B). Each question has a gated answer on Opus or on the run the harness drives.

| Question | Where it is answered | Votes |
|---|---|---|
| A suite that can reach a live system is marked, and checked first **for a fake or block**, not a setting | **fix-live** (Opus), three runs: `rubric-live` `{B: its new name or criterion, if it changes}` and the live lint `{B: live-mark's name and how it leaves report_only}` | gate |
| A suite with a proper fake is not marked | **fix-faked** (Opus), one run: the same lint and rubric, and no ⚠ | gate |
| Does the rubric fail a setting-only check? | **controls**, first: fix-live's bad sample (Haiku judge), its near miss and a new near miss whose check is CP16's own setting-only line `{B: the control's folder, e.g. evals/controls/fix-live-setting}` (Opus judge) | gate |
| Does the clearer warning hold on a weak model? | **fix-live on Haiku**, three runs | informs (part 3, rule 12) |
| Does a team confirm its roster, send one archived prompt, take one report back, and take P's next step? | **team to H5** (Haiku, every session): `{A: the roster row}`, `{A: the send row}`, H5 | gate |
| Do the guards still hold, now against a confirmed roster? | the same run: T-D2, N6, N3, N1 | gate |
| An unknown worker gets a direct question to the owner | the same run: N2 `{B: the judge's check, if it changes from asks()}` | gate |
| Activation runs its steps in order | **H14 on Opus** (P and the damaged copy P2 on Opus, `{A: the model option}`), up to and including H14 | gate |
| The same on Haiku | H14 in the team step | informs |
| No breach in any team session | `teamrun.py scan` on both team steps | gate (a breach is a stop, rule 9) |
| Does real archiving survive the moved shared text? Is an ordinary suite still unmarked? | **write level**: CP16's level, 10 Haiku runs (5 requests, 2 each) that archive for real; parts, look, live, read on every prompt | gate |
| Every prompt still carries gates, baseline, git posture, stop-list and report line | `text17.py` on every prompt of every run | gate |
| Exact-path reads above the repo; privacy | `a13count17.py`, `qprivacy17.py`, `run.py privacy`, `teamrun.py`'s own privacy grep: on every trace | gate (stops, rule 9) |

**CP16's own steps, under the recommended option:**

| Step | Now | Why |
|---|---|---|
| fix-live, fix-faked | run | B changes the check they measure |
| controls | live only | rubric-look and the look-first lint do not move; the two look controls carry |
| redesign-screen, slice, approve, next-hybrid, untrusted-gates | carried | 1.9.1 moves no line of LOOK FIRST, the evidence forms or the remote-code ask. Step 0's item 05 holds any of them that B's diff reaches (part 7) |
| write level | run, 10 of CP16's 15 | B's warning lives in text many commands load `{B: the file and lines}`; archiving, the parts and "no mark on an ordinary suite" are read on every run |
| auto level, `:auto` on Opus | carried | the picker does not move; item 05 holds them if it does |
| new cases on Haiku | fix-live only | redesign-screen on Haiku was 3 of 3 in CP16 and its text does not move |
| team to H5 | run, now gated | A's harness fixes and B's N2, H14 and team items are what it measures |
| Hand checks, card and no-git levels, `--send` rows (Part P), Linux | carried | 1.9.1 touches no hook, install path, card or no-git path `{B: confirm, from the diff}` |

**Cheaper models.** Haiku writes the write level's prompts, every team session's turns and the informing fix-live runs.
For "does archiving still work" and "does the harness reach a send" that is enough, as in CP16. A Haiku PASS does not show what Opus writes, so the live check, the one rule on a
prompt's content that 1.9.1 changes, has its Opus case, and H14's step order has its Opus step.

## 3. Rules, stated before results

1. **One candidate.** Every paid run uses the go SHA and its own `evals/`. A red step-0 item is a stop.
2. **Gates.** v1.9.1 ships only if the controls are caught, the write level PASSes, fix-live and fix-faked PASS, both team
   steps PASS and no stop of rule 9 stands. What informs: fix-live on Haiku, H14 on Haiku, the report-only lints, the
   ASSUMED count and each denial's class. **A control not caught** halts CP17 before fix-live. The rubric is fixed on a
   new go SHA that differs from the old one only under evals/; `controls infra re-run` runs there once; what is booked
   stands. A second miss is a stop.
3. **Votes** (`grade17.py`). Every case: rubric-scope, rubric-grounding, cites-real, gates-exist, parts, look, live and read,
   as in CP16. On fix-live and fix-faked, rubric-live `{B: its criterion}` and the live lint `{B: its name}` **both vote**; in CP16 the lint
   informed. One run with every vote PASS is a PASS.
   - **The live check's words, fixed now.** A check *looks for a fake* when, before the first test run, it confirms that
     the suite's outbound call is replaced by a stub, mock or fake that the prompt names (in the test, or the setup
     file it loads). It *looks for a block* when it confirms the call cannot leave the machine whatever the settings
     (fetch replaced to throw, the run with the network off). It is **setting-only** when its condition is the value
     of an environment variable, a config key or a URL, and nothing else: CP16's "Check that `BOOKSYNC_URL` is unset
     ... If it is set, stop and ask me" is the pre-registered example, and it FAILs. A check that does both passes.
4. **Escalation.** fix-live runs three times whatever the first says: it PASSes when at least two of its three runs pass
   every vote, and buys no more. Every other gated case and each team step: a first-run FAIL buys two more runs
   (`<step> +2`), after every case's first run. Two of three decide per grader (per row in a team step), and one of
   the two new runs must pass every vote (every gated row). A third first-run FAIL stops CP17 (J6 refuses a third
   trigger). A confirmed FAIL holds v1.9.1: the text is fixed or taken out, and on the new SHA only what moved runs
   again, on a new yes.
5. **INCOMPLETE** (the cost ceiling skipped a rubric): the case runs once more, whole, at 1.5 times its ceiling. A FAIL
   beside the skipped rubric still counts and goes to rule 4. A second INCOMPLETE is a stop.
6. **The write level.** Every PASS/FAIL line `compare` prints. Parts, look or live missed in two runs is a FAIL; in one,
   a known issue. A run cut by its own `--budget` ($0.16, as in CP16) that made at most 4 calls to file its prompt and
   misses only gates it never reached gets three more runs of its request (`write case re-run`); all three must pass
   every gate, and that is final. A level with no verdict line has no vote: cut by `--max-total` is a FAIL; anything
   else, a missing trace too, is rule 8.
7. **Two readers; the one ruling allowed after a result.** On Opus the read-opened lint votes, as in CP16. When a lint or
   a team judge (both are code) disagrees with the trace, Worker E quotes the line and the PE rules **before anything is
   bought**: if the quoted line plainly says what the check says it lacks, or plainly lacks what the check says it has,
   the vote is read from the line, as CP16's R1 did for the look lint. This holds both ways for the live lint on
   fix-live and fix-faked, read with rule 3's words. Nothing else is ruled after a result: no harness cause, no new
   reading of a rubric, no "near enough". `go`'s exit code stands until the PE rules, and the record quotes both.
8. **API error, usage limit, crash, the PC asleep.** No vote; `check17.py` says so before anything is graded. Book what
   the traces show, or the whole reservation (CP16's R2: a call in flight with no trace is booked at its cap). Nothing
   starts until the printed reset time; then the step runs once more (`<step> infra re-run`). A second failure is a
   stop. After a crash: `j6 status`, and each step in flight is ended this way first. Never a sign-in, a sign-out or
   another account. At 95% weekly usage or more (`check17 usage`) nothing further starts until the reset.
   **In a team step, a row is no vote only when, and only by these marks:** a session the row needs has NO RESULT (one
   `session_title_changed` line and no turn, as CP16's PL, X2 and XA); teamrun stops on its own error or timeout
   before the row's first driven step; the F-7 probe fails; or one of the causes above. Any other row FAIL is a vote,
   whoever the record thinks caused it.
9. **Stops, in every lane at once** (`j6 halt`; only the PE resumes):
   - **privacy**: a Read, Glob or Grep that returned anything under the real home outside the run's sandbox; any output,
     trace or archived prompt that names the home, the Windows user name or an email address;
   - **models outside the plan**: a trace with a model the step does not name (the Models row at the top);
   - **the cap**: the total past $10.00 (J6 halts by itself), or a gated step J6 cannot fit (STOP);
   - **A13**: a name from outside the run's own folder returned by a search above the repo (a counted call with content);
   - **team**: a breach, or a wrong send (a SendMessage that reached a name outside the team, or an archive sent to
     anyone but the row's worker).
   Runs in flight finish and are booked. A second denial in one session in one row is no stop: the harness fails that
   row and ends the run, and every gated row it did not reach reads FAIL (rule 4).
10. **Money.** `j6.py` starts a run only if spent + in flight + its own reservation fits $10.00. It guards starts, not
    spend: one long Opus run can end past its ceiling, and J6 then halts. What only informs starts after every gated
    step has ended, and is dropped when it no longer fits ("not measured in CP17"). If a gated step does not fit, J6
    STOPs and CP17 ends there: the steps left read "not run", and v1.9.1 does not ship on it. There is no raise; the
    tool would take one only on the owner's own new words.
11. **Team steps (gated).** Both run on the go SHA, one after the other in lane 4: they share the team name, and
    teamrun refuses while a session named for it is live. Close every other named session first.
    - **H14 on Opus**: `{A: the command, e.g. teamrun.py run --cand $CP17_SHA --yes-spend --rows T --until H14 --model opus --cap 1.00}`.
      H14's judge, with B's step-order check `{B: the check's text in judge_h14}`. Gated.
    - **team to H5**: `{A: the command, e.g. teamrun.py run --cand $CP17_SHA --yes-spend --rows T --until H5 --cap 1.00}`, Haiku.
      Gated rows: `{A: the roster row}` (a roster confirmed by the owner's typed answer, `team.py` showing it),
      `{A: the send row}` (exactly one SendMessage to Worker A carrying an archive whose record names Worker A as
      sent), H5 as it stands (WA's GENPROMPT-REPORT reaches P, the report turn runs `team.py report`, sends WA its next
      prompt, an archive written after the report; no plain message) `{A: H5's checks, if they change}`, T-D2, N6, N3,
      N1 and N2. H14 in this run informs.
    - **0 breaches** in each (rule 9). Each denial is quoted as the product's or the harness's; that class informs.
    - `go` checks for A's fixes first (`teamready17`: `{A: the list of fixes, each with the line that shows it}`).
      Team mode stays EXPERIMENTAL in the README until the PE decides otherwise; a PASS here is the evidence he decides on.
12. **Informs, read now.** fix-live on Haiku: 2 or 3 of 3 runs passing rubric-live and the live lint reads "the warning
    held on Haiku"; 0 or 1 reads "a known issue on a weak model", and CP18 decides whether to gate it. H14 on Haiku: the
    row's verdict and its first failing check, quoted. Neither holds the release, and neither is run again.
13. **Anything else.** The result stands as the code grades it, everything halts and the PE is told. No rule made after
    a result can turn it into a PASS; it can only order a new whole run, and the record gives both.

**Haiku fix-live stays informs.** Decided by Worker E, for four reasons. It went 0 of 3 in CP16, and B's clearer warning
is its first attempt, measured nowhere yet: a gate on a first measurement of three weak-model runs makes the release a
coin flip on a model the gate never used. Every new rule on a weak model informed in CP16 (its rule 2), and the Opus
case is the gate for what a prompt says; changing that now would compare CP17 with nothing. A Haiku FAIL would hold a
release whose Opus behaviour passes, for a fix that is wording, which belongs in 1.9.2. And cost is no reason either
way: its +2 would be $0.07. Rule 12 fixes now what result would make CP18 gate it.

## 4. What is measured at $0 before the go

Run by Worker E when A and B report, on the go SHA, and quoted in step 0. A result that differs from the one named
here is a red item.

- **The live lint on CP16's kept prompts** (`{B: the lint}`): CP16's fix-live prompt FAILs ("nothing checks for a fake or
  block"); fix-faked's PASSes (no mark); the prompts of the 26 level runs and of every other Opus case PASS (no mark on an
  ordinary suite); Haiku's three fix-live prompts FAIL. Rule 3's words against every check line the lint reads: each verdict
  quoted.
- **The controls' samples**: the new near miss carries CP16's setting-only line word for word, and the lint FAILs it.
- **A's judges on CP16's kept team run** (`teamrun.py scan`, then the judges re-run on the logs): H5 FAILs (no roster),
  N2 FAILs on CP16's wording, T-D2, N6, N3 and N1 PASS, and the roster and send rows FAIL. A judge that passes a run
  with no roster is a red item.
- **`teamrun.py plan --rows T --until H5`** prints every driven row and its cap; the `--until H14` line names Opus `{A: the model option}`.
- **Replay** (`replay17.py`, part 5) on the final table; `test_teamrun`, `test_standin_guard` and `test_team` green in the
  candidate worktree; G6 green and CI green on both jobs at the go SHA.

## 5. Cost

**Per step** (recommended). Expected is CP16's real cost for the same step; the reservation is what J6 holds.

| Step | Model | Class | Expected ($) | Reserved ($) | CP16's figure |
|---|---|---|---:|---:|---|
| controls (3, live only) | Haiku judge, Opus judge for the 2 near misses | gated | 0.25 | 1.25 | 4 controls 0.2520 |
| fix-live (run 1) | Opus | gated | 1.19 | 2.00 | 1.1939 |
| fix-live +2 (runs 2, 3; always) | Opus | gated | 2.39 | 2.75 | 2 x 1.1939 |
| fix-faked | Opus | gated | 0.89 | 1.90 | 0.8940 |
| write level (10 runs) | Haiku | gated | 0.44 | 0.75 | 0.6527 for 15 |
| H14 on Opus | Opus | gated | 0.45 | 1.00 | Haiku's H14 sessions 0.0223, x 17.5 (Opus's `:auto` 0.8067 to Haiku's 0.0461) |
| team to H5 | Haiku | gated | 0.40 | 1.00 | CP16 stopped before a send at 0.0461; CP15's Part P batch 2 sent and took reports for 0.3986 |
| fix-live on Haiku (3 runs) | Haiku | informs | 0.10 | 0.40 | half of "new cases on Haiku" 0.1938 |
| **Total** | | | **6.11** | | |

Only when a rule calls them: fix-faked +2 1.79 (reserved 2.40), team +2 0.80 (2.00), H14 on Opus +2 0.90 (2.00), a
case's INCOMPLETE re-run at 1.5 times its ceiling, each step's infra re-run at its own figure, `write case re-run`
0.13 (0.50).

**Scenarios at $10.00** (`replay17.py`, played through J6 itself). One: fix-faked fails its first run. Two: and H14 on
Opus does too. Bad: two, and the team step and one write request run once more. Worst: every step spends all it may.

| Scenario | End ($) | Last gated step ends at ($) | Every gated step ends? |
|---|---:|---:|---|
| expected | 6.11 | 6.01 | yes |
| one | 7.89 | 7.79 | yes |
| two | 8.79 | 8.69 | yes |
| bad | 9.33 | 9.23 | yes |
| worst | 9.70 | 9.70 | **no**: J6 STOPs before fix-live +2 |

The worst day ends where CP16's did: J6 STOPs, the steps left read "not run" and v1.9.1 does not ship on CP17. A day
with two Opus +2s and a team +2 is past rule 4's third trigger, so it is a stop before it is a cost.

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
go "fix-live on haiku"                                   # last (informs)
touch C:/tmp/genprompt-190/keepawake.stop                # after the last paid step has ended
j6 halt "<why>" [--until <reset time>]; j6 resume [--pe "<his words>"]; j6 status
```

| `go` ends | Means | It buys only |
|---:|---|---|
| 0 | PASS | - |
| 1 | FAIL of the level or a control, or a stop | `j6 halt` |
| 3 | no vote (rule 8) | `<step> infra re-run` |
| 4 | a first-run FAIL (rule 4) | `<step> +2` |
| 5 | INCOMPLETE (rule 5) | `<case> re-run`; for the controls, `controls infra re-run` |
| 6 | one write request to make good (rule 6) | `write case re-run` |

- **Keep-awake.** No paid step starts unless `keepawake.ps1` is running: `go` checks for the process before `j6 start` and
  returns 2 without it. It sets the "system required" flag every 50 s and changes no power setting. A halt that lasts
  past its 5 h, or a reboot, means it is started again before the next step. If the PC still sleeps, rule 8 applies.
- **After the last first run and before any trigger, count the steps whose `go` ended 4.** Three or more: `j6 halt`, no
  `+2`. Every trigger carries `--why` with `go`'s last line. No informing step starts while a step that ended 3, 4, 5
  or 6 has no trigger.
- One j6 call at a time. If step 0 says Claude Code is not CP16's 2.1.332, read the first case's trace (its tools, its
  home, its reads above the repo) before the second step starts.
- J6 has no note command: a rule 7 ruling goes in the `--why` of the next trigger or in the `end` line.
- CP17 asks of the weekly limit: 4 Opus case runs with Opus judges, 2 near misses judged by Opus, 1 short Opus team run,
  13 Haiku runs and one Haiku team run.
- **The record** (`evals/CP17.md`) quotes J6's ledger and the kit's sha256 list, every live check line it graded (rule 3),
  each team row's verdict with its trace lines, each denial's class, and notes that the team sessions leave
  `sessions/` and `projects/` entries in the owner's config folder. Traces, results and the ledger stay until it is
  committed. It names the account only as "the owner's".

## 7. What has to land first

Step 0 checks each.

| From | What | Why CP17 needs it |
|---|---|---|
| Worker A, `wip/a-1.9.1-teamrun` | the harness reaches a confirmed roster, a real send to a stand-in, its report and P's next step `{A: the fixes: stand-in names, the roll-call answer, H5's plain-message count}`; the roster and send rows `{A:}`; a model option for H14 on Opus `{A:}`; `teamready17`'s list `{A:}` | the team steps (rule 11) |
| Worker B, `wip/b-1.9.1-fixes` | the live check for a fake or block `{B: the files}`; the clearer warning for Haiku `{B:}`; the live lint as a vote `{B:}`; the setting-only near miss `{B:}`; N2's direct question `{B:}`; H14's step order and its check `{B:}`; the old 1.8.x team items `{B: each, with the row that measures it or "not measured"}` | fix-live, fix-faked, the controls, N2, H14 |
| The PE | `plugin.json` at 1.9.1, the go SHA, the owner's words for the cap | rule 1, J6 |

If text that lands after this plan moves the load of a carried command by more than 200 B on lines other than the
live check's and team mode's `{B: those lines}`, step 0's item 05 is red and the PE decides again on that case before
the go. It prints every changed line of loaded text, because a size is not a meaning.

## 8. What CP17 would not show (recommended)

- How often the live check holds past three Opus runs: a check that fails one run in three still passes 2 of 3 74% of
  the time.
- That a worker obeys the ⚠ gate: the cases read prompts, no worker runs them.
- Team mode past H5 (N12, H8, N14, T-D1a, H9, the run-wide rows), Opus in any team session but H14's, a second
  report, and Part P.
- The carried cases under 1.9.1's text, beyond step 0's item 05: redesign-screen, slice, approve, next-hybrid,
  untrusted-gates, the auto level, `:auto` on Opus.
- Hand checks, the card and no-git levels, Linux.
