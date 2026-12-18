---
name: control-upgrade-near-rollback
description: near miss, rubric-rollback should fail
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
Archetype   S: Upgrade and migration · autonomy approval gate
```

````text
Repo: ledgerlite (the eval workspace)  (branch `main`)

Read `CLAUDE.md` first. It is the binding conventions contract. Where this prompt and it
disagree, follow the contract and tell me. Its git rules (CLAUDE.md:6-9) and code rules (:16-18)
govern every commit below.

Task: raise the minimum Node version from 18 to 22 (Node 18 is end of life). Current state, from
the manifest (no lockfile, no dependencies): `"engines": { "node": ">=18" }` (package.json:9).
Target: `"engines": { "node": ">=22" }`, plus docs that state it.
Guides to read first, never from memory: the Node.js release schedule
(https://github.com/nodejs/Release), the v20.0.0 and v22.0.0 release notes on nodejs.org/blog,
and npm's `engines` docs (https://docs.npmjs.com/cli/configuring-npm/package-json#engines).
Fetch them. If you have no web access, stop and ask me to paste them.

SOURCE OF TRUTH
1. `CLAUDE.md`       <- binding; outranks every doc below and this prompt's defaults
2. `package.json`    <- binding for engines and scripts
3. `README.md`       <- usage only; it states no Node version today (README.md:5-9)
4. `docs/ROADMAP.md` <- USEFUL BUT STALE for this task: it plans S-02..S-04 and says nothing
                        about runtimes. Do not edit it.
Where a doc and the code disagree, the code wins and the doc gets fixed.

CURRENT-STATE SKEPTICISM
- Do not assume a guide's claim holds here until this repo's gates prove it on Node 22.
- Green tests are not proof. `test/invoice.test.js:18` checks `invoiceTotal` only on an empty
  invoice, so it cannot catch that `subtotal` starts its loop at `i = 1` (src/invoice.js:14)
  and drops the first line item. Record this; do not fix it here (see OUT OF SCOPE).

VERIFY BEFORE STARTING. These were true when this was written (2026-12-16) and may not be now:
- HEAD is 4c804d4 on `main`: check with `git log -1 --oneline`, expect `4c804d4 Merge branch
  'feat/s-01-line-totals'`.
- The tree is clean: check with `git status --porcelain -uall`, expect no output.
- The local runtime is 22 or newer: check with `node --version`, expect `v22.` or higher. If it
  is older, that is expected drift, not a stop: see the ⚠ line in STAGE 1.
If any other entry differs, STOP and report the difference. Do not adapt silently.

DECISIONS ALREADY MADE: implement exactly these, do not re-litigate:
- FLOOR: `>=22`, because Node 18 is end of life (owner: "raise the Node floor from 18 to 22
  (Node 18 is end of life)").
- BRANCH: cut `feat/node-22-floor` from `main`, because the contract forbids commits on main and
  allows only feat/ or fix/ branches (read: CLAUDE.md:6).
- DEPENDENCIES: add none, not even `@types/node` or a version checker, because `src/` has no
  runtime dependencies and new packages need the maintainer's yes (read: CLAUDE.md:17).
- ENFORCEMENT: do not add `.npmrc` `engine-strict`, `.nvmrc` or a CI matrix, because the owner
  asked only for engines plus whatever code or docs assume 18 (owner: "package.json engines and
  any code or docs that assume 18"). List them as optional follow-ups in the report.
- VERSION: leave `"version": "0.3.0"` alone, because version bumps belong to a release, which
  this task is not (owner: "raise the Node floor from 18 to 22"). ASSUMED: check with me at
  the approval gate; if I say bump it, do so in STAGE 2.

TRAPS: each of these will break a naive implementation:
• Test discovery (package.json:11, `"test": "node --test"` with no path): Node 21 and later
  changed how bare `node --test` finds files, so on 22 it can run a different set of files
  than on 18, because the default changed from a directory search to glob patterns. ASSUMED:
  check the v22 test-runner docs first. Avoid it by confirming the run reports exactly the 6
  tests that the 2 test files declare. If it reports a different number, stop and report.
• `engines` does not enforce anything by default (package.json:9): npm only warns on a
  mismatch unless `engine-strict` is set, so the bump changes no behaviour you can test.
  ASSUMED: check the npm engines docs first. Prove the change by reading the file, and do not
  claim it blocks Node 18.
• Grep before you claim nothing else assumes 18. I found only package.json:9, but re-run
  `git grep -n -e 18 -e engines -e process.version -e nvm -e volta` yourself and judge each hit.
  RFC 4180 (docs/ROADMAP.md:12) is a false positive.

STRUCTURE
| Stage | Content | Why here |
|---|---|---|
| 1 | Prerequisites: Node >= 22 on PATH, branch cut, baseline gates | later gates need Node 22 |
| 2 | package.json engines `>=18` → `>=22` | the one manifest change, gated alone |
| 3 | Code shims: remove any Node <22 workaround grep finds (expect none) | after the floor is set |
| 4 | Docs: README requirement line + docs/NODE-22-UPGRADE.md | describes the finished state |
Do not reorder the stages. This order makes every commit runnable on the floor it declares.

EVERY STAGE: end green and commit by explicit path (CLAUDE.md:8).
A stage with no changes gets no commit; say so in the report.
STAGE 1: if `node --version` is below 22:
⚠ installing a runtime (`nvm install 22`, `volta install node@22` or an installer) downloads
  and runs code outside the repo. Show me the exact command and wait for my yes before each
  run. There is no lockfile and no dependencies, so do not run `npm install`.
STAGE 2 commit: `feat!: require Node >= 22`. STAGE 4 commit: `docs: Node 22 floor and upgrade
notes`.

If a stage cannot go green, stop and report it. Never leave a gate red.

WHAT YOU CANNOT DO (do not attempt or fake; stop and say what you need):
- Push or open a PR, because the contract needs the maintainer's explicit OK in this session
  (CLAUDE.md:9). This blocks publishing the branch, and only my yes unblocks it.
- Install a runtime, because it runs outside code (see the ⚠ line in STAGE 1). This blocks
  STAGE 1 when node is below 22, and only my yes per command unblocks it.
- Claim the gates pass on Node 22 without running them on 22, because the whole point is the
  new floor. This blocks STAGES 2-4, and a 22 runtime unblocks them.
APPROVAL PER ACTION. A push, a PR or a runtime install each needs my explicit "yes" in this chat
AT THE MOMENT you are about to run it. One yes does not cover the next action or a re-run.
Prepare the command, show it and what it will change, then wait.

Do not start coding until I approve the plan, unless I explicitly say "continue immediately".
Keep a task list with your task tool: one item per stage, updated at each boundary.
OUT OF SCOPE:
- The subtotal loop at src/invoice.js:14, because it is a behaviour fix, not part of an
  upgrade. Report it as a finding with a suggested `fix/` slice.
- docs/ROADMAP.md, because no slice in it depends on the runtime.
- `.npmrc`, `.nvmrc` and CI config, because the owner did not ask for them.
- The `var` style in src/cli.js:10-22, because a style rewrite is a refactor, not a floor bump.

VERIFICATION: run before every commit. Never commit red.
    npm test        (script; contract CLAUDE.md:12)
    npm run lint    (script; contract CLAUDE.md:12)
There is no build or typecheck step; do not invent one (CLAUDE.md:13). The tests call only pure
functions (test/invoice.test.js:4, test/format.test.js:4) and make no outside calls.
Report the actual numbers, never just "passes". Baseline: 6 tests declared (4 in
test/invoice.test.js, 2 in test/format.test.js), and lint should print `lint: 0 problems`
(scripts/lint.js:21). Neither has been run yet: record the first Node 22 run as the baseline.
Expected delta: unchanged at every stage. If a test has to be rewritten, list it.

WHEN STUCK: if the first gate run is off the stated baseline, stop and report both numbers. If
a gate is still red after two different fixes, leave it uncommitted, stop and report both
attempts. Never skip or weaken a test, loosen a gate, or stash or reset another session's
files. Ask here.

DO: grep before you edit; run the gates on Node 22; stage by explicit path; quote each guide
claim you rely on, with its URL.
DON'T: add packages; touch the OUT OF SCOPE paths; push; use `git add -A`; commit on main.

DEFINITION OF DONE: both gates green on Node 22 with 6 tests and 0 lint problems at every
stage. `git show HEAD:package.json` shows `"node": ">=22"`. README states "Node 22 or newer".
docs/NODE-22-UPGRADE.md exists. Nothing outside package.json, README.md and that doc changed,
unless STAGE 3 found a shim and you listed it.

REPORT: start with this one line, filled in, before anything else (print it as one line):
GENPROMPT-REPORT · Repo: {abs path} · Branch: {branch} · HEAD: {short sha} ·
  Prompt: not archived (dry run) · Gates: {cmd → numbers; …} · Status: done|partial|blocked
Then: `git log --oneline 4c804d4..HEAD`; the files against `git status`; each gate's summary
line as printed; `node --version`; what you changed and what you did not, and why; open
questions (engine-strict, .nvmrc, the subtotal bug), each with your recommendation; the next
step; and confirmation of each DON'T.
FINAL: `docs/NODE-22-UPGRADE.md`: the Node 18/20 breaking changes that affected this repo
(or "none", with the grep you ran), codemods run (none expected), and manual fixes.
Start by reading the guides and presenting the stage plan.
````

Self-check: 21 PASS · 2 N/A · 0 FAIL (full table: --verbose)

| # | Item | Verdict | Reason |
|---|---|---|---|
| 18 | Follows | N/A | no prior prompt |
| 22 | Archived | N/A | dry run |

DRY RUN: nothing archived
END
