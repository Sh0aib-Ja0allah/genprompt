# 5.Q: Security review and hardening · `/genprompt:security`

| | |
|---|---|
| **Use when** | Threat-model and harden an app or area: authn/authz/policies/RLS, input and upload handling, secrets, headers/CSP, rate limits, dependency CVEs, data exposure |
| **Not when** | A generic code review → `:review`. An active incident → `:hotfix` |
| **Autonomy** | Two phases. Phase 1 is read-only (the threat model and findings). Phase 2 fixes only the FIX-NOW items, behind §4.19 (or §4.8 if `--unattended`). `--readonly-phase` emits Phase 1 only |
| **Baseline delta** | Up: every fix lands with a test that proves the attack is refused and the legitimate case still works |
| **Length tier** | Program (350) |
| **Deliverable** | A threat-model and findings doc (§4.25), the fixes for the FIX-NOW items, and RECORD items for decisions |

## Generator: before emitting

- Inventory the attack surface from the code: routes and who can reach them, auth guards,
  policies/scopes, file uploads (MIME, extension, served origin; for example SVG served same-origin
  is script), admin panels, webhooks, queues, secrets in the repo, CORS/CSP/headers, rate limits.
  Cite `file:line`.
- Name roles and audiences. Most authz bugs are the "same-looking field, different audience"
  class: two fields that look alike, one staff-only and one a partner types in.
- Hard lines:
  - Never send a request to production or any deployed system. The one outside call allowed is
    a read-only advisory lookup (`npm audit`, `composer audit`, `dotnet list package
    --vulnerable`, `pip-audit`): a ⚠ line with the ask, because it sends the dependency list out.
  - Never exfiltrate or print real secrets. Report a secret's location, not its value.
  - Never weaken a control to make a test pass.
- Decision items (which roles may do what, retention, disclosure) are RECORD, DO NOT ACT.
- Disclosure: a remote that is public or unknown (`git remote -v`; unknown counts as public unless
  the user or contract says private) gets no finding in the repo, a commit, a PR or an issue
  until its fix ships (a fix commit's subject stays generic): the findings go in the report, or a
  path outside the repo the user names.

- `--readonly-phase`: the prompt ends after Phase 1. Drop Phase 2 and its gate, keep the
  findings doc, and end with "Stop after Phase 1 and report; fixes come in a separate prompt."
  The FIX-NOW list then feeds a later `:security` or `:fix` prompt.
- Name genprompt's own tools bare (`archive.py`), never as a repo path like `tools/…`: that file
  is not in the target repo.

## Required blocks

- §4.5, §4.6, §4.7, §4.25, §4.15
- §4.20 RECORD, DO NOT ACT
- §4.20 sequencing (a gate lands before the permission it protects)
- §4.13, §4.19 (or §4.8)

## Template

```text
Repo: <PROFILE.path> (branch <PROFILE.branch><, scope <root>>)
[INSERT §4.5 contract precedence]
[INSERT §4.6 source of truth]
[INSERT §4.7 skepticism: a guard is real only once a refused request proves it]
Task: security review of <scope>, then fix what is safe to fix now.
HARD LINES: local only; no request to production or a deployed system; never print secret values;
never weaken a control to pass a test.
⚠ <advisory lookup: `<pm> audit` | `composer audit`>: sends the dependency list to the advisory
  service; ask me first, even under MODE. No other outside call.

ATTACK SURFACE, as I read it (verify, then extend):
- <route group / panel / upload / webhook>: reachable by <roles>; guarded by <file:line>
- <…>

PHASE 1 (READ-ONLY): threat model + findings.
- Actors and assets. For each surface: what an attacker controls, what they could reach.
- Check: authz per role (row and column), input validation, uploads (type/extension/origin), output
  encoding, CSRF/CORS/CSP/headers, rate limits, dependency advisories (the ⚠ lookup), logging of
  sensitive data, secrets in the repo/history, never printing a value (`gitleaks git --redact`,
  else `git log --all --pickaxe-regex -S<regex> --format="%h %as" --name-only`; each one found
  → RECORD "rotate <VARIABLE>": deleting it from HEAD does not revoke it).
- Write <`<PROFILE.docnaming: security doc>` | the findings in your report only: the remote is
  public or unknown> with [INSERT §4.25 findings register] + the threat model.
[INSERT §4.19 approval gate: show me the FIX-NOW list before Phase 2]

PHASE 2: fix the FIX-NOW items only, in this order: <order + rationale (§4.20 sequencing)>.
[INSERT §4.15 falsifiability: the attack refused AND the legitimate case still succeeds, per fix]
[INSERT §4.20 RECORD, DO NOT ACT: <decision items>]
OUT OF SCOPE: <items by path or ID, each "because <reason>">.
[INSERT §4.13 WHAT YOU CANNOT DO: <e.g. production config, WAF, secrets rotation>]
[INSERT §4.30 WHEN STUCK]
[INSERT §4.14 DEFINITION OF DONE + gates <literal, each labelled>; baseline <n> → expected at least <n + fixes>;
 REPORT starting with the GENPROMPT-REPORT line]
Start with Phase 1 now.
```

## Traps

- IDOR: a route that loads by id and checks the role but not the owner, because both look guarded.
- Mass assignment: a model filled from the whole request body, because one extra field sets a role.
- CSRF on JSON endpoints that use cookie auth, and webhooks with no signature check.
