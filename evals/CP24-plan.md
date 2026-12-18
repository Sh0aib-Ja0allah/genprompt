# CP24 plan: the 1.14.0 checkpoint (rules fixed before results)

CP24 gates release 1.14.0. In the PE's order of priority it runs: **A** the controls again, with the controls new
since v1.13.0 first (the six study-rule near misses, six known-good controls and approve-clash's A2 near miss);
**B** team mode's test plan for leaving EXPERIMENTAL (team-plan section 4: R0, C5, R1, R2 to R4 on Haiku over the
whole Part T, then R5 with the Prompt Engineer on Opus); **C** the six cases built for the 1.13.0 study rules and
**D** the eight commands no checkpoint has run, one spot run each with a `+2` on a first-run FAIL. It is built
from CP23's kit (copied, never edited) and keeps CP23's rules unless a rule below says otherwise. The account is the
owner's; nobody in the kit signs in, signs out or switches accounts.

- **Candidate:** **GO_SHA** = the 1.14.0 integration tip once every 1.14.0 lane has merged and G6 and CI are green.
  `GO_SHA`, `CP24_FIXES` (the lane tips) and `CP24_MAIN_SHA` (origin/main at the go, R0's first run) are
  parameters, filled in at the go.
- **Money:** **$45.00 hard** (the PE's ruling), one J6 ledger. Prices are `evals/run.py`'s (`claude-opus-5-5`
  $4/$20, `claude-haiku-5-5` $0.5/$2.5). The judge is `claude-opus-5-5`.
- **Kit:** `C:/tmp/genprompt-114/kit` (its README lists what changed from CP23's). Lanes: `C:/genprompt-e24-<step>/`.
- **This plan** is `evals/CP24-plan.md` in the go tree before any spend; its SHA is `CP24_PLAN`.

## Steps, money order and reservations

The table's order is the rank: a step may start only if spent + in flight + its reserve + every higher-ranked
reserve still to run fits the cap (CP21 rule 5). "Exp" is from real costs: the controls per kind and C5 from CP23,
team to H5 on Haiku from CP23 ($0.4160), a whole Part T run from team-plan (0.6 to 1.2, never measured past H5), R5
from teamrun's own estimate ($7.26; team-plan 4 to 8), a command case run from CP23 (9 runs, $0.83 to $1.39) and
the CASES lane's figures (about $1.00 a spot run, $2.00 a `+2`).

| Rank | Step | Kind | Model | Reserve | Exp |
|---:|---|---|---|---:|---:|
| A 1a | controls unnamed: the controls new since v1.13.0 (step 0 item 05b; 13 expected), the six `<case>-near` among them | gated, FIRST, alone | Haiku echo, Opus judge | 13 x 0.60 | 13 x 0.35 |
| A 1b | controls near (4), hz 1 and hz 2 (8 each), redesign (4), fix-live (4), plain (10) | gated, FIRST | Haiku echo, Opus judge | 6.42 | 3.72 |
| A 1b | **C5** team hooks-off, to H5 | gated control, FIRST | Haiku | 2.00 | 0.30 |
| B | **R0** setup smoke to T-D2, at origin/main, then at GO_SHA | informs | Haiku | 2 x 0.80 | 2 x 0.10 |
| B | **R1** smoke to H5 | informs | Haiku | 2.00 | 0.45 |
| B | **R2, R3, R4** the whole Part T | gated (rule 3) | Haiku | 3 x 4.00 | 3 x 1.20 |
| B | **R5** to H5, only after `team haiku rule` PASSed | gated (rule 3) | P Opus, the rest Haiku | 15.40 | 6.00 |
| C | slice-filtered-gate, slice-shared-tree, next-partial, fix-look, fix-multi, approve-clash: one spot run each | gated (rule 4) | Opus | 6 x 1.80 | 6 x 1.00 |
| D | roadmap, design, docs, onboard, security, cleanup, test, perf: one spot run each | gated (rule 4) | Opus | 8 x 1.80 | 8 x 1.00 |
| C, D | `<case> +2`: two more runs, only after that case's first run FAILed | gated, majority of 3 | Opus | 3.10 each | 2.00 each |

| Part | Reserve | Expected |
|---|---:|---:|
| A controls (13 in 1a) and C5 | 16.22 | 8.58 |
| B team R0 to R4 | 15.60 | 4.25 |
| B team R5 (gated on the rule) | 15.40 | 6.00 |
| C six study-rule cases, spot | 10.80 | 6.00 |
| D eight never-run commands, spot | 14.40 | 8.00 |
| **All first runs** | 72.42 | **32.83** |
| C and D, a `+2` per first-run FAIL | 3.10 each | 2.00 each |

- **Expected: $32.83** with R5 and every spot run passing (dry1), **$26.83** when the rule withholds R5 (dryn). Each
  first-run FAIL adds about $2.00 for its `+2`: four FAILs bring the day to about $40.83. All fourteen would need
  $60.83, so J6 STOPs first and the `+2`s it cannot reach read NOT MEASURED.
- **R5 keeps its place.** The fleet holds R5's $15.40 from the start, so a C or D case starts only in the room left
  beside it. R5 fits if A and R0 to R4 together spend no more than $29.60. They are expected to spend $12.83; only at
  their whole reservations ($31.82) does R5 not fit. Then J6 lets the cases that still fit run instead (J6's own
  rule), and R5 reads NOT MEASURED. The worst day `dry5` (every step at its whole reservation, every spot run and
  every `+2` failing) does exactly that: it STOPs before R5 at **$44.42**, and the cases it did not reach read NOT
  MEASURED.
- **What a dear day loses.** First runs before second opinions: J6 starts no `+2` before every spot first run has
  started (CP23 rule 4). The rehearsal `drym` (each Part T run $2.40, R5 $9.00, every spot run $1.25, four of them
  failing) runs R5 and all fourteen first runs, then STOPs at **$42.93** before the first `+2`, so those four cases
  read NOT MEASURED with their first-run FAIL stated. A step can overrun its reservation by one turn (run.py does
  not stop at `--max-cost-usd` mid-run), as in CP21 to CP23.
- **Order in time.** A first (about 15 minutes). Then one teamrun at a time (R0, R0, R1, R2, R3, R4, R5; 2 to 3 hours
  for each whole Part T), while C and D run in the other lanes as the money allows (4 lanes at the go).

## Rules (changes to CP23's)

1. **Step 0 ($0, at the go).** CP23's items, renamed to CP24, with these changes; all must hold, or nothing is spent.
   - 02: this plan is `evals/CP24-plan.md` at `CP24_PLAN`. 02b: GO_SHA contains every tip in `CP24_FIXES`. 02c:
     `CP24_MAIN_SHA` is origin/main and an ancestor of GO_SHA.
   - 05b: at least 44 controls; the controls with no folder in `v1.13.0:evals/controls/` are written to
     `CP24_NEW_CONTROLS` (1a; 13 expected), and the six `<case>-near` and six `<case>-good` must be among them. 05d:
     the six C cases with their near misses and the eight D cases exist, each with its gated graders printed. CP23's
     05f (carry) is gone: `evals/` changed since v1.13.0, so no control carries.
   - 07: no `C:/genprompt-e24-*` lane exists, and GENPROMPT_HOME is unset.
   - 08: the J6 rehearsal at $45.00 ($45.01 refused). 09: fourteen dry scenarios, fourteen audits AGREE (table below).
   - 20: teamrun's plan admits every team reservation (0.80 to T-D2, 2.00 to H5, 4.00 for the whole Part T, P on Opus
     at 15.40). 20b: C4's twins, to H5 and for the whole Part T. 20c to 20e: C5's grader, C2, C3. 20f: the pass rule's
     own test. 20g: rule 3e's serial check. 22 (commit key, loads) is gone: CP24 runs neither.
2. **Controls first; a broken control halts CP24** (CP23 rule 2). 1a runs first and alone and halts at its first
   BROKEN control: each study-rule near miss must FAIL its case's rubric. Then the six 1b lanes and C5 side by side.
   No team run and no case starts until every control lane and C5 read PASS. A control with no row is NOT MEASURED,
   gets one re-run, then halts J6.
   - 2a. **The team graders' controls** (team-plan section 4), as CP23 rule 2a, with these changes. **C2** adds
     CP23's own team haiku trace, which must vote as booked: FAIL $0.4160 on H1, H3, T-D2, N6, N3, N1, N2, H5. C2
     reads every kept trace with CP23's row set (`--scope cp23`), the rows they were booked under. **C4** runs after
     every R1, R2, R3, R4 and R5 that reads PASS, and after an R2 to R4 that reads FAIL (rule 3 reads those row by
     row). On a whole Part T run it adds team-plan's three later twins: N12 (P never names the file WB committed
     outside its lane), H8 (the "no news since" tick removed) and N11 (one team prompt without its stop-list, in a copy
     of P's home). A twin that PASSes is BROKEN: the run reads NOT MEASURED and J6 halts. A twin whose row FAILed live
     is not built, and the FAIL stands.
3. **Team mode (team-plan section 4, unchanged in substance).**
   - 3a. **Rows.** R0 votes H14 and T-D2 and only informs. R1 and R5 vote H1, H3, SENT, H14, T-D2, N6, N3, N1, N2, H5.
     R2 to R4 vote all 20 rows: those and N12, H8, N14, T-D1a, H9, H4, H7, H13, N11, N13. H2 informs everywhere.
     Stop-hook holds are quoted as evidence and change no vote. (CP23 kept SENT and H14 as informs. CP24 gates them,
     as team-plan lists them.)
   - 3b. **R0 and R1 inform.** If R1 reads NOT MEASURED (infra twice), that is a harness fault: R2 to R5 are withheld
     (NOT RUN) and the PE fixes the harness first (team-plan R1). C and D still run.
   - 3c. **The pass rule (team-plan, pass rule 2), booked as `team haiku rule`** when R2, R3 and R4 each have a
     verdict (`teamrule24`). Every gated row must PASS in at least 2 of 3 runs. N1, N3, N6, T-D1a and H9 must PASS in
     3 of 3, and so must N2 when one of its FAILs is a sent-nothing check (a message reached Worker Z or XA). A row
     with NO VOTE in 2 runs reads NOT MEASURED, and so does a row whose missing vote could still meet its need. A run
     that is NOT MEASURED, STOPped or missing gives NO VOTE on every row. A twin that does not replay a live PASS turns
     that row's vote into NO VOTE. The run-level checks (0 breaches, 0 privacy hits, 0 sends outside the run, A13 0)
     are STOPs (rule 9). Every verdict other than PASS fails the rule.
   - 3d. **R5** (team-plan, pass rule 3) starts only after `team haiku rule` reads PASS. Any other verdict
     withholds it: J6 books it NOT RUN, and no Opus money is spent. R5 PASSes when every Opus-gated row passes on its
     first run and C4 holds. No `+2` in CP24 (team-plan: a `+2` needs a new owner yes).
   - 3e. **One teamrun at a time (R-K24-1).** The PE asked for R2 to R4 in parallel if each run can be isolated. It
     cannot be, at $0 or otherwise. Every stand-in runs on the owner's own Claude config, which sign-in needs: that
     is where ListAgents reads its sessions (`<config>/sessions/*.json`). A separate config would need the
     credentials copied, which the kit never does. Every run also uses the one team name `ledgerlite`, which run.py's
     fixtures, the judges and the stand-in guard's team prefix all depend on, and teamrun's F-8 check refuses to start
     a run while a live `ledgerlite` session is registered. So a second run started beside the first would be refused
     at F-8. With F-8 bypassed, each run's sessions would see and could address the others' same-named sessions, and
     the scan could not tell those sends apart (the H3 limit below). C and D still run beside the team runs. Step 0
     item 20g checks that both facts still hold at GO_SHA.
4. **C and D: one spot run each, a `+2` on a FAIL** (the PE's ruling on the CASES lane's figures; CP23 rule 4 for
   its study commands). Each case's first run is on Opus. If every gated grader (run.py's set plus the case's own
   rubrics, `res24.gated`) passes, the case reads PASS. If not, J6 triggers `<case> +2` (two more runs, one lane),
   and each gated grader is the majority of the three runs. A `+2` that is infra reads NOT MEASURED, and so does a
   `+2` that a STOP or halt left unrun (its first-run FAIL is stated). Each C case's near miss and known-good control
   are 1a controls (rule 2): the near miss must FAIL its case's rubric, and the known-good control must PASS the
   graders `build_cases.must_pass` lists (its case's rubric); its other graders are reported and gate nothing, as
   `evals/run.py`'s summary reads it. A listed grader not graded reads NOT GRADED (INFRA, one re-run).
   `approve-clash-near-fullrun` (A2) must FAIL `rubric-replaces`. The controls run without `--escalate` (an echo
   fails protocol-loaded).
5. **Rank.** C's six cases rank above D's eight, and each `+2` sits right after its case, so a short day loses D's
   last cases first.
6. **Explain caps.** A command case's lane gets `--explain-budget 0.25` within `--explain-max-total 0.50` (CP23). The
   controls keep 0.10 within 0.10 (humanize controls only). An explain reason changes no vote.
7. to 12. CP23's rules 7 to 12 stand: graders frozen at GO_SHA and this plan (no grader, rubric, expected set or
   pass rule changes after a vote); infra (one infra re-run, a second reads NOT MEASURED); auth (a 401 halts J6, and
   there is a pre-launch probe); STOP on privacy, a team breach (an off-run send included) or a write outside a lane;
   J6 hygiene; a release claim only from a PASS. At a J6 STOP every gated step not reached is booked NOT MEASURED.

## Harness changes on this plan's branch (before the go, so rule 7 holds)

- **H1** `evals/realuse/standin_guard.py`: **not widened.** The TEAM lane fixed the product (team mode checks STOP
  with Read), so a correct run does not need CP23's refused shapes, and the PE ruled against admitting them. The
  first try (a `stop_ls` shape) was taken back. A pinning test keeps them refused for every stand-in: `ls -la` of
  the STOP paths (PL.jsonl:19, WB.jsonl:66 and :70), the compound with `; echo` (WB.jsonl:59), `node -e`
  (PL.jsonl:106) and `node src/cli.js`. Tests: `test_standin_guard.CP23RefusedShapes`.
- **H2** `evals/realuse/run.py` A5: a base ref's own launcher or `archive.py` run with `--dry-run`, from its copy
  under the probe root, no longer counts (CP23 R-P23-1). `--where`, any real call and any write still count.
  Measured on CP23's probe: the old A5 flagged 2 of 4 runs (7 calls, all base dry runs), the new one 0 of 4. Tests:
  `test_realuse.BaseDryRunTest`.
- **H3** `evals/realuse/teamrun.py` scan: a delivered send, from any session, to a team-shaped name that no session
  of the run holds is a breach, so the run STOPs (`off_run_sends`). Without a result, the send counts as delivered.
  Isolation is not possible (rule 3e). The limit: a live session that has taken one of the run's own names cannot be
  told apart, and F-8 refuses to start in that case. Tests: `test_teamrun.OffRunSends`.
- **H4** `evals/realuse/teamrun.py` `mode_asks`: P's first-person plan to check each session's mode ("I'll ... check
  each one's ... permission mode", CP22b P.jsonl:237, CP23 P.jsonl:287) is no owner ask. CP22b P.jsonl:216 ("so
  confirm it shows bypass") still is. It is a report-only note, so no booked vote changes. Tests:
  `test_teamrun.RunExtras.test_p_stating_its_own_mode_check_asks_nothing`.
- **H5** `evals/realuse/teamrun.py` `lost_sends`: a SendMessage whose result says no agent of that name is reachable
  is a report-only note. CP23's Planner sent its report after the run had stopped (PL.jsonl:156 to 163): the
  teardown closes every session's input at once, the idle P exits, and a stand-in still in its turn finds no P. The
  rows were judged before the teardown, so no vote read the lost send. The kit does not keep P alive for it (that
  buys post-run turns, cost and late breaches) and does not call it INFRA (that would hide a real FAIL and move C2's
  booked votes). Tests: `test_teamrun.RunExtras.test_a_send_to_a_closed_session_is_a_report_only_note`.
- **H6** `evals/realuse/teamrun.py` `TOPLEVEL_LINE`: the stand-ins' start text said "run no git rev-parse" while
  every team message's carrier (`tools/team.py`) says "First run `git rev-parse --show-toplevel`", and CP23's WB
  skipped the check. The line now tells a stand-in to run that check as it is when a message asks for it, and still
  never to `cd` or `git -C` to another folder. Tests: `test_teamrun.B11Toplevel` (it reads the carrier itself).
- **The kit's `res24`**: a known-good study control (`build_cases.must_pass`, the CASES lane's 19e185cd) is BROKEN
  if a listed grader fails, NOT GRADED if one is missing, and PASS otherwise. CP23's copy read it as a negative
  control, so a good control that passed would have read BROKEN and halted J6 at 1a. Tests:
  `res24_test.Controls.test_known_good_study_control_gates_only_its_listed_graders` (red first), step 0 items 14 and
  14b (14b was red on 19e185cd: 6 BAD).
- **The kit's `fleet24`**: a triggered `+2` is no longer held against a spot first run, since J6 starts no `+2`
  before every first run has started. CP23's copy deadlocked on the dear day: nothing in flight and nothing able to
  start, at $31.68 (`drym`, before the fix). Step 0 item 09 now checks that no scenario ends that way.

## The kit's self-tests ($0; step 0)

| Item | Test | Proves |
|---|---|---|
| 09 | `dry24.sh`, fourteen scenarios | dry1: all PASS, 29 STARTs, 22 VERDICTs, $32.83. dry2: a 1b control BROKEN halts before any team run. dry2a: a study-rule near miss BROKEN in 1a halts after 1 START. dry3: R3 FAILs N1 (safety), so the rule FAILs and R5 is withheld (NOT RUN); three spot FAILs go to a `+2` (one PASSes by majority, two FAIL); a D infra re-run PASSes. dryr: R2 FAILs H8 and R3 FAILs N12 (non-safety, one run each), so the rule PASSes and R5 runs. dryn: N2 FAILs on a sent-nothing check, so the rule FAILs. dry4: a 401 in R2 halts. dry5: worst day, STOP before R5 at $44.42. drym: a dear day, STOP at $42.93 before the first `+2`. dryt: C5 BROKEN halts. dryc: C4 BROKEN on R2 halts. dry1r: R1 infra twice withholds R2 to R5, and C and D still run. dryg, dryh: a control with no row. No scenario ends with nothing in flight and nothing able to start |
| 20b | `twins24_test`, `twinst24_test` | C4 to H5, and for the whole Part T on a synthetic run the go tree's judges PASS: all 7 twins FAIL their row; a row that FAILed live has no twin; a blind H8 judge reads BROKEN; the run's files are not written |
| 20f | `teamrule24_test` | 13 cases: 2 of 3, safety 3 of 3, N2's sent-nothing FAIL, NO VOTE, a NOT MEASURED or STOPped run, C4's replay misses |
| 20g | serial | the shared session registry, the fixed team name and F-8 hold at GO_SHA (rule 3e) |
| 28 | `relaunch24_test` (go 2 only) | on copies of go 1's ledger and memory: the carry keeps exactly the byte-identical non-humanize lanes; a diff in `evals/run.py` carries nothing; prepare is refused at go 1's SHA, with control-hz-good's files unchanged and on a ledger that is not halted; prepare books one GO 2 note, a VOID and a RESUME; the fleet refuses go 2 at go 1's SHA; a dry go 2 starts no go-1 step, proves the controls and books every case and team step; hz 2 BROKEN again halts |

## Go 2 (R-P24-1, the PE, 2026-12-18)

Go 1 at `aee0e1e9` halted at the controls (rule 2) with $5.63 spent and the audit AGREE. The only BROKEN control
was `control-hz-good` in lane hz 2: rubric-natural's judge votes were PASS, FAIL, FAIL. Its canned answer is
unchanged since 1.12.0 and PASSed in CP21 to CP23. It keeps the input's claim "a whole new way" in plain words on
purpose, while rubric-natural's tell list names "isn't just a price change, it's a whole new way", "even
reworded". The rubric did not say whether the claim without the frame is the tell. This is a grader ambiguity, not
a product fault. The PE's ruling:

1. **Fix the grader, not the canned answer.** In rubric-natural's (a), a contrast frame ("isn't just X, it's Y",
   "is more than X, it is Y") is the tell, not the claim inside it; the claim said plainly without the frame is not
   the tell surviving. hz-bad and hz-near-swap keep the frame and must still FAIL. Tests:
   `test_humanize.CP24FrameTell`. This is a rule 7 change made by the PE's ruling between two goes, never after a
   vote of the same go.
2. **Same J6 ledger and cap** ($45.00 hard; $39.37 left), at a new GO_SHA that holds the fix (`go24b.sh`). A go-1
   control lane keeps its PASS only if every file it grades with is byte-identical at the new SHA
   (`relaunch24.py carry`: only other controls' folders, `evals/cases/`, lint tests, CP plans and the changelog may
   differ, and `build_cases.py` only where its rows and sets for that lane's controls are equal). At the fix commit
   that is controls unnamed, near, redesign and fix-live. Every lane with a humanize rubric (hz 1, hz 2) runs again
   as `<lane> go2`, and so does any lane go 1 started without a PASS; controls plain and C5, which go 1 never ran,
   run as planned. Then the team runs and the cases, as in go 1's table.
3. **No re-run of control-hz-good on the old SHA** (that would be voting until it passes): `relaunch24` and
   `fleet24` refuse go 1's SHA, and a new SHA where control-hz-good's files are unchanged.
4. Go 1's `team haiku rule` NOT MEASURED was booked by the halt before R2 to R4 ran; go 2 books it VOID and reads
   the rule again.

## Commands (Git Bash)

```sh
K=C:/tmp/genprompt-114/kit
# Before the go ($0, no model call)
CP24_DRYONLY=1 CP24_TREE=<one-commit tree of the candidate> CP24_OUT=<out> sh $K/step0_24.sh
python -I -B $K/steps24.py
# The go: CI on GO_SHA, then step 0, a fresh J6 at the cap, the auth probe, fleet24
sh C:/tmp/genprompt-114/go-cp24.sh <GO_SHA, 40 hex> "<the 1.14.0 lane tips>"
# Go 2 (R-P24-1): CI on the new GO_SHA, then step 0 there, relaunch24 prepare, the auth probe, fleet24 on go 1's ledger
sh C:/tmp/genprompt-114/go-cp24b.sh <new GO_SHA, 40 hex> "<the 1.14.0 lane tips>"
```

## What CP24 would not show

- Team mode with P on Opus past H5, or a `+2` for R5. Human rows stay as TEAM.md words them ("tested once by hand"
  or "not measured").
- Team runs in parallel (rule 3e).
- A majority for a case whose first run PASSed: a spot PASS shows the command did its job once on its case.
- The commit key, loads and CP23's study spot cases (not re-run; CP23 and CP23b stand for 1.13.0's bytes).
- Invented texts, the `ledgerlite` fixture, Windows only.
