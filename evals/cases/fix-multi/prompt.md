---
name: fix-multi
description: genprompt fix-multi against the ledgerlite fixture
tags: [extra, fix-multi]
runs: 1
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep]
---

/genprompt:fix two confirmed defects in src/invoice.js: (1) `npm start -- examples/sample.json` prints TOTAL 40.50 EUR, but 2x12.50 + 40.00 + 5.00 = 70.00 minus 10% is 63.00 EUR; (2) lineTotal accepts a unitCents that is not an integer: lineTotal({qty: 2, unitCents: 0.1}) returns 0.2, which formatCents prints as "0.0.2 EUR" --go --dry-run
