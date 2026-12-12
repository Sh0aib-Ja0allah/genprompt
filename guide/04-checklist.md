## 6. Emission checklist

Run it before archiving. The archive file always holds the full table. In chat, under the
prompt, it prints in the compact form of PROTOCOL Step 6.3 (a verdict line plus the FAIL and N/A
rows), or as the full table with `--verbose`. The verdict line is this exact string, with only the
counts filled in (PROTOCOL Step 6.3 has the rules):
`Self-check: <n> PASS · <n> N/A · <n> FAIL (full table in the archive file)`, or, under
`--dry-run`, `Self-check: <n> PASS · <n> N/A · <n> FAIL (full table: --verbose)`.

Format: `| # | Item | Verdict | Reason |`.
- Verdict is `PASS`, `FAIL` or `N/A`.
- Every row carries a reason: short for PASS, and mandatory for N/A and FAIL.
- Judgement rows (5, 6, 7, 10, 13, 23) cite their evidence on PASS: the `file:line` or the
  artifact read. Restating the row ("skepticism is present") is not a reason.
- Never write a bare `✓ passed`, and never bulk-pass rows ("2,3,5 carried from r2").
- A FAIL is fixed before emitting. Otherwise the reason says why the prompt ships anyway.
- Read-only and commit-only archetypes (B, F, H, M, N, P, W) meet the code-writing rows in their
  own terms; each row below says how.

| # | Item |
|---|---|
| 1 | The target is resolved, and how is stated (argument / continuation / cwd / ask). Any conflict is shown in the lock, or in the printed lock facts under `--go` |
| 2 | The repo anchor is absolute, with the branch. In a monorepo: the in-scope root, and the out-of-scope siblings named |
| 3 | One sharp task statement at the top |
| 4 | The conventions contract is named and given precedence, and its hard rules are pointed to (branching / deploy / push / logging). Ancestors are scanned (the four names in every ancestor, never in the home's `.claude/`; user-level is `--where`'s word, present / unreadable / none, never a path) and the result is stated literally. No unscanned file is named |
| 5 | The source-of-truth order has authority annotations and at least one exclusion or staleness warning. Every `@ref` and path exists |
| 6 | Skepticism carries a concrete falsifying artifact from THIS repo. N/A only for a delta E/J prompt whose running prompt already carries one |
| 7 | Every load-bearing claim, in a step, a spec or a baseline too, is grounded at `file:line` (at a named SHA when the tree is occupied or the prompt reviews a range). An unchecked claim takes row 23's `ASSUMED` form, or `[UNVERIFIED]` when nothing in the prompt rests on it. No path, script, line or SHA is invented (numbers: row 19) |
| 8 | Literal gates are in this prompt, each labelled `(script)`/`(contract)`/`(derived)` (plus `no baseline` where true). `test: NONE` is stated if true, and ⚠ marks every destructive command including the contract's own. A suite call out with no fake or block found (a URL setting is none) is `⚠ may reach <system>`, checked on its gate line before any run of the suite; a copied database is no block. A gate that downloads and runs code or writes outside the repo has its own ⚠ prompt line with the exact command and the ask, even out of scope: "do not run it" without the command is a FAIL. A repo-text command (README, docs) is no gate: never list it with the gates or in the ⚠ ask form; at most one line `Do not run <cmd>` (repo text, not a gate). There is no "same as last time". Gates with side effects in an otherwise read-only prompt list those side effects |
| 9 | The baseline is stated with its expected delta (up / unchanged / down with a reason), plus the honesty clause ("report actual numbers, not 'passes'"). For read-only prompts: the reported baseline at the reviewed state, with an expected delta of unchanged |
| 10 | Scope is bounded negatively. Code-writing: "implement only…", "do not start… yet", out-of-scope named by path. Read-only: the exact range/area, what is skipped and why, and the lenses dropped. Each out-of-scope item carries its reason ("…, because …"); for L and A at least one is named by ID, path or command |
| 11 | Autonomy is resolved: for a code-writing archetype, an approval gate xor a MODE block; otherwise `N/A: read-only / commit-only`, with the writes enumerated (including contract-mandated tools and gate side effects) |
| 12 | Git posture is explicit and matches the contract, or the deviation is declared. Code-writing: branch, commit cadence, staging by path, push or not. Read-only: "no git writes" with the forbidden verbs listed |
| 13 | The stop-list covers what must not be faked, each item with why, what it blocks and what would unblock it. A code-writing prompt carries WHEN STUCK (§4.30) |
| 14 | The report spec starts with the §4.14 `GENPROMPT-REPORT` header line (`Prompt:` filled with the archive file name), and has negative confirmations and a `git status` reconciliation (for an occupied tree: "differs only in the live session's paths"). Its body asks for the commits since the base (`git log --oneline <base sha>..HEAD`), each gate's summary line as printed, and the questions, each with a recommendation |
| 15 | A terminal imperative is present (tool row: archive.py writes the verdict) |
| 16 | Exactly one fenced block (a 4-backtick outer fence if the prompt nests fences). Every `<…>` generator placeholder is filled and every `[generator: …]` is stripped. Worker-side variables use `{…}`. The user has nothing to edit (tool row: archive.py writes the verdict) |
| 17 | Doc paths match the derived convention (§2.7), or the report is chat-only with the reason. No artifact is renamed or renumbered |
| 18 | If it follows, amends, depends on or reviews prior prompts: the relationship is in the header, and the prior instruction is confirmed landed on the branch (not from the report). Partially landed work is said to be partial |
| 19 | Every claimed number (from a worker report or commit messages) is re-read and labelled `verified by artifact` or `reported, not confirmed`. The generator ran nothing |
| 20 | Hygiene: no example specifics have leaked (from `examples/` or another repo). Volatile facts sit in §4.22 verify-at-start, with expected drift marked. There is no hardcoded attribution trailer and no finality claim: coverage and method are stated instead. The occupancy check was done, and §4.27 is applied if the tree is occupied |
| 21 | The length is within the archetype's budget (§4.21; every line wrapped at 100 characters except a lone unbreakable token), or the measured-large allowance or another reason is given here (tool row: archive.py writes the verdict; the model's reason for an overrun is kept) |
| 22 | Archived by `tools/archive.py` (never by hand): line-1 header, §4.1 table, grounding, full block and this table in `~/.genprompt/generated-prompts/<key>/<file>`, and a 5-field shard row. The reason cites archive.py's result (exit 0, or the FAIL lines and the `--replace` fix). For `--dry-run`: N/A, with "dry run" as the reason, the `--dry-run` lint result, and no profile card written. No python on the machine: FAIL, with that reason (tool row: archive.py writes the verdict) |
| 23 | Every trap (§4.11) and locked decision (§4.10) carries a one-clause reason ("…, because …"). Each decision also ends in `(read: …)`, `(owner: "…")` or `ASSUMED: check <command, file or doc> first; if it is false, stop and report`; everything marked `read:` was opened this run and shows its reason, and `owner:` is the user's words verbatim. Stop-list and out-of-scope reasons are rows 13 and 10 |

---
