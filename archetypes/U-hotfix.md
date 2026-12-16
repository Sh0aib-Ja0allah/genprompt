# 5.U: Hotfix / incident · `/genprompt:hotfix`

| | |
|---|---|
| **Use when** | Something is broken for real users now (lockout, crash, data exposure, a failing critical flow) and time matters |
| **Not when** | Known defects, no urgency → `:fix`. Nobody affected now and the cause unknown → `:investigate`, then `:fix`, because a hotfix trades rigour for speed |
| **Autonomy** | §4.8 MODE locally (§4.19 with `--attended`); §4.23 per action for anything live and the forward-port push |
| **Baseline delta** | Up by at least one regression test that reproduces the incident |
| **Length tier** | Focused (200) |
| **Deliverable** | A verified mitigation, a minimal root-cause fix with a regression test, forward-ported, and a short postmortem note |

## Generator: before emitting

- Capture the incident facts: symptom, since when, who is affected (severity), the user's
  errors/logs, recent deploys/commits (`git log --since`), each known or `[UNVERIFIED]`.
- The base is what users run: the ref the user names, else the newest tag (`git log --tags
  --no-walk --date-order --format="%h %D" -5`, ASSUMED in §4.22), because the default branch may
  hold unreleased work.
- Minimal diff; anything else found is a postmortem follow-up. Mitigation may come first, and a
  revert is one: name the candidate commit if the timing points at it.
- Name genprompt's own tools bare (`archive.py`), never as a repo path like `tools/…`: that file
  is not in the target repo.

## Required blocks

- §4.5, §4.7, §4.9, §4.14, §4.15, §4.22
- §4.23 (anything live)
- §4.8 or §4.19
- follow-ups in the postmortem, each with why it waits

## Template

```text
Repo: <PROFILE.path> · fix branch `<fix/slug>` cut from the deployed <tag|sha>, not <PROFILE.branch>
[INSERT §4.5 contract precedence]
[INSERT §4.7 skepticism: the suspect commit is a lead until the repro pins it]
INCIDENT: <symptom>, since <when>, affecting <who>. Severity: <impact, users, data at risk>.
Evidence: <errors/logs/screens>. Suspects: <commits since <date>: sha subject>, <…>.
[INSERT §4.22 VERIFY: the deployed ref is <tag|sha> (<re-check>); else stop]

[INSERT §4.8 MODE: local triage and the local fix only | §4.19 gate with --attended]
[INSERT §4.23 APPROVAL PER ACTION: revert/deploy/data repair/config on <env>; the forward-port push]
WHAT YOU CANNOT DO (do not attempt or fake; stop and say what you need):
- production data, PII or live credentials in a repro or test, because they leak into logs;
  blocks a data-only repro; unblocked by a scrubbed sample from me.

STEP 1: TRIAGE: reproduce locally at the deployed ref, local or synthetic data only (the exact
        steps). If you cannot reproduce it, say so and list what you need from me.
STEP 2: MITIGATE: the fastest safe mitigation (flag, revert {sha}, config) and its rollback;
        ask before any live action. After each yes: VERIFIED BY <signal: error rate, log line,
        health check, the repro> within <window> in every environment, or say it is not (a
        deploy log is no signal: a CDN may serve the old build).
STEP 3: ROOT CAUSE: [INSERT §4.9 mechanism → chain → consequence], with path:line.
STEP 4: FIX: minimal diff. [INSERT §4.15: failing regression test first, load-bearing, legitimate
        case still works]
STEP 5: FORWARD-PORT the fix to <default branch> (<cherry-pick | merge>, per the contract), gates
        green there, because the next release is cut from it.
STEP 6: POSTMORTEM in `<PROFILE.docnaming: incident note>`: timeline, root cause, why tests/CI
        missed it, the fix, follow-ups (not done now).

OUT OF SCOPE: <items by path or ID, each "because <reason>">.
[INSERT §4.30 WHEN STUCK]
[INSERT §4.14 DEFINITION OF DONE + gates <literal, each labelled>; baseline <n> → at least
 <n+1>; DON'T refactor or widen scope; REPORT starting with the GENPROMPT-REPORT line]
Start with STEP 1 now.
```

## Traps

- Reverting a commit with a migration, because a revert never runs `down()`.
