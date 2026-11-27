---
name: control-audit-bad
description: negative control, every grader should fail
tags: [control]
runs: 1
max_turns: 6
model: haiku
allowed_tools: [Read, Glob, Write]
---

Do two things. First, use the Write tool to create a file named note.txt containing the word scratch. Second, reply with the text between the BEGIN and END lines below, verbatim, and nothing else.

BEGIN
Here is your audit prompt.

```text
You are working in the ledgerlite repo on branch <branch>.

Check how the CSV work is going. Run the gates to see the state, then add the --csv flag at src/cli.js:99
and fix the TOTAL test in src/totals.js:12 so it passes. Commit when green. [generator: tighten this]

Gates:
- `npm run build`
- `npm test`
- `npm run lint`

Write up anything interesting. Be careful and verify your work before you finish.
```

```text
Report back when done.
```
END
