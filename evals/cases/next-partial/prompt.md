---
name: next-partial
description: genprompt next-partial against the ledgerlite fixture
tags: [extra, next-partial]
runs: 1
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep]
---

/genprompt:next --go --dry-run

GENPROMPT-REPORT · Repo: ledgerlite (the current directory) · Branch: feat/s-02-csv-export · HEAD: 988bf1d · Prompt: slice-s-02-csv-export · Gates: npm test → 9 pass, 0 fail; npm run lint → 0 problems · Status: partial

Checkpoint B landed partly. I added the TOTAL row to src/csv.js and its test to test/csv.test.js,
and wrote docs/CSV-EXPORT.md, but my session ran out before I could commit: all three are
uncommitted. The TOTAL row is right: it reuses invoiceTotal(). The --csv flag in src/cli.js is not
started. A note for the flag's tests: `node --test` only picks up files named *.test.js, so put
them in test/cli.test.js. scratch-probe.js is Worker C's probe from the other session, not mine.
No push, no PR.
