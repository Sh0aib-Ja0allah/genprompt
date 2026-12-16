# 5.Z: Branch sync · `/genprompt:sync`

| | |
|---|---|
| **Use when** | A branch must catch up with its base: merge conflicts, a merge or rebase stopped half-way, a branch that diverged, a long-lived branch or fork to bring up to date |
| **Not when** | Finished work with no conflict to commit → `:commit` (its upstream step syncs a clean tree). A dependency major → `:upgrade`. Red gates after the sync with an unknown cause → `:investigate` |
| **Autonomy** | Code-writing: §4.19 gate (the resolution plan first) or §4.8 MODE. Merge by default. A rebase, reset or force-push only where the contract allows it, and only behind §4.23, one yes per action |
| **Baseline delta** | Unchanged: the synced branch passes the gates both sides passed. State both sides' numbers |
| **Length tier** | Focused (200) |
| **Deliverable** | The branch joined with its base (a merge commit unless the contract says otherwise), each conflict resolved with which side and why, gates green, nothing pushed without its yes |

## Generator: before emitting

- Ground the state with read-only git (never merge, abort or check out): `git status`,
  `git log --oneline -5` on both sides, `git rev-list --left-right --count <base>...<branch>`
  (behind and ahead), and the files git lists as conflicted
  (`git diff --name-only --diff-filter=U`). Say whether a merge or rebase is already in progress.
- Take the method from the contract (merge or rebase, and whether shared branches may be
  rewritten). If it is silent, merge: a merge never rewrites history others may have pulled.
- Record the pre-sync SHA in the prompt. `git merge --abort` (or `--abort` for the rebase in
  progress) is the way back, and the report names it; after the merge commit, in a clean tree
  only, it is ⚠ `git reset --hard <pre-sync sha>`, under §4.23. A merge this branch stopped in is
  not occupancy, unless another session is resolving it.
- The gates are the ones both sides' manifests and the contract define. A command that only the
  README or a doc mentions is no gate (§6 row 8): at most `Do not run <cmd>` (repo text, not a
  gate).
- Per conflicted file, name what each side changed and why (`git log <base>..<branch> -- <file>`,
  and the other way). "Take ours" or "take theirs" on a whole file is a decision, never a default.
- Name genprompt's own tools bare (`archive.py`), never as a repo path like `tools/…`: that file
  is not in the target repo.

## Required blocks

- §4.5, §4.6, §4.7, §4.10, §4.11, §4.13, §4.14, §4.22
- §4.23 for a push, and for any rebase, reset or force-push the contract allows
- §4.27 when occupied
- §4.8 or §4.19

## Template

```text
Repo: <PROFILE.path> (branch <branch>, base <base branch>, pre-sync HEAD <sha>)
[INSERT §4.5 contract precedence: quote the rule on merge, rebase and shared branches]

NOW: bring <branch> up to date with <base> (<n> commits behind, <m> ahead, <k> files in conflict).
Method: <merge | rebase, because the contract says <rule>>.

[INSERT §4.19 approval gate: show the resolution plan per file before resolving, or §4.8 MODE]
[INSERT §4.22 VERIFY BEFORE STARTING: HEAD is <sha>; <base> is at <sha> (moving is expected drift:
 fetch once, then pin it); merge or rebase in progress: <yes/no>]
[INSERT §4.6 SOURCE OF TRUTH: contract > each side's commit messages and briefs > the code]
[INSERT §4.7 SKEPTICISM: a conflict that is only whitespace, or a side whose change was reverted]

CONFLICTS (each side's intent, from its log):
  1. <file>: ours <what and why (sha)>; theirs <what and why (sha)>
     → <keep both as … | ours | theirs, because …>
  2. …
[INSERT §4.10 DECISIONS ALREADY MADE: the method; never a whole-file ours/theirs without a reason]
[INSERT §4.11 TRAPS: lockfiles (regenerate, never hand-merge), generated files, migrations numbered
 on both sides]
<Lockfile in conflict: merge the manifest, then ⚠ <exact command that regenerates the lockfile, e.g.
 `npm install --package-lock-only`>: resolves packages from the registry; ask me first.>

OUT OF SCOPE: do not start these, do not drift into them: <files and work, each "because <reason>">.
[INSERT §4.13 WHAT YOU CANNOT DO: reach a remote that fetch cannot (stop, report the error); rewrite
 history the contract protects]
[INSERT §4.23 APPROVAL PER ACTION: the push; any rebase, reset or force-push]
[INSERT §4.27 OCCUPIED TREE, if the occupancy check fired]
[INSERT §4.30 WHEN STUCK]
[INSERT §4.14 literal gates, each labelled (script|contract|derived), with both sides' baselines;
 DEFINITION OF DONE: `git diff --name-only --diff-filter=U` prints nothing; before the merge
 commit, `git diff --check HEAD` shows no "leftover conflict marker" (whitespace warnings from the
 base are not yours); no marker line (`git grep -nE "^(<<<<<<<|>>>>>>>)"`); build and tests
 green at both sides' counts; lockfile regenerated, not hand-merged; the way back named; REPORT
 starting with the GENPROMPT-REPORT line, then one row per conflict]
Start with the VERIFY block now.
```

## Traps

- A green gate after dropping the other side's tests. Count the test functions on both sides and
  in the result.
- A rebase on a branch others have pulled. It rewrites their history; merge instead unless the
  contract says otherwise.
