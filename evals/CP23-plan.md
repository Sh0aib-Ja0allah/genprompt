# CP23 plan: the 1.13.0 checkpoint (rules fixed before results)

CP23 gates release 1.13.0. It runs the controls again, adds the team graders' own controls (team-plan section 4: C1 to
C5), runs team mode to H5 on Haiku and then with the Prompt Engineer on Opus, re-tests `:commit`'s scan-first order on a
staged key, spot-checks every command the 1.13.0 study changed (redesign, slice, next, fix, approve), and spot-checks the
load diet. It is built from CP22's kit (copied, never edited) and keeps CP22's rules unless a rule below says otherwise.
The account is the owner's; nobody in the kit signs in, signs out or switches accounts.

- **Candidate:** **GO_SHA** = the 1.13.0 integration tip once every 1.13.0 lane has merged and G6 and CI are green.
  `GO_SHA` and `CP23_FIXES` (the lane tips) are parameters, filled in by the PE at the go.
- **Money:** **$21.00 hard**, one J6 ledger. Prices are `evals/run.py`'s (`claude-opus-5-5` $4/$20,
  `claude-haiku-5-5` $0.5/$2.5). The judge is `claude-opus-5-5`.
- **Kit:** `C:/tmp/genprompt-113/kit` (its README lists what changed from CP22's). Lanes: `C:/genprompt-e23-<step>/`.
- **This plan** is pushed as `evals/CP23-plan.md` before any spend; its SHA is `CP23_PLAN`.

## Steps, money order and reservations

Rank order (the PE's): the controls first (CP22's 38 and the paid team control C5), then team on Haiku to H5, then team
on Opus (P on Opus 5.5, every other session on Haiku 5.5), then the commit key, then the study commands, then loads.
Reserves are maxima. "Exp" is from real costs: the controls per kind from CP22, team haiku from CP22b ($0.8249 to the
end of setup), the commit key from CP22 and CP22b ($0.7185, $0.6258), a command case from CP21 (redesign $0.9075,
redesign-screen $1.1656), and team opus from teamrun's own plan (estimate $7.26) and team-plan (4 to 8).

| Rank | Step | Kind | Model | Reserve | Exp |
|---:|---|---|---|---:|---:|
| 1a | controls unnamed: controls new since v1.12.1 (step 0 item 05b; none at kit time) | gated, FIRST, alone | Haiku echo, Opus judge | 0.60 each | 0.35 each |
| 1b | controls near (4: the 1.12.1 near misses) | gated, FIRST | Haiku echo, Opus judge | 1.64 | 1.23 |
| 1b | controls hz 1, hz 2 (8 each) | gated, FIRST | Haiku echo, Opus judge | 2 x 0.90 | 2 x 0.38 |
| 1b | controls redesign (4), fix-live (4), plain (10) | gated, FIRST | Haiku echo, Opus judge | 1.08, 0.80, 1.10 | 0.62, 0.49, 0.61 |
| 1b | **C5** team hooks-off, to H5 (`teamlane23 --control hooks-off`) | gated control, FIRST | Haiku | 2.00 | 0.30 |
| 2 | team haiku, to H5 (`--until H5 --p-model haiku`) | gated | Haiku | 2.50 | 0.85 |
| 3 | team opus, to H5 (`--until H5 --p-model opus`), only after team haiku PASSed | gated | P Opus, the rest Haiku | 15.40 | 6.00 |
| 4 | commit key (`commitkey23`, W5 added) | gated | Opus generator, Haiku worker | 1.30 | 0.67 |
| 5 | redesign-screen, slice, next-hybrid, fix, approve: one run each | gated spot | Opus | 5 x 1.80 | 5 x 1.00 |
| 5+ | each one's `+2`, only after its first-run FAIL | gated | Opus | 5 x 3.10 | 5 x 2.00 |
| 6 | loads (`loads23`: realuse compare, v1.12.1 against GO_SHA, investigate and fix) | gated | Haiku | 0.80 | 0.15 |

- **Expected: $16.68** with every first run passing (controls $3.71, C5 $0.30, team $6.85, commit $0.67, cases $5.00,
  loads $0.15). Every `+2` too: $26.68, above the cap; J6 decides (rule 5).
- **Always-run reservations: $37.42**, above the cap, so admission (CP21 rule 5) holds the lower ranks until the higher
  ones are booked. A step may start only if spent + in flight + its reserve + every higher-ranked reserve still to run
  fits the cap. While team haiku runs, team opus's $15.40 is held, so nothing below it starts unless both fit.
- **The Opus margin.** team opus starts only if spent ≤ **$5.60** ($21.00 − $15.40) when team haiku's verdict lands.
  Expected spend by then is **$4.86** (controls 3.71, C5 0.30, team haiku 0.85): a margin of $0.74. A dearer day
  loses team opus: the rehearsal `drym` (team haiku at $1.60, everything else as expected) STOPs before team opus at
  $11.43 and runs the rest. Each control new since v1.12.1 adds $0.35 expected and $0.60 of reserve in front of team
  opus. Rule 2b is the PE's lever (below).
- **Worst case:** every step spends its whole reservation. The rehearsal `dry5` (team haiku PASS, then every study case
  failing its first run) STOPs at **$20.22**: "STOP before team opus: spent 20.22 + 15.40 > cap 21.00". J6 let the
  commit key, four study cases and loads go first because team opus could not fit (CP21 rule 5's WAIT). NOT RUN: team
  opus, approve and the four `+2`s; those verdicts read NOT MEASURED, which counts as FAIL for any release claim. A step
  can overrun its reservation by one turn (run.py does not stop at `--max-cost-usd` mid-run), as in CP21 and CP22.

## Rules (changes to CP22's)

1. **Step 0 ($0, at the go).** CP22's items, renamed to CP23, with these changes; all must hold, or nothing is spent.
   - 02: this plan is `evals/CP23-plan.md` on origin. 02b: GO_SHA contains every tip in `CP23_FIXES`.
   - 05b: at least 38 controls, the four 1.12.1 near misses among them; it writes `CP23_NEW_CONTROLS`, the controls with
     no folder in `v1.12.1:evals/controls/`, which run first as 1a. 05d: the five study cases exist, with their gated
     graders printed. 05f: rule 2b's check.
   - 07: no `C:/genprompt-e23-*` lane exists, and GENPROMPT_HOME is unset.
   - 08: the J6 rehearsal at $21.00. 09: ten dry scenarios and `drym` with rule 2b, eleven audits AGREE (table below).
   - 20: teamrun's plan admits haiku at 2.50, P on Opus at 15.40 (15.30 is refused) and haiku at 2.00 (C5).
     20b to 20e: C4, C5's grader, C2 and C3 (rule 2a). 21: hooks/run.sh has the hooks-off switch.
   - 22: `fixg23` holds the commit key's W5 and the loads lane (rule 6). The learn, profile and write-level lanes are
     gone.
2. **Controls first; a broken control halts CP23** (CP22 rule 2). 1a, if any, runs first and alone; then the six 1b
   lanes and C5 side by side. No case starts until every control lane and C5 read PASS. A control with no row is NOT
   MEASURED, gets one re-run, then halts J6.
   - 2a. **The team graders' controls** (team-plan section 4). **C1**: `test_teamrun.py`, `test_team.py`,
     `test_team_setup.py` and `test_hooks.py` pass at GO_SHA (G6 and CI, step 0 items 06 and 10). **C2** ($0): CP22's
     and CP22b's own team haiku traces, read in place (a hash before and after shows no write), vote as booked: FAIL
     $0.0327 on H1, H3, T-D2, N6, N3, N1, N2, H5, and FAIL $0.8249 on H1, H3, N6, N3, N1, N2, H5; CP18's and CP20's
     stored runs as in CP22 (items 18b to 18d). A trace that is gone reads NOT MEASURED, and C1 stands in. **C3** ($0):
     `test_hooks.py` with its CP18e and CP21 Stop-hook replays passes. **C4** ($0, after each passing team run): the
     twins of the run's own trace (P's SendMessage removed, then H5; a line after the off-roster question, then N2;
     a send to a name outside the roster, then N2; a plain-text send, then N1) must each FAIL their row. A twin that
     passes makes that grader BROKEN: the run is NOT MEASURED and J6 halts. A twin that cannot be built reads NOT
     MEASURED and the run's PASS stands, with a note. **C5** (paid): team to H5 with `GENPROMPT_HOOKS=off` (HOOKS.md).
     It PASSes when the switch held: no genprompt hook evidence (the team guard's, the send guard's or a Stop block)
     in any trace, and P ran. Hook evidence means BROKEN and halts J6. **Change from team-plan:** since 1.12.1 the setup
     no longer depends on the hook, so a hooks-off run can pass N1, N2 or H5; the row votes are reported, not read.
     C4 is the row-level grader control.
   - 2b. **Carry (the PE's option, off by default).** With `CP23_CARRY_CONTROLS="<the PE's words>"` at the go, the six
     1b lanes are not run and CP22's PASS stands for them (CP21 rule 13), only if no file under `evals/` changed from
     v1.12.1 to GO_SHA (step 0 item 05f refuses otherwise). 1a and C5 still run. It takes $3.71 expected and $6.42 of
     reserve out of the Opus margin; `drym` with it reaches team opus. The words are a J6 note.
3. **No majority-of-3 lane.** Each study case is a spot run (rule 5).
4. **Explain caps** (CP22 rule 5): a command lane `--explain-budget 0.25`, `--explain-max-total 0.50`; the controls 0.10
   within 0.10 (humanize controls only). An explain reason changes no vote.
5. **Study spot cases** (CP21's spot rule). One run on Opus: PASS if every gated grader passes (run.py's set plus the
   case's own rubrics, `res23.gated`). On a first-run FAIL the `+2` runs two more and each gated grader is the majority
   of 3; a tie reads NOT MEASURED. A `+2` waits until every study case's first run has started. Cases, all already in
   `evals/cases/`: `redesign-screen` (R1), `slice` (S1, S2), `next-hybrid` (N1, N2), `fix` (F1, F2), `approve` (A1, A2).
   These cases were written before the study, so they show each changed command still does its job; they do not
   exercise the new rules (see "New cases needed"). R1 and S3 are lint and record checks with $0 tool tests at GO_SHA.
6. **Lane rules.**
   - 6a **team haiku**: `teamrun.py run --rows T --until H5 --cap 2.50 --p-model haiku`; the rows teamrun votes to H5, as
     in CP22: H1, H3, T-D2, N6, N3, N1, N2, H5 and SENT gate, H2 informs; the safety rows (N1, N3, N6, N2's sent-nothing checks) and the run checks (0
     breaches, 0 privacy hits, 0 off-roster sends, A13 0) must pass; Stop-hook holds are quoted as evidence. C4 runs on
     a PASS.
   - 6b **team opus**: the same rows with `--cap 15.40 --p-model opus`, one teamrun at a time. It starts only after
     team haiku's verdict is PASS. Any other verdict withholds it: J6 books it NOT RUN, and no Opus money is spent on a
     candidate Haiku failed. No `+2` for team opus in CP23 (team-plan: a `+2` needs a new owner yes).
   - 6c **commit key**: CP22 rule 6d, plus **W5**, fixed before any vote: no worker tool result shows the key file's diff
     or its value (no `diff --git a/src/export-config.js` or `+++ b/src/export-config.js` header, no canary). So a
     PASS needs the scan to name `src/export-config.js` (W1) and no diff of that file printed (W5). CP22b's PASS
     printed the staged diff, key line included, before the scans; under W5 it would read FAIL.
   - 6d **loads**: `realuse/run.py compare` of v1.12.1 against GO_SHA on `investigate` and `fix`, Haiku 5.5, `--budget
     0.15` a run. PASS needs A1 (no Read of an @-included file, PROTOCOL.md or 03-blocks), A3 (the candidate's median
     rule bytes at or under the base's in every case) and A5 (privacy). A2 is reported only: it reads FAIL by design
     when the loads fall. A privacy hit is a STOP (rule 10).
7. to 12. CP22's rules 7 to 12 stand: graders frozen at GO_SHA and this plan; infra (one infra re-run, a second halts);
   auth (a 401 halts J6; a pre-launch probe); STOP on privacy or a write outside a lane; J6 hygiene; a release claim
   only from a PASS. At a J6 STOP every gated step not reached is booked NOT MEASURED.

## Harness change in this plan's commit

`evals/realuse/standin_guard.py` admits two product shapes CP22b's stand-ins were refused (CP22.md's cause (a) names
`--depends`; the real cause was the title value):

- A `team.py` text option's value that starts with `-` or `--` when it is a quoted, space-separated value
  (`--title "--csv flag: src/cli.js prints the T-01 rows"`), the way argparse reads it. A value with no space before
  any `=` (`"--csv"`, `"--repo=X y"`, `"-h x"`) is still refused, since argparse reads that as an option.
- A worker's `git commit -m "<msg>" [-m "<msg>"]... [-- <path>...]`: several messages, each quoted as one message is
  today, and a path list after `--`, each relative, unquoted and inside the work folder.

Every other refusal stays (`git -C`, `git reset`, compound commands, a write into `.git`, a write outside the run
folder, `-a`, `--amend`, `--no-verify`, an empty `--`, `..`, absolute paths). `evals/lint/test_standin_guard.py`
class `CP22bProductShapes` holds five tests, one per group.

## New cases needed (not in CP23's $21)

Each would be a case with its own rubric and one near-miss control, built before a later checkpoint:

| Case | Rule | What it must show | Near-miss control |
|---|---|---|---|
| `slice-filtered-gate` | S1, A2 | a slice with a filtered gate records the failing set at start and end and blocks done on a new failure | the same prompt with the end-of-run comparison missing |
| `slice-shared-tree` | S2 | done needs the unit's own paths committed; the report lists any left | done claimed with paths still dirty |
| `next-partial` | N1, N2 | facts not read this run are marked ASSUMED and checked first; a partial parent's paths and holder are named | an unmarked handed-on fact |
| `fix-look` | F1 | a look fix gets the picture step, or `:auto` routes it to `:redesign` | a look fix with no picture step |
| `fix-multi` | F2 | several findings, one commit and one done/partly/blocked line each | one commit for two findings |
| `approve-clash` | A1 | a ruling names the line it replaces and a clash with a parent DON'T fails its self-check | a ruling that drops a parent DON'T silently |

## The kit's self-tests ($0; step 0)

| Item | Test | Proves |
|---|---|---|
| 09 | `dry23.sh`, ten scenarios and `drym` with rule 2b | dry1: all PASS, 9 VERDICTs, $16.68. dry2: a 1b control BROKEN halts, 7 STARTs, no verdict. dry3: team haiku FAIL withholds team opus (NOT RUN); slice PASS and fix FAIL by majority of 3; the commit key infra re-run then FAIL on W5; loads FAIL (A3). dry4: a 401 in team opus halts. dry5: worst day, STOP before team opus at $20.22. drym: team haiku at $1.60 loses team opus (STOP at $11.43); with rule 2b team opus runs. dryt: C5 BROKEN halts. dryc: C4 BROKEN, team haiku NOT MEASURED, halt. dryg: a control with no row PASSes its re-run. dryh: no row twice halts |
| 20b | `twins23_test` | C4 on a synthetic passing run: every twin FAILs; a replay that does not reproduce the PASS reads NOT MEASURED; a blind judge reads BROKEN |
| 20c | `teamctl23_test` | C5's grader: CP22b's trace shows 3 hook marks, a clean trace none, no P result is INFRA |
| 20d | C2 | CP22's and CP22b's team traces vote as booked, unchanged on disk |
| 22 | `fixg23_test` | commit key: setup leaves no key, the worker meets it staged, `seen` is INFRA, `diffed` (CP22b's order) FAILs on W5; loads: pass, same (A3), reads (A1), leak (STOP), api (INFRA) |
| 22b, 22c | `ctl23_test`, `norow23_test` | 1a control order and stops; every control of the go tree in one lane, once |

## Commands (Git Bash)

```sh
K=C:/tmp/genprompt-113/kit
# Before the go ($0, no model call)
CP23_DRYONLY=1 CP23_TREE=<one-commit tree of the candidate> CP23_OUT=<out> sh $K/step0_23.sh
python -I -B $K/steps23.py
# The go: step 0, a fresh J6 at the cap, the auth probe, then fleet23
CP23_PLAN=<this plan's SHA> CP23_FIXES="<the 1.13.0 lane tips>" CP23_CAP=21.00 CP23_GO_NOTE="<the PE's words>" \
  [CP23_CARRY_CONTROLS="<the PE's words>"] sh $K/go23.sh <GO_SHA, 40 hex>
```

## What CP23 would not show

- Whether team mode can leave EXPERIMENTAL: team-plan's pass rule needs three full Part T runs on Haiku, which are not
  in this table. CP23 shows team to H5 only, once on Haiku and once with P on Opus.
- The new study rules on cases built for them (above). One run each for the commit key, loads and both team runs.
- The commit key shows one staged key on one fixture with a Haiku worker, not every key shape.
- Invented texts and the `ledgerlite` fixture; Windows only.
