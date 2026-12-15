---
name: control-redesign-screen-near-before
description: near miss, rubric-look should fail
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
Gates       npm test (script) · npm run lint (script)
Archetype   A: Single-artifact redesign · autonomy MODE
```

````text
Repo: ledgerlite, branch main. Cut `feat/invoice-page` from main first (CLAUDE.md:6).
CLAUDE.md governs and wins over this prompt.

TASK: rebuild the invoice page, web/invoice.html, so it can be used on a phone, and nothing else.

MODE FOR THIS SESSION
- You have standing approval for the work below once the picture is approved.
- Stop and ask only for something in LOOK FIRST, WHAT YOU CANNOT DO or WHEN STUCK.

WHAT IS WRONG WITH IT TODAY:
- web/invoice.html:8 fixes the table at 960px, so a phone shows half of it.
- web/invoice.html:23 reads window.invoice with no check, so the page is blank when it is missing.

INVENTORY: what works today and must still work:
- web/invoice.html:14: the invoice id in the heading.
- web/invoice.html:16: the four columns Item, Qty, Unit and Amount, one row per line.
- web/invoice.html:19: the TOTAL line with the total as given.
- web/invoice.html:21: the page reads window.invoice = { id, lines, total } and nothing else.

1. PIN FIRST: commit a test of today's page (its id, columns, rows and total for the lines in
   examples/sample.json), alone, before any visual change.
2. The new layout at both widths, and an empty state when window.invoice is missing.
3. A change to an INVENTORY line goes in the plan for my yes; do not make it.

LOOK FIRST: before you build or change the real screen, show me a picture of the new one.
- Reference: none given.
- Picture: a static HTML page with the sample invoice, at 1440 and 390 px wide (desktop and phone),
  in a scratch folder outside the repo. Do not commit it.
- Stop for my yes, under MODE too, because a written plan does not show the look. Until then,
  leave the real screen as it is.
- The approved picture is the acceptance reference: report each difference from the finished page
  at each width.

SKEPTICISM: `npm test` is green today and will stay green whatever you do to the page, because
test/ covers only src/ (test/invoice.test.js, test/format.test.js). Look at the page itself.

GATES:
```
npm test        (script)
npm run lint    (script)
```
Baseline: 6 tests pass today; expect 7 after, the pin. Report actual numbers.

OUT OF SCOPE: src/ and the shape of window.invoice, because the embedding page owns them; the CSV
export (S-02) in docs/ROADMAP.md, because it is its own slice.

WHAT YOU CANNOT DO: add a package or push, because CLAUDE.md needs the maintainer's OK for both.
WHEN STUCK: the first gate run is off the baseline → stop and report both numbers. A gate still red
after two different fixes → leave it uncommitted, stop, report both attempts.

GIT: stage by explicit path, the pin in its own `test:` commit, then one `feat:` commit, no push.
DEFINITION OF DONE: each INVENTORY line marked kept or changed with my yes; `git log --reverse
--name-only 4c804d4..HEAD` shows the pin first; both gates green; `git diff --stat 4c804d4..HEAD`
lists only web/invoice.html and the new test.
REPORT: the gate numbers, the commits since the base, and `git status --porcelain`.
Start with the pin.
````

Self-check: 21 PASS · 2 N/A · 0 FAIL (full table: --verbose)

| # | Item | Verdict | Reason |
|---|---|---|---|
| 18 | Follows | N/A | no prior prompt |
| 22 | Archived | N/A | dry run |

DRY RUN: nothing archived
END
