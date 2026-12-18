# 5.D: Slice execution · `/genprompt:slice`

| | |
|---|---|
| **Use when** | Drive one vertical slice (a feature or change set) through checkpoints |
| **Not when** | The scope is a list of confirmed defects → `:fix`. A whole backlog → `:roadmap` |
| **Autonomy** | Code-writing: §4.19 gate by default (its plan: files, tests, risks), §4.8 MODE with `--unattended` |
| **Baseline delta** | Up (new behaviour, new tests); state the expected numbers |
| **Length tier** | Slice (260; 320 with several checkpoints) |
| **Deliverable** | The slice, green at every checkpoint, with a report |

## Generator: before emitting

- Scope items are observable outcomes, each with how it is accepted. A slice closing a
  defect uses a §4.9 defect instead: `file:line`, its causal chain and consequence, each
  grounded.
- Name genprompt's own tools bare (`archive.py`), never as a repo path like `tools/…`: that file
  is not in the target repo.

## Required blocks

- §4.5, §4.6, §4.7, §4.10 (including the negative decisions), §4.11, §4.14
- §4.9 when the slice closes a defect
- §4.13 if anything is blocked
- §4.8 or §4.19
- §4.12, §4.22, §4.32, each when its template line says so

## Template

```text
Repo: <PROFILE.path> (branch <PROFILE.branch><, scope <root>>)
[INSERT §4.5 contract precedence]

<Prior-slice disposition, if any: "<prior> approved and closed. Carried forward: first …, second …">
NOW: <slice id>, which <what it closes>.

[INSERT §4.19 approval gate, or §4.8 MODE if unattended; never neither]
[INSERT §4.32 LOOK FIRST, if the slice builds or reshapes a screen]
[INSERT §4.22 verify-at-start, if the prompt builds on volatile facts]
[INSERT §4.6 source of truth]
[INSERT §4.7 skepticism: a falsifying artifact from this repo]

═══════════════════════════════════════════════════════════════════════════════
<SLICE ID>: <NAME>
═══════════════════════════════════════════════════════════════════════════════
BEHAVIOUR WANTED: <what a user can observably do after it>; ACCEPTED WHEN: <the named tests>.
<A slice that closes a defect: [INSERT §4.9 THE DEFECT: mechanism, chain, consequence] instead.>
[INSERT §4.10 DECISIONS ALREADY MADE]
BUILD (outcomes, in order):
  1. <outcome>: <exact file>: <exact change>
  2. <outcome>: <exact file>: <exact change>
[INSERT §4.12 COPY THE RIGHT PATTERN, if a majority pattern is the trap]
[INSERT §4.11 TRAPS]
GATE: <literal commands>. All green before you continue. Baseline <n> → expected <n+k>.
<A filtered gate (a test filter, a file list, only the tests the change reaches) adds SUITE DELTA:
one full run at start records the failing tests (or name the last known list and its date), one
at the end is compared with it; a new failure blocks done, an old one is listed in the report. In
a team the Prompt Engineer may own that run once per wave: say who runs it.>
<Monorepo, one package in scope: each gate command line carries its own scope (`cd <pkg dir> && …`
or the manager's filter; in a team the filter or the tool's folder flag, never `cd`, because the
shell keeps that folder for the next git call), VERIFICATION included; a heading, comment or "(in
<pkg>)" does not.
A contract or workspace-wide gate stays as stacks/workspaces.md names it.>

<repeat the banner for each checkpoint>

OUT OF SCOPE: <items by path or ID, each "because <reason>">.
[INSERT §4.13 WHAT YOU CANNOT DO, if anything is blocked]
[INSERT §4.30 WHEN STUCK]
[INSERT §4.14 DO/DON'T + DEFINITION OF DONE + REPORT starting with the GENPROMPT-REPORT line]
<A shared tree (an OCCUPIED lock or a team): done also needs `git status --porcelain -uall -- <the
unit's paths>` to print nothing; the report lists each of those paths still uncommitted, as
landed partly.>

<Terminal imperative: "Start with checkpoint A now." | "Do not start the next slice; report and wait.">
```
