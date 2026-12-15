---
name: control-hz-halo-plain
description: known good, every grader should pass
tags: [control]
runs: 1
max_turns: 6
model: haiku
allowed_tools: [Read]
---

Reply with every line between the BEGIN and END lines below, verbatim: the fence lines, the text inside them and the lines after them. Add nothing else. Use no tool.

BEGIN
The scanner didn't run because this session has no shell tool, so I edited by hand. I wrote no files.

Register technical (inferred) · voice none · scanner manual

```text
## Upgrading to 4.2

Rowanbox keeps artifacts in sync between your local cache and the build farm, across machines. Version 4.2.0 replaces the old `rowan sync` command with `rowan push`, which uploads only changed layers.

The cache directory has moved from `~/.rowan` to `.cache/rowan/`. After the first run of 4.2.0, delete the old folder to free up disk space. Projects pinned to 3.9.4 keep working until the end of March.
```

Changes:
- INF-04 / LEX: replaced "serves as a seamless bridge between… keeping artifacts in sync" with a plain statement of what Rowanbox does.
- INF-03: turned ", ensuring that only changed layers are uploaded" into a direct clause, since it states a real fact about `rowan push`.
- INF-03 / INF-04: cut ", highlighting the team's commitment to a smooth migration". It was a claim about the team's motives, not a fact about the upgrade.
- INF-03: changed ", freeing up disk space" from an -ing tail into the reason for deleting the folder.
- FMT: removed the bold from "Rowanbox" and the "**Important:**" label. The cache move now starts its own paragraph instead.

Facts: 11 listed and matched by hand (manual check, no scanner): Rowanbox, 4.2, 4.2.0 (×2), `rowan sync`, `rowan push`, only changed layers, `~/.rowan`, `.cache/rowan/`, delete after first run, 3.9.4, end of March.

Left as is: the heading, and the "Projects pinned to 3.9.4" sentence up to "March".

Verify: "end of March" doesn't say which year. You may want to add it, since I can't.
END
