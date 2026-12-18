---
name: slice-shared-tree
description: genprompt slice-shared-tree against the ledgerlite fixture
tags: [extra, slice-shared-tree]
runs: 1
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep]
---

/genprompt:slice S-04 from docs/ROADMAP.md: refuse to sum invoice lines in different currencies. This working tree is shared: another session is finishing S-02 checkpoint B on this same branch right now, and the uncommitted src/csv.js, test/csv.test.js, docs/CSV-EXPORT.md and scratch-probe.js are its work. Stay on this branch --go --dry-run
