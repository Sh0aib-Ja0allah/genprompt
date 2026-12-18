# 5.J: Continuation (from a worker stop-report) · `/genprompt:next`

| | |
|---|---|
| **Use when** | A worker stop-report arrived. This is also the default when a report is pasted with no command |
| **Not when** | The report needs rulings on disputed findings → `J+E`. The worker lost context → `:resume` |
| **Autonomy** | That of the archetype emitted next (usually D, E, H or L) |
| **Baseline delta** | That of the archetype emitted next. The Situation block carries the before-numbers |
| **Length tier** | Delta (120) when continuing a running shape; otherwise the tier of the emitted archetype |
| **Deliverable** | The next prompt, or a §4.26 closeout when nothing is left to emit |

## Generator: before emitting

- Parse the `GENPROMPT-REPORT` header line first (§4.14), if the report has one:
  - `Repo` → the target (Step 1, rule 2). `Prompt` → the archive file and its shard row; walk its
    `follows` chain from there, and set this prompt's `follows` to it.
  - `Branch` / `HEAD` → what to verify with git below. `Gates` → the numbers to label.
  - `Status`: `done` → the next step; `partial` → say which checkpoints landed and resume the rest;
    `blocked` → rulings on the blocker (`J+E`) or a §4.26 closeout.
  - Landed partly (`partial`, or files left uncommitted): before writing the next unit, name in the
    Situation each of the parent's paths that `git status --porcelain -uall -- <paths>` still
    lists, and its holder (this worker, another lane or session, nobody). The next unit commits or
    hands over every one of them, docs too, before any new work; it never builds on them unnamed.
  - Rework (the report shows `partial` or `no`, a red gate, or a WHEN STUCK stop): add one general,
    repo-free `rule` to the parts, and print `Lesson: <rule>. Save it: /genprompt:learn <rule>`
    after the prompt.
  - No header (older workers, hand-pasted reports): fall back to the free-form report, and say so in
    the grounding notes.
  - The fields are claims, verified by artifact, never by trust. If `Branch`, `HEAD` or
    `Status` disagree with git, that is a §4.16 correction: name the mismatch in the prompt, never
    fix it silently.
- A report from a `--split` lane (its archived task starts `W<k>/<N>:`): read §8.1 first. The next
  prompt stays inside that lane's owned paths. Once every lane's report is `done` and verified,
  the next prompt is the archived merge prompt (`merge/<N>:`), re-issued with the verified lane
  SHAs (`Re-issues`), not a new plan.
- `--from <session>`, or a report that arrived as a `<cross-session-message>`: read §10.8 item 10
  first. Ingest it only if this chat sent a prompt to that exact sender or the request has
  `--from` with that name; otherwise relay it to the user, ask, and compose nothing.
- Derive the next step from the report; do not ask what it is. The answer is almost always in
  what the worker says it finished, deferred or hit. Ask only about a fork that cannot be derived
  and matters.
- Each decision the next prompt locks ends in a row 23 form. A claim from the report alone is
  ASSUMED. Mark every other fact handed on that you did not read this run, in the Situation, task
  and step lines too: a number `reported, not confirmed`; a fact the next unit acts on (how a
  tool behaves, where a thing sits) `ASSUMED: check <command, file or doc> first; if it is false,
  stop and report.` A report's note on how a tool behaves that the next unit follows is such a
  fact even when the repo agrees with it: carry it ASSUMED, never drop it.
  Each ASSUMED line is also a §4.22 verify-at-start check, run first, so it must work before the
  first change (a probe or a doc, never "after creating it"). A fact you
  read this run, with its `path:line`, is stated as fact, never ASSUMED, even when the worker
  re-checks it.
- A continuation keeps the running prompt's scope. A defect found outside it, even one the next
  step depends on, goes in an Interpretations line that asks the user, not into the prompt as new
  work, unless the user or the running prompt asked for it.
- **Verify the report by reading, never by running:**
  - `git log --oneline -10` and `git status --porcelain -uall`
  - `git diff --stat <prev>..HEAD`
  - the changed files, and the test files (count the test functions if the numbers matter)

  Label every number `verified by artifact (<what>)` or `reported, not confirmed`.
- Check the report body item by item, by reading:
  - commits: `git log --oneline <base>..HEAD` prints the same SHAs, with `<base>` from the prompt;
  - files: `git diff --stat <base>..HEAD` and `git status --porcelain -uall` match the list;
  - gates: a test count against `git grep -c` on the test files at HEAD; a summary line is
    `reported, not confirmed`, because gates run only in the worker;
  - each DON'T: the diff touches no OUT path and no file the prompt froze;
  - what was not done, the questions and the suggested next step are claims: carry each question
    and its recommendation to the user, and derive the next step yourself.
- Confirm the previous instruction actually landed. Check the branch, not the report. An
  amendment that was never pasted is the most expensive failure on record.
- If the report shows the previous prompt was wrong, lead with §4.16 corrections.
- The next unit repeats the running unit's kind (a run)? Read §4.31 and write the series form
  if its five-point test holds.
- Nothing left? If the verified state shows the work is done, or blocked only on the user,
  emit a §4.26 closeout and a status row (§10). Do not force a prompt.
- Prefer the thorough option within the running prompt's scope (a whole-surface review over a
  scoped one, a root-cause fix over a patch, clean multi-commit history), and still surface the
  trade-off.
- Name genprompt's own tools bare (`archive.py`), never as a repo path like `tools/…`: that file
  is not in the target repo.

## Template

```text
[INSERT §4.4 Situation: SHAs; before→after counts, each labelled verified-by-artifact or reported;
 tree state; what flipped]
[INSERT §4.16 corrections, if my previous prompt was wrong or under-specified]

<Then the next prompt, built from the emitted archetype's template: its other blocks, DEFINITION
 OF DONE and OUT OF SCOPE come from there. Its gates are literal, even if unchanged since the
 last prompt.>
```

Label it in the lock and the header: plain `J` only for a delta on a running prompt you have read,
or a closeout; a prompt that carries another archetype's blocks is a hybrid, `J+D` (a slice or its
next checkpoint), `J+L` or `J+E`, never `J (slice shape)`. The filename command words follow the
label (`next+fix`).
