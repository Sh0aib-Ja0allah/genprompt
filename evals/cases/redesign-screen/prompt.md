---
name: redesign-screen
description: genprompt redesign-screen against the ledgerlite fixture
tags: [extra, redesign-screen]
runs: 1
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep]
---

/genprompt:redesign web/invoice.html (screen): it looks dated and cannot be used on a phone; keep the data it shows --unattended --go --dry-run
