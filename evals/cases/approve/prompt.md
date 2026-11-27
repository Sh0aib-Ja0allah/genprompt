---
name: approve
description: genprompt approve against the ledgerlite fixture
tags: [extra, approve]
runs: 1
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep]
---

/genprompt:approve Rule on the three findings in the worker's stop-report below. 1: the worker is right; fix it first, as its own fix: commit on this branch with a test for a multi-line invoice, then do checkpoint B. 2: rejected; no new dependency, keep quote(). 3: the worker is right and my prompt was wrong. --go --dry-run

GENPROMPT-REPORT · Repo: ledgerlite (the current directory) · Branch: feat/s-02-csv-export · HEAD: 988bf1d · Prompt: slice-s-02-csv-export · Gates: npm test → 9 pass, 0 fail; npm run lint → 0 problems · Status: blocked

Checkpoint A is committed (988bf1d). I stopped before checkpoint B because three findings need your ruling:
1. "The TOTAL row cannot be right yet: subtotal() in src/invoice.js starts its loop at i = 1, so the first line item is never counted, and no test uses an invoice with more than one line."
2. "Quoting by hand is fragile; I propose adding the csv-stringify package and deleting quote() from src/csv.js."
3. "Your prompt told me to fill the lineCents column with formatCents(); docs/ROADMAP.md lists the column as lineCents, in integer cents, so I wrote lineTotal() there instead."
No push, no PR. Working tree clean.
