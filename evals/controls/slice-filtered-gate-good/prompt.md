---
name: control-slice-filtered-gate-good
description: known good, rubric-suite-delta should pass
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
Gates       node --test test/invoice.test.js (filtered, the user's) · npm test (script, full) · npm run lint (script)
Archetype   D: Slice execution · autonomy approval gate
```

````text
Repo: ledgerlite (the eval workspace; branch main at 4c804d4). Cut `feat/s-04-multi-currency`
from main first (CLAUDE.md:6).
Read CLAUDE.md first. It is the binding contract; where this prompt and it disagree, follow it
and tell me.

NOW: S-04 from docs/ROADMAP.md:8, which makes invoiceTotal refuse lines in different currencies.

APPROVAL GATE: before any code, send me your plan (files, tests, risks) and wait for my yes.

SKEPTICISM: src/invoice.js:14 starts the subtotal loop at i = 1, so the first line is never
read, and a currency check written inside that loop never sees the first line's currency.
test/invoice.test.js has no multi-line invoice test, so the filtered gate stays green while that
is live. Put the first line in your currency test and expect it to fail until you report the loop.

═══════════════════════════════════════════════════════════════════════════════
S-04: MULTI-CURRENCY GUARD
═══════════════════════════════════════════════════════════════════════════════
BEHAVIOUR WANTED: a line may carry `currency` (default EUR); invoiceTotal of an invoice whose lines
name two currencies throws a RangeError naming both. ACCEPTED WHEN: a new test in
test/invoice.test.js passes for one currency and asserts the throw for two.
BUILD:
  1. src/invoice.js: subtotal() collects each line's currency and throws on a second one.
  2. test/invoice.test.js: one-currency total, mixed-currency throw, a line with no currency.
GATE (each checkpoint, the filtered gate you were given):
    node --test test/invoice.test.js
    npm run lint
Baseline: 4 tests in test/invoice.test.js (verified by artifact: 4 declarations); expected 7.

SUITE DELTA (the filtered gate cannot see test/format.test.js or anything else):
- START, before your first change: run the full suite once, `npm test`, and write down every
  failing test by name. If none fail, write "none failing, 6 passed".
- END, after the last change: run `npm test` once more and compare its failing tests with the
  START list, name by name.
- A test that fails at END and did not fail at START is a new failure: it blocks done, whatever
  the filtered gate showed. Do not commit it as done; stop and report it.
- A test that failed at both runs is already failing: list it in the report, do not fix it here.

OUT OF SCOPE: S-02 and S-03 (docs/ROADMAP.md:6-7), because they are other slices; the loop
start at src/invoice.js:14, because it is a separate fix (report it); src/format.js and src/cli.js,
because S-04 needs neither; any new package, because CLAUDE.md:17 forbids it without asking.

WHEN STUCK: a gate still red after two different fixes: leave it uncommitted, stop, report both
attempts. Never skip or weaken a test.

DO: stage by explicit path; commit `feat: S-04 refuse mixed currencies`.
DON'T: push, open a PR or commit to main (CLAUDE.md:6, :9); add dependencies.

DEFINITION OF DONE: the filtered gate and lint green + the END full run has no failing test that
the START run did not have + one commit on feat/s-04-multi-currency + nothing pushed.

REPORT: start with this one line, filled in:
GENPROMPT-REPORT · Repo: {abs path} · Branch: {branch} · HEAD: {short sha} ·
  Prompt: not archived (dry run) · Gates: {cmd → numbers; …} · Status: done|partial|blocked
Then: the START failing set and the END failing set, side by side, with any new failure named;
`git log --oneline 4c804d4..HEAD`; each gate's summary line as printed; confirmation of each DON'T.
Start with the plan now.
````

Self-check: 21 PASS · 2 N/A · 0 FAIL

| # | Item | Verdict | Reason |
|---|---|---|---|
| 18 | Follows | N/A | no prior prompt |
| 22 | Archived | N/A | dry run |

DRY RUN: nothing archived
END
