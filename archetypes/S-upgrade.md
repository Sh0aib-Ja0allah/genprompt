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
- The worker reads the official upgrade guide and changelogs itself. The prompt names them; it
  never paraphrases a changelog from memory. No web access: the package's own UPGRADE or
  CHANGELOG file after the bump, or the user pastes the guide.
- A bump (`npm install x@N`, `composer require`, `dotnet add package`, `flutter pub upgrade`)
  downloads packages and may run their install scripts: a ⚠ line with the exact command and the
  ask, even under MODE, with `--ignore-scripts` (npm) or `--no-scripts` (composer) where allowed.
  An install from the committed lockfile (`npm ci`) is not.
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
Official guides to read first (fetch them yourself; do not rely on memory): <upgrade guide URLs/names>.

[INSERT §4.10 DECISIONS ALREADY MADE: target versions; what is NOT upgraded now; lockfile policy]
[INSERT §4.11 TRAPS: known breaking areas in THIS repo: <file:line uses of APIs that change>]

[INSERT §4.20 Structure: stage | content | why here]
STAGE 1: prerequisites (runtime/tooling versions, config).  GATE + commit.
STAGE 2: bump <package> only. Fix breakages. GATE + commit.  <repeat per major>
STAGE n: remove deprecations and shims. GATE + commit.
EVERY STAGE: first record its PRE-STAGE SHA {sha} (`git rev-parse HEAD`).
⚠ <exact bump command, with --ignore-scripts where the stack allows>: downloads packages and may
  run their scripts; ask me before each run, even under MODE. Then, read-only: the lockfile diff's
  new transitive packages and licences; a new advisory or licence → RECORD.
<Data migration: dry run on a copy → verify row counts/checksums → [INSERT §4.23] before any
 non-local run → the rollback steps, written down.>

[INSERT §4.20 STOP/DEFER with revert: a stage that cannot go green is rolled back (uncommitted:
 `git checkout {sha} -- <manifest> <lockfile>`, then `<lockfile install>`; committed: `git revert
 <stage sha>`), logged; stop and report]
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
