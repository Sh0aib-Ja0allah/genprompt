# 5.A: Single-artifact redesign · `/genprompt:redesign`

| | |
|---|---|
| **Use when** | One screen, dialog, component, module or controller needs a senior-level rebuild |
| **Not when** | Several files share the problem → `:slice`. A behaviour defect with a repro → `:fix`. Behaviour and layout both stay, only the structure moves → `:cleanup` |
| **Autonomy** | Code-writing: an approval gate by default (show the plan first), a MODE block if `--unattended` |
| **Baseline delta** | Up by a test pinning today's behaviour, committed before any structural or visual change (or one already at `file:line`). None weakened |
| **Length tier** | Focused (200) |
| **Deliverable** | The rebuilt artifact, plus a summary of its decisions |

## Generator: before emitting

- Read the target: name what is wrong at `file:line`, because "modernise it" yields a restyle
  that misses the real defect. Fill INVENTORY from the file, each line at `file:line`.
- Role: the NEAREST manifest's one stack (a blended role advises for neither), or the contract's
  persona verbatim.
- A screen, dialog or component gets the UI lines and §4.32; with a token source (CSS variables,
  `tokens.json`, a theme), a `(derived)` token-drift gate: `git diff -U0 <base sha> -- <target>`
  grepped for new `#hex`, `rgb(` and raw `px`, expect 0; with axe or Playwright in the repo, a
  `(derived)` a11y gate. A module, service or controller gets the non-UI lines: no picture,
  token-drift or a11y gate.
- Name genprompt's own tools bare (`archive.py`), not as repo paths. A missing input is "a path
  that does not exist", never an invented name, because that reads as a citation.

## Required blocks

- §4.5 (inline: the "Read <PROFILE.contract> first" lines), §4.6 (short), §4.7 (a falsifying
  artifact about this file), §4.13, §4.14
- §4.19 or §4.8
- §4.32 for a screen

## Template

```text
Repo: <PROFILE.path> (branch <PROFILE.branch><, scope <root>>)
Read <PROFILE.contract> first. It is the binding conventions contract, and for this artifact it
requires: <the contract's relevant rules, e.g. design-system components, tokens, typing, RTL>.
[INSERT §4.6 source of truth, short: the contract, then this file's callers and tests]
[INSERT §4.7 skepticism: a falsifying artifact about this file]

Act as a <PROFILE.role>. Rebuild `<target file>` (<screen|dialog|component|module|controller>)
to a senior standard.

WHAT IS WRONG WITH IT TODAY (grounded):
- <file:line>: <problem and its consequence>

INVENTORY: what works today and must still work:
- <file:line>: <UI: an action, field, state (loading/empty/error/disabled), route or accessible
  name | non-UI: an export, flag, output, error or exit code>

1. PIN FIRST: commit a test of today's behaviour (<what it asserts | the existing `<test:line>`>),
   alone, before any structural or visual change.
2. <UI: layout, spacing, hierarchy, every INVENTORY state, focus and keyboard order>
   <non-UI: error handling, boundaries and naming; the public surface stays exactly as it is>
3. Refactor structure, naming and state; extract a part only where it earns its keep. Cut weak
   patterns; do not over-engineer. Touch nothing outside this file and the parts you extract.
4. A change to an INVENTORY line goes in the plan for my yes; do not make it.

OUT OF SCOPE: do not start these, do not drift into them:
- <sibling files by path>, because <their behaviour is what this rebuild must keep>

[INSERT §4.19 approval gate, or §4.8 MODE if unattended]
[INSERT §4.32 LOOK FIRST, for a screen]
Constraints: no new packages, no new env vars. <git posture>. Out of bounds: <PROFILE.forbidden>.

[INSERT §4.13 WHAT YOU CANNOT DO: <a behaviour change without my yes; a new package>]
[INSERT §4.30 WHEN STUCK]
[INSERT §4.14: literal gates, each labelled (script|contract|derived); baseline up by the pin;
 DEFINITION OF DONE: each INVENTORY line marked kept or changed with my yes; `git log --reverse
 --name-only <base sha>..HEAD` shows the pin first; `git diff --stat <base sha>..HEAD` lists only
 the target and parts extracted from it; REPORT starting with the GENPROMPT-REPORT line]
Summarise the key decisions, and what you left alone and why.
<terminal imperative>
```
