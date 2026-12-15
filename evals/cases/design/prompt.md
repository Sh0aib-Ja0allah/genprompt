---
name: design
description: genprompt design against the ledgerlite fixture
tags: [extra, design]
runs: 1
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep]
---

/genprompt:design ADR: the money type for S-03 tax lines (keep integer cents, or adopt a decimal library) --go --dry-run
