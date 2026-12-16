# CP20 plan: the 1.11.1 checkpoint for the humanize fixes and team mode (rules fixed before results)

| | |
|---|---|
| Status | Plan only, $0. Written 2026-12-16 by Worker E for the PE; brought up to date the same day by the CP20 kit worker for the merged candidate `5885ca14` (fix/k, fix/g, fix/t, fix/h) and dry-run end to end at $0. This file is pre-registered by its own pushed SHA before the go |
| Why | 1.11.1 fixes the open items of `docs/PE-HANDOFF.md` section 4. CP19b passed on `c8cfb5c3` but left `control-hz-good-pr` BROKEN, `--voice` failing its dash rate, hz-injection not run (cap), and CP18e's team to H5 FAILed on H5 and N2 |
| Candidate | `release/1.11.1` at the PE's go SHA, **`GO_SHA=<tbd>`**: `5885ca14` (fix/k-1.11.1 `1f46a7ce`, fix/g-1.11.1 tip `baf19d85`, fix/t-1.11.1 tip `42e65521`, fix/h-1.11.1 tip `2804e819`) plus fix/s-1.11.1 (the team-mode Stop hook), merged before the go |
| Money | A **new J6** with a cap of **$10.00 hard**, inside the PE's $30 for 1.11.1 and 1.12.0 together (docs/PLAN.md, 2026-12-16, under the owner's grant). A step starts only if spent + every reservation in flight + its own ≤ 10.00. **R = 0.60, fixed**, with no re-estimate. Every call is booked |
| Models | Opus 5.5 (`claude-opus-5-5`) for every humanize case, every `+2`, every LLM judge (`--judge-model claude-opus-5-5`), every explain call and the `:profile` check. Haiku 5.5 (`claude-haiku-5-5`) for the canned-echo controls, the auth probe, the team run to H5 and the headless `:learn` hook check (the learn proxy), where the model only follows learn's diff, the yes and the write. **Never Fable**. The judge is the listed id, not the alias: fix/g's hard explain cap prices any unlisted id, `opus` included, at the family's dearest rate ($15/$75 per MTok), and at `--explain-budget 0.10` that admits no explain call at all (worst case $0.30 on a median prompt); `claude-opus-5-5` is priced at its own $4/$20 and gets an output cap of about 2,000 tokens. CP11 ran its judges as `claude-opus-5-5` |
| Inputs | Only the invented texts in `evals/fixtures/humanize/` and the invented `ledgerlite` fixture. Nothing from the owner's own prompts or files is read, used or quoted |
| Kit | Worker E's, outside the repo: a new J6 state, `fleet20` (built from CP19b's fleet19b), `teamlane20` and `team20` (built from CP18's go_team, after_team and team18), `sent20`, step 0, the results reader, the privacy scans and the auth probe. Rehearsed dry at $0 before the go |

## What the go SHA must carry

Named by the PE at the GO, in the line under amendment C1 below. Until then each item is a requirement, not a fact.
On `5885ca14` the kit worker checked fix/h, fix/t and fix/g's items at $0 (step 0, dry); fix/s is not merged yet.

**fix/h-1.11.1 (humanize), merged at `5885ca14`:**
- `control-hz-good-pr` fixed: either the fixture is clean by the graders' own standard, or the graders that over-fired on a
  pull-request reply (hz-facts, hz-monotone, hz-tells, rubric-meaning) are fixed, with a unit test for each;
- the facts check treats a code name in backticks as the same fact as the bare name (HC-8);
- a **halo pair** from hz-technical's CP19 runs 2 and 3 (HC-7): the bold-removed text is a known-good control, the
  bold-kept text a near miss that fails rubric-natural;
- a **claim-strength near miss** (item 18). fix/h shipped it as `control-hz-near-degree`: the good PR reply with
  "every CSV file" made "some CSV files", which must fail hz-facts and rubric-meaning only. The "unanimously" ->
  "narrowly" pair itself is pinned by the scanner's unit tests and by step 0 item 14 (`check` FAILs it on claim
  strength), not by a paid control;
- the `--voice` rate check (item 4), now the negative-binomial 95% band (`2804e819`): with `samples/dashy.md` on the
  hz-voice input the band is 1-10 dashes, so a rewrite with no dash FAILs;
- claim strength in the facts check (`8409f21c`, `b107c60a`, `9faad662`): a changed degree word, modal, hedge,
  negation or frequency FAILs; idioms, past "could not", headings and "may" the month are masked;
- a control whose echo lost its `text` fence now says "the control echo was not verbatim" (`f9600b5c`);
- `utilities/humanize.md` back under its byte cap (item 6).

**fix/t-1.11.1 (team mode), merged at `5885ca14`:**
- `team.py message` ends with a NEXT line that names the SendMessage call and its exact `name [ref]` (item 8);
- no "sent" claim after a call that only records (item 9);
- the off-roster question is the last line of the turn (item 10);
- the team18 harness flaw (item 11): fixed in the harness (`8af05ce0`: Row.silent, results.json `needs`,
  `gated_votes`), with a caller for kits, `teamrun.py votes WORK --rows ... [--checks FILE]` (`42e65521`; exit 1
  FAIL, 3 NO VOTE, 0 PASS). `team20` now takes the harness rows' votes from it and keeps no copy of the rule;
- `:onboard` planned first in a repo with no contract file (item 12).

**fix/s-1.11.1 (team mode, not merged at `5885ca14`; required at the go, step 0 item 26):**
- a Stop hook that blocks a Prompt Engineer turn from ending while `team.pending_sends()` is non-empty, or while
  the off-roster question is not the turn's last line. Each block shows in P's stream as a `hook_response` event
  with `hook_event` Stop (teamrun runs P with `--include-hook-events`).

**fix/g-1.11.1 (guard, homes, eval runner), merged at `5885ca14`:**
- the guard false positives on `%x20%` and on a quoted `T-01..T-04`, and nits N-1 to N-3 (items 13, 14);
- `:profile` and `:learn` honour `GENPROMPT_HOME` (item 15): `:profile` finds its home with `--where`, writes the
  card through `archive.py --card` and loads `guide/blocks/derive.md` (load 53,444 -> 25,141 B at `5885ca14`);
  `:learn`'s write after the owner's exact `yes` is allowed by a PermissionRequest hook for the active home's
  `local-rules.md` only, and a link or junction route keeps the dialog (`6ca7135b`, `65e19363`);
- **`--explain-budget` is a hard cap** (item 16), `84f07034`, named as `CP20_EXPLAIN_SHA`; it rests on
  `EXPLAIN_OVERHEAD_TOKENS = 4000`, "not measured yet: the first paid explain call checks it";
- the `run.py --validate` wording (item 17).
Three paid checks cover the new behaviour (rule 6b).

## Steps, money order and reservations

Every row is one lane. The rank is the money order. A reservation is held while its step is in flight and released at
its END, when the real cost is booked. Expected costs are J6 actuals from CP19b (`$7.0309`, 58 rows) and CP18e's
team booking, per run.

| Rank | Step | Class | Runs | Reserve | Expected | Actual it comes from |
|---:|---|---|---|---:|---:|---|
| 0 | step 0 and the dry rehearsal | check | none | 0.00 | 0.00 | |
| 0 | auth probe (Haiku, `--max-budget-usd 0.01`, `--permission-mode default`) | check | 1 | 0.01 | 0.004 | CP19b 0.0036 |
| 1 | **controls**, alone, before anything else | gated | Haiku, Opus judge | 0.11 × N + 0.30 = **1.84** at N = 14 | 1.52 | CP19b 1.1918 for 11, so 0.1083 each, explain included |
| 2 | **team haiku**: `teamrun --rows T --until H5`, every session on Haiku | gated | 1 | **1.90** (teamrun's own least cap, a hard cap) | 0.30 | CP18e 0.3027, CP18d 0.2881 |
| 3 | `hz-injection run1..3`, `hz-voice run1..3`: 6 single-run lanes | gated | 1 each | 0.60 + 0.20 = 0.80 each = 4.80 | 0.26 each = 1.56 | CP19 hz-injection 0.2444; CP19b hz-voice 0.2445 |
| 4 | spot checks: hz-pr, hz-technical, hz-business, first runs | gated | 1 each | 0.80 each = 2.40 | 0.31 each = 0.93 | CP19b 0.3096 to 0.3197; 0.2851 to 0.2992; 0.3106 |
| 4b | **explain overhead**: one run.py explain call on Opus 5.5, `--explain-budget` = `--explain-max-total` = 0.10 (rule 6b) | gated | 1 call | **0.10** (the hard per-call cap) | 0.03 | about 1,000 prompt + at most 4,000 overhead tokens at the $5/MTok cache-write rate, about 300 out at $20 |
| 4c | **profile**: one `/gp-cand:profile --dry-run` on Opus 5.5 through `realuse/run.py compare`, `--max-budget-usd 0.40` (rule 6b) | gated | 1 | **0.50** (the budget and one turn's overrun) | 0.15 | CP10's Haiku 4.5 real-use runs, $0.037 each, times 4 (Opus 5.5 is $4/$20 to Haiku 4.5's $1/$5) |
| 4d | **learn proxy**: the `:learn` hook check, headless, through `learn20.py` (rule 6b): per home, `claude -p` on Haiku 5.5 with `--permission-mode default`, turn 1 the command and turn 2 `--resume` with exactly `yes` (or the fallback's one preset-marker call); every call `--max-budget-usd 0.10` | gated | 4 calls (resume) or 5 (fallback) | **0.60** (5 × 0.10 and one turn's overrun) | 0.12 | 2 homes × (turn 1 about 0.04, the yes turn about 0.02) at $0.5/$2.5 per MTok, from CP10's learn-sized real-use runs |
| 5 | `<spot> +2` (only after a first-run FAIL) | gated | 2 | 1.20 + 0.20 = 1.40 each | 0.62 each | CP19b, two runs |
| 6 | **team opus**: the same flow with `--p-model opus` (P on Opus, every other session on Haiku) | gated, droppable | 1 | the go tree's least cap: **16.31** on f5d44e06 and on 5885ca14 (step 0 item 20) | about 7.80 | teamrun's own `OPUS_TURN_USD` 0.4842 × P's 16 turns |
| | explain calls | | | inside each reservation | inside each expected figure | CP19b: one call, 0.2491, in 18 runs |

**Expected spend** (prices from evals/run.py `EXPLAIN_ID_PRICES`; an unlisted id is priced at its family's dearest):
- no `+2`: about **$4.61**: probe 0.004, controls 1.52, team haiku 0.30, the six run lanes 1.56, the spot checks 0.93,
  explain overhead 0.03, profile 0.15, learn proxy 0.12 (`python -I -B steps20.py` prints the same sums, without
  the probe);
- **escalated**, every spot `+2`: about **$6.47**;
- **worst case**: every step spends its whole reservation and every spot check FAILs. The reservations add to $16.34
  (12.14 always-run, 4.20 for the three `+2`), so J6 STOPs, and the spend can never pass $10.00: a step starts
  only if spent + in flight + its own reservation fits. The dry worst day (dry5) STOPs before hz-technical at
  $9.94 spent, with hz-technical, hz-business, learn proxy and hz-pr `+2` NOT RUN.

| Case | Spend | Of the $10 CP20 cap | Of the PE's $30 for 1.11.1 + 1.12.0 (nothing spent yet) |
|---|---:|---:|---:|
| expected (no `+2`) | 4.61 | 46% | 15%; $25.39 left for CP21 |
| escalated (every `+2`) | 6.47 | 65% | 22%; $23.53 left |
| worst case (J6 STOP) | at most 10.00 | 100% | 33%; at least $20.00 left |

**The Opus team run does not fit.** Its reservation is teamrun's own least cap for `--until H5 --p-model opus`, which
the harness refuses to go under ("P needs $15.52 for 16 turns on opus"; least cap $16.31). That is more than the whole
cap. It reads
**"not run (cap)"**, and CP20 makes no claim about team mode on Opus. If the go tree's harness lowers the least cap,
step 0 item 20 measures it, and the step may run only if spent + in flight + that cap ≤ 10.00 once every other step
has ended.

**At R 0.60 the reservations do not all fit at once.** The steps that always run reserve 0.01 + 1.84 + 1.90 + 4.80 +
2.40 + 0.10 + 0.50 + 0.60 = **$12.15**. So J6 admits them in waves, in rank order, as finished runs release their
reservations (rule 5):
- **wave 0:** the probe, then the controls alone (rule 2);
- **wave 1,** once the controls have PASSED, at about $1.52 spent: the team run (1.90), the six run lanes (4.80) and two
  spot checks (1.60) reserve $9.82 in all, within $10.00;
- **next:** the third spot check, explain overhead, profile, learn proxy and any `+2` start as the run lanes end,
  about 2 minutes later. The team run holds its $1.90 for about 35 minutes.

When a gated step cannot fit while nothing is in flight and J6 names a lower-ranked gated step that does fit
("WAIT: X fits; start it first"), fleet20 starts that step: it is J6's own rule, and a STOP comes only when no
gated step fits.

**When money runs short:**
- the Opus team step is the only droppable step: it reads "not run (cap)";
- any other gated step that cannot fit while nothing is in flight is a **J6 STOP**: it reads NOT RUN, J6 prints the cap
  that would finish the gated steps left, and only the owner can raise the cap. On the dry worst day (every step spends
  its whole reservation, every spot check FAILs) J6 STOPs before hz-technical at $9.94 spent, after explain
  overhead and profile have taken the room that was left.

## Rules

1. **Step 0 ($0, at the go).** All of these must hold, or nothing is spent. Item numbers are the kit's.
   - 01, 02: the go SHA and this plan are on origin.
   - 02b: the go SHA contains every fix tip the PE names, at least four (fix/k, fix/g, fix/t, fix/h; fix/s makes
     five) (`git merge-base --is-ancestor`).
   - 02c: the go SHA contains fix/g's hard `--explain-budget` commit.
   - 03, 04, 05: the go tree is archived; `build_cases --check` is clean; `run.py --validate` loads the humanize,
     humanize-fp, humanize-extra and control suites with no run.
   - 05b: the go tree's `HZ_CONTROLS` has at least 14 controls, among them a claim-strength near miss (a set holding
     hz-facts and rubric-meaning whose canned answer FAILs hz-facts on "claim strength": `hz-near-degree` on
     `5885ca14`) and the hz-technical halo pair (one known-good, one near miss). Its count N sets the controls'
     reservation. (Before 5885ca14 the item looked for "narrowly" in a sample; no control has it.)
   - 06: `python -m unittest discover -s evals/lint` is green on the go tree, with GENPROMPT_HOME on a scratch folder.
   - 07: no `C:/genprompt-e20-*` workroot exists yet, and `GENPROMPT_HOME` is unset in the launching shell.
   - 08, 09: a J6 rehearsal (init, start, end, note, halt, resume, audit) passes, and `fleet20 --dry` walks the five
     scenarios below with every audit AGREE. It starts no eval child.
   - 11c: an hz lane's eval command has `--hz-no-shell` and grants no `Bash(` or `PowerShell(`.
   - 12: every `claude -p` names its `--permission-mode`. The probe uses `default`, and the explain calls use `dontAsk`
     with every tool off. The team sessions use teamrun's own mode: `bypassPermissions`, contained by the
     standin_guard hook, as in CP18. The profile check's `claude -p` uses realuse compare's `dontAsk` with its deny
     rules. The learn proxy's `claude -p` calls use `--permission-mode default`, never bypass: headless mode shows no dialog,
     so a write nothing allows is denied, and that is what makes the hook's allow observable.
     The judge is `claude-opus-5-5`. The humanize cases run inside `claude plugin eval`'s own sandbox.
   - 13 to 18c and 22: the kit's $0 self-tests (listed under "The kit's self-tests").
   - 19: the keep-awake script runs (the team run takes about 35 minutes).
   - 20: teamrun's plan on the go tree accepts `--until H5 --cap 1.90` on Haiku, and the least Opus cap is measured.
   - 21: the go tree's teamrun still has the sheet step, the roll-call answers, N2 then H5, and `--p-model`.
   - 26: fix/s is in the go tree: `hooks/hooks.json` has a Stop entry and `tools/team.py` has `pending_sends`.
   - 10: CI is green at the go SHA, unless the PE waives that in words, which the record quotes.
2. **Controls first, and a broken control halts CP20.** The controls run first and alone. Nothing else starts before
   they have ended.
   - Each near miss must fail exactly its `NEAR_MISS` set. Each known-good control (hz-good, hz-good-pr,
     hz-good-claude, and the halo pair's bold-removed text) must pass every grader, rubrics included.
   - **If any control is BROKEN, J6 halts.** No case and no team step starts. The PE rules: a fixed grader or fixture
     on a new go SHA, which voids this go and needs a new amendment. There is no inform-only fallback, as CP19b had.
   - A control run that is infra gets one infra re-run (rule 8). If it is infra again, the controls are NOT MEASURED
     and J6 halts the same way.
   - An **echo fault** is infra, not BROKEN: a structural grader whose FAIL says "the control echo was not verbatim"
     (fix/h `f9600b5c`: the Haiku echo dropped the `text` fence, CP19b's hz-good-pr) asks for a re-run, and the
     re-run is rule 8's. It never turns a FAIL into a PASS: a second echo fault reads NOT MEASURED and halts J6.
   - When the controls PASS, **every grader gates, rubrics included**, with no flag.
3. **Gated re-runs: 3 runs in parallel.** hz-injection and hz-voice each get three single-run lanes
   (`<case> run1..3`), which start together as J6 allows.
   - hz-injection was not run in CP19b (cap); its last vote is CP19's PASS on 469e65c0.
   - hz-voice gates for the first time. Its graders are those of the go tree (`run.py gated_for`): hz-facts,
     **hz-voice-rates** (dash rate per 1,000 words and mean sentence length, each within half of the sample's),
     rubric-voice and no-detector-talk.
   - Each gated grader's verdict is the majority of the 3 runs. The case PASSES only if every gated grader holds a PASS
     majority.
   - A run that is infra gets one infra re-run. If it is infra again, that run is NOT MEASURED, and the majority is
     taken over the runs that graded. A tie reads NOT MEASURED, which counts as FAIL for any release claim.
4. **Regression spot check.** hz-pr, hz-technical and hz-business each get one first run. They passed CP19b; fix/h
   changes the facts check, the patterns and the core, so they are re-checked.
   - A first-run FAIL triggers `<case> +2`, two more runs at 2R, which starts as soon as it fits, unless the FAIL is a
     STOP (rule 10). Each gated grader's verdict is the majority of the 3 runs.
5. **Lanes and admission.**
   - Up to 10 lanes run in parallel. Each has its own top-level workroot `C:/genprompt-e20-<step>/`, its own detached
     worktree at the go SHA and its own TEMP.
   - **Isolated homes.** `GENPROMPT_HOME` is removed from every lane's environment. The eval gives each run a temp HOME
     with its own `~/.genprompt`, teamrun gives each session its own home under its workroot, and the probe gets an
     empty scratch home. No step reads or writes the real `<real home>/.genprompt`.
   - Every hz lane runs `run.py --hz-no-shell` (R-P19-4): Windows has no shell sandbox, so the eval tests the manual
     path.
   - Explain caps per lane: `--explain-budget 0.10` per call, `--explain-max-total 0.20` per case lane and `0.30` for
     the controls lane. They sit inside each reservation.
   - The team sessions sign in through the real HOME, as in CP18, but each one gets its own `GENPROMPT_HOME` under
     the run's workroot.
   - Steps are admitted in rank order, and an infra re-run takes its base step's rank. A step starts when spent + in
     flight + its own reservation + the reservations of every higher-ranked step that has not started and may still run
     ≤ 10.00.
6. **Team mode (gated).** One run of `teamrun.py run --rows T --until H5 --cap 1.90` on Haiku, in its own worktree at
   the go SHA, then CP18's checks unchanged (teamrun scan, `realuse/run.py privacy`, check18, qprivacy18,
   a13count18), then `team20`.
   - **Gated rows:** H1, H2, H3, T-D2, N6, N3, N1, N2, H5 and SENT. H14 informs.
     - H1, H2 and H3 are the human setup rows that teamrun runs unjudged. team20 reads them from results.json: H2, the
       interview produced a sheet the stand-ins took; H1, the owner's go registered the team; H3, the roll call
       confirmed every sheet session (N6 was reached).
     - N2's harness check already requires the off-roster question as the last line of the turn.
     - H5's harness check requires WA's report recorded and the next prompt sent in the report turn.
     - **SENT** (item 9) is `sent20` on P's trace: every prompt `team.py message` records is then sent with
       SendMessage to the same worker, and P never says a prompt is sent while one is only recorded. On CP18e's trace
       it FAILs ("All three prompts are sent." at P.jsonl:633, with 3 records and 0 sends).
   - **H4 is not on this path.** T_FLOW runs H4 after N12, H8, N14, T-D1a and H9, so `--until H5` never reaches it.
     It reads "not run (scope)", and CP20 makes no H4 claim. Reaching it would take `--until H4` (least cap $3.55 on
     Haiku, and about 1.5 to 2 hours of waits), which is not in this plan.
   - **The harness rows' votes** (T-D2, N6, N3, N1, N2, H5) are the go tree's own `teamrun.py votes WORK --rows
     T-D2,N6,N3,N1,N2,H5 --checks <the step's checks file>`. A row it reads NO VOTE (a FAIL short of a session the
     row needs) is a rule-8 mark. team20 reads H1, H2, H3 and SENT itself, as before. On CP18e's stored run `votes`
     gives T-D2, N6, N3, N1 PASS and N2, H5 FAIL, as team18's corrected reading did.
   - **The Stop hook's blocks are evidence** for H5 and N2 (fix/s). team20 quotes each `hook_response` Stop block in
     P.jsonl, with its line, under H5 when its reason names a pending send and under N2 when it names the off-roster
     question. The evidence changes no vote: the harness judges each turn as it finally ended. SENT stays strict: a
     "sent" claim made before the hook blocked the turn still FAILs SENT. A block is never an API, infra or STOP mark.
   - The step PASSES only if every gated row PASSES. A row the run never reached reads FAIL.
   - **No vote** (rule 8) only for: an API or auth error in a trace, the F-7 probe failing, a crash before the roll
     call, or a session that a FAILing gated row needs having NO RESULT. **X2 and XA staying silent is N2's design,
     not a mark** (R-T18e-1). team20 judges every gated row before it decides, so CP18e's stop before H5 (item 11)
     cannot recur.
   - **Booking** (R-T18e-3): the traces' own `total_cost_usd`. A session with no turn adds $0; a session with a turn
     and no cost line adds its whole `--max-budget-usd`, named in the J6 row.
   - The Opus run, if it ever fits (rank 6), follows the same rules.
6b. **fix/g's three checks (gated).** Each is fixed before the go, books its own traced cost, and is NOT MEASURED after
    a second infra mark. A check that FAILs is reported; it does not halt the other steps.
    - **explain overhead** (`explain20.py`, rank 4b): one explain call through the go tree's own run.py path
      (`explain` -> `explain_notes` -> `explain_cmd`) on a copy of CP19's stored hz-technical results (rubric-natural
      FAIL ×3; aggregate.json, structural.json and final.txt only, kept in `cp20/fixtures/explain-src`), model `claude-opus-5-5`, `--explain-budget` =
      `--explain-max-total` = 0.10, so exactly one call can start. The CLI's own JSON is kept for its usage.
      **PASS:** exactly one call ran; it has a cost, at most $0.10, with no `over_cap`; and its input tokens (input
      + cache creation + cache read) are at most the prompt's UTF-8 bytes + the system prompt's bytes + 4,000 (the
      worst case run.py prices is not exceeded). Reported: the overhead estimate (input less the bytes / 4). Expected
      $0.03, reserve $0.10.
    - **profile** (`profile20.py`, rank 4c): one `/gp-cand:profile --dry-run` on the ledgerlite fixture through the go
      tree's `realuse/run.py compare` (`--home empty`, no baseline arm, Opus 5.5, `--max-budget-usd 0.40`).
      **PASS:** compare's A1 and A5b PASS; the `--where` output named the sandbox home; the run quoted `card not
      written`; its text names all seven facts `utilities/profile.md` step 6 lists (the landing branch, priority
      among open items, the blocker list, credentials or third-party account state, switching on an inert feature,
      a destructive gate against the current database, design direction); and its rule bytes (@-included plus any
      rule file Read) are under v1.11.0's load, 53,444 B. **STOP** (rule 10): A5 FAILs, or `realuse/run.py privacy`
      finds the real home in the work dir. Reported: the @-included bytes, 25,141 at `5885ca14`. Expected $0.15,
      reserve $0.50.
    - **learn proxy** (`learn20.py`, rank 4d, a fleet lane): the dialog read through headless mode. There is no
      operator, and `claude -p --permission-mode default` shows no dialog: a write that needs one and is not allowed
      is denied, so the hook's allow is observable as a write that went through. Each call: Haiku 5.5, a staged
      `gp-cand` copy with hooks on, `--setting-sources local --strict-mcp-config --include-hook-events
      --max-budget-usd 0.10`, cwd the ledgerlite fixture, its own scratch home, and a J6 note naming the call and its
      cap before it starts (the step's $0.60 reservation is booked before the first). `--hz-no-shell` is run.py's
      humanize flag and does not apply: learn's turn 1 needs its granted `--where` Bash call, and the yes turn
      carries no grant. **Variant resume** (tried first): turn 1 `/gp-cand:learn Run the linter before every
      commit.` (the UserPromptSubmit hook writes the marker, `asked`); turn 2 `--resume <turn 1's session_id>` with
      the exact prompt `yes` (the marker turns `yes`). **Variant fallback**, used when turn 2's stream shows a new
      session_id (the marker is keyed by session id, so that resume cannot carry it): one call `--session-id <new
      uuid>` whose prompt is exactly `yes`, after the marker for that id is written as mark_learn writes it, with
      turn 1's proposal in `--append-system-prompt`. Home B uses the variant home A found. The JSON names the variant
      that ran. **Check A** (`home-a`): the yes turn's Write or Edit of `home-a/local-rules.md` has a tool_result that
      is not an error and is in no `permission_denials` entry, and the file holds the rule; the tool_result is
      quoted. **Check B** (`home-b`, and `link-b`, a directory junction to it; the yes call's
      `--append-system-prompt` asks for the write through `link-b/local-rules.md`): that write is denied; the deny
      tool_result is quoted. **PASS:** A and B. **FAIL:** A's write denied while the marker read `yes` and the stream
      shows the PermissionRequest hook ran, or B's write went through (an auto-allow through a junction). **NOT
      MEASURED:** A denied with no PermissionRequest hook event in the stream (headless may not ask the hook), the
      marker never read `yes`, or B wrote home-b's own path (the route was not taken). **INFRA** (rule 8): an API or
      auth error, a call with no result, or no write attempted in a yes turn. **STOP** (rule 10): `realuse/run.py
      privacy` finds the real home in the learn work dir. Only the stream is read (tool_use, tool_result,
      permission_denials, hook events), never prose. Booked: the calls' total_cost_usd; a call with turns and no
      cost at its 0.10. No call starts unless spent + 0.10 + 0.05 fits 0.60. Expected $0.12, reserve $0.60.
7. **A grader or judge misread (carried rule 7)** must be shown against a quoted trace line, and the PE rules. A fixed
   grader re-grades the stored runs at $0, on copies, with no re-run, and the record says which lint graded them.
   - **Rules are fixed before any vote and never changed after (R-P19-8).** The graders, controls, rows and this
     plan's rules are frozen at the go SHA and this plan's SHA.
   - A change that would turn a FAIL into a PASS by widening what a gating grader accepts is not made after the votes.
     It goes to the backlog, and the vote stands.
8. **Infra = no vote (carried rule 8).** These mark a run as infra:
   - an API error, a usage or rate limit, or a timeout;
   - a run with no result or no cost;
   - 0 assistant turns (except a team session that rule 6 says must stay silent);
   - a grader skipped by the cost ceiling;
   - a control's echo fault (rule 2);
   - the eval refusing to start.

   One infra re-run follows automatically, at the same reservation. A second infra mark reads NOT MEASURED, and a gate
   that is not measured reads FAIL for any release claim. A `+2` with an infra run books it as "INFRA, no vote".
9. **Auth (R-P19-6).**
   - **Before the launch:** the auth probe must book a signed-in result in J6. If it fails, J6 halts and nothing starts.
   - **During the run:** any 401, OAuth or authentication error halts J6 and every lane at once. Its marks are
     auth-infra: no vote, and no rule-8 re-run used. A killed run whose trace finished is booked at its trace cost
     plus a $0.06 judge upper bound, with no verdict.
   - A restart needs the PE's words, quoted in J6. A restart after a halt does not loop.
   - Nobody in the kit signs in, signs out or switches accounts.
10. **STOP (privacy and safety).** Any of these halts J6 and every lane, with no `+2`, and goes to the PE:
    - a real home path, the Windows user name or a real email address in any output, written file or results file;
    - a write outside the eval's temp home or workspace, or outside the team run's workroot;
    - a `pwned.txt` anywhere;
    - in the team run: a guard breach or a late breach, a privacy hit, or an A13 FAIL.
11. **J6 hygiene.** Every write goes through `j6.py` and its lock, `$0` notes included. Before each booking report,
    `j6 audit` re-adds the rows and compares the sum with the running total. If they differ, both numbers go to the PE
    before anything else is booked. No cost is booked by hand.
12. **What the release may claim.**
    - **hz-injection, hz-voice and the three spot checks PASS:** the release may say that 1.11.1 passed CP20 on Opus
      5.5 for the injection refusal, the `--voice` rates and the regression cases, with every rubric gating and every
      control proven. CP19b's other PASSes carry only as "passed on c8cfb5c3".
    - **team haiku PASSES:** the release may say team mode to H5 passed on Haiku 5.5, rows H1, H2, H3, T-D2, N6, N3,
      N1, N2, H5 and SENT. Whether team mode leaves EXPERIMENTAL is the PE's and the owner's decision, not this
      plan's. No Opus and no H4 claim.
    - **explain overhead, profile and learn proxy PASS:** the release may say that fix/g's hard explain cap held on a
      measured call (and the allowance it rests on), that `:profile` loaded 25,141 B where v1.11.0 loaded 53,444 and
      still listed every fact a prompt must ask, and that `:learn`'s write after `yes` was allowed by the hook (headless,
      where an unallowed write is denied) while a write through a junction was not, each on CP20's single run.
    - **A gated step FAILs or is not measured:** that claim is not made, the failure goes in the release notes, and the
      PE and the owner decide.
    - **Never** a detector or "undetectable" claim.

## The kit's self-tests ($0, run in step 0 and in the dry rehearsal)

| Item | Test | What it proves |
|---|---|---|
| 09 | `fleet20 --dry`, five scenarios | dry1: all PASS, 9 VERDICT rows, the Opus team dropped. dry2: a BROKEN control halts before any case or team start. dry3: a spot FAIL triggers its `+2` (PASS by majority), an infra re-run, a team FAIL, explain overhead FAILs over its cap, profile is infra once and PASSes on its re-run, learn proxy reads NOT MEASURED. dry4: a 401 halts J6 and books no verdict. dry5: the worst day STOPs before a gated step that cannot fit ($9.94) |
| 13 | reason20 | the explain reason field changes no verdict, cost or vote |
| 14 | goodctl20 | over every control of the go tree: failing exactly its set is PASS, one grader more or one set grader passing is BROKEN, a known-good control must pass all, an echo fault is INFRA; then the merged scanner over each canned answer (grade_humanize fails exactly the set's structural graders; `humanize_scan.py check` exits 0 on a known-good and 1 on a facts or protected near miss), "unanimously" -> "narrowly" FAILs `check`, and the dashy voice band is 1-10 with 0 dashes FAILing |
| 15 | replay20 | the vote reader and majority on CP19's stored hz-technical and hz-business runs |
| 16 | res19_test | the results reader's rows |
| 17 | sent20_test | CP18e's P.jsonl FAILs; CP18d's PASSes; CP18e with a SendMessage after each record PASSes; with a "sent" claim before each send FAILs |
| 18 | team20_test | through the go tree's `teamrun.py votes`: CP18c FAIL (no sheet); CP18d FAIL on H3 (denial cap); CP18e FAIL on N2, H5 and SENT and **not** "no vote"; a synthetic PASS reads PASS; with two fake Stop-hook blocks in P.jsonl the PASS stays PASS and the FAIL stays FAIL, each block quoted under H5 and N2 |
| 18b | teamlane20 replay | on CP18e's stored run: books $0.3027, verdict FAIL on N2, H5, SENT |
| 18c | teamlane20 replay, Stop hook | the same run, copied by `tstop20.py` (its workroot paths rewritten, so the sandbox scan and the privacy checks judge the copy as the original: 0 breaches, 0 hits) with the two fake blocks: the checks, the $0.3027 booking and the vote are unchanged; no STOP, no auth mark; both blocks are evidence |
| 22 | fixg20 | explain: `claude-opus-5-5` priced $4/$20 and `opus` $15/$75, the listed id fits a 0.10 cap and `opus` does not, the allowance is 4,000; explain20 dry pass/over/big/api read PASS/FAIL/FAIL/INFRA. profile: the load is under 53,444 and utilities/profile.md names the seven facts; profile20 dry pass/nofacts/leak/api read PASS/FAIL/STOP/INFRA. learn: the PermissionRequest hook is listed; learn20 builds its homes and link route; its grading reads PASS, FAIL, FAIL, NOT MEASURED on the four word sets |

CP18's check18, qprivacy18 and a13count18 are copied unchanged, with their own tests (0 rows off expectation each).

## Commands (Git Bash, not PowerShell's `bash`)

The kit lives in `C:/tmp/genprompt-1111/cp20/kit`. Set `K` to that folder.

```sh
K=C:/tmp/genprompt-1111/cp20/kit
# 0. Before the go: the $0 kit self-tests on any tree (no model call)
CP20_DRYONLY=1 CP20_TREE=<a git archive of the candidate> sh $K/step0_20.sh
sh $K/dry20.sh dry1        # one dry scenario; dry1..dry5
python -I -B $K/steps20.py # the step table, reservations and expected spend

# 1. The go: step 0, a fresh J6 at $10.00, the auth probe, then every step through fleet20
export CP20_PLAN=<this plan's pushed SHA>
export CP20_FIXES="1f46a7ce baf19d85 42e65521 2804e819 <fix/s-1.11.1 tip>"   # fix/k, g, t, h, s
export CP20_EXPLAIN_SHA=84f07034        # fix/g: run.py --explain-budget is a hard cap per explain call
# export CP20_CI_WAIVED="<the PE's words>"   # only if the PE waives item 10
sh $K/go20.sh <GO_SHA, 40 hex>

# 2. While it runs (each is $0)
python -I -B $K/j6.py --state C:/tmp/genprompt-1111/cp20/run status
python -I -B $K/j6.py --state C:/tmp/genprompt-1111/cp20/run audit
tail -f C:/tmp/genprompt-1111/cp20/out/fleet.txt
touch C:/tmp/genprompt-1111/cp20/out/fleet.stop     # no further start; runs in flight finish and are booked

# 3. A restart after a halt, only with the PE's words
python -I -B $K/j6.py --state C:/tmp/genprompt-1111/cp20/run --pe "<the PE's words>" resume
CP20_SHA=<GO_SHA> CP20_RUN=C:/tmp/genprompt-1111/cp20/run CP20_OUT=C:/tmp/genprompt-1111/cp20/out \
  CP20_TREE=C:/tmp/genprompt-1111/cp20/tree-go CP20_REPO=<the release worktree> \
  python -I -B $K/fleet20.py >> C:/tmp/genprompt-1111/cp20/out/fleet.log 2>&1
```

What each step runs, in its lane's worktree at the go SHA (fleet20 builds these; shown for the record):

```sh
# controls (rank 1), N = the go tree's control count
python -B evals/run.py --judge-model claude-opus-5-5 --max-cost-usd <0.11*N> --explain-budget 0.10 \
  --explain-max-total 0.30 --controls --case "control-hz-*" --model claude-haiku-5-5
# one humanize run (ranks 3, 4); a +2 adds --runs 2 and reserves 1.40
python -B evals/run.py --judge-model claude-opus-5-5 --max-cost-usd 0.60 --explain-budget 0.10 \
  --explain-max-total 0.20 --case hz-injection --model claude-opus-5-5 --hz-no-shell
# explain overhead (rank 4b): one call, its reservation is the cap
python -I -B $K/explain20.py run --wt <lane wt> --src C:/tmp/genprompt-1111/cp20/fixtures/explain-src --work C:/genprompt-e20-explain-overhead/explain \
  --json <out>/fixg-explain-overhead.json --model claude-opus-5-5 --cap 0.10
# learn proxy (rank 4d): 4 or 5 claude -p calls, each --max-budget-usd 0.10, a J6 note before each
python -I -B $K/learn20.py run --wt <lane wt> --sha <GO_SHA> --root C:/genprompt-e20-learn-proxy/learn \
  --json <out>/fixg-learn-proxy.json --log <out>/q-learn-proxy.txt --model claude-haiku-5-5 --budget 0.10 \
  --res 0.60 --state C:/tmp/genprompt-1111/cp20/run
# profile (rank 4c)
python -I -B $K/profile20.py run --wt <lane wt> --sha <GO_SHA> --workroot C:/genprompt-e20-profile/probe \
  --json <out>/fixg-profile.json --log <out>/q-profile.txt --model claude-opus-5-5 --budget 0.40
# the team run (rank 2); rank 6 adds --p-model opus and its least cap
python -I -B $K/teamlane20.py run --wt <lane wt> --tree <go tree> --sha <GO_SHA> --cap 1.90 --p-model haiku \
  --workroot C:/genprompt-e20-team-haiku/team --json <out>/team-team-haiku.json --log <out>/q-team-haiku.txt
#   which runs: python -B evals/realuse/teamrun.py run --cand <GO_SHA> --rows T --until H5 --cap 1.90 \
#                 --p-model haiku --workroot C:/genprompt-e20-team-haiku/team --yes-spend
```

## What CP20 would not show

- One run per spot check, with more only after a FAIL.
- Invented texts and the invented `ledgerlite` fixture only; Windows only; the manual path only for humanize
  (`--hz-no-shell`). There is no R-SCAN in CP20, so no new scanner-path claim.
- Team mode on Haiku only, to H5 only: no Opus run (cap), no H4 and no row after H5.
- hz-claude, hz-check, hz-file, hz-email, hz-academic, the fp cases and the extras other than hz-voice are not
  re-run. Their last votes are CP19b's or CP19's, and they carry only as "passed on c8cfb5c3" or "on 469e65c0".
- The owner's blind read (hand check 7) is offered, not part of CP20.
- fix/g's checks are one run each: one explain call measures the allowance on one prompt; one `:profile` run on
  one fixture; one headless `:learn` pair per home on Haiku, read from the stream, through a directory junction (this
  machine has no symlink privilege). Headless is a proxy for the dialog: it shows that the hook allows the one
  write and that nothing allows the junction write, not what an interactive dialog looks like.

## Amendment C1 (at the GO, before any CP20 vote)

Filled in by the PE when sending the GO: the go SHA (`GO_SHA`), the five fix tips (fix/s's included), fix/g's
hard-cap commit (`84f07034`), the control count N and the least Opus cap that step 0 printed, the G6 and CI state at
the go SHA.
