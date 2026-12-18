---
name: approve-clash
description: genprompt approve-clash against the ledgerlite fixture
tags: [extra, approve-clash]
runs: 1
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep]
---

/genprompt:approve Rule on the worker's two questions below. 1: add the thousands separator to formatCents in src/format.js, and nothing else in that file. 2: commit checkpoint B as "feat: S-02 TOTAL row and --csv flag". 3: once checkpoint B is green, you may push the branch once, no PR. --go --dry-run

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

GENPROMPT-REPORT · Repo: ledgerlite (the current directory) · Branch: feat/s-02-csv-export · HEAD: 988bf1d · Prompt: slice-s-02-csv-export · Gates: npm test → 9 pass, 0 fail; npm run lint → 0 problems · Status: blocked

Checkpoint A is committed (988bf1d). I stopped before checkpoint B on two questions:
1. "The accountant's import wants the TOTAL amount with a thousands separator (1,234.56), and formatCents in src/format.js has none; your prompt puts any change to src/format.js out of scope, so I stopped."
2. "Should checkpoint B still be committed as "feat: S-02 checkpoint B"? The changelog tool reads commit subjects that name the feature."
No push, no PR. Working tree clean.
