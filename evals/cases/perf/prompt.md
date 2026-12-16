---
name: perf
description: genprompt perf against the ledgerlite fixture
tags: [extra, perf]
runs: 1
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep]
---

/genprompt:perf `npm start` on an invoice with 10,000 lines feels slow; make the TOTAL faster without changing the output --go --dry-run
