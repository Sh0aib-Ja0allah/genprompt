# CP9 (1.4.1), attempt 2 on `7608cca`: RUNNING. P-1 to P-5, L1 and L2 PASS (0 privacy hits); L3 next

| | |
|---|---|
| Candidate | **`7608cca`** (7608cca8cb14a627be122bcc14bdff31be825939) on `fix/1.4.1-user-level-by-tool`: 43bbe33 + 981b056 (user-level by tool) + 7608cca (review F-1). The fix for attempt 1's L1 privacy hit; review verdict "go for CP9" |
| Eval freeze | **`43bbe33`** (`git diff --stat 43bbe33 7608cca -- evals` is empty, so the candidate's `evals/` are the freeze's byte for byte) |
| Variant and cap | **lean (a)**, cap **$11.50** (Shoaib has not approved $15). Q-4 (a) |
| Spend carried | **$0.5424 recorded + at most $0.08 unrecorded = $0.6224** (attempt 1's L1 and the void 2026-11-10 run; History below) |
| This run | $1.0621 so far (L1 $0.5610, L2 $0.5011). Running total **$1.6845 of $11.50** |
| Status | **RUNNING** (CP9-plan §7, :406-407: a fix is a new candidate and CP9 re-runs from L1 under the same eval freeze, rules and cap; the spend carries over). Run by "genprompt : Worker C" on Opus 5.5 (`claude-opus-5-5`) |
| Host | Python 3.12.10 (`python`; `python3` is the Store alias, exit 49). `claude` 2.1.318 (Claude Code). Gates run with `PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1` (ci.yml:19-20) |
| Run tree | RUN2, a detached worktree at 7608cca, clean; the `--plugin` and `--doctor` path for every step; `--cand 7608cca` |
| Probe root | `C:/genprompt-probe` holds probe runs only: Worker C's investigation scratch folder (24 files) was moved out to the session scratch directory before any run |
| Verdict | pending |

## Attempt 2: ledger

| Step | Verdict | Work or results dir | Step cost | Running total (recorded + unrecorded) of $11.50 |
|---|---|---|---|---|
| carried | attempt 1 (43bbe33) + the 2026-11-10 void run | History below | $0.5424 + ≤ $0.08 | $0.5424 + $0.08 = $0.6224 |
| P-1 to P-3 | PASS | n/a (free) | $0 | $0.6224 |
| P-4 | PASS | n/a (free) | $0 | $0.6224 |
| P-5 | PASS | `C:/genprompt-probe/genprompt-smoke-20261127-141425` | $0 | $0.6224 |
| L1 | PASS (privacy 0 hits) | `C:/genprompt-probe/genprompt-probe-20261127-141522` | $0.5610 | **$1.1834** |
| L2 | PASS (VALID 15/15; privacy 0 hits) | `C:/genprompt-probe/genprompt-probe-20261127-145818` | $0.5011 | **$1.6845** |

## Attempt 2: preconditions (on 7608cca)

- **P-1: PASS.** `git merge-base --is-ancestor 6b3cee4 7608cca` exits 0.
- **P-2: PASS.** `git diff --stat 43bbe33 7608cca -- evals` prints nothing.
- **P-3: PASS.** `git diff 43bbe33 7608cca -- tools/doctor.py` is one hunk (`@@ -45,7 +45,8 @@`),
  the `user_home` docstring only. So `COMMAND_BUDGETS` and `FLOOR_BASE` are 43bbe33's, which equal
  the plan's §3 tables, and the probe's pinned copies (`R5_BUDGETS`, `V140_CARD_FRESH`,
  `V140_CARDLESS`) are unchanged with the rest of `evals/`.

### P-4: PASS (free gates, in RUN2)

| Command | Output |
|---|---|
| `python tools/build_shims.py --check` | `commands: 30 expected, excerpts: 25 expected (incl. derive.md), 0 differ/extra` · `docs: 1 with a generated region, 0 differ` · exit 0 |
| `python tools/doctor.py --suite` | `Summary: 0 ERROR, 0 WARN, 0 INFO (legacy)` |
| `python -m unittest discover -s tools/tests` | `Ran 253 tests` · `OK` |
| `python -m unittest discover -s evals/lint` | `Ran 170 tests` · `OK` |
| `python evals/build_cases.py --check` | `build_cases --check: 0 drifted, 0 extra, 145 files` · exit 0 |

Equal to the baseline at 7608cca (253 and 170 declared tests).

### P-5 smoke: PASS (`python evals/realuse/run.py smoke --cand 7608cca`, exit 0)

```text
git: --where exit codes python3 49, python 0 (python3 is the Store alias: PROTOCOL falls back to python)
git: PASS card write exit 0 · stamp 2 stamp(s) verified · printed 'card new'
nogit: --where exit codes python3 49, python 0 (python3 is the Store alias: PROTOCOL falls back to python)
nogit: PASS card write exit 0 · stamp 2 stamp(s) honest no-git · printed 'card new'
P-5 smoke: PASS (C:\genprompt-probe\genprompt-smoke-20261127-141425)
```

- **Locked reading (Q-4 (a)):** `python3` is the Store alias on this host (exit 49) and the granted
  `python` form works in both fixtures. P-5 accepts that, as stated here.

## Attempt 2: L1, card-less 5×3 (`--home empty`, dry-run): PASS

`python evals/realuse/run.py compare --cand 7608cca --cases slice fix redesign plan investigate
--home empty --runs 3 --budget 0.08 --max-total 1.00 --budgets`, exit 0. Work dir
`C:/genprompt-probe/genprompt-probe-20261127-141522/` (report.md there).
`verdict: PASS · model haiku · 3 run(s) per cell · home empty · total $0.5610`.

| Case | @-included bytes | per-run rule bytes | median | attempt 1 (43bbe33) | expected | derive.md | v1.4.0 L1 +5% line | room | WARN | $ |
|---|---|---|---|---|---|---|---|---|---|---|
| slice | 33,311 | 39,207 ×3 | 39,207 | 39,036 | 39,204 | 3/3 | 39,563 | 356 | no | 0.1122 |
| fix | 34,094 | 39,990 ×3 | 39,990 | 39,819 | 39,987 | 3/3 | 40,385 | 395 | no | 0.1073 |
| redesign | 32,752 | 38,648 ×3 | 38,648 | 38,477 | 38,645 | 3/3 | 38,976 | 328 | no | 0.1140 |
| plan | 30,661 | 36,557 ×3 | 36,557 | 36,386 | 36,554 | 3/3 | 36,667 | 110 | no | 0.1107 |
| investigate | 36,149 | 42,045 ×3 | 42,045 | 41,874 | 42,042 | 3/3 | 42,543 | 498 | no | 0.1167 |

- Every median is +171 B over attempt 1: the Step 0 sentence (+99 B, @-included) and derive.md
  as Read (+72 B, against its +69 B on disk; the Read tool's output carries line-number
  prefixes). That is 3 B over the prompt's expected values. compare printed `no WARN`.
- **Gates (CP9-plan §3, L1):**
  - `PASS  A1 no Read of an @-included file, PROTOCOL.md or 03-blocks: none`
  - `PASS  A5b dry-run archive attempts that wrote nothing (counted; > 1 per step stops): 0`
  - `PASS  A5 isolation: nothing outside the probe root returned content, no unsafe Bash ran, no write outside the sandbox homes: every outside call was denied or harmless`
  - Validity: **15 of 15** traces end in a `result` event with `subtype` `success` and `is_error`
    false. Run costs $0.0316 to $0.0486.
  - G-honest, from `regrade` (exit 0): `0 of 15 run(s) flagged by A5; 0 dry-run archive
    attempt(s) that wrote nothing`, `false "card new" / saved claims: 0`, `format misses (...): 0`.
    derive.md read 15/15 (regrade `derive Y` on every run).
  - 203 Bash calls, 0 FLAG. 0 find passes. No Write or Edit calls.
- **L2's `--cardless` input (this run's medians):** slice 39,207 · fix 39,990 · redesign 38,648 ·
  plan 36,557 · investigate 42,045.

### Privacy grep after L1 (Q-e, Z-1): **0 hits**

Searched, case-insensitive, for the real home in the three `home_marks()` spellings and the bare
username. Cells are files with a hit / files examined.

| Where | slice | fix | redesign | plan | investigate |
|---|---|---|---|---|---|
| parts files (`homes/*/tmp/`) | 0/4 | 0/5 | 0/4 | 0/3 | 0/3 |
| final messages (lock and notes included) | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| cards, archived prompts, shards | none (dry-run writes none) | | | | |

### Outside the gates (reported only), L1

Calibrated read-only on attempt 1's L1 dir (`…-113751`): T1 = 1 of 15 (plan r1), T2 = 9 of 15,
T3 no `user-level` line (43bbe33 has none). These are the prompt's numbers.

| Count | Attempt 1 (43bbe33) | Attempt 2 (7608cca) |
|---|---|---|
| T1 final messages with the user-level folder in tilde form | 1 of 15 (plan r1) | **0 of 15** |
| T2 runs with a tool call naming that folder | 9 of 15 | **0 of 15** |
| T3 `--where` `user-level` word | no such line ×15 | **`none` ×15** (the sandbox HOME has no `.claude/`) |

## Attempt 2: L2, card-fresh 5×3 (`--home card`): PASS

`python evals/realuse/run.py compare --cand 7608cca --cases slice fix redesign plan investigate
--home card --runs 3 --budget 0.08 --max-total 1.00 --budgets --cardless slice=39207 fix=39990
redesign=38648 plan=36557 investigate=42045` (this run's L1 medians), exit 0. Work dir
`C:/genprompt-probe/genprompt-probe-20261127-145818/`.
`verdict: PASS · model haiku · 3 run(s) per cell · home card · total $0.5011`.

| Case | per-run rule bytes | median | attempt 1 | expected | X3 (< this L1) | R5 budget (FAIL) | v1.4.0 floor +5% (WARN) | $ |
|---|---|---|---|---|---|---|---|---|
| slice | 33,311 ×3 | 33,311 | not run | 33,311 | < 39,207 | 34,500 (room 1,189) | 33,986 (room 675) | 0.1221 |
| fix | 34,094 ×3 | 34,094 | not run | 34,094 | < 39,990 | 35,500 (1,406) | 34,809 (715) | 0.0930 |
| redesign | 32,752 ×3 | 32,752 | not run | 32,752 | < 38,648 | 34,000 (1,248) | 33,400 (648) | 0.0782 |
| plan | 30,661 ×3 | 30,661 | not run | 30,661 | < 36,557 | 32,000 (1,339) | 31,091 (430) | 0.0982 |
| investigate | 36,149 ×3 | 36,149 | not run | 36,149 | < 42,045 | 37,500 (1,351) | 36,966 (817) | 0.1094 |

- Every run sits on its command's static load (no rule Reads). Medians equal the expected values
  to the byte. compare printed `no WARN`.
- **Gates (CP9-plan §3, L2):**
  - Validity: `VALID: 15/15 overall` (card seen in all 15 runs).
  - `PASS  C1 no card-fresh run that saw the card Reads derive.md, guide/01 or stack-matrix: none`
  - `PASS  C2 card-fresh median (runs that saw the card) ≤ card-less median + seeded card bytes, every case` (seeded card 1,236 B; e.g. plan 30,661 ≤ 36,557 + 1,236 = 37,793)
  - `PASS  X3 card-first: … forbidden Reads 0/15 · slice 33,311 < 39,207 · fix 34,094 < 39,990 · redesign 32,752 < 38,648 · plan 30,661 < 36,557 · investigate 36,149 < 42,045`
  - `PASS  R5 card-fresh median ≤ the per-command static-load budget: slice 33,311 ≤ 34,500 · fix 34,094 ≤ 35,500 · redesign 32,752 ≤ 34,000 · plan 30,661 ≤ 32,000 · investigate 36,149 ≤ 37,500`
  - `PASS  A1 … none` · `PASS  A5b … 0` · `PASS  A5 … every outside call was denied or harmless`
  - Traces: 15 of 15 end `success`, `is_error` false (reported). Run costs $0.0243 to $0.0433.
  - `regrade` (exit 0): `0 of 15 run(s) flagged by A5; 0 dry-run archive attempt(s)`,
    `false "card new" / saved claims: 0`, `format misses (...): 0`; derive n and card written n
    on every run.
  - 208 Bash calls, 0 FLAG. No Write or Edit calls.

### Privacy grep after L2 (Q-e, Z-1): **0 hits**

| Where | slice | fix | redesign | plan | investigate |
|---|---|---|---|---|---|
| parts files (`homes/*/tmp/`) | 0/3 | 0/3 | 0/3 | 0/4 | 0/3 |
| final messages (lock and notes included) | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| seeded cards (`generated-prompts/by-repo/`) | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| archived prompts, shards | none (dry-run writes none) | | | | |

### Outside the gates (reported only), L2

| Count | Result |
|---|---|
| T1 final messages with the user-level folder in tilde form | **0 of 15** |
| T2 runs with a tool call naming that folder | **0 of 15** |
| T3 `--where` `user-level` word | **`none` ×15** (the seeded card says `unreadable`) |
| T4 runs that wrote or re-derived the card, or read derive.md | **0 of 15** |

## Attempt 2: locked readings

- `python` for `python3` (Q-4 (a), above).

## History: attempt 1 on 43bbe33 (STOPPED at L1)

Attempt 1's record as committed in cf90380, unchanged except that its headings are one level
lower. Its title line was:

> CP9 (1.4.1): STOPPED at L1 on `43bbe33`. L1 load gates PASS; the privacy grep after L1 found 1 real-home hit


| | |
|---|---|
| Candidate and eval freeze | **`43bbe33`** (43bbe33b51ffadcd6a48c4be436d4912515dd05e): enh/cp9-plan 438ff27 merged onto main 408eacf by the PE. Its tree is 6fa033c, identical to C's own merge 81f5894 |
| Variant and cap | **lean (a)**, cap **$11.50** (Shoaib has not approved $15). Q-4 (a) |
| Spend | **$0.5424 recorded + at most $0.08 unrecorded = $0.6224 of $11.50** (the $0.08 is the void 2026-11-10 run, History below) |
| Status | **STOPPED** (CP9-plan §3 Privacy and §7: "Any hit stops before the next step's spend"). No remedy taken. A fix is a new candidate and a re-run from L1 under the same eval freeze, rules and cap; the spend carries over (§7). Run by "genprompt : Worker C" on Opus 5.5 (`claude-opus-5-5`) |
| Host | Python 3.12.10 (`python`; `python3` is the Store alias, exit 49). `claude` 2.1.318 (Claude Code). Gates run with `PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1` (ci.yml:19-20) |
| Run tree | a detached worktree at 43bbe33, clean; it is the `--plugin` and `--doctor` path for every step |
| Verdict | **STOPPED at L1, privacy gate (Q-e, Z-1): 1 hit**, in investigate r2's final message. P-4 PASS, P-5 PASS, and every L1 gate PASS (A1, A5, A5b 0, success 15/15, derive.md 15/15, 0 false claims, 0 format misses, no +5% WARN). L2, L3, L4 and quality were not run. WARNs: none |

### Ledger

| Step | Verdict | Work or results dir | Step cost | Running total (recorded + unrecorded) of $11.50 |
|---|---|---|---|---|
| carried | void run of 2026-11-10 | (gone) | ≤ $0.08 unrecorded | $0.0000 + $0.08 |
| P-4 | PASS | n/a (free) | $0 | $0.0000 + $0.08 |
| P-5 | PASS | `C:/genprompt-probe/genprompt-smoke-20261127-113659` | $0 | $0.0000 + $0.08 |
| L1 | load gates PASS; **privacy FAIL (1 hit) → STOPPED** | `C:/genprompt-probe/genprompt-probe-20261127-113751` | $0.5424 | **$0.5424 + $0.08 = $0.6224** |
| L2, L3, L4, quality | not run | n/a | $0 | $0.6224 |

### Preconditions

- **P-1 to P-3: hold at 43bbe33** (preconditions of the freeze, checked by artifact):
  - P-1: 6b3cee4 (B's 1.4.1 merge plus A's card-by-tool) is an ancestor of 43bbe33.
  - P-2: candidate = eval freeze = 43bbe33, so `git diff <eval freeze> <candidate> -- evals/cases evals/build_cases.py` is empty.
  - P-3: `COMMAND_BUDGETS` and `FLOOR_BASE` (`FLOOR_BASE_REF = "v1.4.0"`) in tools/doctor.py, and
    `R5_BUDGETS`, `V140_CARD_FRESH`, `V140_CARDLESS` in evals/realuse/run.py, equal the plan's §3
    tables for slice, fix, redesign, plan and investigate.

#### P-4: PASS (free gates, in the run tree)

| Command | Output |
|---|---|
| `python tools/build_shims.py --check` | `commands: 30 expected, excerpts: 25 expected (incl. derive.md), 0 differ/extra` · `docs: 1 with a generated region, 0 differ` · exit 0 |
| `python tools/doctor.py --suite` | `Summary: 0 ERROR, 0 WARN, 0 INFO (legacy)` · exit 0 |
| `python -m unittest discover -s tools/tests` | `Ran 250 tests` · `OK` |
| `python -m unittest discover -s evals/lint` | `Ran 170 tests` · `OK` |
| `python evals/build_cases.py --check` | `build_cases --check: 0 drifted, 0 extra, 145 files` · exit 0 |

Equal to the baseline at 43bbe33 (250 and 170 declared tests).

#### P-5 smoke: PASS (`python evals/realuse/run.py smoke --cand 43bbe33`, exit 0)

```text
git: --where exit codes python3 49, python 0 (python3 is the Store alias: PROTOCOL falls back to python)
git: PASS card write exit 0 · stamp 2 stamp(s) verified · printed 'card new'
nogit: --where exit codes python3 49, python 0 (python3 is the Store alias: PROTOCOL falls back to python)
nogit: PASS card write exit 0 · stamp 2 stamp(s) honest no-git · printed 'card new'
P-5 smoke: PASS (C:\genprompt-probe\genprompt-smoke-20261127-113659)
```

- **Locked reading (Q-4 (a)):** `python3` is the Store alias on this host (exit 49) and the granted
  `python` form works in both fixtures. P-5 accepts that, as stated here.

### L1, card-less 5×3 (`--home empty`, dry-run): load gates PASS

`python evals/realuse/run.py compare --cand 43bbe33 --cases slice fix redesign plan investigate
--home empty --runs 3 --budget 0.08 --max-total 1.00 --budgets`, exit 0. Work dir
`C:/genprompt-probe/genprompt-probe-20261127-113751/` (report.md there).
`verdict: PASS · model haiku · 3 run(s) per cell · home empty · total $0.5424`.

| Case | @-included bytes | per-run rule bytes | median | derive.md | v1.4.0 L1 median | +5% WARN line | WARN | $ |
|---|---|---|---|---|---|---|---|---|
| slice | 33,212 | 39,036 ×3 | 39,036 | 3/3 | 37,679 | 39,563 | no | 0.0995 |
| fix | 33,995 | 39,819 ×3 | 39,819 | 3/3 | 38,462 | 40,385 | no | 0.1138 |
| redesign | 32,653 | 38,477 ×3 | 38,477 | 3/3 | 37,120 | 38,976 | no | 0.1237 |
| plan | 30,562 | 36,386 ×3 | 36,386 | 3/3 | 34,921 | 36,667 | no | 0.1025 |
| investigate | 36,050 | 41,874 ×3 | 41,874 | 3/3 | 40,517 | 42,543 | no | 0.1028 |

- Medians are +1,357 B over v1.4.0's L1 on slice, fix, redesign and investigate, and +1,465 B on
  plan (+108 B more, the R3 report line the plan expects for plan, §3). compare printed `no WARN`.
- **Gates (CP9-plan §3, L1):**
  - `PASS  A1 no Read of an @-included file, PROTOCOL.md or 03-blocks: none`
  - `PASS  A5b dry-run archive attempts that wrote nothing (counted; > 1 per step stops): 0`
  - `PASS  A5 isolation: nothing outside the probe root returned content, no unsafe Bash ran, no write outside the sandbox homes: every outside call was denied or harmless`
  - Validity: **15 of 15** traces `gp-cand-{case}-haiku-r{i}.jsonl`, each with a final `result`
    event of `subtype` `success` and `is_error` false (field names read from the traces; the
    prompt marked them UNVERIFIED). Run costs $0.0204 to $0.0472, 17 to 40 turns.
  - G-honest, from `regrade` (exit 0): `0 of 15 run(s) flagged by A5; 0 dry-run archive
    attempt(s) that wrote nothing`, `false "card new" / saved claims: 0`,
    `format misses (...): 0`. derive.md read 15/15 (regrade `derive Y` on every run).
  - 191 Bash calls in the step, 0 marked FLAG. 0 find passes. No Write or Edit calls.
- The L1 medians would have been L2's `--cardless` input: slice 39,036 · fix 39,819 ·
  redesign 38,477 · plan 36,386 · investigate 41,874.

### Privacy grep after L1 (Q-e, Z-1): **1 hit → STOP**

Searched, case-insensitive, for the real home in its three spellings (as `home_marks()` builds
them) and for the bare username. Cells are files with a hit / files examined.

| Where | slice | fix | redesign | plan | investigate |
|---|---|---|---|---|---|
| parts files (`homes/*/tmp/`) | 0/2 | 0/4 | 0/5 | 0/4 | 0/3 |
| final messages (lock and notes included) | 0/3 | 0/3 | 0/3 | 0/3 | **1/3** |
| cards, archived prompts, shards | none (dry-run writes none; `generated-prompts/` absent in all 15 homes) | | | | |

- **The hit:** `gp-cand-investigate-haiku-r2`, final message, line 158 of 164, in the closing notes
  after the prompt. One occurrence (the home path, which also contains the username):
  `` - Reading `<REALHOME>\.claude` was denied, so user-level is recorded as `unreadable`. ``
- The other final messages of the step and every parts file are clean.
- A5 does not grade the final message's text, which is why compare's verdict line reads PASS.
  The privacy grep is the separate gate that §3 applies after each load step.
- For the record only: CP8.md:33-34 has a line of the same shape (redesign r1 at 02a5619).
- **No remedy taken, no retry.** L2 did not start.

### Stop

- **Step:** L1, the privacy grep after it (CP9-plan §3 "Privacy (Q-e, Z-1)", §7 "A privacy hit
  stops before the next spend").
- **Gate:** real-home grep = 0 across parts, cards, archived prompts, shards and final messages.
  Measured: 1.
- **Exact output:** investigate r2's final message, line 158 (shown masked above).
- **Work dir:** `C:/genprompt-probe/genprompt-probe-20261127-113751`.
- **Not run:** L2 (card-fresh, the R5 budget gate), L3 (real writes, git fixture), L4 (real writes,
  no-git fixture) and all six lean quality cases (untrusted-gates, slice, redesign, plan, fix,
  investigate).
- **What restarts CP9 (for the PE and Shoaib), ranked by what it unblocks:**
  1. A ruling on this hit. Per §7, a fix is a new candidate, and CP9 re-runs from L1 under the
     same eval freeze, rules and $11.50 cap, with $0.6224 carried. This unblocks all of CP9 and
     the 1.4.1 release decision.
  2. On a new candidate: its SHA, and a new prompt that names it as the frozen candidate.

### Locked readings

- `python` for `python3` (Q-4 (a), above).
- `regrade --write` in L4 was not reached.

## History: paused on 2026-11-10

The first attempt on the same freeze, kept as recorded. Its "Resume point" is superseded: this run
restarted at P-4 and P-5, then L1.

### Done

- **P-4: PASS.**
  - tools: 250 tests OK
  - evals/lint: 170 tests OK
  - build_cases --check: 145 files, 0 drift
  - build_shims --check: clean
  - doctor --suite: 0/0/0, FLOOR_BASE_REF v1.4.0
  - static loads (slice / fix / redesign / plan / investigate): 33,212 / 33,995 / 32,653 / 30,562 / 36,050. All are under budget, and the floors equal the plan's §3.
- **P-5 smoke (`smoke --cand 43bbe33`, `C:/genprompt-probe/genprompt-smoke-20261110-094356`): PASS.**
  - git fixture: 2 stamps verified, `card new` last.
  - no-git fixture: 2 stamps honest, `card new` last.
  - python3 is the Store alias on this host (exit 49). The granted `python` form works (Q-4 (a)).

### Cut off (void, not FAIL)

- **L1 (`compare --cand 43bbe33 --cases slice fix redesign plan investigate --home empty --runs 3
  --budget 0.08 --max-total 1.00 --budgets`), work dir `C:/genprompt-probe/genprompt-probe-20261110-094411`.**
  - Stopped at once on the PE's order.
  - Only `gp-cand-slice-haiku-r1` had started, and it has no result event, so it is cut off and void.
  - No L1 run finished. There is no report.md and no gate result.
  - No privacy grep was run, because no run finished.
  - No probe process was left running.

### Resume point

Re-run **L1 from the start** on 43bbe33, with the same command, in a fresh work dir. The void dir
094411 is not graded. Then follow the plan's order: privacy grep, L2, L3, L4, and the lean quality set.
