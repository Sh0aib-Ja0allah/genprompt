# 5.V: Cleanup / maintenance · `/genprompt:cleanup`

| | |
|---|---|
| **Use when** | Remove dead code or a retired feature, park a feature behind a flag, tighten or change CI gates, or refactor with no behaviour change |
| **Not when** | The behaviour should change → `:slice` or `:fix`. A red build or failing gate → `:fix` (cause known) or `:investigate`. One screen or module rebuilt, layout included → `:redesign`. Dependency majors → `:upgrade` |
| **Autonomy** | Code-writing: §4.8 MODE or §4.19 gate. Deletions are listed before they happen |
| **Baseline delta** | Unchanged (the same tests pass). It goes down only for tests of the removed code, listed one by one |
| **Length tier** | Focused (200) |
| **Deliverable** | A smaller or cleaner tree with an identical behaviour surface, and a list of what was removed and why it was safe |

## Generator: before emitting

- Prove "dead" before prescribing a deletion. Find every reference with Grep (routes, config,
  jobs/schedules, templates, dynamic string references, reflection/container bindings, tests,
  docs). A feature that is *inert by design* (a flag off on purpose, a command scheduled
  nowhere) is not dead: it needs a ruling.
- Grep proves only this repo. A public surface (export, HTTP route, DB column or table, event,
  CLI flag, config key) may have callers in other apps (web, mobile, admin portal), partners,
  cron or services on the same database. Read the consumers the user or contract names where
  you can, and say which you could not. An item one of them calls, or may call unread, is parked
  (deprecated, flagged off, logged), not deleted, with a RECORD for its owner. That is no Unknown:
  lock the parking as an interpretation and write the prompt.
- CI gate changes: make any loosening explicit and justified. Tightening needs the tree to pass
  first.
- Refactor: name the invariant (public API, rendered output, response shapes) and how to prove
  it unchanged.
- Name genprompt's own tools bare (`archive.py`), never as a repo path like `tools/…`: that file
  is not in the target repo.

## Template

```text
Repo: <PROFILE.path> (branch <PROFILE.branch><, scope <root>>)
[INSERT §4.5 contract precedence]
[INSERT §4.7 skepticism: "unused" holds only after a search for dynamic references]
Task: <remove <feature/dead code> | park <feature> behind <flag> | refactor <area> without
behaviour change>.

[INSERT §4.8 MODE or §4.19 gate]
INVARIANT: <what must be identical before and after: routes, responses, rendered output, public API>.
Prove it with: <tests / route list diff / snapshot / output diff>. CAPTURE it before any change:
<route list | export list | snapshot | output> → {scratch}/before.txt (PowerShell 5.1: `| Out-File
-Encoding utf8`); STEP 3 diffs against it.

CANDIDATES (references I found; you must re-check before deleting):
- <path>: referenced by <none | only tests | …>
OUTSIDE CALLERS, per public surface: <checked in <app or repo>: none | called at <file:line>, or
  could not check <web / mobile / admin>: PARK it, do not delete>
[INSERT §4.11 TRAPS: dynamic references, config/cron/schedule entries, container bindings,
 migrations (append-only: never delete an applied migration)]
[INSERT §4.10 DECISIONS: <inert feature X stays; flag default; what is out of scope>]

STEP 1: list every deletion/change with its reference check. Report, then proceed (MODE) or wait
        (gate); a public-surface deletion waits for my yes even under MODE.
STEP 2: apply in small commits: one concern per commit.
STEP 3: prove the invariant.

<[INSERT §4.20 one predicate, not N guards], for a consolidation refactor>
OUT OF SCOPE: <items by path or ID, each "because <reason>">.
WHAT YOU CANNOT DO (do not attempt or fake; stop and say what you need):
- drop a DB column or table, or edit an applied migration, because a revert does not bring the
  data back; blocks <item>; unblocked by a migration plan I approve.
[INSERT §4.30 WHEN STUCK]
[INSERT §4.14 DEFINITION OF DONE + gates <literal, each labelled>; baseline <n> UNCHANGED (or
 −k: exactly these removed tests: …); DON'T skip/xfail tests, loosen thresholds, or delete
 migrations; REPORT starting with the GENPROMPT-REPORT line]
Start with STEP 1 now.
```
