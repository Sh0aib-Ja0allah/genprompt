<!-- genprompt v3: key=lint-demo | repo=lint-demo | path=/srv/repos/lint-demo | date=2026-10-07 | archetype=D | follows=- | flags=- | via=cwd | lock=accepted -->

| Field | Value |
|---|---|
| Repo | lint-demo, branch main |
| Archetype | D: Slice execution |

Grounding: the gates come from package.json:7-9 (fixture).

````text
Repo: /srv/repos/lint-demo, branch main. Contract: CLAUDE.md governs.

NOW: Slice S02, add the settings page.

MODE FOR THIS SESSION: work through the checkpoints without asking.

VERIFY AT START:
- git status is clean: check with `git status --porcelain`, expect no output.

CHECKPOINT A: settings page
BUILD: the page and its route, registered beside the others at src/routes.js:12.
GATE: npm test (script) · npm run lint (script)
Example of a nested block the worker may need:
```bash
git show {sha}:{path}
```
COMMIT: stage by path.

OUT OF SCOPE: src/billing/, because it is slice S03.
WHAT YOU CANNOT DO: push, or edit files outside src/settings/.
DEFINITION OF DONE: /settings renders, both gates pass, and the tree is committed.
REPORT: start with a GENPROMPT-REPORT line, then gates with real numbers, git status and
negative confirmations.

Start with CHECKPOINT A now.
````

| # | Item | Verdict | Reason |
|---|---|---|---|
| 21 | Length | PASS | 24 lines, Slice cap 260 |
