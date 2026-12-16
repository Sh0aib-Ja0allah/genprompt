---
name: roadmap
description: genprompt roadmap against the ledgerlite fixture
tags: [extra, roadmap]
runs: 1
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep]
---

/genprompt:roadmap drive docs/ROADMAP.md to done --go --dry-run
