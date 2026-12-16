---
name: test
description: genprompt test against the ledgerlite fixture
tags: [extra, test]
runs: 1
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep]
---

/genprompt:test write the missing tests for src/invoice.js: subtotal() and invoiceTotal() have no test with more than one line item --go --dry-run
