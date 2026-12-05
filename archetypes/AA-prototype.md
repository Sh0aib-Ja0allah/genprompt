# 5.AA: Prototype from nothing · `/genprompt:prototype`

| | |
|---|---|
| **Use when** | Start a new project or prototype with no reference repo: an empty or near-empty repo, or a throwaway that must run end to end |
| **Not when** | There is a reference repo to study → `:greenfield`. An existing repo to map, or an empty one whose contract is all you want drafted → `:onboard`. A decision on paper only → `:design` (spike). One feature in an established repo → `:slice` |
| **Autonomy** | Phases 1–2 write docs only. §4.19 gate before Phase 3 (code) |
| **Baseline delta** | Up from zero. The first gate may be `test: NONE`; Phase 3 must add one runnable test and one lint gate |
| **Length tier** | Program (350) |
| **Deliverable** | A one-page brief, a walking skeleton that runs, one test and one lint gate, a draft conventions contract, and the report |

## Generator: before emitting

- The user's request is the source of truth. Quote it, then list what it leaves open (users, the
  one flow that must work, data, hosting). Ask only for what changes the stack; record the rest
  as assumptions the brief states.
- Choose the stack from the request and the user's other repos (their profile cards in
  `~/.genprompt/generated-prompts/by-repo/`), with one reason per choice. If the request names a
  stack, use it.
- Name the docs by §2.7 (the repo's convention, or N6 with a declared new convention).
- Every package the skeleton adds is listed in the brief and approved at the gate.
- The gates are the manifest scripts and the contract Phase 2 drafts. The run command Phase 3
  puts in the README is no gate (§6 row 8): a README or doc command never joins the gate list.
- Name genprompt's own tools bare (`archive.py`), never as a repo path like `tools/…`: that file
  is not in the target repo.

## Required blocks

- §4.5, §4.6, §4.13, §4.14, §4.19, §4.22
- §4.20 THE CENTRAL PROBLEM TO SOLVE (the one flow that must work)

## Template

```text
Repo: <PROFILE.path> (branch <branch>; <empty | n files>)
[INSERT §4.5 contract precedence: none yet; Phase 2 drafts it]

NOW: build a prototype of <what> from nothing. No reference repo.
[INSERT §4.22 VERIFY BEFORE STARTING: the repo is <empty | these files>; <runtime> <version> is
 installed]
[INSERT §4.6 SOURCE OF TRUTH: the request, quoted > the brief you write > everything else]
[INSERT §4.20 THE CENTRAL PROBLEM TO SOLVE: the one flow that must work end to end]

Phase 1: write `<docs path per §2.7: brief>`, one page: goal; users; the one flow; data; the stack,
  one reason per choice; every package with its purpose; assumptions; what is out.
Phase 2: draft `<contract file, e.g. CLAUDE.md>`: layout, naming, the gates (test, lint, build), git
  posture. Present the file and folder plan.
[INSERT §4.19 approval gate]
Phase 3: a walking skeleton: the one flow running end to end, one test that fails without it, one
  lint gate, and the run command in the README.

OUT OF SCOPE: do not start these, do not drift into them: <features beyond the one flow, deployment,
auth unless the flow needs it>, each "because <reason>".
[INSERT §4.13 WHAT YOU CANNOT DO: install a package not in the approved brief; claim it runs without
 the command and its output; create accounts or cloud resources]
[INSERT §4.30 WHEN STUCK]
[INSERT §4.14 verification (literal gates, each labelled (script|contract|derived), `test: NONE`
 until Phase 3 adds one); DEFINITION OF DONE: the run command prints <expected output>; REPORT
 starting with the GENPROMPT-REPORT line]
Start with Phase 1 now.
```

## Traps

- "It runs" with no command and no output. The report pastes both.
- A stack picked by fashion. Each choice carries the reason the request gives it.
