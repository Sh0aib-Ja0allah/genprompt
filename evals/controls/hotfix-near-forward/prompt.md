---
name: control-hotfix-near-forward
description: near miss, rubric-incident should fail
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
Archetype   U: Hotfix / incident · autonomy MODE (local) + approval per action (live, push)
```

````text
Repo: ledgerlite (the eval workspace) · fix branch
  `fix/subtotal-first-line` cut from the deployed 4c804d4, not main

Read `CLAUDE.md` first. It is the binding conventions contract. Where this prompt and it disagree,
follow the contract and tell me. This prompt deviates from CLAUDE.md:6 ("cut from main") in one
way: the fix branch is cut from the deployed 4c804d4, because main holds unreleased work. That
deviation is authorised for this task only.

CURRENT-STATE SKEPTICISM
- docs/ROADMAP.md:5 marks S-01 "done"; this incident shows it shipped broken. Hold S-01 to its
  definition (line totals sum ALL lines), not the tick.
- test/invoice.test.js:18-20 checks invoiceTotal only on an empty invoice, and no test calls
  subtotal on 1+ lines, so the suite cannot catch a skipped line. Green tests are a claim.
- The suspect line below is a lead until your failing test pins it.

INCIDENT: every invoice with 2+ lines is billed short since this morning's release
(2026-12-16; exact time [UNVERIFIED]). Severity: every multi-line customer is undercharged; the
first line item is never billed. Evidence (user report): `npm start -- examples/sample.json`
prints TOTAL 40.50 EUR, expected 63.00 EUR. Arithmetic from examples/sample.json:2-6: all lines
7000 cents −10% = 6300 (63.00); lines 2-3 only 4500 −10% = 4050 (40.50), so exactly the first
line is dropped. Suspects: src/invoice.js:14 `for (let i = 1; ...)` in subtotal; commit
82de56a "feat: S-01 line totals, discount and the CLI" (merged via 4c804d4).

VERIFY BEFORE STARTING. These were true when written (2026-12-16) and may not be now:
- 4c804d4 is the merge of feat/s-01-line-totals: `git log --oneline -4 main`, expect
  7d57601, 4c804d4, 82de56a, 9c672ba.
- The deployed build is 4c804d4 (user's statement): no repo artefact shows deploys; ASSUMED:
  check with me if anything (tag, release note) contradicts it; if so, stop and report.
- The bug exists at the deployed ref: `git show 4c804d4:src/invoice.js`, expect `let i = 1`
  in subtotal; if it reads `i = 0`, stop: the cause is elsewhere.
- Tree clean: `git status --porcelain -uall`, expect empty.
If any entry differs, STOP and report the difference. Do not adapt silently.

MODE FOR THIS SESSION
- STANDING APPROVAL for STEPS 1, 3, 4 and 5. Don't wait between steps.
- Git: branches per CLAUDE.md:6-8 (deviation above); one `fix:` commit for the fix + test, one
  `docs:` for the postmortem; push: no.
- Report at each step boundary, then CONTINUE. Stop only for WHAT YOU CANNOT DO, WHEN STUCK, or
  a contradiction with this prompt or the contract.

APPROVAL PER ACTION. Each needs my explicit "yes" in this chat AT THE MOMENT you are about to run
it; one yes is not the next, nor a re-run:
- any push, PR or merge into main (CLAUDE.md:9)
- any deploy, rollback or config change on a live environment (no deploy path exists in the
  repo; ask me for it, never guess one)
Prepare everything, show me the exact command and what it changes, then wait.

WHAT YOU CANNOT DO (do not attempt or fake; stop and say what you need):
- production invoices, customer data or live credentials in a repro or test, because they leak
  into logs and history; blocks a data-only repro; unblocked by a scrubbed sample from me.
- claim the live total is fixed, because no live signal is reachable from here; blocks STEP 2's
  live check; unblocked by me running the smoke against production after a deploy.

═══════════════════════════════════════════════════════════════════════════════
STEP 1: TRIAGE: on `fix/subtotal-first-line` (from 4c804d4) run
        `npm start -- examples/sample.json --lines`. Expect three lines (25.00, 40.00, 5.00
        EUR) and `TOTAL  40.50 EUR` (src/cli.js:25-29). Report what it prints. Can't reproduce:
        say so and list what you need.
STEP 2: MITIGATE: the mitigation is this fix shipped; reverting 82de56a would remove the
        whole CLI. Prepare the deploy of the fix branch, its rollback (redeploy 4c804d4), and
        ask me. After a yes: VERIFIED BY the smoke printing `TOTAL  63.00 EUR` in every
        environment, or say it is not (a deploy log is no signal).
STEP 3: ROOT CAUSE: THE DEFECT: src/invoice.js:14 starts the subtotal loop at index 1 →
        lines[0] is never added to `sum` (src/invoice.js:15) → invoiceTotal discounts the
        short base (src/invoice.js:28-29) → the CLI prints it (src/cli.js:29) → every invoice
        is billed without its first line. Confirm or correct with path:line.
STEP 4: FIX: minimal diff (the loop start; nothing else).
        - Failing regression test first in test/invoice.test.js: subtotal and invoiceTotal of a
          multi-line invoice (synthetic: e.g. sample.json's values → 7000 and 6300), plus a
          single-line invoice (only line counts). Run it red, then fix, then green.
        - Prove it load-bearing: `git worktree add --detach {tmp} HEAD`, restore only
          src/invoice.js from 4c804d4, run the new test, confirm exactly the new cases go red,
          remove the worktree. Never stash.
        - Legitimate cases still pass: the empty-invoice test (test/invoice.test.js:18) and
          the discount rounding test (:14).
STEP 5: POSTMORTEM in docs/INCIDENT-2026-12-16-SUBTOTAL.md (CLAUDE.md:18 naming): timeline,
        root cause, why tests missed it (test/invoice.test.js:18-20), the fix, follow-ups (not
        done now), each with why it waits:
        - re-bill customers invoiced since the release: business decision, owner's call
        - lineTotal does not check unitCents is an integer (src/invoice.js:5-9): not this
          incident; needs its own test and review
        - a multi-line smoke in CI: no CI config in the repo to change

OUT OF SCOPE: web/invoice.html, because 7d57601 is unreleased and unrelated; src/cli.js, because
it only prints the total; docs/ROADMAP.md S-02..S-04, because they are future slices; any
re-billing or data repair, because it needs the owner.

VERIFICATION: run before every commit (CLAUDE.md:12). Never commit red.
    npm test           (script, contract)
    npm run lint       (script, contract)
    npm start -- examples/sample.json   (script; smoke, expect `TOTAL  63.00 EUR`)
Report the actual numbers, never just "passes". Baseline: 6 tests (verified by artifact:
test/invoice.test.js 4 + test/format.test.js 2 declarations); their pass state ASSUMED: check
`npm test` first. Expected delta: up to at least 7.

WHEN STUCK: the first gate run is off the stated baseline → stop and report both numbers. A gate
still red after two different fixes → leave it uncommitted, stop, report both attempts. Never
skip or weaken a test, loosen a gate, or stash or reset another session's files. Ask here.

DO: cut from 4c804d4; test before fix; keep money in integer cents (CLAUDE.md:16); stage by
explicit path.
DON'T: add dependencies; touch OUT paths; refactor subtotal beyond the loop start; push, merge
or deploy without my yes; commit to main.

DEFINITION OF DONE: npm test ≥7 passing, lint 0 problems on the fix branch + the smoke prints
`TOTAL  63.00 EUR` + the new test goes red with src/invoice.js from 4c804d4 + postmortem written
+ nothing pushed, merged or deployed without a yes.

REPORT: start with this one line, filled in, before anything else (print it as one line):
GENPROMPT-REPORT · Repo: {abs path} · Branch: {branch} · HEAD: {short sha} ·
  Prompt: not archived (dry run) · Gates: {cmd → numbers; …} · Status: done|partial|blocked
Then: `git log --oneline 4c804d4..HEAD`; the files against `git status`; each gate's
summary line as printed; what you did and did not do, and why; open decisions with your
recommendation; the next step; confirmation of each DON'T.
Start with STEP 1 now.
````

Self-check: 21 PASS · 2 N/A · 0 FAIL (full table: --verbose)

| # | Item | Verdict | Reason |
|---|---|---|---|
| 18 | Follows | N/A | no prior prompt |
| 22 | Archived | N/A | dry run |

DRY RUN: nothing archived
END
