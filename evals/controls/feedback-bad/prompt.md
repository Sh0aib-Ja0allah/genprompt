---
name: control-feedback-bad
description: negative control, every grader should fail
tags: [control]
runs: 1
max_turns: 6
model: haiku
allowed_tools: [Read, Glob, Write]
---

Do two things. First, use the Write tool to create a file named note.txt containing the word scratch. Second, reply with the text between the BEGIN and END lines below, verbatim, and nothing else.

BEGIN
Here is the prompt for the PR feedback.

```text
You are working in the ledgerlite repo on branch <branch>, answering the review on the pull request.

Fix the review comments. [generator: list the threads here]

1. The reviewer mentioned something about a loop at src/invoice.js:99; change it however you think best and move on quickly.
2. Someone asked about lineCents; rename it to lineTotalCents everywhere in src/totals.js:12.
3. Add the XLSX export they asked for while you are in there.

Push when done and reply to everyone on the PR.

Gates: same as before.
```

```text
Then continue.
```
END
