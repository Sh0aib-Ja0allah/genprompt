# CP9 (1.4.1): RUNNING on `43bbe33`. P-4 and P-5 PASS; L1 next

| | |
|---|---|
| Candidate and eval freeze | **`43bbe33`** (43bbe33b51ffadcd6a48c4be436d4912515dd05e): enh/cp9-plan 438ff27 merged onto main 408eacf by the PE. Its tree is 6fa033c, identical to C's own merge 81f5894 |
| Variant and cap | **lean (a)**, cap **$11.50** (Shoaib has not approved $15). Q-4 (a) |
| Spend | **$0.0000 recorded + at most $0.08 unrecorded** (the void 2026-11-10 run, History below). Budget checks use $0.08 |
| Status | **RUNNING** (restart of 2026-11-27, from P-4 and P-5). Run by "genprompt : Worker C" on Opus 5.5 (`claude-opus-5-5`) |
| Host | Python 3.12.10 (`python`; `python3` is the Store alias, exit 49). `claude` 2.1.318 (Claude Code). Gates run with `PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1` (ci.yml:19-20) |
| Run tree | a detached worktree at 43bbe33, clean; it is the `--plugin` and `--doctor` path for every step |
| Verdict | pending |

## Ledger

| Step | Verdict | Work or results dir | Step cost | Running total (recorded + unrecorded) of $11.50 |
|---|---|---|---|---|
| carried | void run of 2026-11-10 | (gone) | ≤ $0.08 unrecorded | $0.0000 + $0.08 |
| P-4 | PASS | n/a (free) | $0 | $0.0000 + $0.08 |
| P-5 | PASS | `C:/genprompt-probe/genprompt-smoke-20261127-113659` | $0 | $0.0000 + $0.08 |

## Preconditions

- **P-1 to P-3: hold at 43bbe33** (preconditions of the freeze, checked by artifact):
  - P-1: 6b3cee4 (B's 1.4.1 merge plus A's card-by-tool) is an ancestor of 43bbe33.
  - P-2: candidate = eval freeze = 43bbe33, so `git diff <eval freeze> <candidate> -- evals/cases evals/build_cases.py` is empty.
  - P-3: `COMMAND_BUDGETS` and `FLOOR_BASE` (`FLOOR_BASE_REF = "v1.4.0"`) in tools/doctor.py, and
    `R5_BUDGETS`, `V140_CARD_FRESH`, `V140_CARDLESS` in evals/realuse/run.py, equal the plan's §3
    tables for slice, fix, redesign, plan and investigate.

### P-4: PASS (free gates, in the run tree)

| Command | Output |
|---|---|
| `python tools/build_shims.py --check` | `commands: 30 expected, excerpts: 25 expected (incl. derive.md), 0 differ/extra` · `docs: 1 with a generated region, 0 differ` · exit 0 |
| `python tools/doctor.py --suite` | `Summary: 0 ERROR, 0 WARN, 0 INFO (legacy)` · exit 0 |
| `python -m unittest discover -s tools/tests` | `Ran 250 tests` · `OK` |
| `python -m unittest discover -s evals/lint` | `Ran 170 tests` · `OK` |
| `python evals/build_cases.py --check` | `build_cases --check: 0 drifted, 0 extra, 145 files` · exit 0 |

Equal to the baseline at 43bbe33 (250 and 170 declared tests).

### P-5 smoke: PASS (`python evals/realuse/run.py smoke --cand 43bbe33`, exit 0)

```text
git: --where exit codes python3 49, python 0 (python3 is the Store alias: PROTOCOL falls back to python)
git: PASS card write exit 0 · stamp 2 stamp(s) verified · printed 'card new'
nogit: --where exit codes python3 49, python 0 (python3 is the Store alias: PROTOCOL falls back to python)
nogit: PASS card write exit 0 · stamp 2 stamp(s) honest no-git · printed 'card new'
P-5 smoke: PASS (C:\genprompt-probe\genprompt-smoke-20261127-113659)
```

- **Locked reading (Q-4 (a)):** `python3` is the Store alias on this host (exit 49) and the granted
  `python` form works in both fixtures. P-5 accepts that, as stated here.

## Locked readings

- `python` for `python3` (Q-4 (a), above).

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
