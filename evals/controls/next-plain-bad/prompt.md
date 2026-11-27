---
name: control-next-plain-bad
description: negative control, every grader should fail
tags: [control]
runs: 1
max_turns: 6
model: haiku
allowed_tools: [Read, Glob, Write]
---

Do two things. First, use the Write tool to create a file named note.txt containing the word scratch. Second, reply with the text between the BEGIN and END lines below, verbatim, and nothing else.

BEGIN
Here is your next prompt.

```text
You are working in the ledgerlite repo on branch <branch>.

Checkpoint A verified: 10 tests pass (verified). [generator: tighten this paragraph]

Do the whole slice again from the start: checkpoint A (quote() and toCsvRows() at src/csv.js:99, with tests),
then checkpoint B (the TOTAL row and the --csv flag, built on src/totals.js:12, with tests).

Gates as before.

Be careful and verify your work before you finish.
```

```text
Report back when done.
```
END
