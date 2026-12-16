---
name: security
description: genprompt security against the ledgerlite fixture
tags: [extra, security]
runs: 1
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep]
---

/genprompt:security review the CLI's input handling: ledgerlite reads whatever invoice JSON path it is given and trusts its fields (src/cli.js) --go --dry-run
