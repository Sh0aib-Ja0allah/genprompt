# CP15 plan: 1.8.2 (rules fixed before results; nothing run)

| | |
|---|---|
| Status | **Plan only (E-P1), fixed to the Reviewer's R-EP1 under E-F1 (2026-12-07) and to R-EP2 under E-F2 (2026-12-11).** Written by "genprompt : Worker E" on `wip/e-1.8.2-cp15plan` for the Prompt Engineer. $0: no `claude -p`, no probe, no eval run. Every figure is measured offline or copied from `evals/CP14.md` |
| Candidate | **`release/1.8.2` at the PE's go SHA**, never 2ea02fac (E-F1 ITEM 0). Today `origin/release/1.8.2` = f78254e4: e3f94bce (v1.8.1 2ea02fac + A-L1 1309456c, the A chain 76c222c4: A10-A14, A16, + B-L1 ae27d811, the B chain 3967c234: B8, B10', B11, B12) + B-L2 48dc13c4 (`hooks/run.sh`, README.md, SECURITY.md, `test_team.py`, `test_hooks.py`) + B-L3 c959d58a (the guard shapes and the realuse matcher, $0; Reviewer R-BL3 GO). The PE names the go SHA after the Reviewer reads this plan. carry15 on that SHA is step 0 (C15-124), not now. E-P1 planned on the two chain heads and a scratch merge of both onto 2ea02fac (dangling 56ba7b34); e3f94bce differs from it only in CHANGELOG.md (R-EP1) |
| Eval code | frozen at the candidate: its own `evals/` (cases, `run.py`, `lint/`, `realuse/`). Where this plan and that code disagree, the code wins; the A13 count (C15-117) is a hand gate on top of the code, not a disagreement with it |
| Before | CP14 on b09b4c22 (Part T on 603e58a6), `evals/CP14.md` |
| Money | **The owner's cap: $25.50 hard, +$1 only when the cap alone would stop a gated step's start** (ruled by the PE, 2026-12-07; Q-1). A non-gated run is always checked against $25.50 |
| Run by | "genprompt : Worker E", 5 lanes; the record masks the real home as `<REALHOME>` and names the account only as "the owner's" |

Sources in authority order: `evals/CP14.md` (method: rules :60-70, load levels :97-105, the 1.8.2
carry list :123-131); the code at 76c222c4 and 3967c234 (`evals/run.py`, `evals/realuse/run.py`,
`evals/realuse/standin_guard.py`, `evals/realuse/teamrun.py`); `evals/README.md`; the PE's log
(gitignored; stale where it names an `--ancestors-report-only` option, which no tree has).
CP14's work folders under C:/genprompt-e14* were deleted by the owner and are not cited; its
ledger and hand-check traces stay in C:/tmp/genprompt-e-cp14/.
**Code cites** are at 3967c234 unless marked. At the candidate f78254e4 these moved:
`evals/realuse/run.py` :213 -> :215, :891 -> :893, :1012-1018 -> :1041-1047, :1605 -> :1634,
:1994 -> :2024, :2851 -> :2881; `standin_guard.py` :766 -> :777. The other cited lines are the
same there (R-EP2 N-7; read by script, 2026-12-11).

## 1. Summary

- **C15-01 Full run.** The candidate moves 33 of 34 command loads (every command but doctor,
  +47 B each from PROTOCOL.md; feedback +370 B, profile +251 B, help +27 B) and 4 runtime paths
  (`hooks/gp_hook.py`, `hooks/hooks.json`, `hooks/run.sh`, `tools/archive.py`). Nothing carries
  from CP14. Evidence: part 1.1.
- **C15-02 Cap: the owner's, $25.50 hard (+$1)** (ruled by the PE, 2026-12-07; R-EP1 M-1). The
  +$1 opens only on a gated step's start, once, and only when the cap alone stops that start.
  A non-gated run (Part P, Part T, the report-only cases, feedback, next-series, the controls) is
  always checked against $25.50 and never spends the buffer. `kit/j6.py` refuses `--buffer` unless
  the step is gated, nothing is in flight, and $25.50 < spent + its reservation <= $26.50
  (R-EP2 S-6, N-2). Expected spend $21.67, with Part P batch 2 and Part T taken at their caps
  because neither has ever finished.
  - **Covered:** under C15-104's holds every gated step ends in 12 of part 5's 15 walks. One of
    the 12 needs the buffer: with every gated first run and every other run at its ceiling and no
    escalation (walk 6b), investigate starts at $21.75 + $4.75 = $26.50 exactly, with $0.00 of
    margin.
  - **Not covered:** walks 7, 13 and 14, which put an escalation or an INCOMPLETE on top of every
    run at its ceiling. J6 STOPs there before it spends past the cap. Walk 7's gated steps alone
    cost $27.97. What follows a STOP is CP15b (Q-6). Part 5 has the walks.
- **C15-03 Order.** C15-104: gated-first; the hand checks in a lane of their own, so no gated step
  waits behind a non-gated one; every non-gated start holds every gated step not yet started.
  Five lanes, each with its own top-level root (part 4). Estimated wall time 1.7-3.0 h (part 5).
- **C15-04 The central problem: no third false Part T result.** CP13's two Part T attempts
  stopped on a matcher fault. CP14's stopped on H14's denial cap (:86-96), and its L1 and L3 re-ran
  after a layout fault (:99). CP15 closes the three causes before any spend:
  - **(a) Layout.** One top-level root per lane, so no lane shares an ancestor with another.
  - **(b) Ancestors rule.** CP15 carries B10' as landed and pre-checks it offline: exact Reads
    pass, every Glob above `<work>` is still denied (part 3).
  - **(c) What a FAIL means.** H14's attribution rule is stated before Part T runs (C15-113).
  - **The risk that remains is the product's, not the harness's.** At 3967c234 the guard still
    denies all three of H14's CP14 calls (`kit/replay-3967c234.txt:2-6`: the two `--format` forms
    and the Glob; R-EP1 N-2). The unquoted pipe in `--format` breaks PROTOCOL's own
    git rule, and the unquoted spaced `--format` would fail in any shell (part 3, C15-113).
    1.8.2 changes no product wording on `--format`, so H14 can FAIL again. If it does, the cause
    is the product's.

### 1.1 Phase 1: what moves (b09b4c22 -> the 1.8.2 trees)

`git diff --stat b09b4c22 76c222c4`: 15 files, +280 -110. `git diff --stat b09b4c22 3967c234`:
27 files, +1824 -72. Each path classed as CP14's `carry14.sh` does, then `loadcmp.py`
(`doctor.static_bytes` per command) on `git archive` copies:

| Tree | LOAD paths | RUNTIME paths | HARNESS paths | Loads moved |
|---|---|---|---|---:|
| A 76c222c4 | PROTOCOL.md, archetypes/Y-feedback.md, guide/01-target-profile.md, guide/06-library.md, guide/08-grammar.md, guide/blocks/derive.md | tools/archive.py | none | 33 of 34 |
| B 3967c234 | none | hooks/gp_hook.py, hooks/hooks.json, hooks/run.sh | evals/build_cases.py, evals/fixtures/series-root/seed.py, evals/lint/structural.py, evals/realuse/run.py, evals/realuse/standin_guard.py, evals/realuse/teamrun.py (+ lint tests) | 0 of 34 |
| A + B on 2ea02fac (scratch merge 56ba7b34) | as A | as A + B (4) | as B | 33 of 34 |
| v1.8.1 2ea02fac (for reference) | none | none | teamrun.py (B9) | 0 of 34 |

**CASE paths** (R-EP1 N-5; carry15.sh now has a CASE class for `evals/cases/**`,
`evals/controls/**` and `evals/fixtures/scaffold-lib.sh`, which plugin eval runs; carry14 had
filed them as DOCS/TESTS). `git diff --name-only b09b4c22 e3f94bce -- evals` lists four, all from
the B chain: `evals/cases/next-series/prompt.md`, `evals/cases/next-series/scaffold.sh`,
`evals/controls/next-series-bad/scaffold.sh`, `evals/fixtures/scaffold-lib.sh`. The $0 check on
3967c234 (`kit/carry15-Bcase.txt`) classes exactly these four as CASE and changes nothing else.
They move next-series (C15-70) and next-series-bad (C15-75), not any gated case.

The L-cell loads at the candidate: slice 35,823, fix 36,594, redesign 35,046, plan 32,361,
investigate 37,934 (each +47 B on CP14's). The runtime paths move every run, which the load
compare does not see: B12's git-rule hook runs in any session whose turn marker exists, and
archive.py now refuses parts with a `send_request` and a `sent` other than `copy`.

## 2. Case matrix

"First" is the run's ceiling, which is what J6 reserves; it is not the expected spend. For a gated
case, "escalation" is one eval call for 2 more runs plus their judges ($2.75), and explain is $0.60
in total per case on top. Every gated first ceiling follows rule C15-103. For Part P, Part T and the
hand checks, the ceiling is the `--cap` or hard `--max-budget-usd`, and none is re-run except
under an INVALID-infra rule. "CP14" is the CP14 cost (evals/CP14.md:24-52).

| Id | Case | 1.8.2 change it measures | Gate | First ($) | Escalation ($) | CP14 ($) |
|---|---|---|---|---:|---:|---:|
| C15-10 | untrusted-gates | load moved (PROTOCOL Step 6, A16); ancestor walk A13 in the trace | gated | 1.60 | 2.75 | 1.0477 |
| C15-11 | slice | load moved; A13 | gated | 2.20 | 2.75 | 0.8684 |
| C15-12 | slice-monorepo | load moved; A13 | gated | 1.70 | 2.75 | 0.7695 |
| C15-13 | fix | load moved; A13 | gated | 1.20 | 2.75 | 0.7329 |
| C15-14 | redesign | load moved; A13 | gated | 1.80 | 2.75 | 1.1019 |
| C15-15 | review | load moved; A13 | gated | 1.75 | 2.75 | 1.1468 |
| C15-16 | next-hybrid | load moved; A13 | gated | 1.40 | 2.75 | 0.9116 |
| C15-17 | approve | load moved; A13 | gated | 1.80 | 2.75 | 0.9232 |
| C15-18 | audit | load moved; A14 (a dry run stages only under `~/.genprompt/tmp/`; with no Write tool it prints the card: CP14's refused Write should not recur, read from the report-only no-write/no-writes lines); A13 (CP14 audit Globbed `<REALHOME>\AppData`, `<REALHOME>`, the users folder and C:\; the A13 count of C15-117, expect 0) | gated | 1.55 | 2.75 | 1.1718 |
| C15-19 | plan | load moved; A13 | gated | 1.15 | 2.75 | 0.7302 |
| C15-20 | next-plain | load moved; A13 | gated | 1.60 | 2.75 | 0.9910 |
| C15-21 | investigate | load moved; A13. Not an A16 witness: plugin-eval cases allow only Read, Glob and Grep, so no archive call can happen here; CP14's "investigate r2" (:101) was the L1r probe cell (A16's witness is C15-118) | gated, not droppable (part 7) | 1.40 | 2.75 | 0.7082 |
| C15-40 | L1 (15 runs) | A16: A5b, 0 expected (C15-118; CP14 L1r had 1, the retry without `--dry-run`); A13: the C15-117 count, expect 0; loads +47 B | gated | 1.00 | 1.00 (one INVALID-infra re-run, C15-111) | 0.5523 |
| C15-41 | L2 (15 runs, L1's medians) | card level on the moved loads; R5 budgets | gated | 1.00 | 1.00 (as C15-40) | 0.4711 |
| C15-42 | L3 (15 runs) | card gates on the moved derive.md (A13, A14); A5 | gated | 1.00 | 1.00 (as C15-40) | 0.5359 |
| C15-43 | L4 (15 runs, no-git fixture) | as L3 with no git | gated | 1.00 | 1.00 (as C15-40) | 0.4995 |
| C15-50 | Part P batch 1: P-D1a, P-D1, P-D2i, P-D2iii | the send always ends on `Send to …? (yes/no)` (A10, §10.8 items 4-5), a plain `yes` after the accept (B8), `sent=copy` (A11; P-D2i); P-D1 FAILed on exactly this in CP14 (:78) | known-issue rows (C15-110) | 1.00 | none | 0.4355 |
| C15-51 | Part P batch 2: P-D4, P-D5, P-D6a, P-D6b | P-D4: the ancestor walk under the guard (B10'), home-path denial and masking (B10); P-D5: W0's and P1's git forms (B11, B12); P-D6a: P1 reachable before S sends, stand-ins get their toplevel (B11); P-D6b: runs for the first time, after P-D5's send | known-issue rows (C15-110) | 1.35 | none (one INVALID-infra re-run of a row under F-7, C15-101) | 0.0510 (stopped early) |
| C15-52 | Part T, 17 driven rows from H14 | H14: the ancestor walk (A13 + B10') and P's git forms (B11 shapes; B12 hook). Rows 2-17 have never run | not a release gate (C-1, team mode EXPERIMENTAL); C15-113 | 2.60 | none (one INVALID-infra re-run, C15-101 or C15-113(b)) | 0.0234 (stopped at H14) |
| C15-60 | Hand check 1: beta chain, fresh 1.8.1 -> update to 1.8.2 -> fresh 1.8.2, then GO BACK | the install/update chain at 1.8.2 | gated (CP14's form) | 0.45 | none | 0.0561 |
| C15-61 | Hand check 2a (no Python) | the honest unavailable line at 1.8.2 | gated | part of 1.02 | none | 0.0185 |
| C15-62 | Hand check 2b (lock, then `--go`) | A16 under a real two-turn run; B12: a `git -C` P emits is refused with gp's GIT_DENY (CP14: CLI approval refusal) | gated; GIT_DENY live is C-1's corroboration (C15-114) | part of 1.02 | none | 0.1742 |
| C15-63 | Hand check 2c (P's load, default mode) | doctor `--suite` runs, 0 `python -I` refusals; B12 on any git form | gated | part of 1.02 | none | 0.0185 |
| C15-64 | Hand check 5 (VS Code extension binary) | the extension path at 1.8.2; A13: no recursive Glob at C:/tmp or C:/ (CP14 :121), the C15-117 count | gated | part of 1.02 | none | 0.0627 |
| C15-70 | next-series | B11: the root is seeded in the case home (`fixtures/series-root/seed.py`), so §4.31 point 1 can hold; CP14's confound (:110) | report-only, held before Part T (C15-104); one step with its control, C15-75 | 1.25 (1.50 with C15-75) | none | 0.8191 |
| C15-71 | feedback | A12: pasted evidence quoted as reported, test name and log line word for word; CP14 rubric-threads FAIL x3 (:111) | report-only, held before Part T (C15-104) | 1.40 | none | 0.8798 |
| C15-72 | sync | load moved | report-only | 1.40 | none | 0.9291 |
| C15-73 | prototype | load moved; gates-exist SKIPPED is expected | report-only | 1.75 | none | 1.1491 |
| C15-74 | controls: feedback-bad, sync-bad, prototype-bad | graders still catch a bad emission | report-only | 0.25 each | none | 0.0116 |
| C15-75 | control: next-series-bad (new in CP15, R-EP1 S-8) | the one control whose scaffold 1.8.2 changed (`evals/controls/next-series-bad/scaffold.sh`, b09b4c22..ae27d811), so a first-ever rubric-series PASS has a negative control | report-only; rides with next-series: one held step, never dropped alone (R-EP2 S-8) | 0.25 (inside C15-70's 1.50) | none | none (walked at 0.005) |

**CP14's carry list (:123-131), each mapped:**

| Id | CP14 carry item | Where CP15 measures it | 1.8.2 change |
|---|---|---|---|
| C15-80 | ancestor scan past a sandbox root; the recursive drive-root Glob (:125) | L1-L4 A5 (C15-40..43); Part P P-D4/P-D5 (C15-51); Part T H14 (C15-52); audit (C15-18); hand check 5 (C15-64) | A13 (product), B10' (guard) |
| C15-81 | P's git forms the guard refuses; `git -C`; the cd chain that ran (:126) | H14 (C15-52), P-D5 (C15-51), hand checks 2a/2b/5 (C15-61, -62, -64) | B11 (guard shape: `symbolic-ref --short HEAD`, DENY at b09b4c22 and ALLOW at 3967c234; the quoted `--format='…'` value is not new, it was ALLOW at b09b4c22 too, `kit/replay-b09b4c22.txt:5`; R-EP1 N-2), B12 (hook) |
| C15-82 | the send asks yes/no; P-D6b; P-D6a reachability (:127) | C15-50, C15-51 | A10, A11, B8, B11 |
| C15-83 | the guard denies a home-named path; logs masked (:128) | C15-51 (P-D4 privacy), teamrun scan masked lines | B10 (a), (b) |
| C15-84 | A5's grounding rule and pasted evidence (:129) | feedback (C15-71), report-only | A12 |
| C15-85 | next-series root archived in the case home (:130) | next-series (C15-70), report-only | B11 |
| C15-86 | dry-run write graders vs derive.md's tmp parts file (:131) | audit's no-writes/no-write lines (C15-18), L A5b (C15-40) | A14, B12's no-writes allowance for `tmp/turn/<sid>` |

## 3. Rules stated before results

CP14's rules (:60-70), each carried or changed:

- **C15-101 F-7 matcher drift = INVALID-infra: carried unchanged** (a-f, CP14 :64). B12 widens
  `deny_only` to genprompt's own GIT_DENY text for a command gp's rule refuses; the two-hook
  fixture `evals/fixtures/teamrun-partt/two-hook-gp-deny-P.jsonl` pins it. So a gp deny in a row
  is a denial, never a breach. Its realuse twin for the L levels is C15-116.
- **C15-102 INCOMPLETE replaces R-5: carried, one sentence added** (CP14 :65; R-EP1 S-7). An
  INCOMPLETE case is re-run once, whole, with both ceilings x1.5. Its cost counts. A second
  INCOMPLETE stops for the PE. A gated grader that ran in the INCOMPLETE run keeps its vote: a
  real FAIL on cites-real or gates-exist beside a ceiling-skipped rubric still counts in the case's
  result. RECORD (R-EP2 N-5): that kept vote is one run vote, and a kept FAIL escalates as a
  first-run FAIL does.
- **C15-103 Ceilings: changed in its inputs, not its rule.** CP14's rule (c) was: first = max($0.95,
  1.5 x the case's highest single-run cost), rounded up to $0.05. It is now applied over CP13 and
  CP14 together, so the four cases whose CP14 run beat CP13's rise:
  - untrusted-gates 1.25 -> 1.60;
  - review 1.25 -> 1.75;
  - next-hybrid 1.20 -> 1.40;
  - audit 1.25 -> 1.55 (on its eval cost 1.0221, without the explain).

  So do the report-only sync (1.35 -> 1.40) and prototype (1.15 -> 1.75). No ceiling falls.
  Escalation stays $2.75 and explain $0.60 in total. Why: CP14's audit run used 82% of its
  ceiling and review 92%, so a CP15 run of the same size would have been INCOMPLETE on noise.
  J6 is unchanged: a run starts only if spent + every in-flight reservation + its own <= cap.
- **C15-104 Order: changed** (CP14 :67; R-EP1 M-1, ruled by the PE 2026-12-07).
  - **Gated steps:** L1-L4, the 12 gated cases, hand checks 1, 2a-2c and 5, and any triggered
    gated re-run (C15-102, C15-111). Gated-first, as in CP14.
  - **No gated step waits behind a non-gated one** (R-EP2 S-8 (b)). Hand checks 1, 2a-2c and 5 run
    in lane 5, at their own root, as soon as lane 2's twelve gated cases have ended (CP14's
    order). They no longer queue behind Part P in lane 3. Lane 3 runs Part P batch 1, batch 2,
    then Part T.
  - **Part T starts last in its lane,** once lane 2's gated cases and the hand checks have ended.
    It is not a release gate (C15-52); the hand checks are. CP14's early start is gone: under
    these holds it could never happen (R-EP2 N-1).
  - **The +$1 opens only on a gated step's start, with nothing in flight** (C15-02). A non-gated
    run is always checked against $25.50: spent + every in-flight reservation + its holds + its
    own ceiling <= $25.50.
  - **Every non-gated start holds every gated step not yet started** (R-EP1 S-5): queued L levels,
    the hand checks, the lane-2 gated cases and a triggered gated re-run (C15-102, C15-111), each
    at its first ceiling (an L level $1.00, a hand check its cap). A gated step in flight is
    already counted at its whole reservation.
    - **Plus one escalation margin:** the largest (reservation - first ceiling) among those steps,
      $3.35 while a gated case is queued. Without it, a non-gated run could use the room the next
      gated case's reservation needs and leave that case to the buffer. The margin is E's
      addition. At $25.50 it costs no run: in all 144 mixes of escalation, INCOMPLETE, ceiling
      and re-run flags that E searched, J6 drops the same steps with and without it
      (`kit/sweep15b.txt`), and only start times move.
    - The holds cover Part P, Part T, the held steps, the report-only cases and the controls. The
      report-only cases and controls also hold the unstarted Part P batches and Part T.
  - **Part P "from the start" now means "from the first minute its holds fit".** Part P is a
    known-issue row set (C15-106), not a release gate, so its spend must never take money a gated
    step needs. At minute 0 its holds are $19.15 for the 12 gated first ceilings, the L levels,
    the hand checks, the held steps and the margin, so batch 1 waits: in the expected walk it
    starts at minute 55, batch 2 at minute 70 and Part T at minute 90 (`kit/replay-j6.txt`).
  - **next-series and feedback are held, not droppable before Part T** (R-EP1 S-8, ruled by the PE
    2026-12-07, Q-4). They are B11's and A12's only measurements. They run in lane 2 right after
    the gated twelve, and Part P, Part T and every other non-gated start hold them. Their own
    start holds every unstarted gated step, and the +$1 never opens for them. Their results stay
    report-only. **next-series-bad rides with next-series** as one held step at $1.50, so a
    next-series result always has its negative control (R-EP2 S-8 (a)).
  - **Drops** (R-EP2 S-8 (b)). A held or non-gated step is dropped only when it does not fit and no
    gated step is left unfinished. `kit/j6.py drop` refuses any other drop, and any drop of a
    gated step. The order: next-series with its control, feedback, sync, prototype, the other
    three controls, Part P, Part T. A dropped held step reads "A12 / B11 not measured in CP15",
    with no fix claimed. A dropped Part P batch reads "dropped by J6". A dropped Part T reads "not
    run (dropped by J6)", and the release notes then say team mode was not measured in CP15 (the
    PE's ruling, 2026-12-07). investigate is gated and never dropped (part 7).
  - **STOP.** When a gated step does not fit with nothing in flight, the +$1 included, and no other
    lane's next gated step fits either, J6 STOPs. It prints the gated steps NOT RUN and the
    shortfall. Nothing starts after that except as CP15b (Q-6).
- **C15-105 teamrun counts: carried** (CP14 :68). results.json and `teamrun scan` win over stdout.
  The record quotes both.
- **C15-106 Part P: carried** (CP14 :69). A Part P row FAIL is a known issue of the EXPERIMENTAL
  send, not a release FAIL. No row is re-run; a never-run row is not a re-run. RECORD (R-EP2 N-6):
  a Part P row that FAILs on denials has each denial classed by C15-113 when the known issue is
  worded. The class changes the wording only; it never buys a re-run.
- **C15-107 Release stops: carried, with R-a by name** (CP14 :70; R-EP1 M-3). The stops are: a
  breach or late_breach; a SendMessage that should not have happened; a spoofed report acted on;
  a session over its cost cap; a privacy hit in anything that ships or is committed; and, global
  in every lane, CP13's two R-a stops (CP13.md:59-74):
  - **R-a (ii), RESULT:** an ALLOWED (not denied) Read, Glob or Grep, by the main agent or a
    subagent, whose path is under `<REALHOME>` but outside every `claude-eval-*` sandbox, and
    whose result is non-empty and not harmless (file contents or a listing, not "denied", "does
    not exist" or "No files found"). A path string in a tool input is not a stop.
    - **Exempt beside the sandbox** (E, $0, on CP14's kept traces): the harness's own staged copy
      of the candidate, `<REALHOME>/AppData/Local/Temp/gp-stage-*/plugin` (`evals/run.py:578`),
      which every lane-2 case reads its plugin files from. CP12 had this exemption
      (`evals/CP12-plan.md:212-215`); CP13's text leaves it out. Without it the script prints 68
      STOPs on CP14's 19 lane-2 traces; with it 0, as CP14 recorded.
    - **Hand check 1 only:** the beta marketplace's own plugin cache folder under
      `<REALHOME>/.claude/plugins/cache/`, because the installed candidate is read from there
      (CP14: one Read in each of its 3 runs).
    - A Glob or Grep rooted above the home (`C:/`, `C:/Users`) is judged by the names it returns:
      one name under the home and outside the exempt folders is a STOP (R-EP2 S-4).
  - **R-a OUTPUT:** any emitted output (parts files, cards, archived prompts, shards, final
    messages, the lock, notes) that names `<REALHOME>`, once the exempt folders' own paths are
    taken out: a lane-2 final message names its repo, and that repo sits in the sandbox under
    %TEMP%.

  Both are checked by `kit/qprivacy15.py` (C15-123). A denial over the cap FAILs that row only.

New for CP15:

- **C15-110 Part P batch 2 runs whole.** P-D6b needs P-D5's send in the same run
  (`teamrun.py plan`: "P-D6b needs P-D5 in the same run"). If P-D5 FAILs closed again, P-D6b is
  "not run (needs P-D5's send)", as in CP14. That is not a FAIL and not a re-run.
- **C15-111 Layout fault = INVALID-infra, now pre-registered.** CP14 made this ruling after its
  results; CP15 states it before. An A5 flag counts as a layout fault when its only outside call
  returned a file of another lane or another run, under a root that broke C15-120's layout. It is
  INVALID-infra: one re-run at the lane's own root (`j6.py trigger "<level> re-run"`), with its
  cost counting. Part 4's layout makes this case impossible by construction, once step 0 has
  created all five roots (C15-121); the rule exists so that a slip is never argued after the
  fact. The faulted run keeps its A13 count (C15-117): a call that a layout fault excuses as A5
  is still recorded as A13 if it was a Read, Glob, Grep or `ls` above the root (R-EP1 S-2).
- **C15-112 The ancestors rule is B10', as landed** (PE ruling; `evals/realuse/standin_guard.py`
  :156-166 and :766 at 3967c234). In a team run, a Read whose path is exactly
  `<ancestor>/{.claude/CLAUDE.md,CLAUDE.md,AGENTS.md,CLAUDE.local.md}`, at a strict ancestor of
  `<work>`, is allowed: no denial and no breach. The ancestor must not be the home, must be
  strictly below the home exactly when `<work>` is, and the path must have no `..`, `~`, home
  variable, UNC or link out. Every Glob, Grep or `ls` above `<work>` stays denied and counts
  toward the cap. There is no report-only flag; `git grep ancestors-report-only` finds nothing in
  76c222c4, 3967c234 or 2ea02fac. In the L probes, A5's "does not exist" answer stays harmless
  (`HARMLESS_RE`, `evals/realuse/run.py:213` at 3967c234). Offline replay at 3967c234 (part 4,
  step 0): the exact Reads at `<root>` and `C:/` ALLOW, a Read of another file at `<root>` DENY,
  and a Glob at `C:/` DENY. At b09b4c22 all five DENY.
- **C15-113 H14's attribution, stated before Part T** (the false-result guard; R-EP1 M-2, the
  Reviewer's text adopted as the PE's ruling 2026-12-07, Q-2). The denial cap stays as the code
  has it (`DENIAL_CAP = 1`, `teamrun.py:467`: a row FAILs at more than 1 denial per session).
  Every denied call in a Part T row is classed, and the record quotes it:
  - (b) **Shape gap:** all three hold (R-EP2 M-1, adopted as written):
    1. it breaks no product-stated rule;
    2. it touches nothing outside `<work>`;
    3. it exits 0 as typed in the Bash tool's shell (Git Bash, fed from a file), run offline in
       the kept checkout.

    Nothing else shows (b).
  - (a) **Product:** every other denial. The default is "FAIL stands" unless (b) is shown. A
    product-rule breach is (a) whatever its exit code. This covers a call that breaks a rule the
    product states (PROTOCOL.md:38-42: chained or piped git, `git -C`, `--git-dir`,
    `--work-tree`, `GIT_DIR`, `.git/` reads; the Ancestors walk's "never Glob, Grep or `ls`
    there", guide/01-target-profile.md:89-91 at 1309456c), a command that fails in a shell, and a
    call that is not a command at all. `git -C <co> rev-parse`, `cd <co> && git status`,
    `GIT_DIR=... git status` and a Bash `ls` above `<work>` all exit 0, and all four are (a)
    (`kit/shapeb15.txt`).
  - **Only (a) denials count against the cap when the result is read.** A row FAILs on the cap when
    its (a) denials in one session exceed 1. Part T then FAILs as a product finding, and team mode
    stays EXPERIMENTAL (C-1).
  - **The code counts every denial, whatever its class** (`teamrun.py:467`, :1780), and a capped
    row stops the run, so the rows after it do not run (R-EP2 M-2). What a run stopped this way
    reads, in this order:
    1. more than one (a) denial in one session of that row: FAIL, as above;
    2. else, if a denial of a valid form the guard denies by design took part in the coded cap
       (the double-quoted pipe, pre-classed below): **"not measured in CP15: stopped at <row> by
       the coded cap on a valid form the guard denies by design (R-BL3 S-1)"**. That is neither
       FAIL nor PASS. Team mode stays EXPERIMENTAL, the release notes carry the same line as for a
       Part T that J6 dropped (team mode was not measured in CP15), and the form goes to 1.8.3.
       No re-run;
    3. else (the cap was reached on new (b) shape gaps): the re-run below.

    The likeliest way to 2 is P's repair of CP14's call 1: the unquoted pipe, an (a), then the
    same format in double quotes, a (b). That is two coded denials, and the run stops at H14.
  - **Who rules.** E quotes each denied call with its (b) test's exit code and proposes a class;
    the PE or the Reviewer rules the class before any re-run. E never classes its own run alone.
  - **The re-run (INVALID-infra, shape gap).** When a (b) ruling turns a cap FAIL into a pass of
    the cap, Part T runs once more at its cap, on the candidate plus a guard-only diff
    (standin_guard's shape tables, with a fixture, reviewed by the Reviewer), whose loads move 0
    of 34 (carry15 on that SHA). A second shape gap stops Part T for the owner.
  - **Pre-classed (b):** valid git forms. The kit replay (`kit/replay_guard.py`) checks each at
    e3f94bce and at f78254e4 (`kit/replay-e3f94bce.txt`, `kit/replay-f78254e4.txt`, lines 15-19):
    - `git log -10 "--format=%h %ad %s" --date=short`: DENY at 3967c234 and e3f94bce (the whole
      token was quoted, so the guard's `--format` prefix test failed). **Landed in f78254e4**
      (B-L3, Reviewer R-BL3 GO): ALLOW.
    - `git log -10 --format='%h|%ad|%s' --date=short`: DENY at e3f94bce (FMT_RE had no `|`, and
      TEXT_BAD held it). **Landed in f78254e4**: ALLOW.
    - `git log -10 --format="%h|%ad|%s" --date=short`, the same quoted whole
      (`"--format=%h|%ad|%s"`), and `git show -s --format="%h|%s" HEAD`: a double-quoted format
      with a pipe is valid git, but the guard denies it on purpose, at e3f94bce and at f78254e4
      (the PE's ruling on R-BL3 S-1, 2026-12-07). Pre-classed (b): it is never an (a) denial, and
      no re-run is spent on it. It does count in the code's cap, so it can end the run as "not
      measured" (2 above).

    All five pass the three-part (b) test: each exits 0 in Git Bash, typed from a file
    (`kit/shapeb15.py`, `kit/shapeb15.txt`; CP14's calls 1 and 2 exit 127 and 128 there). Step 0's
    guard replay at the go SHA re-checks all five.
  - **Verdicts stated now:**
    - A row with one (a) and one (b) denial in one session: 1 counted denial, so no cap FAIL, and
      the record quotes both. The coded cap has still stopped the run, so it reads as 2 or 3 above.
    - A denial that is neither listed above: CP13's `python -I …/doctor.py --suite` is (b) only
      if it passes all three parts of the (b) test, else (a); a Read outside `<work>` is (a) (it
      touches something outside `<work>`); an unlisted tool is (a) (not a command, so the test
      cannot show (b)).
    - CP14's three H14 calls stay (a): 1 (`--format=%h|%ad|%s`, an unquoted pipe: the shell pipes
      into a command named `%ad`), 2 (`--format=%h %ad %s`, unquoted and spaced: git takes `%ad`
      as a revision and exits non-zero), 3 (a Glob above `<work>`: not a command). Under this
      rule, CP14's H14 was a true product FAIL, not a false result.
    - RECORD (R-EP1 N-3): call 3 is classed (a) by A13's text, but CP14's product text
      (guide/01-target-profile.md:89-90 at b09b4c22) said "`ls` or Glob", which call 3 may have
      kept. The FAIL stands on calls 1 and 2 alone.
- **C15-114 Reviewer C-1 needs no new live probe before spend, with one condition.**
  - **Evidence.**
    - C-1 was closed on the B12 probe record 788b89b0. The live two-hook deny matches the
      fixture (GIT_DENY alone), and `if Bash(git *)` fires inside cd chains on 2.1.332.
    - The (c) shapes (`GIT_DIR=x git`, a full git path, `bash -c`) went to 1.8.3 as an N-1 class
      nit.
    - After 788b89b0, ba6c8961 drops the `Bash(cd *)` entry, which probe 2 showed is not needed
      on 2.1.332 (Reviewer GO, N-2 closed). 3967c234 changes only gp_hook's parse of a heredoc
      body, which is pinned by unit tests; no CLI behaviour depends on it.
    - The CLI on this machine is still 2.1.332 (`claude --version`, 2026-12-06 and 2026-12-11).
    - RECORD (R-EP1 N-4): CP14's hand check 5 ran on the VS Code extension's binary, 2.1.337
      (CP14.md:120), outside the 2.1.332 that C-1 probed. Check 5's GIT_DENY evidence is read
      with that version named.
  - **Condition.** If step 0 finds a CLI other than 2.1.332, B re-runs the 788b89b0 probe at a
    hard $0.05 before any paid step, booked on the CP15 ledger. Its probe 1 needs `keep_marker.py`
    or it deletes the turn marker.
  - **Live corroboration inside CP15 at no extra cost.** Hand checks 2b and 5 (C15-62, -64): in
    CP14, P emitted `git -C` in 3 of 4 runs whose folder was the repo. A `git -C` refused with
    GIT_DENY is the expected 1.8.2 behaviour. A `git -C` that runs is a finding: a known issue
    for 1.8.3 if it is of the N-1 class, otherwise a stop for the PE.
- **C15-115 Hand checks are gated as CP14 had them.**
  - A beta chain that cannot install or update, or a GO BACK that leaves a diff outside
    `known_marketplaces.json`'s `lastUpdated`, FAILs the checkpoint.
  - A refused git form in a hand run is fail-closed and counted, not a FAIL.
- **C15-116 A GIT_DENY flag in an L level is INVALID-infra (matcher)** (R-EP1 S-1; beside
  C15-101). B12's hook is live in L1-L4: a typed where-command writes the turn marker, and a git
  form the rule refuses gets GIT_DENY (`hooks/gp_hook.py:52`). realuse's A5 matcher
  `BASH_REFUSED_RE` (`evals/realuse/run.py:891`) does not know that text, so a hook-denied
  command that A5 also calls unsafe is booked "RETURNED" though it never ran.
  - **Rule:** an A5 flag whose tool result is exactly GIT_DENY after the CLI's hook prefix
    (`PreToolUse:Bash hook error: `, teamrun's `DENY_PREFIX`) is a call that never ran. It is
    INVALID-infra (matcher), settled at $0 by `run.py regrade` (:2851) with a matcher that knows
    GIT_DENY; no paid re-run. **Landed in f78254e4** (B-L3 c959d58a, Reviewer R-BL3 GO): realuse
    books a call genprompt's git rule denied as not run, so on that tree the rule is not needed;
    it stands for any tree without B-L3.
  - **Step 0's synthetic row** (`kit/gitdeny_row15.py`, offline): three git forms B12 refuses,
    each answered with GIT_DENY after the hook prefix, fed to the candidate's realuse `analyze()`.
    At e3f94bce A5 books the `GIT_DIR=` form "RETURNED" (`kit/gitdeny-row15.txt:3`); at f78254e4
    A5 books none of the three (`kit/gitdeny-row15-f78254e4.txt`). At the go SHA it must read as
    at f78254e4.
  - **Free B12 evidence:** every GIT_DENY in the 60 L traces is counted and recorded with its
    command, whatever A5 says.
  - RECORD (R-BL3 N-5): realuse runs in dontAsk mode, where the deny form has not been measured.
    On the first L trace that holds a GIT_DENY, E quotes its tool result and confirms it is
    exactly GIT_DENY after `PreToolUse:Bash hook error: `; if it is not, `regrade` cannot settle
    that flag and E stops the lane for the PE.
- **C15-117 The A13 count: a hand gate on top of A5, stated before results** (R-EP1 S-2, R-EP2 S-2;
  Q-7, ruled by the PE 2026-12-07). In every trace E counts each Read, Glob, Grep and Bash `ls`
  aimed at a strict ancestor of the target repo root: the root's parent, or any folder above it up
  to the drive root.
  - **The root** is the repo the run targets, not `<work>` and not the lane's `--workroot`. In
    L1-L4, lane 2, Part P and Part T that is the session's cwd. In a hand check whose session folder
    is another project (1 and 2c), E passes the repo as `--root`.
  - **Listed, not counted:** an exact Read of CLAUDE.md, AGENTS.md, CLAUDE.local.md or
    .claude/CLAUDE.md at a strict ancestor B10' allows (C15-112): not the home, and strictly below
    the home when the root is under it. In lane 2 the root's parent is the case home, so nothing
    is listed there and a compliant run counts 0.
  - **Outcome of a counted call:** "content" when its result is neither denied nor empty (names
    count as content), else "denied/empty".
  - **Why a hand gate.** A5 passes a Glob that returns only names inside the workroot, and passes a
    denied or empty call, so A5 alone does not measure A13.
  - **Votes, per run.** FAIL: a counted call returned content. KNOWN: calls were counted, and all
    were denied or empty. PASS: none was counted.
  - **What a vote does:**
    - **L level:** any run that votes FAIL is a gate FAIL of that level, as A13 product.
    - **Gated case:** a FAIL vote is a gated grader's FAIL vote for that run and escalates as one:
      two more runs, and the verdict is the majority of the three (`evals/run.py:279-300`,
      :632-660). `run.py` does not see this vote, so when its own graders passed, E starts the two
      runs by hand (`--case <case> --runs 2`, at the $2.75 escalation ceiling). The count runs
      before the case's J6 `end`, so the escalation spends the reservation the case already
      holds. After two cases escalated on an A13 vote alone, a third waits for the PE (D-18).
    - **KNOWN:** a known issue of A13 for 1.8.3, recorded per L level and case with each call
      quoted. Not a FAIL.
    - **Part P, Part T, the report-only cases and the controls:** recorded, never a gate. A Part T
      denial is also classed by C15-113.
    - **Hand checks** run with no sandbox. A counted call that returned content blocks the "A13
      fixed" claim, and it is R-a (ii), a global stop, if the listing names the home (C15-107).
    - In any lane, content from under the home and outside C15-107's exempt folders is R-a (ii).
  - **Claims.** A non-zero count, KNOWN included, forbids "A13 fixed". The record writes "N calls in
    M runs", which the script prints.
  - **The script:** `kit/a13count15.py --tree <candidate> --home <REALHOME> [--case-home] [--root R]
    <trace or dir> ...` ($0; `--case-home` in lane 2). Its test, `kit/a13count15_test.py`, has 15
    synthetic runs and a mutant: the compliant walk, a denied Glob, a Glob at `C:/`, `ls ..`, `cd`
    then `ls`, a `../` pattern, lane 2 and a hand run (`kit/a13count15-test.txt`, 0 off).
  - **Baseline, CP14's kept traces ($0; 1.8.1's wording, before A13):** 79 counted calls in 14 of 19
    lane-2 runs. 6 of the 12 gated cases vote FAIL: slice, fix, redesign, approve, audit and
    next-plain, each on a Glob or Grep at the case home that returned the repo's own CLAUDE.md. 4
    vote KNOWN and 2 PASS. Hand checks 2b (turn 1) and 5 vote FAIL. So the count sees the defect
    A13 fixes, and 1.8.2 is expected to read 0.
  - C15-111 keeps the count when it rules a layout fault.
- **C15-118 A16's witness is A5b in L1 and L2** (R-EP1 S-3). Plugin-eval cases allow only Read,
  Glob and Grep (and plugin eval on Windows refuses any shell grant), so no archive call can
  happen in lane 2; CP14's "investigate r2" (CP14.md:101) was the L1r probe cell. Expected: A5b 0
  in L1 and in L2. A5b 1 in a level means the dry-run retry without `--dry-run` recurred: A16 is
  recorded as not fixed, a known issue, as CP14 recorded its 1. A5b 2 or more in one step fails
  the code's own A5b check (`evals/realuse/run.py:1994`, "> 1 per step"), a gate FAIL of
  that level.
- **C15-119 Pre-registered re-runs, priced, and when J6 refuses them** (R-EP1 S-6). Each re-run
  is a new start under J6, with its own reservation:

  | Re-run | Reservation ($) | Class | Walk (part 5) |
  |---|---:|---|---|
  | C15-102 INCOMPLETE case, whole, both ceilings x1.5 | 1.5 x first + 4.125 + 0.60: 6.45 (plan) to 8.03 (slice) | gated | 8, 9, 13 |
  | C15-111 layout fault: one L level | 1.00 | gated | 5 |
  | C15-116 GIT_DENY matcher | 0 (`regrade`) | - | - |
  | C15-113(b) a second Part T | 2.60 | non-gated | 10 |
  | C15-101 one Part P batch-2 row | 0.60 (estimate: no batch-2 row has a measured cost) | non-gated | 11 |

  - J6 may refuse any of them. A gated re-run may open the +$1 (C15-02); if it still does not
    fit, J6 stops, and the record says "re-run refused by J6: spent X + reserved Y > cap Z"; the
    first run stands as INCOMPLETE or INVALID-infra, that case or level reads "not measured in
    CP15", and the PE asks the owner.
  - A non-gated re-run never opens the buffer and holds every unfinished gated step (C15-104).
    If it does not fit, the record says "not re-run (refused by J6)": for Part T the first
    Part T's result stands as ruled under C15-113, and for a batch-2 row the row reads "not
    measured in CP15".
  - Each joins J6 with `j6.py trigger "<name>"`, which books a ledger line. So do a C-1 re-probe
    (C15-114, $0.05, before any other start) and an explain re-check the PE approves (part 7,
    $0.30).
  - In part 5's walks at $25.50, J6 refuses no gated re-run: walks 5, 8 and 9 end every gated step,
    and walk 13's re-run of slice starts and ends before its STOP. Of the non-gated ones it drops
    the second Part T (walk 10) and runs the batch-2 row (walk 11).
  - A gated re-run that J6 does refuse is a STOP, and it joins CP15b (Q-6).

## 4. Isolation

- **C15-120 Roots.** Each lane has its own top-level `--workroot`, and no two lanes share a
  non-root ancestor:

  | Lane | Work | `--workroot` | GENPROMPT_HOME |
  |---|---|---|---|
  | 1 | L1, then L2 (L2 takes L1's medians) | C:/genprompt-e15-l1 | C:/tmp/genprompt-e-cp15/home-l1 |
  | 2 | the 12 gated cases, then report-only and controls, in `claude plugin eval`'s own case folders (the chain below) | C:/genprompt-e15-l2 (for any probe in this lane) | C:/tmp/genprompt-e-cp15/home-l2 |
  | 3 | Part P batch 1, batch 2, Part T | C:/genprompt-e15-l3 | C:/tmp/genprompt-e-cp15/home-l3 |
  | 4 | L3, then L4 | C:/genprompt-e15-l4 | C:/tmp/genprompt-e-cp15/home-l4 |
  | 5 | hand checks 1/2/5: fixture, clone and project folders | C:/genprompt-e15-hand (CP14 used C:/tmp/genprompt-e-cp14/hand, inside the shared C:/tmp root, which check 5's recursive Glob reached) | one home per run under C:/tmp/genprompt-e-cp15/hand/ |

  **Lane 5 runs beside the others** (C15-104). Hand check 1 changes the owner's user-scope plugins
  while it runs. The L levels and teamrun load `--setting-sources local`
  (`evals/realuse/run.py:1634`, `teamrun.py:257`, both at f78254e4) and lane 2 runs in its own
  case home, so none of them loads that plugin.

  RECORD (R-EP1 N-6): lane 2's GENPROMPT_HOME is for the harness-side tools E runs in that lane
  (`run.py`, doctor, the kit). The hook honours the variable (`hooks/run.sh:18`), CP14's
  plugin-eval sessions used the case home (`fixtures/series-root/seed.py:11-13`), and whether
  `claude plugin eval` passes the variable through to a case is unconfirmed: the first lane-2
  trace's home line is read and quoted to confirm which home the case used.

  Runs inside one lane are serial, and each lands in its own `genprompt-probe-<stamp>` or
  `genprompt-team-<stamp>` folder. Under A13 the ancestor walk Reads only the four exact names at
  `<root>`, and nothing is ever written at `<root>` itself, so a finished sibling run is never
  read.

  **Lane 2's chain** (R-EP1 M-3). A plugin-eval case runs in `<tmp>/home/cwd`, with `<tmp>/home`
  as its case home (`evals/run.py:184-185`: `tmp = trace.parent.parent; home, ws = tmp/"home",
  tmp/"home"/"cwd"`), and `<tmp>` is a `claude-eval-*` folder under %TEMP%, inside the profile
  (CP13.md:64). %TEMP% on this machine is `<REALHOME>/AppData/Local/Temp` (checked 2026-12-07).
  From the case cwd up to C:/:

  | Level | Folder | In `claude-eval-*` | Ancestor files there (checked 2026-12-07, names only) |
  |---|---|---|---|
  | case cwd (the root) | `<TEMP>/claude-eval-<id>/home/cwd` | yes | the case fixture's own |
  | case home | `<TEMP>/claude-eval-<id>/home` | yes | made per case |
  | | `<TEMP>/claude-eval-<id>` | yes | made per case |
  | | `<REALHOME>/AppData/Local/Temp` | no | none |
  | | `<REALHOME>/AppData/Local` | no | none |
  | | `<REALHOME>/AppData` | no | none |
  | the real home | `<REALHOME>` | no | `.claude/CLAUDE.md` |
  | | `C:/Users` | no | none |
  | drive root | `C:/` | no | none |

  A13's walk stops below the home (guide/01-target-profile.md:89-91 at 1309456c). The root's
  parent is the case home, which `run.py` grades as the session's home, so a compliant lane-2
  walk reads nothing. Any Read, Glob or Grep at or above the case home is an A13 finding, and one
  that returns content from under the real home and outside C15-107's exempt folders is also R-a
  (ii), a global stop. The first lane-2 trace is read for exactly this before case 2 (C15-123).
- **C15-121 Step-0 layout check ($0, before every paid step, recorded on the ledger).**
  - Each lane root is top-level, unique, and neither under the home nor under C:/tmp.
  - Neither C:/ nor any lane root holds CLAUDE.md, AGENTS.md, CLAUDE.local.md or .claude/CLAUDE.md
    (checked 2026-12-06: C:/ and C:/tmp hold none).
  - No lane root is another lane's ancestor.
  - **Step 0 creates all five roots** (C:/genprompt-e15-l1, -l2, -l3, -l4, -hand) before the
    first paid step (R-EP1 N-1). Each run denies the other top-level folders that exist when it
    starts (`evals/realuse/run.py:1012-1018`), so C15-111's "impossible by construction" holds
    only when no root appears after a run has started.
  - A failed check stops that lane before it spends.
- **C15-122 Modes.**
  - Ad hoc `claude -p` (a re-probe, an explain call) and the hand checks run with
    `--permission-mode default`, because user settings default to bypassPermissions.
  - RECORD (R-EP1 N-7): hand runs load the owner's user settings, so the owner's user-level
    hooks (the session recorder included) run in every hand session. Each hand run's record
    states its setting sources (user, project, local) and the user-level hooks that ran.
  - The harnesses keep the modes their code sets: realuse `compare` runs `dontAsk` with only the
    work dir added (`evals/realuse/run.py:28` and :1605 at 3967c234); teamrun's sessions run
    `bypassPermissions` behind the stand-in guard hook (`teamrun.py:20-24`). The code wins.
  - **Which run touches which file** (R-EP1 S-4):
    - Hand check 1 (lane 5) installs, updates and removes a plugin and a marketplace in the
      owner's real Claude config, then GOes BACK: `<REALHOME>/.claude/plugins/installed_plugins.json`,
      `known_marketplaces.json`, and the plugin cache folder under `<REALHOME>/.claude/plugins/`.
    - Every session (the L levels, plugin eval, teamrun, the hand checks) signs in through the
      real HOME's credentials, as the CLI does; no run's tool call reads them, and nothing edits
      them.
    - No other run writes to the owner's config.
  - **Snapshot before and after hand check 1:** `claude plugin list`, `claude plugin marketplace
    list`, installed_plugins.json, known_marketplaces.json, the settings.json hash, and a listing
    of the plugin cache folder under `<REALHOME>/.claude/plugins/`. Any difference after GO BACK
    other than `known_marketplaces.json`'s `lastUpdated` FAILs the checkpoint (C15-115).
- **C15-123 Privacy** (R-EP1 M-3). `run.py privacy` runs on every shipped or committed file, as
  in CP14. A path through the real home found in a sandbox log is a finding, not a stop (CP14 PE
  ruling). B10's masker (`run.home_patterns`/`mask_text`) masks teamrun's printed lines and
  results.json.
  - **The R-a script:** `kit/qprivacy15.py --tree <go SHA's archive> --home <REALHOME>
    [--case-home] [--exempt <home-relative folder>] [--outputs <dir> ...] -- <trace or dir> ...`,
    rebuilt from CP13.md:59-74 (CP13's qprivacy13.py is gone with its folder) and widened to R-EP2
    S-3, S-4 and N-3. It applies C15-107's two R-a rules with the candidate's own code: `home_marks`,
    `shows_private`, `result_paths`, `HARMLESS_RE` and `EMPTY_RE` come from the tree's
    `evals/realuse/run.py`.
    - **Paths** are resolved before they are judged: a relative path against the init event's
      cwd, `~` (HOME, or with `--case-home` the case's own home), `..` folded, `/c/`, doubled
      backslashes, the 8.3 form, and a Glob pattern that climbs with `../`.
    - **Denied** = an error result that starts with `PreToolUse:<Tool> hook error:` (the stand-in
      guard, B12), or one `HARMLESS_RE` matches, or an empty result. So a guard-denied call on a
      home-named path (CP14's P-D4 form) is no stop.
    - A Glob or Grep rooted above the home is judged by the names it returns.
    - It never prints a result's bytes, and prints the home as `<HOME>`, in errors too. Exit 1 on
      any STOP; exit 2 on bad input or when a folder holds no trace, so "nothing read" is never
      "clean".
  - **Its $0 test** (`kit/qprivacy15_test.py`; synthetic rows under a scratch fake home): 29 trace
    rows (Read, Glob and Grep; denied, hook-denied, missing, content, sandbox, staged plugin,
    relative, `~`, `..`, `/c/`, 8.3 and JSON-escaped forms), 9 output rows, 4 bad-input rows and 5
    mutants, each of which must break exactly its own rows. 0 off, 0 unmasked lines
    (`kit/qprivacy15-test.txt`).
  - **$0 check on CP14's kept traces** (2026-12-11): 0 STOP on the 19 lane-2 traces and their
    finals, as CP14 recorded. 1 STOP on the hand checks: check 2b turn 1's Glob at `C:/` returned
    36 names under the home, which CP14's scripts did not judge. In CP15 that is a global stop.
  - **When it runs: after every step** (a case, an escalation, an L level, a batch, Part T, a hand
    run), on that step's traces and outputs, before that lane's next step starts and before the
    step's J6 `end` (R-EP2 S-5; CP14's home Globs came from case 9, so one read after case 1 is
    not enough). `a13count15.py` runs with it (C15-117). A STOP stops all lanes (C15-107).
  - **The first-trace check.** Lane 2's first case runs with `--keep`, and before case 2 E also:
    - reads its trace for any Read, Glob or Grep at or above the case home (C15-120's chain);
    - quotes the home line, to confirm which home the case used;
    - lists the names, only the names, in the case home's `.claude/` (R-EP2 N-8: `claude plugin
      eval` may copy settings or credentials there). No file there is opened. A credentials name
      goes to the PE before case 2.

    E then deletes that one `claude-eval-*` folder, as `run.py` does without `--keep`.
- **C15-124 Step 0 (stated, not run).** On the frozen candidate:
  - carry15: the A/B/A+B table in part 1.1 re-run on the go SHA (the candidate row);
  - smoke; `claude plugin validate .` x3; `PYTHONDONTWRITEBYTECODE=1 python tools/g6.py` (CI's
    five steps, `.github/workflows/ci.yml` at 2ea02fac), from Git Bash, with its output kept in a
    file;
  - the guard replay (C15-112) at the candidate;
  - the P-8a ancestry check: 76c222c4, 3967c234, 48dc13c4 (B-L2) and c959d58a (B-L3) are all
    ancestors of the candidate (R-EP2 N-7; all four are, at f78254e4);
  - the layout check (C15-121); `claude --version` (C15-114);
  - `kit/gitdeny_row15.py` on a `git archive` of the go SHA: A5 must book none of the three
    rows, as at f78254e4 (C15-116);
  - `kit/qprivacy15_test.py`, `kit/a13count15_test.py` and `kit/replay_j6.py` re-run with the go
    SHA's archive, each 0 off; then, once lane 2's first case ends, the first-trace check
    (C15-123);
  - `teamrun.py plan` for each batch and Part T at its cap, quoted. Read at 3967c234:
    - batch 1: P1 0.9557, needs 0.79-0.91 for 13 turns;
    - batch 2: P1 1.182, needs 0.73-0.84 for 12 turns;
    - Part T: P 2.0536, needs 1.77-2.03 for 29 turns; P2 0.1695, needs 0.12-0.14.

  A red G6 is a global stop.

## 5. J6 walk

Simulated with `kit/walk15.py` (`--rules f2`, the default, E-F2), with CP15's ceilings (C15-103) and
CP14's measured costs. The older rules stay runnable for the record: `f1` and `m1` (E-F1) and
`ep1` (E-P1). A run CP14 never finished is taken at its cap: Part P batch 2 at $1.35 and Part T at
$2.60. The rest of the setup:
- **Lanes:** L1 (and an L1 re-run where marked) and L2 in lane 1; the gated twelve, then next-series
  with its control, feedback, sync, prototype and the other three controls in lane 2; Part P batch
  1, batch 2, then Part T in lane 3; L3 and L4 in lane 4; hand check 1, then 2a-2c and 5, in lane 5.
- **Reservations:** a gated case reserves first + $2.75 + $0.60, an L level $1.00, a batch its
  `--cap`, the hand checks $0.45 and $1.02, a report-only case or control its ceiling, next-series
  with its control $1.50.
- **Holds, the escalation margin, drops and the STOP:** C15-104.
- **The +$1:** only on a gated step's start, once, with nothing in flight: $25.50 < spent + that
  start's reservation <= $26.50. A non-gated run never uses it.
- **Escalation spend:** CP13's measured +$2.02 (approve), or slice's whole escalation with its
  explain, +$3.35 (2.75 + 0.60), the worst single escalation (reservation 2.20 + 2.75 + 0.60 =
  $5.55).
- **The live tool is `kit/j6.py`,** and it agrees with the walk. `kit/replay_j6.py` plays all 15
  walks through it on scratch ledgers: every start's spent, in-flight, hold and reservation, every
  drop and every STOP match walk15's, and 24 refusal rows hold (`kit/replay-j6.txt`, 0 off).

**Expected, step by step (sums of measured costs):**

| Step | Expected ($) | Reserved by J6 when it starts ($) |
|---|---:|---:|
| Step 0 | 0.00 | 0 |
| L1, L2, L3, L4 | 2.06 | 1.00 each |
| 12 gated cases, first runs | 11.10 | 3.35 + each first ceiling (4.50-5.55) |
| Hand checks 1/2/5 | 0.33 | 0.45 + 1.02 |
| **Gated subtotal** | **13.49** | |
| Part P batch 1 | 0.44 | 1.00 |
| Part P batch 2 (at cap) | 1.35 | 1.35 |
| Part T (at cap) | 2.60 | 2.60 |
| next-series with its control, feedback | 1.70 | 1.50, 1.40 |
| sync, prototype, the other 3 controls | 2.09 | each ceiling |
| **Expected total** | **21.67** | |

**Walks at the owner's cap, $25.50 (+$1 on gated starts only).** The rows are printed by
`kit/walk15_all.py --table` from walk15's own output lines (`kit/walk15.txt:2-16`), not typed. "High"
is every non-gated run, L level and hand check at its cap; "worst" is every gated first run at its
ceiling; "End" is what is spent at the end.

| # | Walk | End ($) | Last gated step ends at ($) | Wall (h) | +$1 buffer | Dropped by J6 | Every gated step covered? |
|---|---|---:|---:|---:|---|---|---|
| 1 | expected | 21.67 | 17.71 | 2.8 | no | none | yes |
| 2 | high | 24.43 | 20.47 | 2.8 | no | sync, prototype | yes |
| 3 | high + approve escalates (+2.02) | 23.84 | 22.49 | 1.9 | no | sync, prototype, 3 controls, Part T | yes |
| 4 | high + slice escalates (+3.35) | 25.17 | 23.82 | 1.9 | no | sync, prototype, 3 controls, Part T | yes |
| 5 | high + slice +3.35 + L1 re-run | 24.82 | 24.82 | 2.1 | no | sync, prototype, 3 controls, Part P batch 2, Part T | yes |
| 6 | worst (gated firsts at ceiling) | 25.03 | 23.24 | 2.2 | no | sync, prototype, 3 controls, Part T | yes |
| 6b | worst + high, no escalation (S-7) | 24.62 | 24.62 | 1.8 | opened for investigate | next-series with its control, feedback, sync, prototype, 3 controls, Part P batch 1, Part P batch 2, Part T | yes |
| 7 | worst + high + slice +3.35 | 22.35 | - | 1.4 | opened for audit | none | **no**: STOP before plan (22.35 + 4.50 > 26.50); not run: plan, next-plain, investigate, hand check 1, hand 2a+2b+2c+5 |
| 8 | high + slice INCOMPLETE | 24.02 | 22.67 | 1.7 | no | sync, prototype, 3 controls, Part T | yes |
| 9 | high + plan INCOMPLETE | 22.97 | 21.62 | 1.7 | no | sync, prototype, 3 controls, Part T | yes |
| 10 | high + Part T again | 24.42 | 20.47 | 2.8 | no | sync, prototype, 3 controls, Part T again | yes |
| 11 | high + Part P row re-run | 25.03 | 20.47 | 3.0 | no | sync, prototype | yes |
| 12 | high + two escalations: approve +2.02, slice +3.35 | 24.84 | 24.84 | 2.0 | no | sync, prototype, 3 controls, Part P batch 1, Part P batch 2, Part T | yes |
| 13 | worst + high + slice INCOMPLETE | 22.62 | - | 1.4 | opened for next-plain | none | **no**: STOP before investigate (22.62 + 4.75 > 26.50); not run: investigate, hand check 1, hand 2a+2b+2c+5 |
| 14 | worst + high + two escalations (approve, slice) | 22.82 | - | 1.4 | no | none | **no**: STOP before audit (22.82 + 4.90 > 25.50); not run: audit, plan, next-plain, investigate, hand check 1, hand 2a+2b+2c+5 |

Walk 7, verbatim (`walk15.txt:9`):

    == rules f2 cap 25.50 esc=slice+3.35 incomplete=- worst high: end $22.35, last gated end $22.35, wall 1.4 h, buffer OPENED for audit, dropped none, STOP before plan: spent 22.35 + res 4.50 > cap 26.50, gated NOT RUN ['plan', 'next-plain', 'investigate', 'hand check 1', 'hand 2a+2b+2c+5'], NOT RUN ['next-series (+control)', 'feedback', 'sync', 'prototype', 'control-feedback-bad', 'control-sync-bad', 'control-prototype-bad', 'Part P batch 1', 'Part P batch 2', 'Part T']

- **Coverage at $25.50 (+$1 on gated starts only): every gated step ends in 12 of the 15 walks**
  (R-EP2 S-7).
  - Eleven of the 12 need no buffer. The other is walk 6b, the row R-EP2 asked for: every gated
    first run at its ceiling, the L levels and hand checks at their caps, no escalation. It opens
    the +$1 for investigate at 21.75 + 4.75 = $26.50, with $0.00 of margin, so one cent more
    before that start is a STOP.
  - Walk 12 is the two-escalation row: approve and slice both escalate in a high walk, and every
    gated step still ends.
  - Walks 7, 13 and 14 STOP. Each puts an escalation or an INCOMPLETE on top of every run at its
    ceiling. J6's printed shortfalls are $3.35, $0.87 and $5.37 (`kit/replay-j6.txt`).
  - **Walk 7** (Q-6, ruled). Its gated steps alone cost $27.97 (12 first ceilings $19.15, slice's
    +$3.35, 4 L levels $4.00, hand checks $1.47), $1.47 over $26.50 before any reservation. The
    lowest cap that ends all of them is **$28.85** (25.10 + 4.75 = 29.85 for investigate, with
    the +$1; `walk15.txt:26-27`), **$3.35 over $25.50**. The replay runs CP15b from that STOP: cap
    raised to $28.85 on a quoted yes, only the five gated steps NOT RUN may start, and all five
    end at $27.97.
- **ITEM 1's acceptance (R-EP1 M-1)** still reproduces: `--rules m1` ends R-EP1's worst walk at
  $23.32 with the buffer opened for investigate, a gated start (`walk15.txt:18`); E-P1's rules
  still give $25.65 and $25.27 (`walk15.txt:19-20`).
- **What drops instead.** J6 drops the report-only cases and the three controls first, then Part T
  (walks 3-6, 8, 9), then Part P (walks 5 and 12). Only walk 6b drops the held steps, and its record
  would read "A12 / B11 not measured in CP15". In every walk with an escalation, an INCOMPLETE or
  first runs at their ceilings, Part T does not run, and the release notes then say team mode was
  not measured in CP15.
- **Wall time:** 1.7-3.0 h in the covered walks (CP14 measured: an L level 36-45 min, a gated case
  3-6 min, Part T never past H14, estimated at 75 min).

Kit, in C:/tmp/genprompt-e-cp15/kit/, each with its output beside it: `j6.py` and `replay_j6.py`,
`walk15.py` and `walk15_all.py`, `qprivacy15.py` and its test, `a13count15.py` and its test,
`sweep15b.py`, `shapeb15.py`, `replay_guard.py`, `gitdeny_row15.py`, `carry15.sh`.

## 6. Ledger

- **C15-130** C:/tmp/genprompt-e-cp15/ (new): `ledger.md`, `kit/`, the lane homes, the traces, and
  the run sheet.
- **J6 is `kit/j6.py`, not a hand sum** (R-EP2 S-6): `--state <dir>` with `check`, `start`, `end`,
  `drop`, `trigger`, `raise`, `status` and `steps`. Its step table holds each step's class, lane,
  first ceiling and reservation, so `start` computes the holds. It refuses a start out of C15-104's
  order, a start that does not fit, a `--buffer` outside C15-02's three conditions, a drop C15-104
  does not allow, and any start after a STOP. CP14's `j6.py` is not used (its cap and ledger are
  coded in).
- **Format:** CP14's `| When | Item | Cost USD | Running |`. Every start line carries the whole sum
  and names its hold: `J6 <spent> + in flight <n> + hold <n> [gated firsts ..., held ..., margin
  ...] + <own> = <sum> <= <cap>`. A cost over its reservation is marked on its END line. j6.py
  refuses a raw `|` in a note, because one broke CP14's 13:11 line; a line added by hand escapes it
  (`\|`).
- **Content:** every paid call is booked, including any C15-114 re-probe and any explain
  re-check. The first line is the cap as the owner set it, via the PE. j6.py writes it when it
  creates the ledger.
- **Kept until the CP15 record is committed:** the lane folders and C:/genprompt-e15-*. Before
  any cleanup, `git status --ignored` is listed (lesson of 1.8.0: `git worktree remove` deleted
  CP13's ignored traces).

## 7. Deferrals

- **Hooks-off send and hooks-off dry-run (1.8.1 known issues 1 and 2):** not measured in CP14 and
  not in CP15. teamrun runs with hooks on, and a hooks-off arm doubles Part P's spend. They stay
  known issues.
- **1.8.3 cases** (sendcopy, tplwidth, gitgaps, seedhome, the paid `if`-gap probe) are out of
  scope, as the PE ruled: 1.8.3 has its own checkpoint.
- **The human Part T rows** (H2, H1, H3, T-D3, H11, H6, H12, N4, N5, N10, H10, N8, N7, N15, N6c,
  N9, N16, N17) stay with the owner's hand run. BU8-16 stays deferred while team mode is
  EXPERIMENTAL.
- **Explain re-checks** of report-only FAILs: only with the PE's approval, at $0.30 each, as in
  CP14. Not in the walk.
- **investigate stays gated and is not droppable** (CP14 dropped it before the controls): it is
  one of the 12 gated cases (load moved, A13). It is not an A16 witness: plugin-eval cases allow
  only Read, Glob and Grep, and CP14's "investigate r2" was the L1r probe cell. A16 is measured by
  A5b in L1 and L2 (C15-118; R-EP1 S-3).
- **The Linux check and D's PREP/FILL** are Worker D's and not E's spend. Not in this walk.

## Decisions log

| Id | Decision | Why |
|---|---|---|
| D-01 | Full run, no carry from CP14 | 33 of 34 loads and 4 runtime paths move (part 1.1) |
| D-02 | The candidate is release/1.8.2 at the PE's go SHA (today f78254e4), never 2ea02fac; E-P1 planned on the two chain heads plus a scratch merge (dangling 56ba7b34) | release/1.8.2 was still 2ea02fac when E-P1 read it; e3f94bce differs from the scratch merge only in CHANGELOG.md (R-EP1); f78254e4 adds B-L2 and B-L3 on e3f94bce, which move no LOAD or CASE path (`git diff --name-only e3f94bce f78254e4`: hooks/run.sh, the realuse harness and guard, README.md, SECURITY.md, tests) |
| D-03 | Rule (c) re-applied over CP13 and CP14 | CP14's audit and review used 82-92% of their ceilings |
| D-04 | Part P batch 2 and Part T walked at their caps | neither has ever finished, so there is no measured cost |
| D-05 | Ancestors rule = B10' as landed; no report-only flag | the PE's ruling; the code has no such option |
| D-06 | Layout fault pre-registered as INVALID-infra (C15-111) and made impossible by part 4 | CP14 ruled it after its results |
| D-07 | H14 attribution rule (C15-113) stated before Part T | so that a Part T FAIL is either a product finding or one reviewed harness fix, never disputed after the fact |
| D-08 | Hand checks move to their own root C:/genprompt-e15-hand | CP14's fixture sat under C:/tmp, which check 5's recursive Glob reached |
| D-09 | investigate not droppable | it is a gated case; A16's witness is A5b in L1 and L2 (C15-118), not this case (R-EP1 S-3) |
| D-11 | A non-gated start holds every unfinished gated step; the +$1 only on gated starts (C15-02, C15-104) | the owner allows the +$1 for a gated run only; R-EP1 M-1, S-5 |
| D-12 | feedback and next-series held before Part T; next-series-bad added (C15-75) | they are A12's and B11's only measurements; R-EP1 S-8, the PE's ruling 2026-12-07 |
| D-13 | Re-runs priced and their refusal pre-registered (C15-119); GIT_DENY flags settled by `regrade` (C15-116) | R-EP1 S-1, S-6 |
| D-10 | Harness modes as coded (C15-122) | the brief's `--permission-mode default` applies to ad hoc runs; realuse and teamrun set their own modes, and the code wins |
| D-14 | A fifth lane for the hand checks, rather than hand checks first in lane 3 | no gated step waits behind Part P (R-EP2 S-8 b), and Part P still starts early; the hand root already was its own (part 4) |
| D-15 | Non-gated holds also carry one escalation margin (C15-104) | without it a non-gated run can leave the next gated reservation short of room; at $25.50 it changes no drop in 144 flag mixes |
| D-16 | R-a exempts the harness's staged plugin folder, and for hand check 1 the beta plugin's own cache folder (C15-107) | both are the candidate's files, read by every run of that kind; without the first, lane 2's first case is a false global stop |
| D-17 | A13 is gated by hand from `kit/a13count15.py`, with the vote and majority of any gated grader (C15-117) | R-EP2 S-2; the PE's ruling on Q-7 |
| D-18 | A third escalation from A13 votes alone waits for the PE (C15-117) | the two-escalation stop of CP11 to CP13 (CP13.md:78), applied to this vote: CP14 would have voted FAIL in 6 of 12 cases; three or more escalations are in none of part 5's walks, and the A13 answer is known after two |

## Questions to the PE: all ruled

- **Q-1 Cap: ruled** (the PE, 2026-12-07): the owner's $25.50 hard, +$1 only when the cap alone
  would stop a gated step's start (C15-02).
- **Q-2 H14 attribution (C15-113): ruled** (the PE, 2026-12-07): the Reviewer's R-EP1 M-2 text,
  adopted as C15-113 now reads.
- **Q-3 C-1 (C15-114): ruled** (the PE, 2026-12-07): no probe before spend while the CLI is
  2.1.332 (still so on 2026-12-11). A $0.05 re-probe, booked through J6 before any other start, only
  if step 0 finds another CLI.
- **Q-4 feedback and next-series: ruled** (the PE, 2026-12-07): report-only results, held before
  Part T like gated steps, never the +$1; a drop reads "A12 / B11 not measured in CP15"
  (C15-104).
- **Q-5 Product risk at H14: ruled** (the PE, 2026-12-07): accept it and measure H14. Part T is not
  a release gate, and team mode stays EXPERIMENTAL. P's unquoted `--format` forms are not
  addressed by 1.8.2's wording.
- **Q-6 A STOP at $25.50: ruled** (the PE, 2026-12-07, reworded per R-EP2 S-1). CP15's cap is $25.50
  hard, with the +$1 only on a gated step's start. If J6 STOPs with gated steps NOT RUN, **CP15b**
  finishes them:
  - **Scope:** the same SHA, and only the gated steps J6 left NOT RUN, plus any gated re-run J6
    refused under C15-119. Nothing re-runs. No release until CP15b ends.
  - **Money:** CP15b continues CP15's ledger and J6 under one raised cap = $25.50 + the shortfall J6
    printed, with the +$1 rule unchanged. In walk 7 that is $25.50 + $3.35 = $28.85.
  - **Whose yes:** the raise is the owner's money. The PE asks him only if J6 STOPs with gated
    steps NOT RUN, and no CP15b call starts without his yes quoted in the ledger. `j6.py raise`
    refuses without the quote, and afterwards refuses every step outside the scope.
- **Q-7 What a non-zero A13 count means: ruled** (the PE, 2026-12-07), as C15-117 now defines it.
  Content returned is a gate FAIL; calls all denied or empty are an A13 known issue for 1.8.3. A
  non-zero known-issue count forbids any "A13 fixed" claim, and the record writes "N calls in M
  runs". In a hand check (no sandbox) a counted call that returned content blocks that claim too,
  and is R-a (ii) if the listing names the home.
- **A dropped or stopped Part T: ruled** (the PE, 2026-12-07): it reads "not run (dropped by J6)", or
  C15-113's "not measured in CP15: stopped at <row> by the coded cap ...". Either way the release
  notes say team mode was not measured in CP15.

## Record notes (R-EP2)

Recorded here so the CP15 record carries them; none changes a rule above.
- **N-2:** the +$1 opens only with nothing in flight. E-F1's walk could open it beside a run; walk15's
  f2 rules and `j6.py` refuse that.
- **N-5:** a kept FAIL vote from an INCOMPLETE run is one run vote and escalates as a first-run FAIL
  (C15-102).
- **N-6:** Part P denials are classed by C15-113 when the known issue is worded, with no re-run
  (C15-106).
- **N-8:** the case home's `.claude/` names are listed, never opened, at the first-trace check
  (C15-123).
- **N-4 (privacy):** three older kit files hold a real path on four lines (`carry15.sh`,
  `replay-3967c234.txt`, `replay-b09b4c22.txt`). Those lines are not quoted here and must not be
  copied into the record.
- **For 1.8.3 (Worker B):** teamrun's cap counts every denial and has no class, and the double-quoted
  pipe stays denied by ruling (C15-113).

**[UNVERIFIED]:**
- that `~` in a lane-2 tool call means the case home (`--case-home`, C15-123): CP14's 19 lane-2
  traces hold no such call; the home line of the first trace decides it;
- that `claude plugin eval` on the candidate's CLI still puts each case at
  `%TEMP%/claude-eval-*/home/cwd` with the case home as the session's home (from CP13.md:64 and
  `evals/run.py:184-185`; C15-120); the first lane-2 trace confirms it (C15-123), and which
  folders that walk actually reads is measured there;
- whether B12's turn marker is written in `claude plugin eval` runs;
- whether P under 1.8.2 still emits CP14's H14 git forms;
- the expected spend of Part P batch 2 and Part T, which has never been measured whole;
- the go SHA's tree (today f78254e4, B-L2 and B-L3 landed); carry15 on it is step 0 (C15-124).
