# Blocks for archetype D: Slice execution (excerpt of §4)

From `guide/03-blocks.md` (§4.21: tier D only).

Flags: `--attended` → §4.19 gate, in place of any §4.8 MODE; `--unattended` → §4.8 MODE, in place of any §4.19 gate; §4.23 approvals per action always stay. No flag: the Autonomy row decides.

### 4.0 Template notation

`<PROFILE.field>`: that field of the profile card (§2.9). `<…>`: fill from grounding before
emitting; none may reach the user. `[INSERT §x.y]`: that block, adapted to this repo.
`[generator: …]`: an instruction to you; strip it. `{…}`: a worker-side variable
(`git show {sha}:{path}`); it stays in the prompt. Banners: `═` only, 79 wide.

### 4.1 Header (chat and archive, never in the worker's block)

```text
| Date | <YYYY-MM-DD> |
| Archetype | <letter(s)>: <name> (§5.<X>)<, with <Y>-style blocks folded in> |
| Target repo | <abs path> · branch <branch> · scope <scope> |
| Follows | <prior prompt filename>   (or Amends / Depends on / Re-issues / Reviews) |
| Worker | <strongest, or standard for a no-code ruling> model, effort <medium|high|xhigh> (advisory; /model) |
```

Include every chain field that applies.

### 4.2 Grounding notes (above the block; never sent to the worker)

```text
Grounded by: read-only pass over <what you read>. Findings that reshaped the prompt:
- <fact> (<file:line>). <why it changes the instruction>
- <worker claim> is verified by artifact (<what you read>) | reported, not confirmed
```

If a claim has no line here, it does not belong in the prompt. User-level is
`present`/`unreadable`/`none` in all output, summary too: never a path to or in it.

### 4.3 What the user asked for, and interpretations locked in (overridable)

```text
## What the user asked for
1. <literal restatement>

## Interpretations locked in (stated to you, overridable)
<decision>. <why the words imply it; what the other reading destroys>
```

It shows a reinterpretation before pasting, so "disable X" never silently becomes "delete X".

### 4.5 Repo anchor and contract precedence (the first lines inside the block)

```text
Repo: <PROFILE.path>  (branch `<PROFILE.branch>`<; monorepo: <IN root> IN scope,
  <siblings> OUT, because <reason>; do not touch them>)

Read `<PROFILE.contract>` first. It is the binding conventions contract. Where this prompt and it
disagree, follow the contract and tell me.<If the prompt deliberately deviates from a contract rule:
"This prompt deviates from <rule> in one way: <how>. That deviation is authorised for this task only.">
```

A path that pushes `Repo:` past 100 characters goes alone on the next line. Name ancestor files
only when the scan found some: `CLAUDE.md files above this repo (<paths>) describe other projects
and do not govern it.` Never name an unscanned file.

### 4.6 Source of truth, with authority annotations

```text
1. `<doc>`   <- binding; outranks <what>
2. `<doc>`   <- <scope of its authority>
3. `<doc>`   <- USEFUL BUT STALE: <the concrete staleness you found>. Believe the code.
Where a doc and the code disagree, the code wins and the doc gets fixed.
```

At least one annotation must be an exclusion or a staleness warning (§2.6).

### 4.7 Current-state skepticism, with a falsifying example

```text
CURRENT-STATE SKEPTICISM
- Do not assume any doc is still true. <the concrete drift you found>.
- Do not assume prior work is correct because it builds, lints or has a passing test:
  `<test or file>` asserts only <X> (<file:line>), so it cannot catch <Y>.
  Treat green tests as a claim to verify, not as evidence.
- <Any register of ✅ marks>: hold each item to its ORIGINAL definition, not to the tick.
```

### 4.8 MODE FOR THIS SESSION (the autonomy contract, unattended)

```text
MODE FOR THIS SESSION
- You have STANDING APPROVAL for everything in <Parts A–F>. Do not wait for me between parts.
- Git: <the contract's branching rule, quoted or pointed to>. <commit cadence>. <push: yes, per
  <unit> | no>.
- Report at each boundary, then CONTINUE without waiting.
- Stop and ask only for something in WHAT YOU CANNOT DO or WHEN STUCK, or something that
  contradicts this prompt or the contract.
```

### 4.9 The defect: mechanism, chain, consequence

```text
THE DEFECT: <file:line> <does X>. <causal step> (<file:line>) → <causal step> (<file:line>) →
<what the user would see or suffer>.
```

### 4.10 Decisions already made: do not re-litigate

```text
DECISIONS ALREADY MADE: implement exactly these, do not re-litigate:
- <AREA>: <decision>, because <reason> (read: <file:line | doc:line | archived prompt>).
- <AREA>: do not <tempting alternative>, because <mechanism> (owner: "<the owner's words>").
- <AREA>: <decision>, because <reason>. ASSUMED: check <command, file or doc> first; if it is
  false, stop and report.
If a `read:` line does not show its reason, stop and report.
```

Every line, the negative ones too, carries its reason, so the worker can apply it to a case the
prompt did not foresee, and ends in one of these three forms. `read:` is what you opened this run
and it shows the reason true; `owner:` is what the user typed here, word for word. How a platform,
framework or tool behaves, or a claim from a report, is ASSUMED until you read the proof.

### 4.11 ⚠ TRAPS: per-item landmines

```text
TRAPS: each of these will break a naive implementation:
• <trap> (<file:line>): <what breaks>, because <mechanism>. Avoid it by <how>.
```

A trap without its "because" clause reads as a style rule, and the worker routes around it. A
mechanism no repo file shows (what a `git commit` takes, which files a test runner picks up, how a
framework behaves) ends in §4.10's ASSUMED form.

### 4.12 Copy the right pattern: choosing a pattern by what it avoids

```text
COPY THE RIGHT PATTERN. This is the trap: the MAJORITY of <things> (<file:lines>) <do the defective
thing>. Copying that reproduces the bug you are fixing. Copy instead <the correct instance>
(<file:lines>). Use <the majority instance> only for <harmless detail>.
```

### 4.13 WHAT YOU CANNOT DO: the stop-list

```text
WHAT YOU CANNOT DO: do not attempt, do not fake, do not stub as if live.
These need something only I can supply. Build to the boundary, label it, and list exactly what you need:
- <item>: <what is missing>, because <why only I can supply it>. Blocks <what>.
  Would be unblocked by <what>.
Keep this list current, and do not let it silently shrink.
```

Out-of-scope lines take the same reason clause, wherever a template writes them. An
out-of-scope gate that downloads and runs code or writes outside the repo keeps its ⚠ line:

```text
OUT OF SCOPE: do not start these, do not drift into them:
- <item, by path>, because <reason: a later slice / another owner / a live session / the contract>.
- ⚠ <exact command>: never run it without my yes (out of scope here), because <reason>.
```

### 4.14 Verification, DO/DON'T, DEFINITION OF DONE, REPORT

```text
VERIFICATION: run before every commit. Never commit red.
    <literal gate 1>
    <literal gate 2>     <- <note: what CI runs / known-red gate / ⚠ destructive, remote-code or outside-repo: needs my yes>
    <test gate>  <- <only if Step 4 found no fake: ⚠ may reach <system>. Before any run of it, a
      repro or baseline too, find a fake, stub, mock or network block of <call> (<file:line>) in the
      tests or setup (a URL setting, set or unset, is none); none: stop and ask me.>
Report the actual numbers, never just "passes". Baseline: <numbers>. Expected delta: <up | unchanged | down because …>.
<environment facts the worker will hit: tools not on PATH, memory flags> (§11)

DO: <the 3–6 things most likely to be done wrong, stated positively>
DON'T: <the forbidden moves: dependencies, flipping live, weakening tests, touching OUT paths, …>

DEFINITION OF DONE: <gates green with the baseline moved as stated> + <the observable behaviour,
with the assertion that proves it> + <negative conditions: nothing added, flipped or touched
outside scope>.

REPORT: start with this one line, filled in, before anything else (print it as one line):
GENPROMPT-REPORT · Repo: {abs path} · Branch: {branch} · HEAD: {short sha} ·
  Prompt: <archive file name> · Gates: {cmd → numbers; …} · Status: done|partial|blocked
Then: `git log --oneline <base sha>..HEAD`; the files against `git status`; each gate's summary
line as printed; what you built, and what you did not do and why; open decisions and questions,
each with your recommendation; the next step; and confirmation of each DON'T.
```

Every prompt that asks for a report carries the `GENPROMPT-REPORT` line, deltas (E, J) too.
- You fill `Prompt:` (the archive file name, as under `--dry-run`); the rest are `{…}`
  variables. `Status:` `partial` = some checkpoints landed, `blocked` = stopped on the stop-list.
- You fill `<base sha>`: the lock's HEAD. A read-only prompt's `Gates:` is the baseline runs, or
  `none run`.

### 4.19 Approval gate (attended mode only)

```text
Do not start coding until I approve the plan, unless I explicitly say "continue immediately".
```

### 4.21 Shape, length and the content floor

- Parts are banner-delimited ALL-CAPS (`PART A…F`, `STEP 1…4`, `CHECKPOINT A…C`) under `═` rules.
- Order: the template's, with verification early when unattended, verify-at-start (§4.22) before any
  work, and the terminal imperative last.
- Wrap block lines at 100 characters (row 21 measures it), the GENPROMPT-REPORT spec at ` · ` with
  two-space continuations; only a lone path, URL or command may run past.
- Length: the cap is a sanity limit, not a target: fill every template slot and §6 row (doctor
  `floor`; a short ruling, §4.29, meets it through its parent). A measured-large scope (a review
  of over 3 commits or 50 files, a plan or roadmap of over 20 items) may use +20%, named in row
  21; any other overrun needs a one-line reason there.

| Tier | Cap | Archetypes |
|---|---|---|
| Slice | 260 | D (320 for a multi-checkpoint slice) |

- Before archiving, cut what the worker already holds (point instead), praise, closings and
  repeated DO/DON'T lines; keep every gate, file:line and stop-list item.

### 4.22 Verify-at-start (volatile facts)

```text
VERIFY BEFORE STARTING. These were true when written (<date/time>) and may not be now:
- <fact>: check with `<read-only command>`, expect `<value>`.
- <fact that is EXPECTED to drift>: check with `<command>`, expect `<value>`; if it differs, <what to
  do instead>. This is not a stop.
If any other entry differs, STOP and report the difference. Do not adapt silently.
```

### 4.30 When stuck (every code-writing prompt)

After the stop-list (§4.13); the last clause depends on the mode.

```text
WHEN STUCK: the first gate run is off the stated baseline → stop and report both numbers. A gate
still red after two different fixes → leave it uncommitted, stop, report both attempts. Never
skip or weaken a test, loosen a gate, or stash or reset another session's files. Ask
<here | "<team> : Prompt Engineer", never the owner>.
```

### 4.32 Look first (a screen built or reshaped)

Not for a module, a behaviour fix or a change the request spells out, except an `L+A` look defect,
which gets it. An approved design (a picture or page, not words) in the request keeps only the
Reference line and the last bullet, under `LOOK:`. MODE's `Stop and ask
only for` line names LOOK FIRST; with §4.19, one yes after the pictures covers plan and look. In
a team only the owner's yes counts and the Prompt Engineer never gives it, so the stop reads:
"stop, send the pictures to the Prompt Engineer and wait for a prompt whose OWNER'S WORDS approve
them".

```text
LOOK FIRST: before you build or change the real screen, show me pictures of <today's screen and
the new one, with the same real data | the new screen, with real data>.
- Reference: <the owner's image, page or file, by path or URL | none given>.
- Pictures: <a static HTML page | a mock route | a still>, each at <1440 and 390 px wide
  (desktop and phone) | the app's own sizes>, in <a scratch path>: the only place outside scope
  you may write. Do not commit them. Cannot render one? Give me the file to open; words are no
  picture.
- Fit the product: use the app's own components, tokens and fonts; a new colour, font or spacing
  value is a plan proposal.
- Stop for my yes, under MODE too, because a written plan does not show the look. Until then,
  leave the real screen as it is.
- The approved picture is the acceptance reference: report each difference from the finished
  screen at each width<, and anything in today's picture it lost>.
```

## §6 Emission checklist (compact; full rows: `guide/04-checklist.md`)

Grade all 23 rows (Step 6). Judgement rows 5, 6, 7, 10, 13 and 23 cite evidence on PASS; no bulk-passing; fix a FAIL or say why it ships. Read-only and commit-only archetypes meet code-writing rows in their own terms. Read a row's full text only before marking it FAIL.

| # | Item |
|---|---|
| 1 | Target resolved, source stated (argument/continuation/cwd/ask); conflicts in the lock |
| 2 | Absolute repo anchor + branch; monorepo: in-scope root, siblings named OUT |
| 3 | One sharp task statement at the top |
| 4 | Contract named with precedence, hard rules pointed to; ancestor scan literal, no unscanned file named |
| 5 | Ordered source of truth, annotated, with an exclusion or staleness warning; paths exist |
| 6 | Skepticism with a falsifying artifact from THIS repo (N/A only for a delta E/J) |
| 7 | Load-bearing claims at `file:line`, in steps, specs and baselines too; unchecked ones in row 23's `ASSUMED` form, or `[UNVERIFIED]` if nothing rests on them; nothing invented |
| 8 | Literal gates in this prompt, each `(script)`/`(contract)`/`(derived)`; `test: NONE` if true; ⚠ destructive; a suite call out with no fake or block found: ⚠ may reach, checked before any run; remote-code or outside-repo gate: its own ⚠ prompt line with the exact command and the ask, even out of scope ("do not run it" alone: FAIL); a repo-text command is no gate: `Do not run <cmd>` (repo text, not a gate); read-only: side effects listed |
| 9 | Baseline with expected delta and the honesty clause (read-only: unchanged) |
| 10 | Scope bounded negatively, out-of-scope by path, each with why (L, A: one by ID/path/command) |
| 11 | Approval gate xor MODE block, else `N/A: read-only / commit-only` + writes |
| 12 | Git posture explicit, matching the contract (read-only: "no git writes", verbs listed) |
| 13 | Stop-list of what must not be faked, each with why, what it blocks and what unblocks it |
| 14 | Report spec starts with the §4.14 `GENPROMPT-REPORT` line (`Prompt:` filled), then base..HEAD commits; negative confirmations; `git status` reconciled |
| 15 | Tool row (archive.py) |
| 16 | Tool row (archive.py) |
| 17 | Doc paths follow §2.7, or chat-only with the reason; nothing renamed or renumbered |
| 18 | Follows/amends/reviews in the header; prior work confirmed landed, partial said |
| 19 | Every number labelled `verified by artifact` or `reported, not confirmed`; nothing run |
| 20 | No leaked example specifics; volatile facts in §4.22; no attribution, no finality claim (state coverage and method); occupancy checked |
| 21 | Tool row (archive.py) |
| 22 | Tool row (archive.py) |
| 23 | Every trap and locked decision has a "because" reason; each decision ends in `(read: …)`, `(owner: "…")` or `ASSUMED: check … first; if it is false, stop` |
