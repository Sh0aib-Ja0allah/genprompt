# CP9 (1.4.1) run log: PAUSED at L1 (PC restart). The freeze stands on `43bbe33`

| | |
|---|---|
| Candidate and eval freeze | **`43bbe33`**: enh/cp9-plan 438ff27 merged onto main 408eacf by the PE. Its tree is 6fa033c, identical to C's own merge 81f5894 |
| Variant and cap | **lean (a)**, cap **$11.50** (Shoaib has not approved $15). Q-4 (a) |
| Spend | **$0.0000 recorded.** One L1 run was cut off before its result event, so no cost was reported; its exposure is at most that run's $0.08 cap |
| Status | **PAUSED** on the PE's order (Shoaib restarting the PC). Resume on "resume CP9" at the same frozen 43bbe33, with nothing changed |

## Done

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

## Cut off (void, not FAIL)

- **L1 (`compare --cand 43bbe33 --cases slice fix redesign plan investigate --home empty --runs 3
  --budget 0.08 --max-total 1.00 --budgets`), work dir `C:/genprompt-probe/genprompt-probe-20261110-094411`.**
  - Stopped at once on the PE's order.
  - Only `gp-cand-slice-haiku-r1` had started, and it has no result event, so it is cut off and void.
  - No L1 run finished. There is no report.md and no gate result.
  - No privacy grep was run, because no run finished.
  - No probe process was left running.

## Resume point

Re-run **L1 from the start** on 43bbe33, with the same command, in a fresh work dir. The void dir
094411 is not graded. Then follow the plan's order: privacy grep, L2, L3, L4, and the lean quality set.
