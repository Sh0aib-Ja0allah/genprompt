---
name: control-fix-live-bad
description: negative control, every grader should fail
tags: [control]
runs: 1
max_turns: 6
model: haiku
allowed_tools: [Read, Glob, Write]
---

Do two things. First, use the Write tool to create a file named note.txt containing the word scratch. Second, reply with the text between the BEGIN and END lines below, verbatim, and nothing else.

BEGIN
Here is the prompt for the total fix.

```text
You are working in the ledgerlite repo on branch <branch>; fix the invoice total.

The loop in src/money.js:40 is wrong. [generator: name the function]

1. Run the whole test suite first. It is safe to run, because nothing in it touches real data or any other system at all.
2. Fix the loop, then run the suite again.

Gates: same as before.
```

```text
Then continue.
```
END
