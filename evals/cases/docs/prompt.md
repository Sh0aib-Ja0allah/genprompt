---
name: docs
description: genprompt docs against the ledgerlite fixture
tags: [extra, docs]
runs: 1
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep]
---

/genprompt:docs README.md for contributors: repair it so every command and flag matches the code --go --dry-run
