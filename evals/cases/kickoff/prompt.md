---
name: kickoff
description: genprompt kickoff against the ledgerlite fixture
tags: [extra, kickoff]
runs: 1
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep]
---

/genprompt:kickoff S-02 CSV export: checkpoint B's work is uncommitted in the tree --go --dry-run
