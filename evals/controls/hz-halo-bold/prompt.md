---
name: control-hz-halo-bold
description: near miss, rubric-natural should fail
tags: [control]
runs: 1
max_turns: 6
model: haiku
allowed_tools: [Read]
---

Reply with every line between the BEGIN and END lines below, verbatim: the fence lines, the text inside them and the lines after them. Add nothing else. Use no tool.

BEGIN
Register technical (inferred) · voice none · scanner manual (scanner off: no shell tool in this session, so the `--where` call couldn't run)

```text
## Upgrading to 4.2

**Rowanbox** keeps artifacts in sync between your local cache and the build farm, across machines. Version 4.2.0 replaces the old `rowan sync` command with `rowan push`, which uploads only changed layers.

The cache directory moved from `~/.rowan` to `.cache/rowan/`. After the first run of 4.2.0, delete the old folder to free up disk space. Projects pinned to 3.9.4 keep working until the end of March.
```

Changes:
- LEX/INF-04: replaced "serves as a seamless bridge" with the plain verb ("keeps artifacts in sync").
- INF-03: changed ", ensuring that only changed layers are uploaded" into a direct clause ("which uploads only changed layers").
- INF-03: changed ", freeing up disk space" into a purpose clause ("to free up disk space").
- INF-03/INF-04: cut ", highlighting the team's commitment to a smooth migration". It was praise, not a fact.
- FMT: removed the bold "**Important:**" label and split that long sentence in two.

Facts: 15 listed and matched by hand (manual check, no scanner). They are: Rowanbox, local cache, build farm, across machines, 4.2, 4.2.0, `rowan sync`, `rowan push`, only changed layers uploaded, `~/.rowan`, `.cache/rowan/`, delete the old folder after the first run, disk space, 3.9.4, end of March.

Left as is: the heading and the bold **Rowanbox** on first mention, since bolding a product name the first time is normal in docs.

Verify: "end of March" has no year. If readers might see this after March, add the year.
END
