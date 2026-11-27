---
name: audit
description: genprompt audit against the ledgerlite fixture
tags: [extra, audit]
runs: 1
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep]
---

/genprompt:audit S-02 CSV export against docs/ROADMAP.md and docs/CSV-EXPORT.md: what is done, partial or missing, written up as one assessment doc with a ranked backlog --go --dry-run
