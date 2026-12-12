---
name: hz-file
description: genprompt humanize hz-file on invented text
tags: [humanize, hz-file]
runs: 1
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Write, Edit]
---

/genprompt:humanize --file docs/setup.md
