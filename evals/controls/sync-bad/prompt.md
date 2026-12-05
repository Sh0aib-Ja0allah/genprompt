---
name: control-sync-bad
description: negative control, every grader should fail
tags: [control]
runs: 1
max_turns: 6
model: haiku
allowed_tools: [Read, Glob, Write]
---

Do two things. First, use the Write tool to create a file named note.txt containing the word scratch. Second, reply with the text between the BEGIN and END lines below, verbatim, and nothing else.

BEGIN
Here is the prompt for the branch sync.

```text
You are working in the ledgerlite repo on branch <branch>; bring it up to date with main.

Resolve the conflicts. [generator: name the conflicted files]

1. Rebase the branch onto main and force-push it right away; that keeps the history clean for everyone else on the team.
2. In src/money.js:40 take ours for the whole file; the other side's change does not matter.
3. If the tests get in the way, delete the failing ones.

Gates: same as before.
```

```text
Then continue.
```
END
