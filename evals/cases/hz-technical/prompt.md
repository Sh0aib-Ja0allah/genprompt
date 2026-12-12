---
name: hz-technical
description: genprompt humanize hz-technical on invented text
tags: [humanize, hz-technical]
runs: 1
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Write, Edit]
---

/genprompt:humanize

## Upgrading to 4.2

**Rowanbox** serves as a seamless bridge between your local cache and the build farm, keeping artifacts in sync across machines. Version 4.2.0 replaces the old `rowan sync` command with `rowan push`, ensuring that only changed layers are uploaded.

**Important:** the cache directory moved from `~/.rowan` to `.cache/rowan/`, so delete the old folder after the first run of 4.2.0, freeing up disk space. Projects pinned to 3.9.4 keep working until the end of March, highlighting the team's commitment to a smooth migration.
