# 5.C: Kickoff with dirty WIP · `/genprompt:kickoff`

| | |
|---|---|
| **Use when** | Starting a unit whose partial, uncommitted WIP is already in the tree, and whose state is unclear |
| **Not when** | A worker lost context mid-way and its prompt is archived → `:resume`. The WIP is clearly a slice or a fix → `:slice` / `:fix`, with a WIP-disposition paragraph, usually the better fit. The repo is unfamiliar or has no contract → `:onboard` first, because a WIP audit judges each file against the contract and gates |
| **Autonomy** | Phases 1–2 are read-only, plus one gap-audit doc. The §4.19 approval gate comes before any code |
| **Baseline delta** | N/A until implementation starts |
| **Length tier** | Focused (200) |
| **Deliverable** | A gap-audit doc with a WIP disposition per file, and a slice plan in chat |

## Generator: before emitting

- Read the real tree (`git status --porcelain -uall`, `git diff --stat`); put its file counts in
  the prompt.
- The WIP is this unit's: a dirty tree is no occupancy signal here. Only a live session is (an
  open MODE or roadmap row with no commit after it, or the user says so); then emit nothing.
- Name genprompt's own tools bare (`archive.py`), never as a repo path like `tools/…`: that file
  is not in the target repo.

## Required blocks

- §4.5, §4.6, §4.7, §4.19, §4.14 (for the later phases)

## Template

```text
Repo: <PROFILE.path> (branch <PROFILE.branch>)
Task: start <unit>: audit → concrete plan → slice by slice → verify → docs.

Current state (read by me: <N> modified, <M> untracked; <git diff --stat summary>):
- Prior work is committed; <unit>'s WIP in the tree may be wrong or incomplete: check each file.

[INSERT §4.5 contract precedence] [INSERT §4.6 source of truth] [INSERT §4.7 skepticism]

WORKING-TREE RULES
- Classify every change as: (1) committed prior work, (2) uncommitted WIP for this unit,
  (3) missing work, (4) unrelated local/editor/tooling files.
- Do not clean up, revert or discard existing work unless I ask.

Phase 1: restate the exact scope from the docs (requirements, entities/routes/screens,
         dependencies and whether they exist, deferrals).
Phase 2: audit the codebase and the working tree. Write `<PROFILE.docnaming: gap audit>`, including
         a WIP disposition per file (keep / revise / partially discard), each with a reason.
Phase 3: present the slice plan in chat.
[INSERT §4.19 approval gate]
Phase 4: first SNAPSHOT the WIP to `{snapshot dir}` outside the repo: `git diff --binary HEAD`
  into wip.patch, plus a copy of each untracked file; check it with `git apply --check -R`. If
  the snapshot or its check fails, stop. Then per approved slice: its files, the gate below
  green, a commit per slice per the contract.
Phase 5: update the docs the slices changed, then report.

OUT OF SCOPE: <items by path or ID, each "because <reason>">.
[INSERT §4.30 WHEN STUCK]
[INSERT §4.14 DEFINITION OF DONE + verification (literal gates, each labelled
 (script|contract|derived)) + REPORT starting with the GENPROMPT-REPORT line, for Phase 4]

Start now with Phase 1 and Phase 2 only: no code edits and no commits before I approve the plan.
```
