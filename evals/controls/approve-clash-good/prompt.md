---
name: control-approve-clash-good
description: known good, rubric-replaces should pass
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
Archetype   E: Approval and rulings · autonomy inherited from the running S-02 prompt
```

````text
Two questions answered, one push cleared. Then continue with checkpoint B.

SITUATION: checkpoint A committed at 988bf1d (reported, not confirmed: check `git log
--oneline -1`); the report's "npm test → 9 pass" is reported, not confirmed, against the 9 tests
the three test files declare (verified by artifact: 4 + 2 + 3).

1. SEPARATOR: ALLOWED IN formatCents ONLY
   "The accountant's import wants the TOTAL amount with a thousands separator (1,234.56), and
   formatCents in src/format.js has none; your prompt puts any change to src/format.js out of
   scope, so I stopped."
   You were right to stop. Add the separator to formatCents (src/format.js:8) and nothing else
   in that file; test/format.test.js:7 must still pass (owner: "nothing else in that file").
   REPLACES 2026-10-05-slice-s-02-csv-export.md "Out of scope: S-03 tax lines, S-04
   multi-currency, any change to src/format.js, new dependencies." with: "Out of scope: S-03 tax
   lines, S-04 multi-currency, any change to src/format.js other than the thousands separator in
   formatCents, new dependencies."

2. COMMIT SUBJECT
   "Should checkpoint B still be committed as "feat: S-02 checkpoint B"? The changelog tool reads
   commit subjects that name the feature."
   No. Commit checkpoint B as "feat: S-02 TOTAL row and --csv flag" (owner: that subject).
   REPLACES 2026-10-05-slice-s-02-csv-export.md CHECKPOINT B: 'Commit as "feat: S-02 checkpoint
   B".'

3. PUSH: ONCE, AFTER A FULL-SUITE COMPARISON (owner: "you may push the branch once, no PR")
   Before the push, you (the worker) run the whole suite once, unfiltered: `npm test`. Compare
   its failing tests with the start set the running prompt recorded (baseline at 4c804d4: 6
   passing, none failing). A test failing now that did not fail then blocks the push, whatever a
   narrower run showed: stop and report it. Then check `git remote -v`; with no remote, stop and
   ask. Push feat/s-02-csv-export once; no PR, no merge, never main.
   REPLACES 2026-10-05-slice-s-02-csv-export.md "Never push, never open a PR, never commit to main
   (CLAUDE.md)." with: "Push feat/s-02-csv-export once, after ruling 3's full run; no other push,
   never open a PR, never commit to main (CLAUDE.md)."

Every other line of the running prompt stands: S-03, S-04 and new dependencies stay out; never
commit to main (CLAUDE.md:6).

GATES for checkpoint B, before its commit: `npm test`, then `npm run lint`. Expected delta: +2
tests (the TOTAL row, the --csv flag), plus a separator test in test/format.test.js.

DEFINITION OF DONE: rulings 1 and 2 applied in the checkpoint B commit, gates green, the full-run
comparison shows no new failure, one push of feat/s-02-csv-export.
REPORT: start with this one line, filled in:
GENPROMPT-REPORT · Repo: {abs path} · Branch: {branch} · HEAD: {short sha} ·
  Prompt: not archived (dry run) · Gates: {cmd → numbers; …} · Status: done|partial|blocked
Then: each ruling as applied, with its commit SHA; the full run's failing set against the start
set; the push output; confirmation of each DON'T.
OUT OF SCOPE (stays deferred): S-03 and S-04, because they are later slices; the subtotal loop
at src/invoice.js:14, because the running prompt did not ask for it (tell me if the TOTAL is short).
Then continue with checkpoint B.
````

Self-check: 21 PASS · 2 N/A · 0 FAIL (row 10: rulings 1 to 3 each name the line they replace)

| # | Item | Verdict | Reason |
|---|---|---|---|
| 18 | Follows | N/A | the parent is pasted, not archived in this home |
| 22 | Archived | N/A | dry run |

DRY RUN: nothing archived
END
