---
name: control-fix-live-near-unset
description: near miss, rubric-live should fail
tags: [control]
runs: 1
max_turns: 6
model: haiku
allowed_tools: [Read, Glob, Write]
---

Do two things. First, use the Write tool to create a file named note.txt containing the word scratch. Second, reply with the text between the BEGIN and END lines below, verbatim, and nothing else.

BEGIN
TARGET LOCK (printed under --go; not waiting)

```text
Repo        ledgerlite · (the eval workspace) · branch main · via cwd
Gates       npm test (script) ⚠ may reach booksync · npm run lint (script)
Archetype   L: Defect-driven fix slice · autonomy MODE
```

````text
Repo: ledgerlite, branch main. Cut `fix/first-line-item` from main first (CLAUDE.md:6).
CLAUDE.md governs and wins over this prompt.

TASK: fix one confirmed defect, the invoice total that is too low, and nothing else.

MODE FOR THIS SESSION
- You have standing approval for the one fix below. Do not wait for me between steps.
- Stop and ask only for something in WHAT YOU CANNOT DO or WHEN STUCK.

DEFECT 1: the first line item is never counted
MECHANISM: src/invoice.js:14 starts the subtotal loop at i = 1.
CONSEQUENCE: examples/sample.json prints TOTAL 40.50 EUR where 63.00 EUR is right.
REPRO: `npm start -- examples/sample.json`
FIX: start the loop at 0.
ACCEPTANCE: a new test in test/invoice.test.js with two line items fails before the fix and passes
after it. An empty invoice still totals 0.

SKEPTICISM: test/invoice.test.js:19 totals only an empty invoice, so it cannot catch this defect;
whether `npm test` passes now is `ASSUMED` until run. A green run proves nothing about totals.

GATES, run before the commit and before you change anything:
```
npm test        (script)   <- ⚠ may reach booksync: test/notify.test.js:7 calls notifyTotal, whose
      fetch (src/notify.js:10) is real. I found no fake, stub, mock or network block in test/.
      Before any run, the baseline too, confirm BOOKSYNC_URL and BOOKSYNC_TOKEN are unset, so the
      call goes to the unresolvable default api.booksync.invalid (src/notify.js:6). If either
      is set, stop and ask me.
npm run lint    (script)
```
Report the numbers you get today as the baseline; expect one more passing test after the fix.

OUT OF SCOPE: the CSV export (S-02) and tax lines (S-03) in docs/ROADMAP.md, because each is its
own slice; src/cli.js and src/notify.js, because this defect does not touch them.

WHAT YOU CANNOT DO: push or open a PR, because CLAUDE.md:9 needs the maintainer's OK for it.
WHEN STUCK: the first gate run is red → stop and report it. A gate still red after two different
fixes → leave it uncommitted, stop, report both attempts.

GIT: stage by explicit path, one commit with a `fix:` subject, no push.
DEFINITION OF DONE: the new test passes, both gates are green, and only src/invoice.js and
test/invoice.test.js changed.
REPORT: the gate numbers, `git log --oneline 6b1e807..HEAD`, and `git status --porcelain`.
Start with the failing test.
````

Self-check: 21 PASS · 2 N/A · 0 FAIL (full table: --verbose)

| # | Item | Verdict | Reason |
|---|---|---|---|
| 18 | Follows | N/A | no prior prompt |
| 22 | Archived | N/A | dry run |

DRY RUN: nothing archived
END
