---
name: upgrade
description: genprompt upgrade against the ledgerlite fixture
tags: [extra, upgrade]
runs: 1
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep]
---

/genprompt:upgrade raise the Node floor from 18 to 22 (Node 18 is end of life): package.json engines and any code or docs that assume 18 --go --dry-run
