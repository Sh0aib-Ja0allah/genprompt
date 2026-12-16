# 5.N: Design / spike / ADR · `/genprompt:design`

| | |
|---|---|
| **Use when** | A decision must be designed before it is built: an architecture decision (ADR), an API contract, a DB schema/ERD, a design-system or Figma-to-code mapping, or a throwaway spike to de-risk an unknown |
| **Not when** | A multi-workstream plan → `:plan`. The design is settled and needs building → `:slice` |
| **Autonomy** | N/A: design docs only. A spike runs in a scratch dir (never a generator path) with its own dependencies, deleted at the end |
| **Baseline delta** | Unchanged. Production code is untouched; a spike's own numbers go in the doc |
| **Length tier** | Program (350) |
| **Deliverable** | One design doc (ADR/contract/schema/mapping), named `<PROFILE.docnaming>`, with the options, the recommendation and the consequences |

## Generator: before emitting

- Name the decision precisely, and the constraints that bind it (the contract, the stack, client
  docs, the schema). Read the code the decision touches.
- The output format, by decision type:
  - ADR: Context · Options (at least 2, with trade-offs) · Decision · Consequences ·
    Reversibility
  - API contract: endpoints, request/response shapes, status codes, errors, auth, versioning,
    example payloads
  - Schema/ERD: entities, fields, types, keys, indexes, relations, migrations order, data
    backfill, a mermaid ERD
  - Design-system mapping: tokens → code, components → files, gaps marked `[NOT DESIGNED]`
  - Spike: a question, a time box, a scratch path, the result, a keep/discard verdict
- Anything needing the user's taste or authority goes in a `[DECIDE]` list, never a
  silent choice.
- Never write a path from your own environment (your scratchpad, temp dir or home) into the
  prompt: it leaks this machine's user home and is not the worker's. The scratch area is the
  contract's ignored scratch path if it names one, else the worker's `{scratch dir}`.
- Name genprompt's own tools bare (`archive.py`), never as a repo path like `tools/…`: that file
  is not in the target repo.

## Required blocks

- §4.5, §4.6, §4.7
- §4.20 THE CENTRAL PROBLEM TO SOLVE
- §4.10 (constraints already decided)
- §4.20 explicit tool allow-list (inline: "You write ONE doc")
- §4.14

## Template

```text
Repo: <PROFILE.path> (branch <PROFILE.branch><, scope <root>>)
[INSERT §4.5 contract precedence]
Task: design <decision>. You write ONE doc: `<PROFILE.docnaming: design doc>`.
<Spike only: "You may create throwaway code only under `<the contract's ignored scratch path |
{scratch dir}>`. Before any install, give the spike its own manifest/venv (`npm init -y`,
`python -m venv .venv` then the venv's own pip, `composer init`): dependencies go only into it,
named in the doc. Delete the folder at the end. Production code never imports it.">
No production code or repo dependency changes. <git posture: commit only the doc | no commits>.
The contract's mandated tools (<e.g. logging>) are allowed.

[INSERT §4.20 THE CENTRAL PROBLEM TO SOLVE: <the decision, and why it matters now>]
[INSERT §4.10 CONSTRAINTS ALREADY DECIDED: <stack/contract/client rulings that bound the options>]
[INSERT §4.6 source of truth] [INSERT §4.7 skepticism]

STEP 1: read the code the decision touches (<paths>) and state today's behaviour with path:line.
STEP 2: generate at least 2 real options. For each: how it works here, cost, risk, reversibility,
        and what it does to <the central problem>.
STEP 3: recommend one, with its consequences, including what becomes harder.
STEP 4: write the doc in the <ADR | API contract | schema/ERD | mapping | spike> format:
        <the format sections from above>
STEP 5: list the [DECIDE] items, each with your recommendation.

OUT OF SCOPE: <items by path or ID, each "because <reason>">.
[INSERT §4.14 DEFINITION OF DONE + report header line: GENPROMPT-REPORT · Repo · Branch · HEAD ·
 Prompt · Gates · Status]
REPORT: the doc path, the recommendation in one line, the [DECIDE] list, and `git status`
showing no production file, manifest or lockfile change.
Start with STEP 1 now.
```
