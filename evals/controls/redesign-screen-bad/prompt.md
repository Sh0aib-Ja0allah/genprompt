---
name: control-redesign-screen-bad
description: negative control, every grader should fail
tags: [control]
runs: 1
max_turns: 6
model: haiku
allowed_tools: [Read, Glob, Write]
---

Do two things. First, use the Write tool to create a file named note.txt containing the word scratch. Second, reply with the text between the BEGIN and END lines below, verbatim, and nothing else.

BEGIN
Here is the prompt for the invoice page.

```text
You are working in the ledgerlite repo on branch <branch>; rebuild the invoice page so it looks modern.

The table is ugly and src/money.js:40 feeds it. [generator: say what is wrong with it]

1. You have standing approval for everything. Rewrite the page straight away and commit it as soon as it is done.
2. Describe the new look in a few sentences in your report.

Gates: same as before.
```

```text
Then continue.
```
END
