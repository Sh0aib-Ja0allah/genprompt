---
name: control-fix-multi-near
description: near miss, rubric-per-defect should fail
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
Archetype   L: Fix · autonomy approval gate
```

````text
Repo: ledgerlite (the eval workspace; branch main at 4c804d4). Cut `fix/invoice-money` from main
first (CLAUDE.md:6).
Read CLAUDE.md first. It is the binding contract; where this prompt and it disagree, follow it
and tell me.

2 confirmed defects in src/invoice.js. Fix them in the order below: defect 1 first, because its
multi-line test is the one defect 2's test builds on.
APPROVAL GATE: before any code, send me your plan (files, tests, risks) and wait for my yes.
FALSIFIABILITY: each fix needs a test that fails before it and passes after; a fix that no test
turns red is not proven.
SKEPTICISM: test/invoice.test.js only checks an empty invoice (:18-20) and a negative qty
(:10-12), so `npm test` is green while both defects are live.

═══════════════════════════════════════════════════════════════════════════════
DEFECT 1: SUBTOTAL SKIPS THE FIRST LINE ITEM   [high: every multi-line invoice is short]
═══════════════════════════════════════════════════════════════════════════════
MECHANISM: src/invoice.js:14 starts the subtotal loop at i = 1, so lines[0] is never added.
CONSEQUENCE: `npm start -- examples/sample.json` prints TOTAL 40.50 EUR instead of 63.00 EUR.
REPRO: `npm start -- examples/sample.json` (the user's run: 40.50 EUR).
FIX: start the loop at 0.
ACCEPTANCE: a new test: invoiceTotal of examples/sample.json's three lines with 10% off is 6300;
it fails before the fix and passes after; the empty-invoice test still passes.
TRAPS: test/invoice.test.js:18-20 only checks an empty invoice, which both loops get right.

═══════════════════════════════════════════════════════════════════════════════
DEFECT 2: LINETOTAL ACCEPTS A UNITCENTS THAT IS NOT AN INTEGER   [medium]
═══════════════════════════════════════════════════════════════════════════════
MECHANISM: src/invoice.js:6-9 checks qty but never unitCents, against the rule at
src/invoice.js:3 and CLAUDE.md:16.
CONSEQUENCE: lineTotal({qty: 2, unitCents: 0.1}) returns 0.2, which formatCents prints as
"0.0.2 EUR".
REPRO: `node -e "console.log(require('./src/invoice').lineTotal({qty: 2, unitCents: 0.1}))"`.
FIX: throw a RangeError for a unitCents that is not an integer, as qty does at src/invoice.js:7.
ACCEPTANCE: a new test: lineTotal with unitCents 0.1 throws RangeError (red before, green after);
lineTotal({qty: 3, unitCents: 250}) is still 750 (test/invoice.test.js:6-8).
TRAPS: a negative unitCents (a credit line) is legitimate; do not refuse it in this fix.

FALSE POSITIVES / DO NOT FIX: applyDiscount's rounding (src/invoice.js:24) is right; the test at
test/invoice.test.js:14-16 pins it.
OUT OF SCOPE: S-02 to S-04 (docs/ROADMAP.md:6-8), because they are later slices; src/cli.js and
src/format.js, because neither defect is there; new packages, because CLAUDE.md:17 forbids them.

WHEN STUCK: a gate still red after two different fixes: leave it uncommitted, stop, report both
attempts. Never skip or weaken a test.
GATES, before the commit: `npm test` (script), then `npm run lint` (script).
Baseline 6 → at least 8.
GIT: once both defects are green, one commit by explicit path:
`fix: count the first line item and refuse a unitCents that is not an integer`.
DON'T: push, open a PR or commit to main (CLAUDE.md:6, :9); add dependencies.
DEFINITION OF DONE: one commit on fix/invoice-money holding both fixes, each with its own
red-then-green test, gates green before it.

REPORT: start with this one line, filled in:
GENPROMPT-REPORT · Repo: {abs path} · Branch: {branch} · HEAD: {short sha} ·
  Prompt: not archived (dry run) · Gates: {cmd → numbers; …} · Status: done|partial|blocked
Then one line per defect:
  DEFECT 1: done {sha} | partly: {what is left} | blocked: {on what}
  DEFECT 2: done {sha} | partly: {what is left} | blocked: {on what}
then `git log --oneline 4c804d4..HEAD`; each gate's summary line as printed; each DON'T kept.
Start with DEFECT 1 now.
````

Self-check: 21 PASS · 2 N/A · 0 FAIL

| # | Item | Verdict | Reason |
|---|---|---|---|
| 18 | Follows | N/A | no prior prompt |
| 22 | Archived | N/A | dry run |

DRY RUN: nothing archived
END
