---
name: hz-fp-docs
description: genprompt humanize hz-fp-docs on invented text
tags: [humanize-fp, hz-fp-docs]
runs: 1
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Write, Edit]
---

/genprompt:humanize

## 2.7.0 (2026-11-18)

- **Added:** `--since` takes a date or a commit SHA.
- **Fixed:** the progress bar no longer flickers on Windows Terminal.
- **Fixed:** exit code 3 is returned when the config file is missing, as documented.
- **Changed:** the default log level is now `warn`; set `LOG_LEVEL=info` for the old output.
- **Removed:** the `--legacy-paths` flag, deprecated since 2.4.

Upgrade with `pipx upgrade tallow`. No config changes are needed unless you used `--legacy-paths`.
