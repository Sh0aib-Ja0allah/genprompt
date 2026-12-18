# CP24 plan: the 1.14.0 checkpoint (rules fixed before results)

CP24 gates release 1.14.0. In the PE's order of priority it runs: **A** the controls again, with the six new
study-rule near misses first; **B** team mode's test plan for leaving EXPERIMENTAL (team-plan section 4: R0, C5,
R1, R2 to R4 on Haiku over the whole Part T, then R5 with the Prompt Engineer on Opus); **C** the six cases built for
the 1.13.0 study rules, three runs each; **D** one run each of the eight commands no checkpoint has run. It is built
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
from teamrun's own estimate ($7.26; team-plan 4 to 8), a command case run from CP23 (9 runs, $0.83 to $1.39).

| Rank | Step | Kind | Model | Reserve | Exp |
|---:|---|---|---|---:|---:|
| A 1a | controls unnamed: the controls new since v1.13.0 (step 0 item 05b), the six `<case>-near` among them | gated, FIRST, alone | Haiku echo, Opus judge | 6 x 0.60 | 6 x 0.35 |
| A 1b | controls near (4), hz 1 and hz 2 (8 each), redesign (4), fix-live (4), plain (10) | gated, FIRST | Haiku echo, Opus judge | 6.42 | 3.72 |
| A 1b | **C5** team hooks-off, to H5 | gated control, FIRST | Haiku | 2.00 | 0.30 |
| B | **R0** setup smoke to T-D2, at origin/main, then at GO_SHA | informs | Haiku | 2 x 0.80 | 2 x 0.10 |
| B | **R1** smoke to H5 | informs | Haiku | 2.00 | 0.45 |
| B | **R2, R3, R4** the whole Part T | gated (rule 3) | Haiku | 3 x 4.00 | 3 x 1.20 |
| B | **R5** to H5, only after `team haiku rule` PASSed | gated (rule 3) | P Opus, the rest Haiku | 15.40 | 6.00 |
| C | slice-filtered-gate, slice-shared-tree, next-partial, fix-look, fix-multi, approve-clash: 3 parallel runs each | gated, majority of 3 | Opus | 18 x 1.55 | 18 x 1.00 |
| D | roadmap, design, docs, onboard, security, cleanup, test, perf: one run each | gated, one run | Opus | 8 x 1.55 | 8 x 1.00 |

| Part | Reserve | Expected |
|---|---:|---:|
| A controls and C5 | 12.02 | 6.13 |
| B team R0 to R4 | 15.60 | 4.25 |
| B team R5 (gated on the rule) | 15.40 | 6.00 |
| C six study-rule cases x 3 | 27.90 | 18.00 |
| D eight never-run commands x 1 | 12.40 | 8.00 |
| **All** | 83.32 | **42.38** |

- **Expected: $42.38** with R5 (dry1), **$36.38** when the rule withholds R5 (dry3, dryn). Both fit the cap.
- **R5 always fits.** R5's reserve is held from the start, so C and D run only in the room left beside it. A and R0 to
  R4 at their whole reservations are $27.62, under the $29.60 that R5's $15.40 leaves: if the rule PASSes, R5 starts
  on any day.
- **What a dear day loses.** C and D run beside the team runs as far as the held reserves allow, so they never take
  R5's money: on a short day D goes first, then C. The rehearsal `drym` (each Part T run $2.40, R5 $9.00, every C and
  D run $1.25) STOPs at **$44.23**, before approve-clash's third run: approve-clash and all eight D cases read NOT
  MEASURED. The worst day `dry5` (every step at its whole reservation) runs A and all of B, then STOPs at **$44.57**
  before C's second run: every C and D case reads NOT MEASURED. A step can overrun its reservation by one turn
  (run.py does not stop at `--max-cost-usd` mid-run), as in CP21 to CP23.
- **Order in time.** A first (about 15 minutes). Then one teamrun at a time (R0, R0, R1, R2, R3, R4, R5; 2 to 3 hours
  for each whole Part T), while C and D run in the other lanes as the money allows (4 lanes at the go).

## Rules (changes to CP23's)

1. **Step 0 ($0, at the go).** CP23's items, renamed to CP24, with these changes; all must hold, or nothing is spent.
   - 02: this plan is `evals/CP24-plan.md` at `CP24_PLAN`. 02b: GO_SHA contains every tip in `CP24_FIXES`. 02c:
     `CP24_MAIN_SHA` is origin/main and an ancestor of GO_SHA.
   - 05b: at least 44 controls; the controls with no folder in `v1.13.0:evals/controls/` are written to
     `CP24_NEW_CONTROLS` (1a), and the six `<case>-near` must be among them. 05d: the six C cases with their near
     misses and the eight D cases exist, each with its gated graders printed. CP23's 05f (carry) is gone: `evals/`
     changed since v1.13.0, so no control carries.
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
4. **C: the six study-rule cases.** Each case runs three times in parallel on Opus. Each gated grader (run.py's set
   plus the case's own rubrics, `res24.gated`) is the majority of 3; a tie reads NOT MEASURED. Each case's near miss
   is a 1a control and must FAIL (rule 2).
5. **D: the eight never-run commands.** One run each on Opus, with no `+2`: PASS only if every gated grader passes.
   It is each command's first measurement, not a majority.
6. **Explain caps.** A command run's lane gets `--explain-budget 0.25` and `--explain-max-total 0.25` (one call per
   run lane). The controls keep 0.10 within 0.10 (humanize controls only). An explain reason changes no vote.
7. to 12. CP23's rules 7 to 12 stand: graders frozen at GO_SHA and this plan (no grader, rubric, expected set or
   pass rule changes after a vote); infra (one infra re-run, a second reads NOT MEASURED); auth (a 401 halts J6, and
   there is a pre-launch probe); STOP on privacy, a team breach (an off-run send included) or a write outside a lane;
   J6 hygiene; a release claim only from a PASS. At a J6 STOP every gated step not reached is booked NOT MEASURED.

## Harness changes on this plan's branch (before the go, so rule 7 holds)

- **H1** `evals/realuse/standin_guard.py`: a team session may `ls` the team STOP files (`stop_ls`: flags first, then
  only `<work>/homes/<home>/teams/[<team>/]STOP` paths, with no glob, no `..` and no other path). These are CP23's
  refused shapes PL.jsonl:19 and WB.jsonl:66 and :70. Still refused: the compound `ls ...; echo "exit=$?"`
  (WB.jsonl:59), `node -e` (PL.jsonl:106: inline code cannot be shown to be read-only), any `node <file>`,
  redirection, and every write. The product fix (team mode checks STOP with Read) is the TEAM lane's. The guard
  admits only what a correct product could still do. Tests: `test_standin_guard.CP23TeamShapes`.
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

## The kit's self-tests ($0; step 0)

| Item | Test | Proves |
|---|---|---|
| 09 | `dry24.sh`, fourteen scenarios | dry1: all PASS, 41 STARTs, 22 VERDICTs, $42.38. dry2: a 1b control BROKEN halts before any team run. dry2a: a study-rule near miss BROKEN in 1a halts after 1 START. dry3: R3 FAILs N1 (safety), so the rule FAILs and R5 is withheld (NOT RUN); C by majority (one PASS, one FAIL); a D case FAILs; a D infra re-run PASSes. dryr: R2 FAILs H8 and R3 FAILs N12 (non-safety, one run each), so the rule PASSes and R5 runs. dryn: N2 FAILs on a sent-nothing check, so the rule FAILs. dry4: a 401 in R2 halts. dry5: worst day, STOP at $44.57 with R5 run. drym: a dear day, STOP at $44.23, D lost. dryt: C5 BROKEN halts. dryc: C4 BROKEN on R2 halts. dry1r: R1 infra twice withholds R2 to R5, and C and D still run. dryg, dryh: a control with no row |
| 20b | `twins24_test`, `twinst24_test` | C4 to H5, and for the whole Part T on a synthetic run the go tree's judges PASS: all 7 twins FAIL their row; a row that FAILed live has no twin; a blind H8 judge reads BROKEN; the run's files are not written |
| 20f | `teamrule24_test` | 13 cases: 2 of 3, safety 3 of 3, N2's sent-nothing FAIL, NO VOTE, a NOT MEASURED or STOPped run, C4's replay misses |
| 20g | serial | the shared session registry, the fixed team name and F-8 hold at GO_SHA (rule 3e) |

## Commands (Git Bash)

```sh
K=C:/tmp/genprompt-114/kit
# Before the go ($0, no model call)
CP24_DRYONLY=1 CP24_TREE=<one-commit tree of the candidate> CP24_OUT=<out> sh $K/step0_24.sh
python -I -B $K/steps24.py
# The go: CI on GO_SHA, then step 0, a fresh J6 at the cap, the auth probe, fleet24
sh C:/tmp/genprompt-114/go-cp24.sh <GO_SHA, 40 hex> "<the 1.14.0 lane tips>"
```

## What CP24 would not show

- Team mode with P on Opus past H5, or a `+2` for R5. Human rows stay as TEAM.md words them ("tested once by hand"
  or "not measured").
- Team runs in parallel (rule 3e).
- A majority for the eight D commands: one run each, so a PASS shows the command did its job once on its case.
- The commit key, loads and CP23's study spot cases (not re-run; CP23 and CP23b stand for 1.13.0's bytes).
- Invented texts, the `ledgerlite` fixture, Windows only.
