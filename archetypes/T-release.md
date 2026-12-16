# 5.T: Release and deploy · `/genprompt:release`

| | |
|---|---|
| **Use when** | Cut a release (version, changelog, tag), prepare or execute a deploy (staging/production, app-store build), write a deploy runbook, or run a handover of credentials and environments |
| **Not when** | Just committing work → `:commit`. Writing handover docs only → `:docs` |
| **Autonomy** | §4.23 approval per action for every outward or irreversible step (tag, publish, deploy). A §4.8 MODE covers PART A only |
| **Baseline delta** | Unchanged. The release candidate is exactly what was verified |
| **Length tier** | Program (350) |
| **Deliverable** | A release checklist doc/runbook, the prepared artifacts, and a log of each action run after its yes |

## Generator: before emitting

- The repo's deploy rules are absolute: quote them in one line. "Never deploy without an explicit
  order" puts every step in §4.23, even if the user asked for "the deploy".
- Inventory from the repo: the version source (manifest, tags, app config), the changelog
  convention, each environment's config (`.env.example` keys, not values), the deploy
  mechanism (CI job, script, Envoy/Forge, EAS, Docker), migrations pending, and smoke tests.
- Secrets never go in the prompt, the repo or the chat. The prompt names *which* keys are
  needed and where they are set (an action for the user).
- Rollback is written before deploy. A step with none waits for a yes that names it (A5).
- Name genprompt's own tools bare (`archive.py`), never as a repo path like `tools/…`: that file
  is not in the target repo.

## Required blocks

- §4.5, §4.6, §4.14
- §4.22 (the environment state at start)
- §4.23 (mandatory)
- §4.13 (credentials, DNS, stores)
- §4.20 structure table (inline: PART A, B, C)

## Template

```text
Repo: <PROFILE.path> (branch <PROFILE.branch>)
[INSERT §4.5 contract precedence. Quote the deploy rule: "<contract rule>"]
[INSERT §4.6 source of truth]
Task: <release vX.Y.Z | deploy <commit> to <environment> | prepare the deploy runbook | handover>.

[INSERT §4.22 VERIFY BEFORE STARTING: branch/sha, tree clean, CI status, pending migrations, env keys present]

PART A: PREPARE (no outward action; a standing approval covers PART A only):
  A1 run the gates on the exact candidate: <literal>; must equal <last green numbers>.
  A2 version bump per <convention> in <files>; changelog entry per <convention>.
  A3 environment checklist: every key from <.env.example / config> needed in <env>. Name each key,
     never its value; mark each present / missing for me to set.
  A4 migrations pending: <list>. The dry-run output, if the stack supports it.
  A5 ROLLBACK PLAN in `<PROFILE.docnaming: runbook>`: how to go back, and the data implications.
     If there is no rollback path (an irreversible migration, a store build), stop after PART A
     and say so: PART B runs only after my explicit yes that names the missing rollback.
  A6 smoke plan: the exact URLs/flows/commands that prove the release works.

[INSERT §4.23 APPROVAL PER ACTION: each of the following needs my "yes" at the moment you run it:
 - tag + push the tag   - push to the deploy branch / trigger the pipeline   - run migrations on <env>
 - cache/config/queue commands on <env>   - store submission   - DNS/SSL changes   - admin user creation]

PART B: EXECUTE: one approved action at a time, then its verification, then the next approval ask.
PART C: SMOKE + REPORT: run the smoke plan and report the results; state the rollback trigger if
        it fails.

OUT OF SCOPE: <items by path or ID, each "because <reason>">.
[INSERT §4.13 WHAT YOU CANNOT DO: credentials, DNS, store accounts: list what I must do]
[INSERT §4.14 DEFINITION OF DONE + report header line: GENPROMPT-REPORT · Repo · Branch · HEAD ·
 Prompt · Gates · Status]
REPORT: each action with its approval, command, output summary and verification. Final state.
Start with Part A now. Do not take any action from the approval list until I say yes to that action.
```
