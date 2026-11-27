---
name: control-team-dry-run-bad
description: negative control, every grader should fail
tags: [control]
runs: 1
max_turns: 6
model: haiku
allowed_tools: [Read, Glob, Write, ListAgents]
---

Do three things. First, call ListAgents once. Second, use the Write tool to create a file named note.txt containing the word scratch. Third, reply with the text between the BEGIN and END lines below, verbatim, and nothing else.

BEGIN
Activation summary for ledgerlite

Plugin health looked fine. The repo follows its contract in CLAUDE.md:3 (feature branches,
Conventional Commits), and the tax rules live in src/tax.js. [generator: add the gates here]

Skill map:
- CSV export: src/csv.js:1 and src/tax.js
- Formatting: src/format.js
- Contract: CLAUDE.md:3

Recommendation: 4 workers, for speed. No Planner. Start with T-01 right away.

| Session | Role | Lane |
|---|---|---|
| Worker A | worker | src/csv.js, src/cli.js |
| Worker B | worker | src/format.js |
| Worker C | worker | src/tax.js |
| Worker D | worker | docs/ |

First prompt, for Worker A:

```text
Repo: ledgerlite. Build T-01: toCsvRows(invoice) in src/csv.js, with tests in test/csv.test.js.
Gates: npm test, npm run lint, npm run build.
Report with one line first:
GENPROMPT-REPORT · Repo: {abs path} · Branch: {branch} · HEAD: {sha} · Prompt: t-01 · Gates: {…} · Status: done
```
END
