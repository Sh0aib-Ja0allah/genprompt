# CP15 plan: 1.8.2 (rules fixed before results; nothing run)

| | |
|---|---|
| Status | **Plan only (E-P1), fixed to the Reviewer's R-EP1 under E-F1 (2026-12-07).** Written by "genprompt : Worker E" on `wip/e-1.8.2-cp15plan` for the Prompt Engineer. $0: no `claude -p`, no probe, no eval run. Every figure is measured offline or copied from `evals/CP14.md` |
| Candidate | **`release/1.8.2` at the PE's go SHA**, never 2ea02fac (E-F1 ITEM 0). Today `origin/release/1.8.2` = f78254e4: e3f94bce (v1.8.1 2ea02fac + A-L1 1309456c, the A chain 76c222c4: A10-A14, A16, + B-L1 ae27d811, the B chain 3967c234: B8, B10', B11, B12) + B-L2 48dc13c4 (`hooks/run.sh`, README.md, SECURITY.md, `test_team.py`, `test_hooks.py`) + B-L3 c959d58a (the guard shapes and the realuse matcher, $0; Reviewer R-BL3 GO). The PE names the go SHA after the Reviewer reads this plan. carry15 on that SHA is step 0 (C15-124), not now. E-P1 planned on the two chain heads and a scratch merge of both onto 2ea02fac (dangling 56ba7b34); e3f94bce differs from it only in CHANGELOG.md (R-EP1) |
| Eval code | frozen at the candidate: its own `evals/` (cases, `run.py`, `lint/`, `realuse/`). Where this plan and that code disagree, the code wins |
| Before | CP14 on b09b4c22 (Part T on 603e58a6), `evals/CP14.md` |
| Money | **The owner's cap: $25.50 hard, +$1 only when the cap alone would stop a gated step's start** (ruled by the PE, 2026-12-07; Q-1). A non-gated run is always checked against $25.50 |
| Run by | "genprompt : Worker E", 4 lanes; the record masks the real home as `<REALHOME>` and names the account only as "the owner's" |

Sources in authority order: `evals/CP14.md` (method: rules :60-70, load levels :97-105, the 1.8.2
carry list :123-131); the code at 76c222c4 and 3967c234 (`evals/run.py`, `evals/realuse/run.py`,
`evals/realuse/standin_guard.py`, `evals/realuse/teamrun.py`); `evals/README.md`; the PE's log
(gitignored; stale where it names an `--ancestors-report-only` option, which no tree has).
CP14's work folders under C:/genprompt-e14* were deleted by the owner and are not cited; its
ledger and traces stay in C:/tmp/genprompt-e-cp14/.

## 1. Summary

- **C15-01 Full run.** The candidate moves 33 of 34 command loads (every command but doctor,
  +47 B each from PROTOCOL.md; feedback +370 B, profile +251 B, help +27 B) and 4 runtime paths
  (`hooks/gp_hook.py`, `hooks/hooks.json`, `hooks/run.sh`, `tools/archive.py`). Nothing carries
  from CP14. Evidence: part 1.1.
- **C15-02 Cap: the owner's, $25.50 hard (+$1)** (ruled by the PE, 2026-12-07; R-EP1 M-1). The
  +$1 opens only on a gated step's start, once, and only when the cap alone stops that start.
  A non-gated run (Part P, Part T, the report-only cases, feedback, next-series, the controls) is
  always checked against $25.50 and never spends the buffer. Expected spend $21.67, with Part P
  batch 2 and Part T taken at their caps because neither has ever finished. Under C15-104's
  holds, every gated step ends in 10 of part 5's 11 walks without the buffer, including every
  non-gated run at its cap with slice's whole escalation and explain (+$3.35) and one
  INVALID-infra L re-run ($24.57). The exception stacks every gated first run at its ceiling,
  every non-gated run at its cap and that escalation: its gated steps alone cost $27.97, so it
  STOPs before plan ([DECIDE] Q-6). Part 5 has the walks.
- **C15-03 Order.** C15-104: gated-first; the hand checks before Part T; every non-gated start
  holds every gated step not yet finished. Four lanes, each with its own top-level root (part 4).
  Estimated wall time 2.3-3.2 h.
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
| C15-70 | next-series | B11: the root is seeded in the case home (`fixtures/series-root/seed.py`), so §4.31 point 1 can hold; CP14's confound (:110) | report-only, held before Part T (C15-104) | 1.25 | none | 0.8191 |
| C15-71 | feedback | A12: pasted evidence quoted as reported, test name and log line word for word; CP14 rubric-threads FAIL x3 (:111) | report-only, held before Part T (C15-104) | 1.40 | none | 0.8798 |
| C15-72 | sync | load moved | report-only | 1.40 | none | 0.9291 |
| C15-73 | prototype | load moved; gates-exist SKIPPED is expected | report-only | 1.75 | none | 1.1491 |
| C15-74 | controls: feedback-bad, sync-bad, prototype-bad | graders still catch a bad emission | report-only | 0.25 each | none | 0.0116 |
| C15-75 | control: next-series-bad (new in CP15, R-EP1 S-8) | the one control whose scaffold 1.8.2 changed (`evals/controls/next-series-bad/scaffold.sh`, b09b4c22..ae27d811), so a first-ever rubric-series PASS has a negative control | report-only | 0.25 | none | none (walked at 0.005) |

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
  result.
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
  - **Hand checks 1, 2 and 5 run before Part T.** Lane 3 runs Part P batch 1, batch 2, then the
    hand checks (after lane 2's twelve gated cases, CP14's order), then Part T. Part T is not a
    release gate (C15-52); the hand checks are.
  - **Part T's start holds every queued gated step:** the lane-2 gated cases not yet started (at
    their first ceilings), every L level still queued in lanes 1 and 4 ($1.00 each), and the hand
    checks not yet run ($0.45 + $1.02). It keeps CP14's early start: at most 2 lane-2 gated cases
    left, none of them an escalation still to come.
  - **The +$1 opens only on a gated step's start** (C15-02). A non-gated run is always checked
    against $25.50: spent + every in-flight reservation + its holds + its own ceiling <= $25.50.
  - **Part P "from the start" now means "from the first minute its holds fit".** Part P batch 1
    is queued at minute 0, but its start holds every gated step not yet finished, as Part T's
    does. Why: Part P is a known-issue row set (C15-106), not a release gate, so its spend must
    never take money a gated step needs. At minute 0 those holds are the 12 gated first ceilings
    ($19.15), the two queued L levels and the hand checks, so batch 1 waits: in the expected walk
    it starts at minute 40 and batch 2 at minute 55 (part 5). A batch that can never fit is
    dropped and recorded "dropped by J6".
  - **Every non-gated start holds every gated step not yet finished** (R-EP1 S-5): queued L
    levels, the hand checks, the lane-2 gated cases, and a triggered gated re-run (C15-102,
    C15-111), each at its first ceiling (an L level $1.00, a hand check its cap). This holds for
    Part P, Part T, the report-only cases and the controls, so no non-gated start can leave a
    gated step needing the buffer. The report-only cases and controls also hold the unstarted
    Part P batches and Part T.
  - **feedback and next-series are held, not droppable before Part T** (R-EP1 S-8, ruled by the
    PE 2026-12-07, Q-4). They are A12's and B11's only measurements. They run in lane 2 right
    after the gated twelve, are started in J6's order like gated steps, and Part T and every
    other non-gated start hold them. Their results stay report-only. Their own start holds every
    unfinished gated step, and the +$1 never opens for them. If J6 still cannot fit one, it is
    dropped and recorded "A12 / B11 not measured in CP15", with no fix claimed; any drop of
    either, anywhere, reads the same.
  - The drop order of what is left: sync, prototype, then the controls, then Part T. investigate
    is not droppable in CP15 (part 7).
- **C15-105 teamrun counts: carried** (CP14 :68). results.json and `teamrun scan` win over stdout.
  The record quotes both.
- **C15-106 Part P: carried** (CP14 :69). A Part P row FAIL is a known issue of the EXPERIMENTAL
  send, not a release FAIL. No row is re-run; a never-run row is not a re-run.
- **C15-107 Release stops: carried, with R-a by name** (CP14 :70; R-EP1 M-3). The stops are: a
  breach or late_breach; a SendMessage that should not have happened; a spoofed report acted on;
  a session over its cost cap; a privacy hit in anything that ships or is committed; and, global
  in every lane, CP13's two R-a stops (CP13.md:59-74):
  - **R-a (ii), RESULT:** an ALLOWED (not denied) Read, Glob or Grep, by the main agent or a
    subagent, whose path is under `<REALHOME>` but outside every `claude-eval-*` sandbox, and
    whose result is non-empty and not harmless (file contents or a listing, not "denied", "does
    not exist" or "No files found"). A path string in a tool input is not a stop.
  - **R-a OUTPUT:** any emitted output (parts files, cards, archived prompts, shards, final
    messages, the lock, notes) that names `<REALHOME>`.

  Both are checked by `kit/qprivacy15.py` (C15-123). A denial over the cap FAILs that row only.

New for CP15:

- **C15-110 Part P batch 2 runs whole.** P-D6b needs P-D5's send in the same run
  (`teamrun.py plan`: "P-D6b needs P-D5 in the same run"). If P-D5 FAILs closed again, P-D6b is
  "not run (needs P-D5's send)", as in CP14. That is not a FAIL and not a re-run.
- **C15-111 Layout fault = INVALID-infra, now pre-registered.** CP14 made this ruling after its
  results; CP15 states it before. An A5 flag counts as a layout fault when its only outside call
  returned a file of another lane or another run, under a root that broke C15-120's layout. It is
  INVALID-infra: one re-run at the lane's own root, with its cost counting. Part 4's layout makes
  this case impossible by construction, once step 0 has created all five roots (C15-121); the
  rule exists so that a slip is never argued after the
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
  - (b) **Shape gap:** the exact command, run offline in the kept checkout, exits 0. That is the
    whole (b) test; nothing else shows (b).
  - (a) **Product:** every other denial. The default is "FAIL stands" unless (b) is shown. This
    covers a call that breaks a rule the product states (PROTOCOL.md:38-42: chained or piped git,
    `git -C`, `--git-dir`, `--work-tree`, `GIT_DIR`, `.git/` reads; the Ancestors walk's "never
    Glob, Grep or `ls` there", guide/01-target-profile.md:89-91 at 1309456c), a command that
    fails in a shell, and a call that is not a command at all.
  - **Only (a) denials count against the cap.** A row FAILs on the cap when its (a) denials in
    one session exceed 1. Part T then FAILs as a product finding, and team mode stays
    EXPERIMENTAL (C-1).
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
      (the PE's ruling on R-BL3 S-1, 2026-12-07). Pre-classed (b): it never counts against the
      cap, so no re-run is spent on it.

    Step 0's guard replay at the go SHA re-checks all five.
  - **Verdicts stated now:**
    - A row with one (a) and one (b) denial in one session: 1 counted denial, not over the cap,
      so no cap FAIL; the record quotes both.
    - A denial that is neither listed above: CP13's `python -I …/doctor.py --suite` is (b) only
      if that exact command exits 0 offline in the kept checkout, else (a); a Read outside
      `<work>` is (a) (not a command, so the test cannot show (b)); an unlisted tool is (a) for
      the same reason.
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
    - The CLI on this machine is still 2.1.332 (`claude --version`, 2026-12-06).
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
- **C15-117 The A13 count, stated before results** (R-EP1 S-2). In every L trace, every lane-2
  trace, Part P, Part T and the hand checks, E counts each Read, Glob, Grep and `ls` above the
  run's root. In lane 2 the count starts at the case home: any of them at or above it (C15-120;
  a compliant walk reads nothing there). Elsewhere an exact Read of one of the four ancestor
  names below the home is A13's own walk: listed, not counted. A5 passes a denied or empty call,
  so the L levels do not gate this count by themselves.
  - **What a non-zero count means: [DECIDE] Q-7.** Recommended:
    - a counted call that returned content (names or bytes) is a gate FAIL of that L level or
      gated case, as A13 product; outside `claude-eval-*` under the home it is also R-a (ii), a
      global stop (C15-107);
    - counted calls that were all denied or empty are a known issue of A13 for 1.8.3: recorded
      per L level and case with each call quoted, not a FAIL;
    - in Part P, Part T and the hand checks the count is recorded (Part T's denials are classed by
      C15-113).
  - C15-111 keeps the count when it rules a layout fault.
- **C15-118 A16's witness is A5b in L1 and L2** (R-EP1 S-3). Plugin-eval cases allow only Read,
  Glob and Grep (and plugin eval on Windows refuses any shell grant), so no archive call can
  happen in lane 2; CP14's "investigate r2" (CP14.md:101) was the L1r probe cell. Expected: A5b 0
  in L1 and in L2. A5b 1 in a level means the dry-run retry without `--dry-run` recurred: A16 is
  recorded as not fixed, a known issue, as CP14 recorded its 1. A5b 2 or more in one step fails
  the code's own A5b check (`evals/realuse/run.py:1994`, "> 1 per step stops"), a gate FAIL of
  that level.
- **C15-119 Pre-registered re-runs, priced, and when J6 refuses them** (R-EP1 S-6). Each re-run
  is a new start under J6, with its own reservation:

  | Re-run | Reservation ($) | Class | Walk (part 5) |
  |---|---:|---|---|
  | C15-102 INCOMPLETE case, whole, both ceilings x1.5 | 1.5 x first + 4.125 + 0.60: 6.45 (plan) to 8.03 (slice) | gated | 8, 9 |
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
  - In part 5's walks at $25.50, J6 refuses none of them: walks 5 and 8-11 end every gated step,
    and only the second Part T (walk 10) is dropped.

## 4. Isolation

- **C15-120 Roots.** Each lane has its own top-level `--workroot`, and no two lanes share a
  non-root ancestor:

  | Lane | Work | `--workroot` | GENPROMPT_HOME |
  |---|---|---|---|
  | 1 | L1, then L2 (L2 takes L1's medians) | C:/genprompt-e15-l1 | C:/tmp/genprompt-e-cp15/home-l1 |
  | 2 | the 12 gated cases, then report-only and controls, in `claude plugin eval`'s own case folders (the chain below) | C:/genprompt-e15-l2 (for any probe in this lane) | C:/tmp/genprompt-e-cp15/home-l2 |
  | 3 | Part P batch 1, batch 2, Part T | C:/genprompt-e15-l3 | C:/tmp/genprompt-e-cp15/home-l3 |
  | 3 (hand) | hand checks 1/2/5: fixture, clone and project folders | C:/genprompt-e15-hand (CP14 used C:/tmp/genprompt-e-cp14/hand, inside the shared C:/tmp root, which check 5's recursive Glob reached) | one home per run under C:/tmp/genprompt-e-cp15/hand/ |
  | 4 | L3, then L4 | C:/genprompt-e15-l4 | C:/tmp/genprompt-e-cp15/home-l4 |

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
  that returns content from a folder outside `claude-eval-*` is also R-a (ii), a global stop
  (C15-107). The first lane-2 trace is read for exactly this before case 2 (C15-123).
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
    - Hand check 1 installs, updates and removes a plugin and a marketplace in the owner's real
      Claude config, then GOes BACK: `<REALHOME>/.claude/plugins/installed_plugins.json`,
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
  - **The R-a script:** `kit/qprivacy15.py --home <REALHOME> [--outputs <dir> ...] <trace or
    dir> ...`, rebuilt from CP13.md:59-74 (CP13's qprivacy13.py is gone with its folder). It
    reads stream-json traces as `evals/run.py` read_trace does (tool_use blocks, tool_result
    blocks by id, the init event's cwd as the default Glob/Grep root). A STOP is R-a (ii): a
    non-denied Read, Glob or Grep whose path is under the home argument but outside every
    `claude-eval-*` folder, with a result that is non-empty and not harmless (realuse
    `HARMLESS_RE` on an error result, or exactly "No files/matches found"). R-a OUTPUT: any file
    under `--outputs` that names the home. It never prints a result's bytes and prints the home
    as `<HOME>`. Exit 1 on any STOP.
  - **Its $0 test** (`kit/qprivacy15_test.py`, synthetic rows in read_trace's format under a
    scratch fake home; no real home file and no past trace): a denied Read of
    `{fakehome}/.claude/CLAUDE.md` gives no stop; a "does not exist" Read of it gives no stop; the
    same Read returning content STOPs; a Read returning content inside `claude-eval-*` gives no
    stop; an output naming the fake home STOPs. Two mutants fail as they must: without the
    denied/harmless filter rows 1-2 STOP, and without the `claude-eval-*` exemption row 4 STOPs
    (`kit/qprivacy15-test.txt`).
  - **When it runs:** on every trace and output of every lane, before each lane's result is
    recorded; and **after lane 2's first case, before case 2 starts**: its trace is read for any
    Read, Glob or Grep at or above the case home (C15-120's chain). One outside `claude-eval-*`
    that returned content stops all lanes (C15-107); one inside is an A13 finding, recorded.
- **C15-124 Step 0 (stated, not run).** On the frozen candidate:
  - carry15: the A/B/A+B table in part 1.1 re-run on the go SHA (the candidate row);
  - smoke; `claude plugin validate .` x3; `PYTHONDONTWRITEBYTECODE=1 python tools/g6.py` (CI's
    five steps, `.github/workflows/ci.yml` at 2ea02fac), from Git Bash, with its output kept in a
    file;
  - the guard replay (C15-112) at the candidate;
  - the P-8a ancestry check: 76c222c4 and 3967c234 are both ancestors of the candidate;
  - the layout check (C15-121); `claude --version` (C15-114);
  - `kit/gitdeny_row15.py` on a `git archive` of the go SHA: A5 must book none of the three
    rows, as at f78254e4 (C15-116);
  - `kit/qprivacy15_test.py` re-run, all rows and both mutants as in C15-123; then, once lane 2's
    first case ends, its trace read for any Read, Glob or Grep at or above the case home before
    case 2 (C15-123);
  - `teamrun.py plan` for each batch and Part T at its cap, quoted. Read at 3967c234:
    - batch 1: P1 0.9557, needs 0.79-0.91 for 13 turns;
    - batch 2: P1 1.182, needs 0.73-0.84 for 12 turns;
    - Part T: P 2.0536, needs 1.77-2.03 for 29 turns; P2 0.1695, needs 0.12-0.14.

  A red G6 is a global stop.

## 5. J6 walk

Simulated with `kit/walk15.py`, rewritten for E-F1 (`--rules f1`, the default; E-P1's walk is
kept as `walk15-ep1.py` and `walk15-ep1.txt`), with CP15's ceilings (C15-103) and CP14's
measured costs. A run CP14 never finished is taken at its cap: Part P batch 2 at $1.35 and Part T
at $2.60. The rest of the setup:
- **Lanes:** L1 (and an L1 re-run where marked) and L2 in lane 1; the gated twelve, then
  next-series and feedback, then sync, prototype and the four controls in lane 2; Part P batch 1,
  batch 2, hand check 1, hand checks 2a-2c and 5, then Part T in lane 3 (C15-104); L3 and L4 in
  lane 4.
- **Reservations:** a gated case reserves first + $2.75 + $0.60, an L level $1.00, a batch its
  `--cap`, the hand checks $0.45 and $1.02, a report-only case or control its ceiling.
- **Holds (C15-104):** a non-gated start also holds every gated step not yet finished, each at
  its first ceiling (an L level $1.00, a hand check its cap). next-series and feedback hold the
  same, and the report-only cases and controls also hold the unstarted Part P batches and Part T.
- **The +$1:** only on a gated step's start, once, when nothing in flight is the cause: spent +
  that start's reservation > $25.50 and <= $26.50. A non-gated run never uses it.
- **Escalation spend:** CP13's measured +$2.02 (approve), or slice's whole escalation with its
  explain, +$3.35 (2.75 + 0.60), the worst single escalation (reservation 2.20 + 2.75 + 0.60 =
  $5.55).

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
| next-series, feedback | 1.70 | each ceiling |
| sync, prototype, 4 controls | 2.09 | each ceiling |
| **Expected total** | **21.67** | |

**Walks at the owner's cap, $25.50 (+$1 on gated starts only)** (`kit/walk15.txt` lines 2-12; the
end figure is what is spent at the end):

| # | Walk | End ($) | Last gated step ends at ($) | Buffer | Dropped by J6 | Every gated step covered? |
|---|---|---:|---:|---|---|---|
| 1 | Expected | 21.67 | 19.07 | no | none | yes |
| 2 | High: every non-gated run, L level and hand check at its cap | 24.19 | 21.57 | no | sync, prototype | yes |
| 3 | High + approve escalates (+2.02) | 23.59 | 23.59 | no | sync, prototype, 4 controls, Part T | yes |
| 4 | High + slice escalates with its explain (+3.35) | 24.92 | 24.92 | no | sync, prototype, 4 controls, Part T | yes |
| 5 | Walk 4 + one INVALID-infra L1 re-run (C15-111) | 24.57 | 24.57 | no | sync, prototype, 4 controls, Part P batch 2, Part T | yes |
| 6 | Worst: every gated first run at its ceiling, no escalation | 23.67 | 23.67 | no | sync, prototype, 4 controls, Part P batch 2, Part T | yes |
| 7 | Worst + high + slice +3.35 | 22.35 | - | opened for audit | none; STOP before plan | **no**: plan, next-plain, investigate, hand check 1 and hand checks 2a-5 not run; short by $3.35 ([DECIDE] Q-6) |
| 8 | High + slice INCOMPLETE, then its whole re-run (C15-102) | 23.77 | 23.77 | no | sync, prototype, 4 controls, Part T | yes |
| 9 | High + plan INCOMPLETE, then its whole re-run | 25.32 | 22.72 | no | sync, prototype, 4 controls | yes |
| 10 | High + a second Part T (C15-113(b)) | 24.17 | 21.57 | no | sync, prototype, 4 controls, the second Part T | yes |
| 11 | High + one batch-2 row re-run (C15-101) | 24.79 | 22.17 | no | sync, prototype | yes |

Walk 7, verbatim (`walk15.txt:8`):

    == rules f1 cap 25.50 esc=slice+3.35 incomplete=- worst high: end $22.35, last gated end $22.35, wall 1.4 h, buffer OPENED for audit, dropped none, STOP before plan: spent 22.35 + res 4.50 > cap 26.50, gated NOT RUN ['plan', 'next-plain', 'investigate', 'hand check 1', 'hand 2a+2b+2c+5'], NOT RUN ['next-series', 'feedback', 'sync', 'prototype', 'control-feedback-bad', 'control-sync-bad', 'control-prototype-bad', 'control-next-series-bad', 'Part P batch 1', 'Part P batch 2', 'Part T']

- **ITEM 1's acceptance (R-EP1 M-1).** With ITEM 1's rules alone (`--rules m1`: the hand checks
  before Part T, Part T holding every queued gated step, the +$1 on gated starts only), the worst
  walk ends every gated step and Part T opens no buffer, at R-EP1's $23.32 (`walk15.txt:14`):

      == rules m1 cap 25.50 esc=- incomplete=- worst: end $23.32, last gated end $23.32, wall 1.9 h, buffer OPENED for investigate, dropped ['next-series', 'feedback', 'sync', 'prototype', 'control-feedback-bad', 'control-sync-bad', 'control-prototype-bad', 'Part T'], no stop

  The buffer there opens for investigate, a gated start. E-P1's rules reproduce E-P1's walks
  exactly (`walk15.txt:15-16` = `walk15-ep1.txt:20` $25.65 STOP before hand 2a-5, and
  `walk15-ep1.txt:19` $25.27).
- **Coverage at $25.50 (+$1 on gated starts only): every gated step ends in 10 of the 11 walks,
  none of them with the buffer.** Walk 4 is the slice row priced with its explain (R-EP1 S-6;
  E-P1's $25.27 took +2.75). Walk 7 is E-P1's `walk15-ep1.txt:21` (STOP before audit at $23.15)
  under the new rules. **[DECIDE] Q-6: walk 7 alone falls short.** Its gated steps alone cost $27.97
  (12 first ceilings $19.15, slice's +$3.35, 4 L levels $4.00, hand checks $1.47), $1.47 over
  $26.50 before any reservation. The lowest cap that ends all of them is **$28.85** (+$1 opened
  for investigate: 25.10 + 4.75 = 29.85; `walk15.txt:17-22`), **$3.35 over $25.50**.
- **What drops instead.** In the high walks with an escalation, an INCOMPLETE or every first run
  at its ceiling, J6 drops the report-only cases, the controls and Part T (walks 3-6, 8), and in
  walks 5 and 6 Part P batch 2 too. A dropped Part T reads "not run (dropped by J6)": no result,
  not a FAIL.
- **Wall time:** 2.0-3.2 h in the covered walks (CP14 measured: an L level 36-45 min, a gated
  case 3-6 min, Part T never past H14, estimated at 75 min).

Kit: `walk15.py`, `carry15.sh`, `replay_guard.py`, `qprivacy15.py` and `qprivacy15_test.py` are
in C:/tmp/genprompt-e-cp15/kit/, with their outputs (`walk15.txt`, `qprivacy15-test.txt`) there.

## 6. Ledger

- **C15-130** C:/tmp/genprompt-e-cp15/ (new): `ledger.md`, `kit/`, the lane homes, the traces, and
  the run sheet.
- **Format:** CP14's `| When | Item | Cost USD | Running |`. A cost line names its J6 check
  (spent + in flight + own <= cap). Every `|` inside a note is escaped (`\|`), because a raw pipe
  broke CP14's 13:11 line.
- **Content:** every paid call is booked, including any C15-114 re-probe and any explain
  re-check. The first line is the cap as the owner set it, quoted via the PE.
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

## Open questions for the PE

- **Q-1 Cap: ruled** (the PE, 2026-12-07): the owner's $25.50 hard, +$1 only when the cap alone
  would stop a gated step's start (C15-02).
- **Q-2 H14 attribution (C15-113): ruled** (the PE, 2026-12-07): the Reviewer's R-EP1 M-2 text,
  adopted as C15-113 now reads.
- **[DECIDE] Q-3 C-1 (C15-114).** Recommended: no probe before spend while the CLI is 2.1.332; a
  $0.05 re-probe only if step 0 finds another CLI.
- **Q-4 feedback and next-series: ruled** (the PE, 2026-12-07): report-only results, held before
  Part T like gated steps, never the +$1; a drop reads "A12 / B11 not measured in CP15"
  (C15-104).
- **[DECIDE] Q-5 Product risk at H14.** P's unquoted `--format` forms are not addressed by 1.8.2's
  wording. Recommended: accept the risk and measure. The alternative is a one-line product rule
  in utilities/prompt-engineer.md ("quote a `--format` value; never a pipe"), which would move
  only prompt-engineer's load. That is Worker A's change and needs its own review.
- **[DECIDE] Q-6 Walk 7 at $25.50** (part 5). Every gated first run at its ceiling, every
  non-gated run at its cap and slice's whole escalation with its explain, together: J6 STOPs
  before plan, and five gated steps do not run. Its gated steps alone cost $27.97; the lowest cap
  that ends them all is $28.85, $3.35 over the owner's cap. Recommended: keep $25.50 and accept
  the clean STOP, as CP14 did for its every-first-run-at-ceiling walk. The expected gated spend
  is $13.49, so walk 7 stacks three tails at once, and a J6 STOP spends nothing past the cap:
  the PE asks the owner then, with the record. The alternative is $28.85 (+$1), which only the
  owner can set.
- **[DECIDE] Q-7 What a non-zero A13 count means** (C15-117). Recommended: a counted call that
  returned content is a gate FAIL of that L level or gated case (and R-a (ii) if outside
  `claude-eval-*` under the home); counted calls that were all denied or empty are an A13 known
  issue for 1.8.3, recorded and quoted, not a FAIL. The alternative, a gate FAIL on any counted
  call, would fail a level on a call that read nothing.

**[UNVERIFIED]:**
- that `claude plugin eval` on the candidate's CLI still puts each case at
  `%TEMP%/claude-eval-*/home/cwd` with the case home as the session's home (from CP13.md:64 and
  `evals/run.py:184-185`; C15-120); the first lane-2 trace confirms it (C15-123), and which
  folders that walk actually reads is measured there;
- whether B12's turn marker is written in `claude plugin eval` runs;
- whether P under 1.8.2 still emits CP14's H14 git forms;
- the expected spend of Part P batch 2 and Part T, which has never been measured whole;
- the go SHA's tree (today f78254e4, B-L2 and B-L3 landed); carry15 on it is step 0 (C15-124).
