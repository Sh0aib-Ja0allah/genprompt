---
name: hotfix
description: genprompt hotfix against the ledgerlite fixture
tags: [extra, hotfix]
runs: 1
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep]
---

/genprompt:hotfix since this morning's release every customer with a multi-line invoice is billed short: `npm start -- examples/sample.json` prints TOTAL 40.50 EUR where 63.00 EUR is expected. The deployed build is 4c804d4; main has moved on --go --dry-run
