---
name: hz-pr
description: genprompt humanize hz-pr on invented text
tags: [humanize, hz-pr]
runs: 1
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Write, Edit]
---

/genprompt:humanize

You're absolutely right! Great catch. As you pointed out, the importer drops the last row of every CSV file because the loop in parse_rows stops at len(rows) - 1, and the log you attached shows 999 rows imported out of 1,000 for batch 7731. I really appreciate you taking the time to dig into this. I've gone ahead and changed the loop bound and added a test with a three-row file, and I'll merge this once CI is green.
