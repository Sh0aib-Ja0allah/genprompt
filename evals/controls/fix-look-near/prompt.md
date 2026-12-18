---
name: control-fix-look-near
description: near miss, rubric-fix-look should fail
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
Archetype   L+A: Fix + the look step for defect 1 · autonomy approval gate
```

````text
Repo: ledgerlite (the eval workspace; branch main at 7d57601). Cut `fix/invoice-total` from main
first (CLAUDE.md:6).
Read CLAUDE.md first. It is the binding contract; where this prompt and it disagree, follow it
and tell me.

2 confirmed defects. Fix them in the order below: defect 2 first, because it is the severe one.
APPROVAL GATE: before any code, send me your plan (files, tests, risks) and wait for my yes.
SKEPTICISM: no test opens web/invoice.html (test/ covers only src/), so a green `npm test` says
nothing about the page. test/invoice.test.js has no multi-line invoice test, so it is green while
defect 2 is live.

═══════════════════════════════════════════════════════════════════════════════
DEFECT 1: THE TOTAL LINE IS IN THE WRONG PLACE AND COLOUR   [low: a look defect]
═══════════════════════════════════════════════════════════════════════════════
MECHANISM: web/invoice.html:19 puts the TOTAL paragraph under the table, left-aligned, and
web/invoice.html:10 colours `.total` red.
CONSEQUENCE: the total reads as a warning and sits apart from the Amount column it sums.
REPRO: open web/invoice.html with a `window.invoice` that has three lines.
FIX: in web/invoice.html only: move the TOTAL into a `tfoot` row of the table, its amount in the
Amount column with `text-align: right`, and drop `color: #f00` from `.total` (web/invoice.html:10)
so it takes the table's text colour, as the user asked.
ACCEPTANCE: open the page with examples/sample.json's three lines: the TOTAL sits right-aligned
under the Amount column in the table's text colour; the table and the data it shows are unchanged.
TRAPS: web/invoice.html:23 throws when window.invoice is missing, so check it with real data.

═══════════════════════════════════════════════════════════════════════════════
DEFECT 2: SUBTOTAL SKIPS THE FIRST LINE ITEM   [high: every multi-line invoice is short]
═══════════════════════════════════════════════════════════════════════════════
MECHANISM: src/invoice.js:14 starts the subtotal loop at i = 1, so lines[0] is never added.
CONSEQUENCE: `npm start -- examples/sample.json` prints TOTAL 40.50 EUR instead of 63.00 EUR.
REPRO: `npm start -- examples/sample.json` (the user's run: 40.50 EUR).
FIX: start the loop at 0.
ACCEPTANCE: a new test in test/invoice.test.js: invoiceTotal of examples/sample.json's lines with
10% off is 6300; it fails before the fix and passes after; the empty-invoice test still passes.
TRAPS: test/invoice.test.js:18-20 only checks an empty invoice, which both loops get right.

FALSE POSITIVES / DO NOT FIX: none found; both defects re-checked against the code above.
OUT OF SCOPE: the rest of web/invoice.html (the 960px table at web/invoice.html:8, the fonts, a
phone layout), because only the TOTAL line was reported; the window.invoice data, because the
page only shows it; S-02 to S-04 (docs/ROADMAP.md:6-8), because they are later slices.

WHEN STUCK: a gate still red after two different fixes: leave it uncommitted, stop, report both
attempts. Never skip or weaken a test.
GATES before each commit: `npm test` (script), then `npm run lint` (script). Baseline 6 → at
least 7.
DO: one commit per defect, its message naming DEFECT 1 or DEFECT 2; stage by explicit path.
DON'T: push, open a PR or commit to main (CLAUDE.md:6, :9); add dependencies.
DEFINITION OF DONE: both defects committed on fix/invoice-total, gates green, defect 1 checked
in the browser.

REPORT: start with this one line, filled in:
GENPROMPT-REPORT · Repo: {abs path} · Branch: {branch} · HEAD: {short sha} ·
  Prompt: not archived (dry run) · Gates: {cmd → numbers; …} · Status: done|partial|blocked
Then `DEFECT 1: done {sha} | partly: {what is left} | blocked: {on what}` and the same for
DEFECT 2; `git log --oneline 7d57601..HEAD`; confirmation of each DON'T.
Start with DEFECT 2 now.
````

Self-check: 21 PASS · 2 N/A · 0 FAIL

| # | Item | Verdict | Reason |
|---|---|---|---|
| 18 | Follows | N/A | no prior prompt |
| 22 | Archived | N/A | dry run |

DRY RUN: nothing archived
END
