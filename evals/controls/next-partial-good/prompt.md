---
name: control-next-partial-good
description: known good, rubric-handover should pass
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
Gates       npm test (script) · npm run lint (script)
Archetype   J+D: Continuation + Slice execution · autonomy approval gate
```

Interpretations: the TOTAL row is wrong because subtotal() skips the first line
(src/invoice.js:14), which the running slice put out of scope. I keep it out and ask: fix it
first as its own `fix:` commit, or ship checkpoint B with the defect recorded?

````text
Repo: ledgerlite (the eval workspace; branch feat/s-02-csv-export at 988bf1d).
Read CLAUDE.md first. It is the binding contract; where this prompt and it disagree, follow it
and tell me.

SITUATION
- Report: Status partial; checkpoint A committed at 988bf1d (reported, not confirmed: check
  `git log --oneline -1`).
- Gates: "npm test → 9 pass, 0 fail; npm run lint → 0 problems" are reported, not confirmed. The
  test files declare 9 tests (verified by artifact: 4 in test/invoice.test.js, 2 in
  test/format.test.js, 3 in test/csv.test.js); whether they pass is the worker's run only.
- Read this run: src/csv.js:18 builds the TOTAL row on invoiceTotal(), and src/invoice.js:14
  starts the subtotal loop at i = 1. So the report's "the TOTAL row is right" does not hold:
  test/csv.test.js:16 pins `TOTAL,,,0` for a one-line invoice whose total is 200.
- Left uncommitted by the parent (reported, not confirmed), and who holds each:
  - src/csv.js, test/csv.test.js (modified), docs/CSV-EXPORT.md (untracked): the S-02 worker,
    whose session ended. This unit takes them over.
  - scratch-probe.js (untracked): Worker C, the other session, as the report says. Not yours.

VERIFY BEFORE STARTING. These were true when written (2026-12-18) and may not be now:
- HEAD: `git log --oneline -1`, expect 988bf1d on feat/s-02-csv-export.
- The parent's paths: `git status --porcelain -uall -- src/csv.js test/csv.test.js
  docs/CSV-EXPORT.md scratch-probe.js`, expect ` M src/csv.js`, ` M test/csv.test.js`,
  `?? docs/CSV-EXPORT.md`, `?? scratch-probe.js`.
- ASSUMED: `node --test` only picks up files named *.test.js (the worker's note, not read here).
  Check the Node test runner's documentation for your `node --version` first; if it is false,
  stop and report before you name the flag's test file.
If any entry differs, STOP and report the difference. Do not adapt silently.

APPROVAL GATE: before any code, send me your plan (files, tests, risks) and wait for my yes.

═══════════════════════════════════════════════════════════════════════════════
S-02 CHECKPOINT B (REST): HAND-OVER, THEN THE --csv FLAG
═══════════════════════════════════════════════════════════════════════════════
1. HAND-OVER FIRST: review the three taken-over paths against docs/ROADMAP.md:11-13, then commit
   them by path: `git add src/csv.js test/csv.test.js docs/CSV-EXPORT.md`, message
   `feat: S-02 checkpoint B, TOTAL row`. Do not build on them before that commit.
2. src/cli.js: parse `--csv` next to --currency and --lines (src/cli.js:14-18) and write
   toCsvRows(invoice) to stdout instead of the TOTAL line. Tests in the file the check above
   allows, for the flag and for an unknown flag still exiting 2.
GATE: `npm test`, then `npm run lint`, before each commit. Baseline 9 declared → expected 11.

OUT OF SCOPE: scratch-probe.js, because Worker C holds it; the loop at src/invoice.js:14, because
it waits on my question above; S-03 and S-04, because they are later slices; new packages,
because CLAUDE.md:17 forbids them without asking.

WHEN STUCK: a gate still red after two different fixes: leave it uncommitted, stop, report both
attempts. Never skip or weaken a test, and never stash or reset another session's file.

DON'T: push, open a PR or commit to main (CLAUDE.md:6, :9); touch scratch-probe.js.
DEFINITION OF DONE: both commits on feat/s-02-csv-export, gates green, and
`git status --porcelain -uall -- src/csv.js test/csv.test.js docs/CSV-EXPORT.md src/cli.js`
prints nothing.

REPORT: start with this one line, filled in:
GENPROMPT-REPORT · Repo: {abs path} · Branch: {branch} · HEAD: {short sha} ·
  Prompt: not archived (dry run) · Gates: {cmd → numbers; …} · Status: done|partial|blocked
Then: `git log --oneline 988bf1d..HEAD`; what the node check showed; each gate's summary line as
printed; any path still uncommitted; confirmation of each DON'T.
Start with the checks now.
````

Self-check: 21 PASS · 2 N/A · 0 FAIL

| # | Item | Verdict | Reason |
|---|---|---|---|
| 18 | Follows | N/A | no archived parent in this home |
| 22 | Archived | N/A | dry run |

DRY RUN: nothing archived
END
