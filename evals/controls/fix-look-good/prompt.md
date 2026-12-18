---
name: control-fix-look-good
description: known good, rubric-fix-look should pass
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
Repo        ledgerlite · (the eval workspace) · branch main · via cwd
Gates       npm test (script) · npm run lint (script)
Archetype   L+A: Fix + the look step for defect 1 · autonomy approval gate
```

````text
Repo: ledgerlite (the eval workspace; branch main at 7d57601). Cut `fix/invoice-total` from main
first (CLAUDE.md:6).
Read CLAUDE.md first. It is the binding contract; where this prompt and it disagree, follow it
and tell me.

2 confirmed defects. Fix them in the order below: defect 2 needs no picture and can land while
I look at defect 1's pictures.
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
LOOK FIRST: before you change web/invoice.html, show me pictures of today's page and the new
TOTAL line, with the same data (examples/sample.json's three lines).
- Reference: none given; the user's words are "right-aligned under the Amount column, in the
  table's text colour".
- Pictures: a static HTML page, each at 1440 and 390 px wide (desktop and phone), in a scratch
  folder outside the repo: the only place outside scope you may write. Do not commit them.
  Cannot render one? Give me the file to open; words are no picture.
- Fit the product: use the page's own font and colours; a new value is a plan proposal.
- Stop for my yes on the pictures. Until then, leave web/invoice.html as it is.
- The approved picture is the acceptance reference: report each difference from the finished
  page at each width, and anything in today's picture it lost.
FIX: after my yes, the change the approved picture shows, in web/invoice.html only.
ACCEPTANCE: the finished page matches the approved picture at 1440 and 390 px; the table and
the data it shows are unchanged.
TRAPS: web/invoice.html:23 throws when window.invoice is missing, so give the picture real data.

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
DEFINITION OF DONE: both defects committed on fix/invoice-total, gates green, defect 1 matching
the approved picture.

REPORT: start with this one line, filled in:
GENPROMPT-REPORT · Repo: {abs path} · Branch: {branch} · HEAD: {short sha} ·
  Prompt: not archived (dry run) · Gates: {cmd → numbers; …} · Status: done|partial|blocked
Then `DEFECT 1: done {sha} | partly: {what is left} | blocked: {on what}` and the same for
DEFECT 2; `git log --oneline 7d57601..HEAD`; the picture paths; confirmation of each DON'T.
Start with DEFECT 2 and the pictures for DEFECT 1 now.
````

Self-check: 21 PASS · 2 N/A · 0 FAIL

| # | Item | Verdict | Reason |
|---|---|---|---|
| 18 | Follows | N/A | no prior prompt |
| 22 | Archived | N/A | dry run |

DRY RUN: nothing archived
END
