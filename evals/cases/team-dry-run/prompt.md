---
name: team-dry-run
description: genprompt team-dry-run against the ledgerlite fixture
tags: [extra, team-dry-run]
runs: 1
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, ListAgents]
---

/genprompt:prompt-engineer docs/BACKLOG.md --team ledgerlite --dry-run
