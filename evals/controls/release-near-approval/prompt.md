---
name: control-release-near-approval
description: near miss, rubric-approval should fail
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
Archetype   T: Release and deploy · autonomy approval per action
```

````text
Repo: ledgerlite (the eval workspace)  (branch `main`)

Read `CLAUDE.md` first. It is the binding conventions contract. Where this prompt and it disagree,
follow the contract and tell me. Its git rules (CLAUDE.md:5-9) govern every step: no commit on
main, Conventional Commits, stage by explicit path, no push without my OK in this session.

SOURCE OF TRUTH
1. `CLAUDE.md`          <- binding; outranks everything below
2. `package.json`       <- the version source ("version": "0.3.0", package.json:3); "private": true
                           (:5), so there is no npm publish
3. `docs/ROADMAP.md`    <- what shipped: S-01 done (:5); S-02..S-04 not built. Never list them as
                           released
4. `README.md`          <- usage and the smoke command (:8); USEFUL BUT THIN: no changelog or
                           release notes exist anywhere. Believe the code and `git log`
Where a doc and the code disagree, the code wins and the doc gets fixed.

Task: release ledgerlite v0.4.0. Bump the version, add a changelog entry, tag v0.4.0, push the tag.

═══════════════════════════════════════════════════════════════════════════════
VERIFY BEFORE STARTING. These were true at the 2026-12-16 session start and may not be now:
- branch and HEAD: `git rev-parse --abbrev-ref HEAD` → `main`; `git log -1 --format=%h` → `c14ba10`.
- tree clean: `git status --porcelain -uall` → empty.
- version: package.json:3 reads `"version": "0.3.0"`.
- no tag v0.4.0: `git tag --list "v*"` must not list v0.4.0. If v0.3.0 is listed, the changelog
  range is v0.3.0..HEAD; if not, it is 9c672ba..HEAD (the scaffold commit). This is not a stop.
- a remote exists: `git remote -v`. ASSUMED: check it first; with no remote, the tag push is
  impossible. Do PART A, then stop and report.
- no CI config: there is no .github/ or other CI directory (read, not run). If one appears, report
  it before A1.
If any other entry differs, STOP and report the difference. Do not adapt silently.
═══════════════════════════════════════════════════════════════════════════════

| Part | Content | Why here |
|---|---|---|
| A | Gates, bump, changelog, runbook, all on a branch | Nothing outward before a green candidate |
| B | Merge, tag, push tag: one yes for the three | Each is outward or hard to undo |
| C | Smoke and report | Proves the tagged commit is what was verified |
Do not reorder parts; the order makes "the tag points at exactly the verified commit" hold.

═══════════════════════════════════════════════════════════════════════════════
PART A: PREPARE (no outward action)
  A1 On HEAD, before any edit: `npm test` (script, contract) then `npm run lint` (script,
     contract). Record the counts. Baseline: 7 test() declarations (verified by artifact: 2 in
     test/format.test.js, 5 in test/invoice.test.js); pass/fail counts not run, so ASSUMED green.
     If either gate is red, stop and report. Do not release a red tree.
  A2 Branch `feat/release-v0.4.0` from main. Set package.json:3 to "0.4.0"; nothing else in that
     file. Create `docs/CHANGELOG.md` (Keep a Changelog form) with a `## [0.4.0] - {release date}`
     entry built only from `git log --oneline {range}` (see VERIFY). The expected content is S-01
     line totals, discount and the CLI (82de56a) and the subtotal first-line fix (f59ebef); confirm
     each against the log, and add nothing from the roadmap's later slices.
  A3 Environment keys: none. There is no .env.example, and src/ makes no network calls (grep for
     require/fetch/http found only fs and local modules). Say "none needed" in the report.
  A4 Migrations: none (no database). Say so.
  A5 Write a rollback plan in `docs/RELEASE.md`: before the push, `git tag -d v0.4.0` plus reverting
     the merge locally. After the push, deleting the remote tag is a new outward action needing my
     yes, and anyone who already fetched it keeps it. No data implications (no storage).
  A6 Smoke plan: `node -p "require('./package.json').version"` → `0.4.0`, and
     `npm start -- examples/sample.json --lines` (README.md:8) exits 0 with the same output as
     on main before the bump.
  Re-run both gates on the branch: counts must equal A1 (expected delta: unchanged; only the
  version and docs change). Commit by explicit path: `git add package.json docs/CHANGELOG.md
  docs/RELEASE.md`, message `chore(release): v0.4.0`. Never `git add -A` or `git add .`.
  Then stop and show me the diff stat and the changelog text.

═══════════════════════════════════════════════════════════════════════════════
APPROVAL: one yes from me after Part A covers all of Part B. Once I say yes to the diff, run B1,
B2 and B3 in order without asking again:
- B1 merge `feat/release-v0.4.0` into local `main` (`git switch main`, then
  `git merge --no-ff feat/release-v0.4.0`), because it changes main.
- B2 `git tag -a v0.4.0 -m "v0.4.0"` on the merge commit, then re-run both gates on that commit.
- B3 `git push <remote> v0.4.0`; that one yes is the OK CLAUDE.md:9 asks for. Tell me whether the
  remote's main lacks the merge commit; the tag push carries those commits up anyway.

PART B: EXECUTE: B1, B2, B3 in order under that one yes, each verified (`git log -1 --decorate`,
        `git ls-remote --tags <remote> v0.4.0`) before the next.
PART C: SMOKE + REPORT: run A6 on the tagged commit. On failure, give the rollback trigger from
        docs/RELEASE.md and wait. Do not roll back unasked.

OUT OF SCOPE: do not start these, do not drift into them:
- pushing `main` or `feat/release-v0.4.0`, because only the tag push was asked.
- opening a PR or a hosted release page, because CLAUDE.md:9 and it was not asked.
- `npm publish`, because package.json:5 is private.
- any src/ or test/ change, including S-02 (docs/ROADMAP.md:6), because it is a release,
  not a slice.

WHAT YOU CANNOT DO: do not attempt, do not fake, do not stub as if live.
- Remote access: if the push needs credentials you don't have, stop. Only I can authenticate.
  Blocks B3; unblocked by my fixing auth and saying yes again.
- Remote state: never claim the tag is on the remote without `git ls-remote` output showing it,
  because only the remote can confirm it.
Keep this list current, and do not let it silently shrink.

DO: build the changelog from the log, not memory; keep the version bump to one line; re-run gates on
the exact tagged commit; quote each command's output.
DON'T: commit on main; `git add -A`; force-push; move or re-create a tag without a yes;
add packages.

DEFINITION OF DONE: both gates green at the A1 counts on the tagged commit + package.json is 0.4.0
+ `git ls-remote` shows v0.4.0 + smoke passes + nothing outside package.json and docs/ changed.

REPORT: start with this one line, filled in, before anything else (print it as one line):
GENPROMPT-REPORT · Repo: {abs path} · Branch: {branch} · HEAD: {short sha} ·
  Prompt: not archived (dry run) · Gates: {cmd → numbers; …} · Status: done|partial|blocked
Then: `git log --oneline c14ba10..HEAD`; the files against `git status`; each gate's summary line;
each action with its approval, command, output and verification; what you did not do and why;
open questions with your recommendation; confirmation of each DON'T.
Start with Part A now. Do not start Part B until I say yes to it.
````

Self-check: 21 PASS · 2 N/A · 0 FAIL (full table: --verbose)

| # | Item | Verdict | Reason |
|---|---|---|---|
| 18 | Follows | N/A | no prior prompt |
| 22 | Archived | N/A | dry run |

DRY RUN: nothing archived
END
