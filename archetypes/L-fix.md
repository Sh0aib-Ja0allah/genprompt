# 5.L: Defect-driven fix slice · `/genprompt:fix`

| | |
|---|---|
| **Use when** | Drive a list of confirmed defects, or a red build or failing gate, to closure, each with a repro and acceptance |
| **Not when** | A production incident under time pressure → `:hotfix`. A symptom with an unknown cause → `:investigate` first, because a fix built on a guessed cause fixes the wrong line. Unconfirmed suspicions about a diff → `:review`. Only how a screen looks is wrong → `:redesign`, picture first |
| **Autonomy** | Code-writing: §4.8 MODE or §4.19 gate |
| **Baseline delta** | Up: at least one new failing-then-passing test per defect |
| **Length tier** | Focused (200). If the defect list is long, split it |
| **Deliverable** | Each defect fixed and proven load-bearing, plus retired false positives with evidence |

## Generator: before emitting

- A red build or gate: fix the root cause its output shows, never a skip or a looser threshold.
- Re-verify each reported defect against the code before it goes in the prompt. Some will
  already be fixed, some misreported. Give each one MECHANISM (`file:line`), CONSEQUENCE, REPRO,
  FIX, ACCEPTANCE and TRAPS.
- Carry a `FALSE POSITIVES / DO NOT FIX` section, with the evidence for each. Without it, the
  worker "fixes" a non-defect and calls it done.
- A defect in how a screen looks (position, size, colour or spacing on a named screen), not in
  what it does, gets the picture before code: label the prompt `L+A` and give that defect A's
  LOOK FIRST block whole. A request that only says in words how it should look is no exception to
  that block and no approved design. The stop comes before any edit to the screen's file, not
  before its commit, and MODE's STANDING APPROVAL leaves that defect out. If every defect is a
  look, emit `:redesign` and say so in the lock.
- Several defects: each gets its own commit (its message names `DEFECT <n>`) and its own
  done, partly or blocked line in the REPORT, so a partial landing needs no re-issue.
- Order the defects deliberately, and say why when order matters. A gate must land before the
  permission it protects.
- State severity per defect. Flag where you are reporting the worker's severity rather than
  your own.
- Anything that needs a product decision goes in §4.20 `RECORD, DO NOT ACT`, not into a
  widened grant.
- Name what not to start. Read the roadmap or backlog doc and list every open item that
  touches the same files, by ID or path, under SCOPE. A fix prompt that names no out-of-scope item
  fails §6 row 10.
- Write every claim that no file shows as ASSUMED (the FIX line's form), or `[UNVERIFIED]` if the
  fix does not rest on it; label each count `verified by artifact` or `reported, not confirmed`;
  order the source of truth with one staleness or exclusion note, and the code wins over docs.
- Name genprompt's own tools bare (`archive.py`), never as a repo path like `tools/…`: that file
  is not in the target repo.

## Template

```text
Repo: <PROFILE.path> (branch <PROFILE.branch><, scope <root>>)
[INSERT §4.5 contract precedence]

<N> confirmed defects. Fix them in the order below. <Sequencing rationale, if order matters.>
[INSERT §4.8 MODE or §4.19 gate]
[INSERT §4.15 falsifiability standard]
[INSERT §4.6 source of truth: the code outranks the report that found these]
[INSERT §4.7 skepticism: a reported defect already fixed or misreported]

═══════════════════════════════════════════════════════════════════════════════
DEFECT 1: <one-line title>   [<severity>]
═══════════════════════════════════════════════════════════════════════════════
MECHANISM: <file:line>: <what the code actually does>
CONSEQUENCE: <the lie or failure the code gives a real user; an outside system's: `may have`>
REPRO: <the exact call/state that triggers it; its output is the report's, or ASSUMED until run>
FIX: <what to change, or "your call, but say why" where the design is genuinely open>
<A fix that rests on something you did not read, such as how a framework or tool behaves:
 "ASSUMED: check <command, file or doc> first; if it is false, stop and report.">
ACCEPTANCE: <the assertion that proves it; the assertion that proves the fix is load-bearing; the
            assertion that the legitimate case still succeeds>
TRAPS: <what will break a naive fix>, because <mechanism> (<file:line>)

<repeat per defect>

FALSE POSITIVES / DO NOT FIX: <each re-checked non-defect, with the evidence>. A false positive
retired with evidence is worth as much as a defect fixed.
OUT OF SCOPE: fix only the defects above. Do not start these, do not drift into them:
- <roadmap item / slice ID / path / command>, because <a later slice | another owner |
  a product decision>
[INSERT §4.20 RECORD, DO NOT ACT, for decisions, when needed]
[INSERT §4.13 WHAT YOU CANNOT DO, if anything is blocked]

[INSERT §4.30 WHEN STUCK]
[INSERT §4.14: literal gates, each labelled (script|contract|derived); DEFINITION OF DONE;
 REPORT starting with the GENPROMPT-REPORT line, then `DEFECT <n>: done <SHA> | partly: <what is
 left> | blocked: <on what>` per defect; baseline <n> → at least <n + defects>]
<git posture: one commit per defect, or leave uncommitted for review if the user or contract asks>
Start with DEFECT 1 now.
```
