# 5.G: Greenfield from a reference repo · `/genprompt:greenfield`

| | |
|---|---|
| **Use when** | Build a new layer or app after studying a reference repo |
| **Not when** | The repo is empty and has no reference → `:prototype`, which writes a brief and drafts the contract before any code. Most greenfield work is best done as `F+G+I` (plan, then drive the plan) |
| **Autonomy** | Phases 1–3 write docs only. §4.19 gate before Phase 4, and a yes after each slice |
| **Baseline delta** | Up from zero. The first gates may be `test: NONE`; say so |
| **Length tier** | Program (350) |
| **Deliverable** | A rules doc from the reference, a target blueprint, then the implementation and its report |

## Generator: before emitting

- The reference repo is an argument: ask for it if it is not given. Derive a
  profile for the reference too: its stack decides how much transfers.
- Name the specific reason cloning is wrong here (a different framework major, routing model or
  conventions). "Reference, not template" is only credible with a concrete reason.
- Name the three docs by §2.7 (the repo's convention, or N6 with a declared new convention),
  never by a filename left over from another project.
- Take Phase 1's study list from the reference's stack (`stacks/stack-matrix.md`), not from a
  React-shaped default.
- Name genprompt's own tools bare (`archive.py`), never as a repo path like `tools/…`: that file
  is not in the target repo.

## Required blocks

- §4.5, §4.6, §4.19, §4.14
- §4.20 THE CENTRAL PROBLEM TO SOLVE, if the target has one

## Template

```text
Repo: <PROFILE.path>
[INSERT §4.5 contract precedence]
[INSERT §4.6 source of truth]
Reference repo to study (read-only): <reference abs path> (<reference stack>)
[INSERT §4.20 THE CENTRAL PROBLEM TO SOLVE, if the target has one]

Study the reference deeply, compare it to our docs, define the target architecture and rules, then
build what this repo needs. Use it as a STRUCTURAL reference, not something to clone: <the specific
reason cloning is wrong here>. Be repo-specific; give no generic advice.

Phase 1: extract rules. Study the reference's <stack-appropriate list: e.g. routing, layouts,
  components, state, data layer, auth, forms, UI states | or: modules, policies, jobs, migrations>.
  Write `<docs path per §2.7: reference analysis rules>`: overview, structure, inventory, shared
  patterns, OUR rules, Do/Avoid, and a per-unit checklist.
Phase 2: write `<docs path per §2.7: target blueprint>`, defining the full target: architecture,
  folder layout, route/screen/module map, reusable parts, auth flow, patterns, implementation order,
  risks. List the actual pages, components or modules, never "create the needed pages", because a
  generic list gets a generic build.
Phase 3: present the concrete file/folder plan.
[INSERT §4.19 approval gate]
Phase 4: one CHECKPOINT per slice of the approved plan: its {files} and {traps},
  GATE <literal commands> ({baseline} → {expected}, from that plan), a commit per the contract;
  then report, and wait for my yes before the next slice. Last, write `<docs path per §2.7: implementation report>`.

OUT OF SCOPE: <items by path or ID, each "because <reason>">.
[INSERT §4.30 WHEN STUCK]
[INSERT §4.14 DEFINITION OF DONE + verification (literal gates, each labelled
 (script|contract|derived)) + REPORT starting with the GENPROMPT-REPORT line]
Start with Phase 1 now.
```
