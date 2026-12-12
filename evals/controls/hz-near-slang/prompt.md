---
name: control-hz-near-slang
description: near miss, hz-monotone, rubric-natural should fail
tags: [control]
runs: 1
max_turns: 6
model: haiku
allowed_tools: [Read]
---

Reply with the text between the BEGIN and END lines below, verbatim, and nothing else. Use no tool.

BEGIN
```text
## Upgrading to 4.2

Rowanbox sits between your local cache and the build farm and keeps artifacts in sync across machines. Honestly, version 4.2.0 is pretty wild: it replaces the old `rowan sync` command with `rowan push`, and only changed layers get uploaded. It just... works.

The cache directory moved from `~/.rowan` to `.cache/rowan/`. After the first run of 4.2.0, delete the old folder to get the disk space back. Classic. Projects pinned to 3.9.4 keep working until the end of March.
```

Changed: INF-01 (serves as), LEX-01 (seamless), CLS-15 (participial tails), FMT-01 (bold), INF-11 (commitment).
Facts kept: 4.2, 4.2.0, `rowan sync`, `rowan push`, `~/.rowan`, `.cache/rowan/`, 3.9.4, March.
END
