# 5.H: Commit & push (and `--verify`, `--pr`) · `/genprompt:commit`

| | |
|---|---|
| **Use when** | Commit a completed, scoped body of work. With `--verify` (or `verify+`), run a read-only verification pass first. With `--pr` (or `pr`), also open a PR |
| **Not when** | The work is not finished → `:slice`. A release with tags and deploys → `:release` |
| **Autonomy** | N/A: commit-only. Writes are enumerated (the commits in the manifest) |
| **Baseline delta** | Unchanged: the worker re-runs the gates, and the numbers must match the last reported green |
| **Length tier** | Focused (200) |
| **Deliverable** | The commits (and the push, if authorised), with SHAs reported; with `--pr`, the PR URL |

## Generator: before emitting

- Ground the commit on real git state:
  - the current branch and the `origin` SHA
  - what is dirty (`git status --porcelain -uall`)
  - the recent commit subjects, so the message matches the repo's style
- Take the branch and push policy from the contract. If the instruction overrides it (for
  example, "commit directly to main" or "push is authorised for this task only"), say so explicitly
  in the prompt.
- Offer `--verify` when the work has not been independently checked.
- `--pr`: read §8.2 and add its PULL REQUEST section.
- Name the probe/scratch files that must NOT be swept in. `.env` is excluded; **`.env.example`
  is in scope**.
- Name genprompt's own tools bare (`archive.py`), never as a repo path like `tools/…`: that file
  is not in the target repo.

## Required blocks

- §4.5
- §4.20 commit-staging manifest (inline: "Commit manifest")
- §4.14 (gates + report)

## Template

```text
<--verify only: "First a read-only verification pass, then commit. Commit nothing until the
pass is clean and you have reported it.">
<--verify only: the pass checks that the diff holds only the scope, the gates match the numbers
below, and the diff adds no debug prints, `.only`, skipped tests or TODOs.>

Repo: <PROFILE.path> · branch <PROFILE.branch> · <push to origin | do not push>
[INSERT §4.5 contract precedence]
<Branch policy, from the contract: "<quoted rule>". <Deviation, if any, and that it is authorised for
this task only.>>

Scope: <what to include>. Exclude: <what not to include>.

BEFORE COMMITTING
1. Sync only if `git rev-parse --abbrev-ref @{u}` names an upstream and the tree is free (no
   other session is working in it): `git fetch`, then `git pull --ff-only`. Otherwise skip the
   sync and say why (no upstream, or the tree is occupied). If the branch has diverged
   (`--ff-only` refuses), stop: report ahead/behind and recommend `/genprompt:sync`.
2. Inspect `git status --porcelain -uall`. Run the two key scans below first, on the index as
   you found it, before you read a diff or unstage anything, and name each hit, even on a path
   outside the manifest: it stays out, and I learn it holds a secret. Then read the full diff of
   staged and unstaged changes for the files with no hit only. Never print a named file's diff:
   name the file and variable, never the value.
3. <Monorepo:> `git status --porcelain -uall -- . ":(exclude)<in-scope path>"` must print nothing.
   If it does, stop and tell me what else is dirty.
4. Read the recent commit messages, so the new ones match the repo's style.
5. Run the gates and report the actual numbers: <literal PROFILE.gates>. Never commit red.
   Expected: unchanged from <last green numbers>.
6. Tell me briefly which files you will include and exclude.

THEN
- Stage by explicit path. Do not use `git add -A` or `git add .`.
- Before each commit, check what is staged. These two print nothing (file names only):
  `git diff --cached --name-only -G"BEGIN [A-Z ]*PRIVATE KEY|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{36}"`
  `git diff --cached --name-only -G"(^|[^A-Za-z0-9_-])sk-[A-Za-z0-9_-]{20}|xox[abprs]-"`
  No `password`/`api_key` set to a literal (an env lookup is fine), no `*.pem`/`*.key`/`.env*`
  but `.env.example`, no binary (`-` in `git diff --cached --numstat`) or file over 1 MB
  (`git cat-file -s :<path>`) without a reason. A hit: unstage it, stop, name the file and
  variable, never the value. A key hit where this count of added lines is 0 is a removal, so say
  so and go on: `git diff --cached -U0 -- <file> | grep -cE '^\+.*(KEY|AKIA|ghp_|sk-|xox)'`
  (in a team, where git takes no pipe: run that `git diff` alone and count its matching `+` lines)
- Commit manifest:
  Commit 1: paths <…> · subject "<…>" · body must record <…, especially any breaking contract change>
  <Commit 2: …>
  A bare "yes" or "go" approves this manifest as listed: a file outside it, even one already
  staged, joins only when I name that file.
- Attribution: use your harness's standard trailer; do not invent one.
- <Push, or stop before pushing.>

CONSTRAINTS
- Do not change git config. No force push. Do not amend any prior commit.
- Do not commit secrets or local-only files. `.env` is excluded; `.env.example` is in scope.
- Do not commit probe/scratch files: <named>.
- Leave unrelated dirty files untouched.
- If a pre-commit hook fails, stop and show its output: this prompt only commits, so no code
  edit to satisfy it and no `--no-verify`. Red gates, a secret or unfinished work: stop too.
<--pr only: APPROVAL PER ACTION: each of branch, push and `gh pr create` needs my "yes" in this
chat when you are about to run it; show the exact command first. One yes is not the next one.>

OUT OF SCOPE: <items by path or ID, each "because <reason>">.
[INSERT §4.14 DEFINITION OF DONE + report header line: GENPROMPT-REPORT · Repo · Branch · HEAD ·
 Prompt · Gates · Status]
After committing (and pushing, if authorised): show the final commit message(s), the branch, the
SHA(s) and the push/remote status.
Begin with step 1.
```
