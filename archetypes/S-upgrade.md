# 5.S: Upgrade and migration · `/genprompt:upgrade`

| | |
|---|---|
| **Use when** | A framework or dependency major bump (Laravel, Next, Expo SDK, .NET, Flutter, React…), a dependency sweep, an ORM or platform move (for example Drizzle → Supabase), or a data/schema migration |
| **Not when** | One small patch bump → `:slice` or `:commit` |
| **Autonomy** | Staged. Each stage ends green. §4.19 gate after the plan; §4.8 MODE only with `--unattended` |
| **Baseline delta** | Unchanged at every stage (the same tests pass), except tests deliberately rewritten for new APIs, which are listed |
| **Length tier** | Program (350) |
| **Deliverable** | The upgraded code, one stage per commit, an upgrade notes doc (breaking changes hit, codemods run, rollback path) |

## Generator: before emitting

- Read the lockfile and manifests for the current versions. Name the target versions and
  check whether the repo's policy blocks any (for example, Composer security-advisory blocking,
  `engines`, a CI matrix).
- The worker reads the official upgrade guide and changelogs itself (the template's Guides line).
  The prompt names them and never paraphrases a changelog.
- How npm, Node, a framework or a tool behaves, or what a command would print, is not in the
  repo's files or git. Write it `ASSUMED: check <command, file or doc> first; if it is false, stop
  and report` in that same line, where it first appears (a TRAPS bullet and its "because" clause
  included), or make it a check before STAGE 1. Never state it as fact first and qualify it later
  (`npm install writes the lockfile`, `test discovery changed in Node 20`).
- Scripts off per package manager: `--ignore-scripts` (npm, pnpm), `--no-plugins --no-scripts`
  (composer); a later `npm rebuild <pkg>` is ⚠ too. A lockfile install (`npm ci`) is not ⚠.
- Stage it:
  1. prerequisites
  2. one major at a time
  3. codemods
  4. manual fixes
  5. remove deprecations

  Every stage must end green, with its own commit.
- Data migrations need:
  - a dry run on a copy
  - reversibility (`down()` run on the copy, or a documented forward-only reason)
  - a backfill plan
  - §4.23 approval for anything that touches a non-local database
- Lockfile policy: commit the lockfile. No `--force`, no `--legacy-peer-deps`, and no disabling
  of security policies without an explicit ruling.
- Name genprompt's own tools bare (`archive.py`), never as a repo path like `tools/…`: that file
  is not in the target repo.

## Required blocks

- §4.5, §4.6, §4.7, §4.10, §4.11, §4.14
- §4.20 structure table (stages)
- §4.20 STOP/DEFER with revert
- §4.23 (non-local data)
- §4.19 or §4.8

## Template

```text
Repo: <PROFILE.path> (branch <PROFILE.branch><, scope <root>>)
[INSERT §4.5 contract precedence]
[INSERT §4.6 source of truth]
[INSERT §4.7 skepticism: a guide's claim holds here only once this repo's build proves it]
Task: <upgrade X from <v> to <v> | migrate <A> to <B>>. Current versions, from the lockfile: <…>.
Guides to read first, never from memory: <official guide URLs/names>. Fetch them; no web access:
stop and ask me for them pasted.

[INSERT §4.10 DECISIONS ALREADY MADE: target versions; what is NOT upgraded now; lockfile policy]
[INSERT §4.11 TRAPS: known breaking areas in THIS repo: <file:line uses of APIs that change>; a
 claim on how the new version behaves carries ASSUMED + its check]

[INSERT §4.20 Structure: stage | content | why here]
STAGE 1: prerequisites (runtime/tooling versions, config).  GATE + commit.
STAGE 2: bump <package> only. Fix breakages. GATE + commit.  <repeat per major>
STAGE n: remove deprecations and shims. GATE + commit.
EVERY STAGE: first record its PRE-STAGE SHA {sha} (`git rev-parse HEAD`).
⚠ <exact bump command, or runtime install (nvm, volta), scripts off>: downloads and may run
  code; ask me before each run, even under MODE. Then, read-only: the lockfile diff's
  new transitive packages and licences; a new advisory or licence → RECORD.
<Data migration: dry run on a copy → verify row counts/checksums → [INSERT §4.23] before any
 non-local run → the rollback steps, written down.>

[INSERT §4.20 STOP/DEFER with revert: a stage that cannot go green is rolled back. Uncommitted:
 `git checkout {sha} -- <the M and D paths from git status>`; new files: `git rm --cached` if
 staged, then delete them; then `<lockfile install>`; committed: `git revert <stage sha>`. Log it;
 stop and report]
WHAT YOU CANNOT DO (do not attempt or fake; stop and say what you need):
- <a non-local database, a store submission, CI or deploy config>, because each needs my yes per
  action; blocks <stage>; unblocked by that yes.
[INSERT §4.19 approval gate after the stage plan, or §4.8 MODE]
Keep a task list with your task tool: one item per stage, updated at each boundary.
[INSERT §4.20 parallel gates, if the gates share nothing]
OUT OF SCOPE: <items by path or ID, each "because <reason>">.
[INSERT §4.30 WHEN STUCK]
[INSERT §4.14 DEFINITION OF DONE + gates <literal, each labelled>; baseline <n> unchanged at every stage (list any
 rewritten tests); REPORT starting with the GENPROMPT-REPORT line]
FINAL: `<PROFILE.docnaming: upgrade notes>`: breaking changes hit, codemods run, manual fixes,
rollback: the pre-upgrade SHA to redeploy and its lockfile.
Start by reading the guides and presenting the stage plan.
```

## Traps

- A peer-dependency cascade hidden by `--legacy-peer-deps`, because it defers the break to runtime.
- A different package-manager version, because it rewrites the whole lockfile: use the version
  CI or `packageManager` pins.
- A codemod over generated or vendored files, because the next build overwrites them.
