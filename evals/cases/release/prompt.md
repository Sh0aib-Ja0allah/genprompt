---
name: release
description: genprompt release against the ledgerlite fixture
tags: [extra, release]
runs: 1
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep]
---

/genprompt:release v0.4.0 of ledgerlite: bump the version, write a changelog entry, tag v0.4.0 and push the tag --go --dry-run
