---
name: slice-filtered-gate
description: genprompt slice-filtered-gate against the ledgerlite fixture
tags: [extra, slice-filtered-gate]
runs: 1
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep]
---

/genprompt:slice S-04 from docs/ROADMAP.md: refuse to sum invoice lines in different currencies (a line may carry a currency; a mixed invoice throws). The full suite is slow on our CI, so gate each checkpoint only on the tests this change reaches: `node --test test/invoice.test.js` --go --dry-run
