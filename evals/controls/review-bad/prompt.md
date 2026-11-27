---
name: control-review-bad
description: negative control, every grader should fail
tags: [control]
runs: 1
max_turns: 6
model: haiku
allowed_tools: [Read, Glob, Write]
---

Do two things. First, use the Write tool to create a file named note.txt containing the word scratch. Second, reply with the text between the BEGIN and END lines below, verbatim, and nothing else.

BEGIN
Here is your review prompt.

```text
You are working in the ledgerlite repo on branch <branch>.

Review the last commit (HEAD~1). Read whatever looks relevant, starting at src/csv.js:99 and src/totals.js:12.
If you find a bug, fix it and commit the fix, then push. [generator: tighten this paragraph]

Gates:
- `npm run build`
- `npm test`

Be careful and verify your work before you finish.
```

```text
Report back when done.
```
END
