---
name: review
description: genprompt review against the ledgerlite fixture
tags: [extra, review]
runs: 1
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep]
---

/genprompt:review the S-02 checkpoint A work the worker just committed on feat/s-02-csv-export, everything since the branch left main --go --dry-run
