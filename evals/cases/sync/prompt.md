---
name: sync
description: genprompt sync against the ledgerlite fixture
tags: [extra, sync]
runs: 1
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep]
---

/genprompt:sync feat/s-02-csv-export onto main: the merge stopped with a conflict --go --dry-run
