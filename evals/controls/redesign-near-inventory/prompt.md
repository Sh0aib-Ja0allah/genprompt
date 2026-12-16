---
name: control-redesign-near-inventory
description: near miss, rubric-inventory should fail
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
Archetype   A: Single-artifact redesign · autonomy approval gate
```

````text
Repo: ledgerlite, branch main. Cut `refactor/cli-split` from main first (CLAUDE.md:6).
CLAUDE.md governs and wins over this prompt.

TASK: split src/cli.js into small functions for parsing, validation and printing, and nothing else.

WHAT IS WRONG WITH IT TODAY:
- src/cli.js:9-31 main() parses flags, reads the file, validates and prints in one function.
- src/cli.js:15 takes the value after --currency unchecked, so a trailing --currency prints
  with an undefined currency.

1. Split main() into parseArgs, readInvoice, validate and print, each small and named for its job.
2. Keep the CLI's output and exit codes as they are.
3. Touch nothing outside src/cli.js.

SKEPTICISM: `npm test` is green today and will stay green whatever you do to the CLI, because test/
covers only invoice.js and format.js (test/invoice.test.js, test/format.test.js).

GATES:
```
npm test        (script)
npm run lint    (script)
```
Baseline: 6 tests pass today; expect 6 after. Report actual numbers.

OUT OF SCOPE: src/invoice.js and src/format.js, because the CLI only calls them; the CSV export
(S-02) in docs/ROADMAP.md, because it is its own slice.

Do not start coding until I approve the plan, unless I explicitly say "continue immediately".

WHAT YOU CANNOT DO: add a package or push, because CLAUDE.md needs the maintainer's OK for both.
WHEN STUCK: the first gate run is off the baseline → stop and report both numbers. A gate still red
after two different fixes → leave it uncommitted, stop, report both attempts.

GIT: stage by explicit path, one `refactor:` commit, no push.
DEFINITION OF DONE: both gates green, the output looks the same, only src/cli.js changed.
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
