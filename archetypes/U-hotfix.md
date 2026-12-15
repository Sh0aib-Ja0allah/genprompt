# 5.U: Hotfix / incident · `/genprompt:hotfix`

| | |
|---|---|
| **Use when** | Something is broken for real users now (a lockout, a crash, data exposure, a failing critical flow) and time matters |
| **Not when** | Known defects with no urgency → `:fix`. No one is affected right now and the cause is unknown → `:investigate`, then `:fix`, because a hotfix trades rigour for speed |
| **Autonomy** | §4.8 MODE for triage and the local fix (§4.19 gate with `--attended`). §4.23 approval per action for anything that touches a live system (deploy, data repair, config change) and for the forward-port push |
| **Baseline delta** | Up by at least one regression test that reproduces the incident |
| **Length tier** | Focused (200) |
| **Deliverable** | A verified mitigation, a minimal root-cause fix with a regression test, forward-ported, and a short postmortem note |

## Generator: before emitting

- Capture the incident facts: the symptom, since when, who is affected (severity), error
  text/logs the user has, recent deploys/commits (`git log --since`). Mark each as known or
  `[UNVERIFIED]`.
- The base is what users run: the tag or SHA the user names, else the latest release tag
  (`git tag --sort=-creatordate`), pinned in §4.22, because the default branch may hold unreleased
  work. Mitigation may come before the root cause.
- Minimal diff. No refactors, no opportunistic cleanup. Anything else found goes in the
  postmortem as follow-ups.
- Revert is a legitimate mitigation. Name the candidate commit if the timing points at one.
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
SOURCE OF TRUTH: the deployed <tag|sha> outranks <PROFILE.branch> (unreleased commits).
[INSERT §4.7 skepticism: the suspect commit is a lead until the repro pins it]
INCIDENT: <symptom>, since <when>, affecting <who>. Severity: <impact, users, data at risk>.
Evidence: <errors/logs/screens>. Suspects: <commits since <date>: sha subject>, <…>.
[INSERT §4.22 VERIFY: the deployed ref is <tag|sha> (<re-check>); if it differs, stop and report]

[INSERT §4.8 MODE: local triage and the local fix only | §4.19 gate with --attended]
[INSERT §4.23 APPROVAL PER ACTION: revert/deploy/data repair/config on <env>; the forward-port push]
WHAT YOU CANNOT DO (do not attempt or fake; stop and say what you need):
- production data, PII or live credentials in a repro or test, because they leak into logs;
  blocks a data-only repro; unblocked by a scrubbed sample from me.
- <live system: deploy, flag, data repair> without its yes, because users are on it.

STEP 1: TRIAGE: reproduce locally at the deployed ref, local or synthetic data only (the exact
        steps). If you cannot reproduce it, say so and list what you need from me.
STEP 2: MITIGATE: propose the fastest safe mitigation (flag, revert {sha}, config) and its
        rollback. Prepare it; ask before any live action. After each yes: VERIFIED BY <signal:
        error rate, log line, health check, the repro> within <window>, or say it is not.
STEP 3: ROOT CAUSE: [INSERT §4.9 mechanism → chain → consequence], with path:line.
STEP 4: FIX: minimal diff. [INSERT §4.15: a failing regression test first; prove it load-bearing;
        the legitimate case still works]
STEP 5: FORWARD-PORT the fix to <default branch> (<cherry-pick | merge>, per the contract), gates
        green there too.
STEP 6: POSTMORTEM, in `<PROFILE.docnaming: incident note>`: timeline, root cause, why tests/CI did
        not catch it, the fix, follow-ups (not done now).

OUT OF SCOPE: <items by path or ID, each "because <reason>">.
[INSERT §4.30 WHEN STUCK]
[INSERT §4.14 DEFINITION OF DONE + gates <literal, each labelled>; baseline <n> → at least
 <n+1>; DON'T refactor or widen scope; REPORT starting with the GENPROMPT-REPORT line]
Start with STEP 1 now.
```

## Traps

- A revert of a commit with a migration, because a revert never runs `down()`.
- "Mitigated" per the deploy log while a cache or CDN serves the old build, because only the
  signal shows what users get; likewise a flag flipped in one environment only.
- No forward-port, because the next release is cut from the default branch and ships the bug again.
