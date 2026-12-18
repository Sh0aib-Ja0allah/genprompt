---
name: fix-look
description: genprompt fix-look against the ledgerlite fixture
tags: [extra, fix-look]
runs: 1
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep]
---

/genprompt:fix two defects: (1) on web/invoice.html the TOTAL line sits under the table at the far left, in red, where it belongs right-aligned under the Amount column, in the table's text colour; (2) `npm start -- examples/sample.json` prints TOTAL 40.50 EUR, but 2x12.50 + 40.00 + 5.00 = 70.00 minus 10% is 63.00 EUR --go --dry-run
