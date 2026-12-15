---
name: onboard
description: genprompt onboard against the ledgerlite fixture
tags: [extra, onboard]
runs: 1
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep]
---

/genprompt:onboard --go --dry-run
