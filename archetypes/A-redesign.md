# 5.A: Single-artifact redesign · `/genprompt:redesign`

| | |
|---|---|
| **Use when** | One screen, dialog, component, module or controller needs a senior-level rebuild |
| **Not when** | Several files share the problem → `:slice`. A behaviour defect with a repro → `:fix`. Behaviour and layout both stay, only the structure moves → `:cleanup` |
| **Autonomy** | Code-writing: an approval gate by default (show the plan first), a MODE block if `--unattended` |
| **Baseline delta** | Up by a new pin, committed first, or unchanged with an existing one; no test weakened |
| **Length tier** | Focused (200) |
| **Deliverable** | The rebuilt artifact, plus a summary of its decisions |

## Generator: before emitting

- Read the target: name what is wrong at `file:line`, because "modernise it" yields a restyle
  that misses the real defect. Fill INVENTORY from the file.
- Role: the NEAREST manifest's one stack (a blended role advises for neither), or the contract's
  persona verbatim.
- A UI artifact (a screen, dialog or component) gets the UI lines and §4.32. With web styles (not
  React Native or Flutter) and a token source (CSS variables, `tokens.json`, a theme), a
  `(derived)` token-drift gate, run after `git add` in Git Bash (not PowerShell 5.1), literally:
      git diff -U0 <base sha> -- <target> {parts extracted from it} |
        grep '^+[^+]' | grep -vE '@media|<(svg|path)|^\+\s*(//|/\*|\*|<!--)' |
        grep -E ':[^;]*#[0-9a-fA-F]{3,8}\b|\b(rgba?|hsla?|oklch)\(|\b([2-9]|[1-9][0-9]+)px\b' |
        wc -l
  expect 0, or each hit at `file:line` in the report, approved in the plan or with why no token
  fits. In a team (no git pipe): add `--output={scratch dir}/drift.diff` to the `git diff`, then
  grep that file. With axe (axe-core, `@axe-core/*`, jest-axe, pa11y) in the lockfile, a
  `(derived)` a11y gate. A module, service or controller gets the non-UI lines.
- A team prompt (it carries TEAM, IN A SHARED TREE): LOOK FIRST's stop is §4.32's team form,
  never "my yes" (in a team, the Prompt Engineer's), whatever the request says, and no later line
  lifts it, because a look the owner had not seen caused most redesign redos.
- No git: an existing pin, or a new one written first and quoted in the report.
- Name genprompt's own tools bare (`archive.py`), not as repo paths. A missing input is "a path
  that does not exist", never an invented name, because that reads as a citation.
- Never write a path from your own environment (your scratchpad, temp dir or home) into the
  prompt, because it leaks this machine's user home.

## Required blocks

- §4.5 (inline: the "Read <PROFILE.contract> first" lines), §4.6 (short), §4.7 (a falsifying
  artifact about this file), §4.13, §4.14
- §4.19 or §4.8
- §4.32 for a UI artifact

## Template

```text
Repo: <PROFILE.path> (branch <PROFILE.branch><, scope <root>>)
Read <PROFILE.contract> first. It is the binding conventions contract and wins over this prompt;
for this artifact it requires: <the contract's relevant rules, e.g. components, tokens, RTL>.
[INSERT §4.6 source of truth, short: the contract, then this file's callers and tests]
[INSERT §4.7 skepticism: a falsifying artifact about this file]

Act as a <PROFILE.role>. Rebuild `<target file>` (<screen|dialog|component|module|controller>)
to a senior standard.

WHAT IS WRONG WITH IT TODAY (grounded):
- <file:line>: <problem and its consequence>

INVENTORY: what works today and must still work:
- <file:line>: <UI: an action, field, state (loading/empty/error/disabled), route or accessible
  name | non-UI: an export, flag, output, error or exit code>

1. PIN FIRST: <commit a new test asserting <which INVENTORY lines>, alone, as your first commit |
   the existing `<test:line>` pins it: run it green first and quote it>. A pin asserts behaviour
   (text shown, actions, states, names), never markup, classes or snapshots. Never edit it after:
   if it breaks, your change is wrong.
2. <UI: layout, spacing, hierarchy, every INVENTORY state, focus and keyboard order>
   <non-UI: error handling, boundaries and naming; the public surface stays exactly as it is>
3. Refactor structure, naming and state; extract a part only where it earns its keep. Cut weak
   patterns; do not over-engineer. Touch nothing outside this file and the parts you extract.
4. A change to an INVENTORY line goes in the plan for my yes; do not make it.

OUT OF SCOPE: do not start these, do not drift into them:
- <sibling files by path>, because <their behaviour is what this rebuild must keep>

[INSERT §4.19 approval gate, or §4.8 MODE if unattended]
[INSERT §4.32 LOOK FIRST, for a UI artifact]
Constraints: no new env vars, no new packages<, except ⚠ one test package for a UI pin if the
repo has no DOM test tooling>. <git posture>. Out of bounds: <PROFILE.forbidden>.

[INSERT §4.13 WHAT YOU CANNOT DO: <a behaviour change or a new package without my yes>]
[INSERT §4.30 WHEN STUCK]
[INSERT §4.14: literal gates, each labelled (script|contract|derived); baseline <up by the pin |
 unchanged>; DEFINITION OF DONE: each INVENTORY line kept or changed with my yes; the pin passes
 unedited: <`git log --reverse --name-only <base sha>..HEAD` shows its commit first, touching only
 it<, and the ⚠ package's manifest and lockfile>, and `git diff {pin sha} -- {pin test}` is empty
 | `git diff <base sha> -- <test>` is empty>; `git diff --stat <base sha>..HEAD` lists only the
 target, the pin test<, that package's manifest and lockfile> and parts extracted from it; REPORT
 starting with the GENPROMPT-REPORT line]
<terminal imperative>
```
