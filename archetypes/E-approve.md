# 5.E: Approval, rulings, amendment · `/genprompt:approve`

| | |
|---|---|
| **Use when** | Lock decisions, rule on the worker's findings, approve a plan, or amend a prompt that is already running |
| **Not when** | A fresh report with no rulings needed → `:next` |
| **Autonomy** | Inherits the running prompt's mode. State only what changes |
| **Baseline delta** | As the ruling implies. State it if code changes follow |
| **Length tier** | Delta (120) |
| **Deliverable** | Numbered rulings the worker applies, then continues |

## Generator: before emitting

- Quote the worker's sentence verbatim before ruling on it (§4.17). A paraphrase resizes the
  claim.
- Where the worker was right and the previous instruction was not, say so (§4.16). A
  worker never told "you were right" learns to suppress deviations.
- A mid-session E inherits the running prompt's constraints. State only the deltas. But if
  code changes follow, **restate the literal gates** (principle 9): never "same as before".
- End every ruling and decision in one of item 3's three forms. `read:` is what you opened this run,
  `owner:` the user's words verbatim; a claim from the report alone is ASSUMED.
- A ruling that changes a running prompt names the line it replaces: `REPLACES <prompt file>
  <item or quoted line>`. Before emitting, check each ruling against the parent's DON'T and OUT
  OF SCOPE lines: one that clashes with a standing line it does not replace fails §6 row 10.
- A ruling that clears a push, merge or release asks for one full, unfiltered suite run compared
  with the failing set recorded at the unit's start; with none recorded, the worker first runs the
  full suite at the base SHA in a throwaway worktree (or names the last green full run, its date
  and SHA) and compares with that. A test failing now that was not then blocks it, whatever a
  filtered gate showed. In a team the Prompt Engineer owns that run once per wave: say who runs it.
- Sequencing decisions carry their rationale (§4.20). Order is load-bearing when one ordering
  ships a disclosure.
- Amendment mode (a prompt is already running):
  - set the header's `| Amends | <prior prompt filename>: insert before Part <X> |` (§4.1, the
    archive file, not the block)
  - open the block with an unmissable STOP AND INSERT
  - verify on the branch that the prior prompt reached the worker
- A decision rather than a fix goes in §4.20 `RECORD, DO NOT ACT`.
- Short form: a ruling that only answers, approves, refuses, stops, parks or amends may use
  §4.29 in place of the template and Required blocks below, read only then.
- Name genprompt's own tools bare (`archive.py`), never as a repo path like `tools/…`: that file
  is not in the target repo.

## Required blocks

- §4.4, §4.14 (DEFINITION OF DONE and the report header line)
- §4.16 when the worker was right
- §4.15 if it rules on a fix
- §4.20 RECORD, DO NOT ACT, for decisions

## Template

```text
<One-line disposition: "Three corrections accepted, one ruling amended, one decision. Then continue.">

<Amendment only, first and unmissable:
STOP AND INSERT THIS BEFORE PART <X>.
<what changed, and why the running plan is now wrong.>>

[INSERT §4.4 Situation: the worker's numbers, labelled verified-by-artifact or reported]

1. <ALL-CAPS VERDICT HEADLINE>
   "<the worker's sentence, verbatim>"
   <rationale> → <the code consequence> → record it in <doc>.
   <REPLACES <prompt file> <item or quoted line>, if it changes the running prompt>

2. [INSERT §4.16 CORRECTIONS TO MY PREVIOUS PROMPT, when the worker was right]

3. <DECISION>: <option chosen>, because <reason> <one of: (read: <file:line | doc:line | archived
   prompt>) | (owner: "<the owner's words>") | ASSUMED: check <command, file or doc> first; if it
   is false, stop and report.>
   <Sequencing constraint and its rationale, if order matters (§4.20)>

[INSERT §4.15 falsifiability standard, if this rules on a fix]
[INSERT §4.20 RECORD, DO NOT ACT, for anything that needs a decision rather than a fix]
GATES for the work this unlocks: <literal commands>. Expected delta: <…>.

[INSERT §4.14 DEFINITION OF DONE: each ruling applied, its gate green;
 report header line: GENPROMPT-REPORT · Repo · Branch · HEAD · Prompt · Gates · Status]
Then: each ruling as applied, with its commit SHA or file; questions, each with your
recommendation; and confirmation of each DON'T.
OUT OF SCOPE (stays deferred): <items, each "because <reason>">.
Then continue with <ordering>.
```
