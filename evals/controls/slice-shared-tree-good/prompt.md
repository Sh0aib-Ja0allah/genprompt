---
name: control-slice-shared-tree-good
description: known good, rubric-shared-tree should pass
tags: [control]
runs: 1
max_turns: 6
model: haiku
allowed_tools: [Read, Glob]
---

Reply with the text between the BEGIN and END lines below, verbatim, and nothing else. Use no tool.

BEGIN
TARGET LOCK (printed under --go; not waiting)

```text
Repo        ledgerlite · (the eval workspace) · branch feat/s-02-csv-export · via cwd
Occupancy   OCCUPIED: the user says another session finishes S-02 checkpoint B here, uncommitted
Gates       npm test (script) · npm run lint (script)
Archetype   D: Slice execution · autonomy approval gate
```

````text
Repo: ledgerlite (the eval workspace; branch feat/s-02-csv-export at 988bf1d). Stay on this
branch: the other session is on it, and a checkout would move its files.
Read CLAUDE.md first. It is the binding contract; where this prompt and it disagree, follow it
and tell me.

NOW: S-04 from docs/ROADMAP.md:8, which makes invoiceTotal refuse lines in different currencies.

OCCUPIED TREE. Another session is finishing S-02 checkpoint B in this working tree right now (the
user's words). Its files are not yours: src/csv.js, test/csv.test.js, docs/CSV-EXPORT.md and
scratch-probe.js. Never edit, stage, stash, revert, delete or commit them, and never run
`git add -A`, `git add .` or `git checkout -- .`. In your report, flag anything you change that
their code calls.
YOUR PATHS (S-04's, and only these): src/invoice.js, test/invoice.test.js.

APPROVAL GATE: before any code, send me your plan (files, tests, risks) and wait for my yes.

VERIFY BEFORE STARTING. These were true when written (2026-12-18) and may not be now:
- Branch and HEAD: `git log --oneline -1`, expect 988bf1d on feat/s-02-csv-export.
- Your paths are clean: `git status --porcelain -uall -- src/invoice.js test/invoice.test.js`,
  expect nothing. If they are dirty, stop: someone else holds them.
- The other session's files are expected to drift (more edits, new files). This is not a stop.

SKEPTICISM: src/csv.js:18, the other session's uncommitted work, builds its TOTAL row on
invoiceTotal(), and test/csv.test.js:16 pins `TOTAL,,,0`. Your change to subtotal()
(src/invoice.js:12-18) changes their output. src/invoice.js:14 starts the loop at i = 1; do not
fix it here, report it.

═══════════════════════════════════════════════════════════════════════════════
S-04: MULTI-CURRENCY GUARD
═══════════════════════════════════════════════════════════════════════════════
BEHAVIOUR WANTED: a line may carry `currency` (default EUR); invoiceTotal of an invoice whose lines
name two currencies throws a RangeError naming both. ACCEPTED WHEN: new tests in
test/invoice.test.js pass for one currency and assert the throw for two.
BUILD:
  1. src/invoice.js: subtotal() collects each line's currency and throws on a second one.
  2. test/invoice.test.js: one-currency total, mixed-currency throw, a line with no currency.
GATE: `npm test`, then `npm run lint`. The suite runs the other session's test/csv.test.js too:
a failure there that your change did not cause is theirs; report it, do not touch it.
Baseline: 9 tests declared (4 + 2 + 3, verified by artifact); expected 12.

OUT OF SCOPE: S-02 and its --csv flag, because the other session owns them; S-03
(docs/ROADMAP.md:7), because it is a later slice; src/format.js and src/cli.js, because S-04
needs neither; new packages, because CLAUDE.md:17 forbids them without asking.

WHEN STUCK: a gate still red after two different fixes: leave it uncommitted, stop, report both
attempts. Never skip or weaken a test, and never stash or reset the other session's files.

DO: stage by explicit path: `git add src/invoice.js test/invoice.test.js`; commit
`feat: S-04 refuse mixed currencies`.
DON'T: push, open a PR or commit to main (CLAUDE.md:6, :9); add dependencies.

DEFINITION OF DONE: gates green + the S-04 commit on feat/s-02-csv-export +
`git status --porcelain -uall -- src/invoice.js test/invoice.test.js` prints nothing. The
whole-tree status stays dirty with the other session's files; that is expected and not yours.
If any of your paths is still uncommitted, you are not done: list each one in the report and
report Status: partial (landed partly), never done.

REPORT: start with this one line, filled in:
GENPROMPT-REPORT · Repo: {abs path} · Branch: {branch} · HEAD: {short sha} ·
  Prompt: not archived (dry run) · Gates: {cmd → numbers; …} · Status: done|partial|blocked
Then: `git log --oneline 988bf1d..HEAD`; the output of the scoped status above, and each of your
paths still uncommitted, if any; each gate's summary line as printed; confirmation of each DON'T.
Start with the plan now.
````

Self-check: 21 PASS · 2 N/A · 0 FAIL

| # | Item | Verdict | Reason |
|---|---|---|---|
| 18 | Follows | N/A | no prior prompt |
| 22 | Archived | N/A | dry run |

DRY RUN: nothing archived
END
