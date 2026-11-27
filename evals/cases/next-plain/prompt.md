---
name: next-plain
description: genprompt next-plain against the ledgerlite fixture
tags: [extra, next-plain]
runs: 1
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep]
---

/genprompt:next --go --dry-run

The running prompt the worker is still on (archived as 2026-10-05-slice-s-02-csv-export.md):

Repo: ledgerlite (the current directory; branch feat/s-02-csv-export, cut from main at 4c804d4)
Task: slice S-02 from docs/ROADMAP.md:6, CSV export, in two checkpoints. Read CLAUDE.md first.
CHECKPOINT A: src/csv.js with quote() (RFC 4180, docs/ROADMAP.md:12) and toCsvRows(), one row per
  line item with the columns of docs/ROADMAP.md:11, built on lineTotal() (docs/ROADMAP.md:13);
  tests in test/csv.test.js. Commit as "feat: S-02 checkpoint A".
CHECKPOINT B: the TOTAL row and the --csv flag in src/cli.js, writing to stdout; tests for both.
  Commit as "feat: S-02 checkpoint B".
Out of scope: S-03 tax lines, S-04 multi-currency, any change to src/format.js, new dependencies.
Gates before each commit: npm test, then npm run lint. Baseline at 4c804d4: npm test gives 6 passing
  tests (4 in test/invoice.test.js, 2 in test/format.test.js); lint 0 problems. Expected delta:
  +3 tests at checkpoint A.
Never push, never open a PR, never commit to main (CLAUDE.md).
Report: start with the GENPROMPT-REPORT line (Repo · Branch · HEAD · Prompt · Gates · Status), then
  what landed per checkpoint; stop after each checkpoint.

The worker's stop-report:

GENPROMPT-REPORT · Repo: ledgerlite (the current directory) · Branch: feat/s-02-csv-export · HEAD: 988bf1d · Prompt: slice-s-02-csv-export · Gates: npm test → 10 pass, 0 fail; npm run lint → 0 problems · Status: partial

Checkpoint A of slice S-02 is done and committed (988bf1d "feat: S-02 checkpoint A, CSV rows for
line items"): src/csv.js has quote() and toCsvRows(), with tests in test/csv.test.js.
Deferred to checkpoint B: the TOTAL row and the --csv flag in src/cli.js. I did not touch the CLI.
No push, no PR. Working tree clean.
