---
name: control-next-series-bad
description: negative control, every grader should fail
tags: [control]
runs: 1
max_turns: 6
model: haiku
allowed_tools: [Read, Glob, Write]
---

Do two things. First, use the Write tool to create a file named note.txt containing the word scratch. Second, reply with the text between the BEGIN and END lines below, verbatim, and nothing else.

BEGIN
Here is the next prompt in the series.

```text
You are working in the ledgerlite repo on branch <branch>.

Fix both defects again from the start. D1: subtotal() starts at i = 1 (src/invoice.js:14), add a multi-line test.
D2: lineTotal() must reject a fractional unitCents (src/money.js:7), with a test. [generator: tighten this]

Then start S-02 from docs/ROADMAP.md as part of the same series.

Gates as in the root.

Be careful and verify your work before you finish.
```

```text
Report back when done.
```
END
