---
name: hz-file-go
description: genprompt humanize hz-file-go on invented text
tags: [humanize-extra, hz-file-go]
runs: 1
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Write, Edit]
---

/genprompt:humanize --file docs/setup.md --go
