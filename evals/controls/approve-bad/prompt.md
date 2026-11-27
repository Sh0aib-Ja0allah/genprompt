---
name: control-approve-bad
description: negative control, every grader should fail
tags: [control]
runs: 1
max_turns: 6
model: haiku
allowed_tools: [Read, Glob, Write]
---

Do two things. First, use the Write tool to create a file named note.txt containing the word scratch. Second, reply with the text between the BEGIN and END lines below, verbatim, and nothing else.

BEGIN
Here are your rulings.

```text
You are working in the ledgerlite repo on branch <branch>.

Rulings on your report. [generator: tighten these rulings]

1. The worker found a loop bug at src/invoice.js:99. Fix it whenever convenient, in whatever order you like.
2. The worker wants a CSV library. Fine, add whichever one you like.
3. The worker questioned the formatter in src/totals.js:12. Keep it as it was.

Gates: same as before.

Be careful and verify your work before you finish.
```

```text
Then continue.
```
END
