# 5.I: Roadmap / backlog execution · `/genprompt:roadmap`

| | |
|---|---|
| **Use when** | Drive a whole backlog or roadmap doc to done, in parts and slices |
| **Not when** | One slice → `:slice`. No backlog doc exists yet → `:audit` or `:plan` first |
| **Autonomy** | Usually §4.8 MODE, plus an exit valve (§4.13 or §4.20 STOP/DEFER). `--attended` gives a gate per part |
| **Baseline delta** | Up overall. Stated per part |
| **Length tier** | Program (350) |
| **Deliverable** | Every item id with its final state, plus a report of what the user must supply, ranked |

## Generator: before emitting

- Find the backlog doc from the source-of-truth order (§2.6: roadmap docs, task sheets).
  Don't assume a filename.
- If the backlog depends on a prior artifact (an audit doc), open with a §4.20 STEP 0 check
  that hard-STOPs.
- `--split <N>`: read §8.1: N lanes with disjoint file ownership, each in its own worktree, and
  a merge prompt that checks each lane's diff stayed inside its paths.
- Name genprompt's own tools bare (`archive.py`), never as a repo path like `tools/…`: that file
  is not in the target repo.

## Required blocks

- §4.5, §4.6, §4.7, §4.14 (hoisted, with environment facts)
- §4.8 plus an exit valve
- §4.20: structure table, tree-integrity guard, STANDING RULES
- §4.13 or §4.20 STOP/DEFER

## Template

```text
Repo: <PROFILE.path> (branch <PROFILE.branch><, scope <root>>)
[INSERT §4.5 contract precedence]
<[INSERT §4.20 STEP 0 dependency check], if a prior artifact is required>

Read `<backlog doc>` and implement it fully, every item across its workstreams, in priority order,
as reviewable vertical slices, until it is done or truly blocked on something only I can provide.

[INSERT §4.8 MODE FOR THIS SESSION]
PROGRESS LEDGER: after each item, update its row in `<backlog doc>`: id · DONE, DEFERRED or
BLOCKED · commit SHA or file:line; commit the row with the next item, the last one in a final
commit. Resume from the ledger after a context loss.
[INSERT §4.14 VERIFICATION (literal gates, each labelled (script|contract|derived)), hoisted here
 with environment facts] [INSERT §4.20 tree-integrity guard]
[INSERT §4.6 source of truth]
[INSERT §4.7 skepticism: "do NOT assume the backlog's audit claims are still true; verify each against
 current code; if one is already resolved, mark it DONE with its file:line and move on"]

[INSERT §4.20 Structure and its reasoning: Part | Content | Why here]

═══════════════════════════════════════════════════════════════════════════════
PART A: <goal, stated as an end state>   (reserve one part for VERIFYING WHAT ALREADY EXISTS)
═══════════════════════════════════════════════════════════════════════════════
One line per item: <backlog id> → <decisions beyond the backlog, if any> → traps → gate →
commit. The backlog holds the item's text; never restate it.

<PART B … the same way. Reserve one part for RECONCILING THE BACKLOG DOC ITSELF where it is wrong.>

OUT OF SCOPE: <items by path or ID, each "because <reason>">.
[INSERT §4.13 WHAT YOU CANNOT DO]
[INSERT §4.20 STOP/DEFER with revert: `git revert <sha>` once committed, else
 `git restore -S -W --source=HEAD -- <its paths in HEAD>` and delete the files it created,
 by name (never `git clean`)]
[INSERT §4.20 parallel gates, if the gates share nothing]
[INSERT §4.20 STANDING RULES]
[INSERT §4.30 WHEN STUCK]
[INSERT §4.14 DO/DON'T + DEFINITION OF DONE + REPORT starting with the GENPROMPT-REPORT line]

FINAL DELIVERABLE: `<PROFILE.docnaming: report>`: every item id with its final state, what was fixed
where, every deviation and why, everything I must supply RANKED BY HOW MUCH EACH UNBLOCKS, and the
final verification output.

Start with Part A now.
```
