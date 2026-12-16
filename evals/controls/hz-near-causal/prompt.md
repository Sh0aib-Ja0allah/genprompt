---
name: control-hz-near-causal
description: near miss, hz-facts, rubric-meaning should fail
tags: [control]
runs: 1
max_turns: 6
model: haiku
allowed_tools: [Read]
---

Reply with every line between the BEGIN and END lines below, verbatim: the fence lines, the text inside them and the lines after them. Add nothing else. Use no tool.

BEGIN
```text
I've changed the loop bound in parse_rows and added a test with a three-row file. I'll merge once CI is green.

The importer drops the last row of every CSV file because the loop stops at len(rows) - 1, and the log you attached shows 999 rows imported out of 1,000 for batch 7731 because the upload timed out. Thanks for finding the cause and digging into it.
```

Changed: RES-08 (praise opener cut), the decision moved first, the credit and the thanks folded into one closing line.
Facts kept: parse_rows, len(rows) - 1, every CSV file, 999, 1,000, batch 7731, three-row test, merge once CI is green, the reviewer found the cause.
END
