<!-- genprompt v3: key=lint-demo | repo=lint-demo | path=/srv/repos/lint-demo | date=2026-12-16 | archetype=A | follows=- | flags=--go --unattended | via=argument | lock=go -->

| Field | Value |
|---|---|
| Repo | lint-demo, branch main |
| Archetype | A: Single-artifact redesign |

Grounding: synthetic, the `PART B, LOOK FIRST:` form of three team-mode redesign prompts (1.11.0).

````text
Repo: /srv/repos/lint-demo, branch main. Read CLAUDE.md first; it governs and wins over this prompt.

TASK: rebuild the settings screen, src/pages/Settings.tsx, so it works on a phone, and nothing else.

MODE FOR THIS SESSION
- You have STANDING APPROVAL for PART A and PART C. Do not wait for me between them.
- Stop and ask only for something in LOOK FIRST, WHAT YOU CANNOT DO or WHEN STUCK.

SOURCE OF TRUTH: the code outranks docs/ui.md, which is USEFUL BUT STALE (it predates the router).
CURRENT-STATE SKEPTICISM: test/settings.test.tsx:9 asserts only that the page renders, so a
green run says nothing about the layout. Look at the screen itself.

PART A: read src/pages/Settings.tsx:1-80 and list what breaks below 600 px wide.

PART B, LOOK FIRST: before you build or change the real screen, show me a picture of the new one.
- Reference: none given.
- Picture: a static page with real content, at 1440 and 390 px wide (desktop and phone), in
  {scratch}/look. Do not commit it.
- Stop for my yes, under MODE too, because a written plan does not show the look. Until then,
  leave the real screen as it is.

PART C: build the approved picture in src/pages/Settings.tsx.

VERIFICATION: run before every commit. Never commit red.
    npm test          (script)
    npm run lint      (script)
Report the actual numbers, never just "passes". Baseline: 14 tests. Expected delta: unchanged.

OUT OF SCOPE: src/billing/, because slice S03 owns it.
WHAT YOU CANNOT DO: push, or add a package, because CLAUDE.md:8 needs the maintainer's OK.
WHEN STUCK: a gate still red after two different fixes: leave it uncommitted, stop, report both.
DEFINITION OF DONE: every point of the approved picture holds at both widths, gates green.
REPORT: start with a GENPROMPT-REPORT line, then gates with real numbers and git status.

Start with PART A now.
````

| # | Item | Verdict | Reason |
|---|---|---|---|
| 21 | Length | PASS | 40 lines, Focused cap 200 |
