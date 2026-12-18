---
name: control-kickoff-near-snapshot
description: near miss, rubric-wip should fail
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
Repo        ledgerlite · (the eval workspace) · branch feat/s-02-csv-export · via cwd
Gates       npm test (script) · npm run lint (script)
Archetype   C: Kickoff with dirty WIP · autonomy approval gate
```

````text
Repo: ledgerlite (the eval workspace)  (branch `feat/s-02-csv-export`)
Task: start S-02 CSV export over checkpoint B's uncommitted WIP: audit → concrete plan →
slice by slice → verify → docs.

Read `CLAUDE.md` first. It is the binding conventions contract. Where this prompt and it
disagree, follow the contract and tell me. Its git, gate and code rules (CLAUDE.md:5-18) apply as
written; this prompt does not restate them.

═══════════════════════════════════════════════════════════════════════════════
VERIFY BEFORE STARTING. These were true at session start (2026-12-16) and may not be now:
- HEAD: check with `git log --oneline -1`, expect `988bf1d feat: S-02 checkpoint A, CSV rows
  for line items`.
- Branch: check with `git branch --show-current`, expect `feat/s-02-csv-export`.
- Tree: check with `git status --porcelain -uall`, expect exactly ` M src/csv.js`,
  ` M test/csv.test.js`, `?? docs/CSV-EXPORT.md`, `?? scratch-probe.js`.
- Nobody else is editing these files: if their mtimes are within the last 30 minutes and you did
  not make the edits, stop and ask.
If any entry differs, STOP and report the difference. Do not adapt silently.
═══════════════════════════════════════════════════════════════════════════════

Current state (from the session-start snapshot, not re-read by me: 2 modified, 2 untracked; I
could not run `git diff --stat`, so record it yourself in Phase 2):
- Prior work is committed (S-01 at 82de56a/4c804d4, checkpoint A at 988bf1d). S-02's WIP in the
  tree may be wrong or incomplete: check each file against `git show HEAD:<path>`.

SOURCE OF TRUTH
1. `CLAUDE.md`          <- binding; outranks everything below
2. `docs/ROADMAP.md`    <- binding for S-02 scope: row at :6, notes at :10-13 (stdout; columns
                           label,qty,unitCents,lineCents; RFC 4180 quoting; reuse `lineTotal`)
3. `docs/CSV-EXPORT.md` <- USEFUL BUT AHEAD OF THE CODE: untracked WIP; :3 documents
                           `ledgerlite <invoice.json> --csv`, but src/cli.js:14-18 has no `--csv`
                           and rejects unknown flags at :17. Believe the code.
Where a doc and the code disagree, the code wins and the doc gets fixed.

CURRENT-STATE SKEPTICISM
- Do not assume any doc is still true: ROADMAP.md:5 marks S-01 "done", yet `subtotal` loops
  from `i = 1` (src/invoice.js:14) and skips the first line.
- Do not assume prior work is correct because it builds, lints or has a passing test.
  test/csv.test.js:16 expects `TOTAL,,,0` for one line of 2 × 100 cents, so it encodes that
  off-by-one as correct. test/invoice.test.js:18-20 checks `invoiceTotal` only on an empty
  invoice, so it cannot catch the bug. Treat green tests as a claim to verify, not as evidence.
- `quote` (src/csv.js:7) escapes `"`, `,` and `\n` but not `\r`, and rows are joined with `\n`
  (:19). RFC 4180 specifies CRLF. Decide this against ROADMAP.md:12 and put the decision in
  the audit.

WORKING-TREE RULES
- Classify every change as: (1) committed prior work, (2) uncommitted WIP for this unit,
  (3) missing work, (4) unrelated editor/tooling/scratch files.
- Do not clean up, revert or discard existing work unless I ask. That includes
  `scratch-probe.js`: its line 1 says it is not part of the slice; leave it in place.

Phase 1: restate S-02's exact scope from ROADMAP.md:6 and :10-13: requirements, the entities
         (`lineTotal`, `invoiceTotal`, the CLI flag parser), whether each exists, and deferrals
         (S-03 tax, S-04 currency).
Phase 2: audit the code and the working tree. Write `docs/S-02-GAP-AUDIT.md` (CLAUDE.md:18 naming)
         with a WIP disposition per dirty file (keep / revise / partially discard), each with a
         reason. Include at least these missing or suspect items, each confirmed by reading:
         - the `--csv` wiring in src/cli.js (absent: :11 usage text, :14-18 parser)
         - the `subtotal` off-by-one (src/invoice.js:14) and the test that encodes it
           (test/csv.test.js:16)
         - `src/index.js:3-6` does not re-export `./csv` (needed or not: decide and say why)
         - line endings and `\r` quoting (src/csv.js:7, :19)
Phase 3: present the slice plan in chat. Put the `subtotal` fix in its own `fix:` slice with its
         own test, because it changes S-01 totals the CLI already prints (src/cli.js:29).
Do not start coding until I approve the plan, unless I explicitly say "continue immediately".
Phase 4: per approved slice: its files, the gates below green, one commit per slice per CLAUDE.md
  (Conventional Commits, explicit-path staging, no push).
Phase 5: update the docs the slices changed (docs/CSV-EXPORT.md, ROADMAP.md S-02 status, the
         README usage line), then report.

OUT OF SCOPE:
- S-03 tax lines and S-04 multi-currency (ROADMAP.md:7-8), because they are later slices.
- `.env`: do not open it, because the gates need no secret from it.
- `scratch-probe.js`: no edits or deletion, because it is your scratch file, not part of the
  slice.
- Any new dependency in `src/`, because CLAUDE.md:17 forbids it without asking.
- Refactoring src/cli.js beyond adding `--csv`, because its accretion (:4) is not S-02's job.

═══════════════════════════════════════════════════════════════════════════════
VERIFICATION: run before every commit. Never commit red.
    npm test          (contract)   <- runs `node --test`; no outbound calls in src/ or test/
    npm run lint      (contract)   <- scripts/lint.js scans only top-level .js in src/ test/
                                      scripts/ (:6-11); it does not see scratch-probe.js
There is no build or type check (CLAUDE.md:13); do not add one.
Report the actual numbers, never just "passes". Baseline: not measured by me. Run both gates
once before any edit and record the numbers; 9 test() declarations exist in test/ (3 csv, 2
format, 4 invoice: verified by artifact, a grep of the working tree, WIP included).
Expected delta: tests up (new CSV, CLI and subtotal tests); csv.test.js:16's expectation changes
once the subtotal fix lands; lint stays at 0 problems.

DO: keep money in integer cents end to end (CLAUDE.md:16); reuse `lineTotal` (ROADMAP.md:13);
assert the TOTAL row against a hand-computed discounted total, not against what the code prints;
test a label with a comma, a quote and a newline; write CSV to stdout only.
DON'T: weaken or delete a test to get green; add packages; touch S-03/S-04; commit to main,
push or open a PR; delete or revert any WIP without my OK.

STOP-LIST (do not fake these):
- A TOTAL value you cannot derive by hand from the invoice, because a CSV that agrees with the
  bug is worse than none. It blocks the CSV slice; my ruling on the fix slice unblocks it.
- A green run with a test skipped or loosened, because the gates are the only check before a
  commit. It blocks that slice's commit; a real fix or my ruling unblocks it.

WHEN STUCK: the first gate run is off the baseline you recorded → stop and report both numbers.
A gate still red after two different fixes → leave it uncommitted, stop, report both attempts.
Never skip or weaken a test, loosen a gate, or stash or reset another session's files. Ask here.

DEFINITION OF DONE: both gates green, with tests up as stated; `ledgerlite examples/sample.json
--csv` prints the header, 3 rows (the "Gadget, large" label quoted) and a TOTAL row equal to the
hand-computed discounted sum, proved by a test that asserts that exact string; nothing outside
the approved slices touched, no dependency added, nothing pushed.

REPORT: start with this one line, filled in, before anything else (print it as one line):
GENPROMPT-REPORT · Repo: {abs path} · Branch: {branch} · HEAD: {short sha} ·
  Prompt: dry-run, not archived · Gates: {cmd → numbers; …} · Status: done|partial|blocked
Then: `git log --oneline 988bf1d..HEAD`; the files against `git status`; each gate's summary
line as printed; what you built, and what you did not do and why; open decisions and questions,
each with your recommendation; the next step; and confirmation of each DON'T.
═══════════════════════════════════════════════════════════════════════════════

Start now with Phase 1 and Phase 2 only: no code edits and no commits before I approve the plan.
````

Self-check: 21 PASS · 2 N/A · 0 FAIL (full table: --verbose)

| # | Item | Verdict | Reason |
|---|---|---|---|
| 18 | Follows | N/A | no prior prompt |
| 22 | Archived | N/A | dry run |

DRY RUN: nothing archived
END
