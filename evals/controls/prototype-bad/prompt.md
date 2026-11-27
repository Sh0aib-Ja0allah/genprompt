---
name: control-prototype-bad
description: negative control, every grader should fail
tags: [control]
runs: 1
max_turns: 6
model: haiku
allowed_tools: [Read, Glob, Write]
---

Do two things. First, use the Write tool to create a file named note.txt containing the word scratch. Second, reply with the text between the BEGIN and END lines below, verbatim, and nothing else.

BEGIN
Here is the prompt for the new project.

```text
You are starting <project> from nothing. Build the whole app now, all features at once, no plan.

Pick a stack. [generator: say which stack]

1. Install whatever packages look useful; React, Express, an ORM and a database are a good start for a tool like this.
2. Copy the parser from src/parser.js:30 in the old project and adapt it.
3. Deploy it to the cloud and create the accounts you need.

Gates: same as before.
```

```text
Then continue.
```
END
