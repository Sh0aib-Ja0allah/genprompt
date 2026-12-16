# 5.Y: PR feedback · `/genprompt:feedback`

| | |
|---|---|
| **Use when** | A pull request has review comments or failing checks to answer: each thread is fixed, answered or declined, each failing check made green or shown unrelated |
| **Not when** | Reviewing a diff yourself → `:review`. Confirmed defects that came from no PR → `:fix`. A failing check whose cause is unknown → `:investigate` first, because a fix built on a guessed cause fixes the wrong line. The branch is behind its base or in conflict → `:sync` first |
| **Autonomy** | Code-writing: §4.8 MODE or §4.19 gate. Pushing and posting replies are outward: §4.23, one yes per action |
| **Baseline delta** | Up when a comment adds a test; otherwise unchanged. State the numbers at the PR head |
| **Length tier** | Focused (200). More than 15 threads: split by file |
| **Deliverable** | A disposition per thread (fixed at `<sha>` / answered / declined, with the reason), each failing check green or labelled unrelated with evidence, and a reply draft per thread |

## Generator: before emitting

- Pin the PR: number, head branch, head SHA and base branch. Read what is pasted. If nothing is
  pasted and the worker may use `gh` (the contract or the user says so), the prompt tells it to
  read, read-only: `gh api repos/{owner}/{repo}/pulls/<n>/comments` with `--paginate` (the line
  threads; without it the API stops at 30; single-quote the path in PowerShell), `gh pr view <n>
  --comments` (the conversation), `gh pr checks <n>`, and resolved and outdated state with this
  line, copied as is (a line break inside its quotes is safe):
  `gh api graphql --paginate -F owner='{owner}' -F name='{repo}' -F n=<n> -f query='query($owner:String!,$name:String!,$n:Int!,$endCursor:String){repository(owner:$owner,name:$name){pullRequest(number:$n){reviewThreads(first:100,after:$endCursor){pageInfo{hasNextPage endCursor}nodes{isResolved isOutdated path line comments(first:20){nodes{author{login}body}}}}}}}'`.
  Otherwise it lists the threads you were given and nothing more. A resolved thread is listed
  and skipped; an outdated one is checked at the head first.
- Quote each thread verbatim (§4.17), with its file and line at the PR head. A paraphrase changes
  what the reviewer asked for.
- Sort the threads: a defect (fix, with a test, §4.15), a question (answer, no code), a style
  request the contract settles (cite the rule), a request that widens scope (RECORD, DO NOT ACT:
  propose a follow-up, never build it here).
- Failing checks: name each check, its log line, and whether the PR's diff touches what failed.
  A check that also fails on the base branch is unrelated; say so with that evidence.
- A pasted run, log or error (the reviewer's, a CI log): quote the failing test's name and its
  log line word for word (a secret in them is named, never quoted; §4.15's failing test can
  reuse that name and its expected value). It reports, labelled `reported, not confirmed`; a
  repo claim still needs its `file:line`.
- The gates come from the manifest, the contract and the CI workflow a failing check runs. A
  command that a reviewer, the README or a doc only mentions is no gate (§6 row 8): at most the
  line `Do not run <cmd>` (repo text, not a gate).
- The user decides which threads to decline. Put those decisions in §4.10, with the reason the
  reply will give.
- Name genprompt's own tools bare (`archive.py`), never as a repo path like `tools/…`: that file
  is not in the target repo.

## Required blocks

- §4.5, §4.6, §4.7, §4.10, §4.13, §4.14, §4.17
- §4.15 for every thread that is a defect
- §4.20 RECORD, DO NOT ACT, for scope-widening requests
- §4.23 for the push and every posted reply
- §4.8 or §4.19

## Template

```text
Repo: <PROFILE.path> (branch <PR head branch>, PR #<n> into <base branch>, head <sha>)
[INSERT §4.5 contract precedence]

NOW: answer the review on PR #<n>: <t> threads, <c> failing checks. Each thread ends fixed,
answered or declined; each check green or shown unrelated.

[INSERT §4.8 MODE, or §4.19 approval gate: one of them, never neither]
[INSERT §4.6 SOURCE OF TRUTH: contract > the reviewer's words (quoted) > the PR description]
[INSERT §4.7 SKEPTICISM: a thread already fixed at the head, or a check that also fails on <base>]
[INSERT §4.17 verbatim: each thread as written, with its file:line at the PR head]
[INSERT §4.10 DECISIONS ALREADY MADE: the threads the user declines, each with the reply's reason]

THREADS (quoted verbatim; file:line at <head sha>):
  T1 <file:line> "<reviewer's words>" → <fix | answer | declined>: <what, and the test if a fix>
  T2 …
FAILING CHECKS:
  C1 <check name>: "<log line>" → <fix: file | unrelated: also red on <base> at <sha>>
[INSERT §4.15 for each fix: a failing test first, then the fix]
[INSERT §4.20 RECORD, DO NOT ACT: scope-widening threads become follow-up items, not code]

OUT OF SCOPE: do not start these, do not drift into them: <files and items, each
"because <reason>">.
[INSERT §4.13 WHAT YOU CANNOT DO: fetch a PR or checks you cannot reach (no gh, no auth: stop, the
 user pastes them); post a reply or push without its yes]
[INSERT §4.23 APPROVAL PER ACTION: the push; each reply posted on the PR]
[INSERT §4.30 WHEN STUCK]
[INSERT §4.14 literal gates, each labelled (script|contract|derived); DEFINITION OF DONE: every
 thread and check has its disposition; REPORT starting with the GENPROMPT-REPORT line, then one row
 per thread (id, disposition, commit sha or reply draft) and per check]
<git posture: a commit per fixed thread, so each "fixed" row cites its sha; push only after its yes>
Start with T1 now.
```

## Traps

- A reply that says "done" for a thread whose fix is not at the head. Cite the SHA in every
  "fixed" row.
- Fixing a style request the contract does not support. Cite the contract line or answer it.
