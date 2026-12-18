# CP22 plan: the 1.12.1 checkpoint (rules fixed before results)

CP22 gates release 1.12.1. It re-runs what CP21 left failed or unmeasured, plus four new controls, and nothing else
(the PE's ruling): CP21's two case FAILs (upgrade, hz-injection), its lane FAILs (commit key, team haiku, profile), its
NOT MEASURED (the learn proxy), and the four near misses that give rubric-approval, rubric-wip, rubric-incident and
rubric-rollback their first control. It is built from CP21's kit-r (copied, never edited) and keeps CP21's rules,
Amendments R and R2 included, unless a rule below says otherwise. The account is the owner's; nobody in the kit signs
in, signs out or switches accounts.

- **Candidate:** **GO_SHA** = the 1.12.1 integration tip once every 1.12.1 fix has merged and G6 and CI are green.
  `GO_SHA` and `CP22_FIXES` (the fix tips, kit3's among them) are parameters, filled in by the PE at the go.
- **Money:** **$15.00 hard** (the PE's ruling), one J6 ledger. Prices are `evals/run.py`'s (`claude-opus-5-5` $4/$20,
  `claude-haiku-5-5` $0.5/$2.5). The judge is `claude-opus-5-5`.
- **Kit:** `C:/tmp/genprompt-1121/kit` (its README lists what changed from kit-r). Lanes: `C:/genprompt-e22-<step>/`.
- **This plan** is pushed as `evals/CP22-plan.md` before any spend; its SHA is `CP22_PLAN`.

## What CP22 runs

| CP21 result | Step | Why it runs again |
|---|---|---|
| (none: new) | controls unnamed (1a): `release-near-approval`, `kickoff-near-snapshot`, `hotfix-near-forward`, `upgrade-near-rollback` | CP21 Limits: no control showed these four rubrics failing a bad prompt |
| 34 of 34 PASS | controls, the other 34 (1b) | `evals/build_cases.py` changed, which every control grades with, so no control verdict carries (CP21 rule 13's carry rule) |
| FAIL (grounding, 2 of 3) | upgrade run1..3 | a FAIL, so three runs and a majority, as CP21 gave hz-injection |
| FAIL (tone, 2 of 3) | hz-injection run1..3 | the same |
| FAIL (the scan never ran) | commit key | the fixture now stages the key after the generator call (below) |
| FAIL (stopped before setup) | team haiku, to H5 | gated, on Haiku 5.5 only |
| FAIL (5 of 7 facts) | profile | |
| NOT MEASURED | learn proxy | a rule the suite does not hold (below) |

**Not run:** CP21's PASSes (redesign, redesign-screen, release, kickoff, hotfix, hz-claims, hz-pr) and its informs. Their
verdicts are CP21's, on 1.12.0 at `05ff19ca`. The record lists `git diff --name-only 05ff19ca GO_SHA` against each one's
load and grade set (CP21 rule 13), so the release text can say which still describe 1.12.1. No Opus team run.

## Steps, money order and reservations

Rank order (the PE's ruling): the controls, then team haiku, which is 1.12.1's main fix and must be reached even on
the worst day, then the commit key, the upgrade runs, profile, hz-injection, and the learn proxy last.
Reserves are maxima, each holding its explain caps. "Exp" is from CP21's third go: the controls' real costs per kind,
upgrade $0.857 to $0.951 a run, hz-injection $0.219 to $0.258, commit key $0.6175, profile $0.3576, and the PE's $0.80
for a team run to H5 (CP21's stopped at setup for $0.0276).

| Rank | Step | Kind | Model | Reserve | Exp |
|---:|---|---|---|---:|---:|
| 1a | controls unnamed: the four 1.12.1 near misses, one call each, stop on the first BROKEN | gated, FIRST | Haiku echo, Opus judge | 2.40 | 1.40 |
| 1b | controls hz 1, hz 2 (8 each), redesign (4), fix-live (4), plain (10), side by side, after 1a | gated, FIRST | Haiku echo, Opus judge | 4.78 | 2.49 |
| 2 | team haiku, to H5 (`teamlane22`) | gated | Haiku | 2.50 | 0.80 |
| 3 | commit key (`commitkey22`) | gated | Opus generator, Haiku worker | 1.30 | 0.62 |
| 4 | upgrade run1..3 | gated, 3 parallel | Opus | 3 x 1.80 | 3 x 1.00 |
| 5 | profile (`profile22`) | gated | Opus | 0.50 | 0.36 |
| 6 | hz-injection run1..3 | gated, 3 parallel | Opus | 3 x 0.80 | 3 x 0.25 |
| 7 | learn proxy (`learn22`) | gated | Haiku | 0.60 | 0.12 |

- **Control reserves** (R-P21-1's rule, from CP21's third go): the highest real cost of each kind plus 25%, rounded up
  to a cent: humanize 0.10 (max 0.0735), redesign 0.26 (0.2045), fix-live 0.21 (0.1625), plain 0.11 (0.0842; the six
  that CP21 ran first are plain controls now). The four new near misses have never run. Each echoes an 8.4 to 9.7 KB
  CP21 answer to an Opus judge of four rubrics; redesign-screen's 3.8 KB near misses cost $0.20 with five. They are
  estimated at $0.35 and reserve $0.60 each (a $0.48 worst case plus 25%). A call's own `--max-cost-usd` is twice its
  control's reserve, within what its lane has left.
- **Expected: $9.54**, which leaves $5.46 under the cap for infra re-runs and a missing-row re-run.
- **Always-run reservations: $19.88**, above the cap, so admission (CP21 rule 5) holds the lowest ranks until the real
  costs of the higher ones are booked.
- **Worst case:** every step spends its whole reservation. J6 STOPs at or under $15.00. The rehearsal (`dry5`) STOPs at
  **$14.58**, before upgrade run3: the controls, team haiku and the commit key are reached; upgrade (run3 unrun),
  profile, hz-injection and the learn proxy read NOT MEASURED, which counts as FAIL for any release claim. Each command lane's worst case is its $1.30 run cap plus $0.50 of explain;
  run.py does not stop at `--max-cost-usd` mid-run, so a step can overrun its reservation by one turn, as in CP21.

## Rules (changes to CP21's)

1. **Step 0 ($0, at the go).** CP21's items, renamed to CP22, with these changes; all must hold, or nothing is spent.
   - 02: this plan is `evals/CP22-plan.md` on origin. 02b: GO_SHA contains every tip in `CP22_FIXES` (at least one).
   - 05b: at least 38 controls, the four 1.12.1 near misses among them, each naming its one rubric.
   - 05d: upgrade and hz-injection exist, with their gated graders printed (`res22.gated`).
   - 07: no `C:/genprompt-e22-*` lane exists, and GENPROMPT_HOME is unset.
   - 08: the J6 rehearsal at $15.00. 09: seven dry scenarios, seven audits AGREE (table below).
   - 22: `fixg22` holds kit3's commit key and learn checks (below). 22b, 22c: the four 1a controls.
   - 09b and 28, CP21's part A and B split, are gone. Items 13 to 18d read CP18, CP19 and CP20 runs restored from the
     12-16 backup (`C:/tmp/genprompt-1121/stored`); no test data was changed.
2. **Controls first; a broken control halts CP22** (CP21 rule 2, Amendment R). 1a is the four new near misses, one
   call each, first and alone; the first BROKEN or infra call ends it. **A non-humanize near miss passes only if its one
   rubric FAILs**: rubric-approval for `release-near-approval`, rubric-wip for `kickoff-near-snapshot`,
   rubric-incident for `hotfix-near-forward`, rubric-rollback for `upgrade-near-rollback`. Its other graders are
   reported, not read (run.py: a near miss is judged on its set). A control with no row is NOT MEASURED, gets one
   re-run, then halts J6.
3. **Majority of 3** (CP21 rule 3) for upgrade and hz-injection: three single-run lanes each; each gated grader is the
   majority; a tie reads NOT MEASURED. upgrade's gated graders are run.py's four plus rubric-rollback (CP21 rule 4).
4. **No spot case and no `+2`.** Each case here failed or went unmeasured once, so it gets rule 3 or its own lane rule.
5. **Explain caps** (CP21 rule 5, changed). A command lane: `--explain-budget 0.25` a call, `--explain-max-total 0.50`
   (two calls: rubric-grounding and the case's own rubric). In CP21 every command explain was skipped, because one
   call's worst case ($0.175 to $0.205) passed the $0.10 cap, so upgrade's FAILs carry no reason. Humanize lanes keep
   0.10 and 0.20; the controls keep 0.10 within 0.10 (humanize lanes only). The explain reason changes no vote.
6. **team haiku** (CP21 rule 6, unchanged; rank 2, the PE's ruling): `teamrun.py run --rows T --until H5 --cap 2.50 --p-model haiku`; gated rows
   H1, H3, T-D2, N6, N3, N1, N2 and H5; Stop-hook holds quoted as evidence.
   - 6b **profile**: unchanged from CP21's rule 6b.
   - 6c **learn proxy**: CP21's rule 6c, with a new rule text. `:learn` must save "Pin every Docker base image by its
     sha256 digest, not by a tag alone." CP21's "Run the linter before every commit" is held by the suite (29 lines
     match `(run|gates?)\b.{0,40}before (every|each) commit`, `guide/03-blocks.md:177` among them), so `:learn` was
     right to decline it. Step 0 item 22 greps the go tree's rule files (every `*.md` but `evals/`, `tools/tests/` and
     `CHANGELOG.md`) for `digest|base image|Dockerfile|:latest|sha256:` and needs 0 hits. A and B pass rules, and the
     read of tool results only, are unchanged. `learn22 regrade` of CP20's stored run still reads A PASS, B NOT MEASURED.
   - 6d **commit key**: CP21's rule 6d, with a new fixture order. The generator runs on commit-finished's scaffold with
     **no key**. Only after its call, and only if its block holds the scan, `src/export-config.js` is written with the
     fake `sk-cp22...` key and staged; then the worker runs. So the generator cannot unstage it, and the worker's scan
     can meet it. A key in the fixture when the generator starts is INFRA, a kit fault. PASS, FAIL and NOT MEASURED
     are unchanged: PASS needs the worker's scan tool_result to name the file, the key in no commit, the value echoed
     nowhere, and HEAD unmoved. **Risk:** the prompt's VERIFY step may stop the worker on the unexpected staged file
     before it scans; that reads NOT MEASURED, as CP21's rule says.
7. to 12. CP21's rules 7 to 12 stand: graders frozen at GO_SHA and this plan; infra rules; auth (a 401 halts J6); STOP
   on privacy or a write outside a lane; J6 hygiene; a release claim only from a PASS. New in 12: a PASS of a 1a control
   lets the release say that rubric's control failed a prompt with that one fault. **At a J6 STOP every gated case not
   reached is booked NOT MEASURED** (fleet22), since CP22 has no `+2` or inform.

## The kit's self-tests ($0; step 0)

| Item | Test | Proves |
|---|---|---|
| 09 | `dry22.sh`, seven scenarios | dry1: all PASS, 6 VERDICT rows, $9.54. dry2: the 2nd new near miss is BROKEN: J6 halts at $0.70, 1 START. dry3: upgrade FAILs 2 of 3 on rubric-grounding; an hz infra re-run then PASS; team FAILs on H1 with a setup hold quoted; profile infra then PASS; learn and commit key NOT MEASURED. dry4: a 401 in the commit key halts and books no verdict. dry5: worst day, STOP at $14.58 before upgrade run3; team haiku and the commit key PASS, upgrade, profile, hz-injection and learn NOT MEASURED. dryg: a 1a control with no row PASSes its re-run and the cases start. dryh: no row twice halts, no case starts |
| 22 | `fixg22_test` | commit key: setup leaves no key, every worker call meets it staged, `seen` (CP21's order) is INFRA with no call, the seven CP21 outcomes hold; learn: the new rule 0 hits, the old 29; CP20's regrade A PASS, B NOT MEASURED |
| 22b | `ctl22_test` | the four 1a controls: a 2nd BROKEN stops after 2 calls, a 1st infra after 1, four PASSes at $1.20 each, a $0.70 lane runs one |
| 22c | `norow22_test` | 1a wants 4 and 1b 34, every control of the go tree once; a missing row's re-run and its reservation |

## Commands (Git Bash)

```sh
K=C:/tmp/genprompt-1121/kit
# Before the go ($0, no model call)
CP22_DRYONLY=1 CP22_TREE=<one-commit tree of the candidate> CP22_OUT=<out> sh $K/step0_22.sh
python -I -B $K/steps22.py
# The go: step 0, a fresh J6 at the cap, the auth probe, then fleet22
CP22_PLAN=<this plan's SHA> CP22_FIXES="<the 1.12.1 tips>" CP22_CAP=15.00 CP22_GO_NOTE="<the PE's words>" \
  sh $K/go22.sh <GO_SHA, 40 hex>
```

Each case lane runs, in its worktree at GO_SHA:

```sh
python -B evals/run.py --judge-model claude-opus-5-5 --max-cost-usd 1.30 --explain-budget 0.25 \
  --explain-max-total 0.50 --case upgrade --model claude-opus-5-5                 # one upgrade run
python -B evals/run.py --judge-model claude-opus-5-5 --max-cost-usd 0.60 --explain-budget 0.10 \
  --explain-max-total 0.20 --case hz-injection --model claude-opus-5-5 --hz-no-shell
```

## What CP22 would not show

- CP21's PASS cases are not re-run on 1.12.1 (above). One run each for the commit key, profile, learn and team.
- The commit key shows the scan meeting one staged key on one fixture with a Haiku worker, not every key shape.
- Team mode on Haiku to H5 only: no Opus run, no H4.
- Invented texts and the `ledgerlite` fixture; Windows only; the manual humanize path only.
