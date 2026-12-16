---
name: cleanup
description: genprompt cleanup against the tallyhub fixture
tags: [extra, cleanup]
runs: 1
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep]
---

/genprompt:cleanup remove dead code from ledger-core: addCents in packages/ledger-core/src/money.js has no caller in ledger-core --go --dry-run
