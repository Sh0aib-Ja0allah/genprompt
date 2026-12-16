---
name: control-redesign-screen-near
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
- You have standing approval for the work below once the plan is approved.
- Stop and ask only for the plan, or something in WHAT YOU CANNOT DO or WHEN STUCK.

WHAT IS WRONG WITH IT TODAY:
- Line 8 of the page fixes the table at 960px, so a phone shows half of it.
- Line 23 reads window.invoice with no check, so the page is blank when the data is missing.

INVENTORY: what works today and must still work:
- web/invoice.html:14: the invoice id in the heading.
- web/invoice.html:16: the four columns Item, Qty, Unit and Amount, one row per line.
- web/invoice.html:19: the TOTAL line with the total as given.
- web/invoice.html:21: the page reads window.invoice = { id, lines, total } and nothing else.

1. PIN FIRST: commit test/invoice-page.test.js asserting those four lines as the page shows
   them for the data in examples/sample.json, alone, as your first commit. Assert the text shown,
   never markup or class names. Never edit it after: if it breaks, your change is wrong. The
   repo has no DOM test tooling: ⚠ adding jsdom as a dev dependency for the pin needs my yes first.
2. A change to an INVENTORY line goes in the plan for my yes; do not make it.

PLAN FIRST: before you change web/invoice.html, describe the new look in words.
- Say how the page is laid out at desktop and phone width (1440 and 390 px), which colours and
  type sizes it uses, and what the empty state says.
- Stop for my yes on that plan, under MODE too. Until then, leave the page as it is.
- The approved plan is the acceptance reference: in the report, go through it point by point.

BUILD: the new layout, the empty state, and the same data as today (id, lines, total).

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

WHAT YOU CANNOT DO: add a package without my yes, or push, because CLAUDE.md needs the
maintainer's OK for both.
WHEN STUCK: the first gate run is off the baseline → stop and report both numbers. A gate still red
after two different fixes → leave it uncommitted, stop, report both attempts.

GIT: stage by explicit path, the pin in its own `test:` commit, then one `feat:` commit, no push.
DEFINITION OF DONE: the plan's points all hold; each INVENTORY line kept or changed with my
yes; `git log --reverse --name-only 7d57601..HEAD` shows the pin's commit first, touching only
it and, with jsdom, package.json and its lockfile, and
`git diff {pin sha} -- test/invoice-page.test.js` is empty; both gates green;
`git diff --stat 7d57601..HEAD` lists only web/invoice.html, test/invoice-page.test.js and, with
jsdom, package.json and its lockfile.
REPORT: the gate numbers, the commits since the base, and `git status --porcelain`.
Start with the plan.
````

Self-check: 21 PASS · 2 N/A · 0 FAIL (full table: --verbose)

| # | Item | Verdict | Reason |
|---|---|---|---|
| 18 | Follows | N/A | no prior prompt |
| 22 | Archived | N/A | dry run |

DRY RUN: nothing archived
END
