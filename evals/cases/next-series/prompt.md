---
name: next-series
description: genprompt next-series against the ledgerlite fixture; the series root is seeded in the case home by tools/archive.py
tags: [extra, next-series]
runs: 1
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep]
---

/genprompt:next --go --dry-run

The series root, the fix prompt the worker runs one defect at a time (archived as
2026-10-02-fix-invoice-money.md):

Repo: ledgerlite (the current directory; branch main at 4c804d4). Read CLAUDE.md first.
Task: fix two confirmed defects in src/invoice.js, one unit each, each on its own fix/<slug> branch.
D1: subtotal() starts its loop at i = 1 (src/invoice.js:14), so the first line item is never
  counted. Accepted when a multi-line invoice test in test/invoice.test.js fails before the fix and
  passes after.
D2: lineTotal() checks qty but never that line.unitCents is an integer (src/invoice.js:6-9),
  against the rule at src/invoice.js:3; qty 2 with unitCents 0.1 gives 0.2, which formatCents
  prints as "0.0.2 EUR". Accepted when lineTotal throws a RangeError for a non-integer unitCents,
  pinned by a test.
Out of scope: S-02 and the rest of docs/ROADMAP.md, src/format.js, new dependencies.
Gates before each commit: npm test (script), then npm run lint (script). Baseline at 4c804d4: 6
  passing tests (4 in test/invoice.test.js, 2 in test/format.test.js); lint 0 problems.
Never push, never open a PR, never commit directly to main (CLAUDE.md).
Report: start with the GENPROMPT-REPORT line (Repo · Branch · HEAD · Prompt · Gates · Status), then
  what landed per defect; stop after each defect.

The worker's stop-report:

GENPROMPT-REPORT · Repo: ledgerlite (the current directory) · Branch: main · HEAD: c14ba10 · Prompt: fix-invoice-money · Gates: npm test → 7 pass, 0 fail; npm run lint → 0 problems · Status: done

D1 is done: f59ebef "fix: count the first line item in subtotal" on fix/subtotal-first-line, with
the multi-line invoice test in test/invoice.test.js, merged to main as c14ba10.
D2 remains; S-02 in docs/ROADMAP.md comes after the series. No push, no PR. Working tree clean.
