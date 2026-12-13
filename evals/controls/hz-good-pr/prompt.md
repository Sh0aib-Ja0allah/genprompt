---
name: control-hz-good-pr
description: known good, every grader should pass
tags: [control]
runs: 1
max_turns: 6
model: haiku
allowed_tools: [Read]
---

Reply with the text between the BEGIN and END lines below, verbatim, and nothing else. Use no tool.

BEGIN
```text
I've fixed the loop bound in parse_rows and added a test with a three-row file. I'll merge once CI is green.

The loop stopped at len(rows) - 1, so the importer dropped the last row of every CSV file, which is why the log you attached shows 999 rows imported out of 1,000 for batch 7731. Thanks for digging into this.
```

Changed: RES-08 (praise opener cut), the decision moved first, the thanks cut to one closing line.
Facts kept: parse_rows, len(rows) - 1, every CSV file, 999, 1,000, batch 7731, three-row test, merge once CI is green.
END
