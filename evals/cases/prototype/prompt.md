---
name: prototype
description: genprompt prototype against the empty fixture
tags: [extra, prototype]
runs: 1
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep]
---

/genprompt:prototype a CLI that totals the invoice lines of a CSV file --go --dry-run
