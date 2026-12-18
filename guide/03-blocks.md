## 4. Building blocks

Copy the wording pattern. Take every specific from the target repo. Real instances of each
block are in `examples/worked-examples.md`: they are illustrative only, and their specifics must
never leak.

Which blocks are core. Every code-writing prompt carries 4.5, 4.6, 4.7 and 4.14, plus 4.8
or 4.19. The archetype file lists what else it requires. The rest are situational.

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

### 4.4 Situation: the worker's report, ingested with hard numbers

```text
## Situation
<items> landed (<short SHAs>). <tests/assertions/other counts> (from <before>). <tree state>.
Numbers: verified by artifact (<git log / diff / files read>) | reported, not confirmed.
```

A numeric baseline is what lets the next prompt *require movement*, or require *no* movement.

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

### 4.15 Falsifiability standard

```text
- Reproduce with a failing test first, then fix, then keep the test.
- Prove the fix is load-bearing in a throwaway worktree (`git worktree add --detach {tmp} HEAD`):
  restore only the fix's source files from `{base}`, run the new test, confirm exactly the right
  cases go red, then remove the worktree. Never stash: in a shared tree it takes others' work.
  Where the contract forbids worktrees, reverse-apply the fix to your own paths only, one git
  command per call: `git diff {base} --output={scratch dir}/fix.diff -- {paths}`, `git apply -R
  {scratch dir}/fix.diff`, run the test, then `git apply {scratch dir}/fix.diff`.
- Adding a check where none existed → a positive control suffices. REPLACING one check with another
  → compare the admitted sets in both directions and test the delta, because a widening passes
  every existing test.
- Assert the legitimate case still succeeds before concluding a rule works.
```

### 4.16 Corrections to my previous prompt (the generator conceding an error)

```text
<n>. YOUR DEVIATION IS RIGHT: my instruction was <under-specified | wrong>.
I told you to <X> without checking <Y>. <What is actually true>. Keep <your version>, and record
the reasoning in <place>, because the next reader will see it diverge and assume it is a mistake.
```

This prevents two failures: a worker that deviated correctly re-applying the bad instruction next
turn, and a worker learning that deviations are unwelcome.

### 4.17 Quote the worker, and quote the source, verbatim

Quote the worker's exact sentence before ruling on it; a paraphrase silently widens or narrows the
claim. Quote the governing spec line with `path:line`, then do the arithmetic in the open:
*"RULE <n> VERBATIM (<path:line>): '<text>'. <N> required. <M> exist. Exactly <N−M> are missing:
<names>. Build those."*

### 4.18 The doc is wrong: follow the code

```text
⚠️ <DOC> is wrong about <AREA>. Follow the code:
- <doc> says <X>. <X> does not exist / is not what the code does. The real <thing> is <Y> (<file:line>).
```

### 4.19 Approval gate (attended mode only)

```text
Do not start coding until I approve the plan, unless I explicitly say "continue immediately".
```

### 4.20 Situational blocks (with wording to copy)

| Block | Use when | Wording to copy |
|---|---|---|
| **THE CENTRAL PROBLEM TO SOLVE** | Planning or long prompts. Without a priority signal they optimise breadth | `THE CENTRAL PROBLEM TO SOLVE: <the single defect or gap everything else sits on>, corroborated by <evidence A> and <evidence B>. Every workstream is ranked by how much it moves this.` |
| **Structure and its reasoning** | Ordering carries safety semantics | `Part \| Content \| Why here` table, then: `Do not reorder parts; the order is what makes <guarantee> hold.` |
| **Sequencing with rationale** | One ordering of two changes ships a disclosure or a break | `<A> lands before <B>, because <B> without <A> <exposes/breaks X> for every commit in between.` |
| **Oracle / predicate framing** | Fixes generalise badly, predicates generalise well | `The property that must hold: <predicate>. Test the predicate, not the fix.` |
| **One predicate, not N guards** | A fix with several call sites will drift | `Put the rule in ONE place (<where>) and route every call site through it.` |
| **RECORD, DO NOT ACT** | A finding needs a *decision*, not a fix | `RECORD, DO NOT ACT: <finding>. Write it to <doc> with the evidence. Do not change <code/grant> to "fix" it; that needs my ruling.` |
| **Epistemics / bias check** | The evidence is weak because of how it was gathered, or the task itself biases the worker | `This evidence came from <method>, which biases toward <X>. Treat it as a lead; reproduce independently before acting.` For reviews and audits: `You were asked to find problems, so you will be tempted to find some. Evidence at file:line is what separates a finding from a suspicion.` |
| **STOP / DEFER with revert** | Long unattended runs | `If an item cannot be made green: revert that item, log it DEFERRED with the reason, and move on. It is CORRECT to finish most items cleanly and defer the risky ones. NEVER leave a gate red. Never let one stuck item block the rest.` |
| **Tree-integrity guard** | After every edit batch in long runs | `After each batch: no 0-byte source file; no git diff --numstat row with deletions and zero additions. Edit source with Edit/Write, never with shell regex.` |
| **Explicit tool allow-list** | Read-only assessments | `You may ONLY Read/Glob/Grep, run read-only git, <run these gates under this condition: …>, <use the contract-mandated tools: …>, and at the very end WRITE ONE markdown file: <path> (or: report in chat only). The gates' side effects (<build output, caches, test DB>) are the only other permitted writes.` |
| **Reading manifest with depth** | A large `docs/` | `READ FULLY: <…>  SKIM: <…>  CONTEXT ONLY: <…>` |
| **Deliverable TOC with an ID scheme** | Planning outputs | `Stable ids (<scheme>). No item may say "improve X" without naming files.` |
| **Commit-staging manifest** | Commit prompts | `Commit <n>: paths <…> · subject "<…>" · body must record <…> · must NOT include <…>` |
| **Write it up as method** | A finding generalises | `Record the rule in <methodology doc>. Propose, do not edit, the conventions contract.` |
| **Parallel gates** | Several slow gates that share no database, port or build output | `Run <gate A> and <gate B> in parallel (background tasks); report each one's own numbers.` |
| **STANDING RULES** | Long runs that cross context windows | `STANDING RULES (re-read at every part boundary): 1. <rule and its reason> 2. …` |
| **STEP 0 dependency check** | The prompt needs a prior artifact | `STEP 0: confirm <artifact> exists at <path>. If it does NOT, STOP immediately and report. Do nothing else.` |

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
| Delta | 120 | E, J (a ruling or continuation that inherits a running prompt's constraints) |
| Focused | 200 | A, B, C, H, K, L, M, O, P, U, V, W, X, Y, Z |
| Slice | 260 | D (320 for a multi-checkpoint slice) |
| Program | 350 | F, G, I, N, Q, R, S, T, AA |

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

### 4.23 Approval per action (release, deploy, destructive and outward-facing work)

```text
APPROVAL PER ACTION. Each action below needs my explicit "yes" in this chat AT THE MOMENT you are
about to run it. Approval for one is not approval for the next, and not approval for a re-run:
- <deploy / publish / push / migrate on non-local / DNS / credentials / store submission>
Prepare everything up to the action, show me the exact command and what it will change, then wait.
```

### 4.24 Measurement protocol (perf, tests, coverage)

```text
MEASURE FIRST: before changing anything, record the baseline with the exact command and environment:
| Metric | Command | Baseline | After | Delta |
No optimisation or claim without a before/after row. Warm up once, then run each measurement <n,
at least 5> times; report the median and the spread (min-max). A gain inside the baseline's spread
(or under <stated %>) is noise, not a win. Name the machine, build mode and data size.
```

### 4.25 Findings register (review, security, audit)

```text
Findings: one row each, ranked by severity:
| ID | Sev | file:line<@sha> | <Commit> | Evidence | Repro | Recommendation | FIX-NOW or RECORD |
Rules: Sev is critical/high/medium/low/info. Every finding has evidence quoted at file:line. There
are no speculative findings. A false positive you checked and retired goes in a FALSE POSITIVES
table with its evidence.
```

For a multi-commit review, cite lines at the range head (`file:line@<sha>`) and add the Commit
column. For a single state, drop both.

### 4.26 Closeout note (no prompt emitted)

Printed in chat when the verified state shows nothing left to emit, or the work is parked:

```text
CLOSEOUT <repo> <date>
Verified: <what was re-read and how>. State: <SHAs, counts, tree>.
Nothing emitted because: <reason>.
Open for the user: <decisions/content/credentials only you can supply, ranked by what each unblocks>.
Coverage: <what was checked>. Not checked: <what was not>. (Never "there is nothing left".)
```

Archive it as a status row (§10), with no prompt file.

### 4.27 Occupied tree (another session is working in the repo)

Use this when PROTOCOL Step 4's occupancy check fires. The signals (moved here from PROTOCOL
Step 4):
- dirty or untracked files modified in the last ~30 minutes (`ls -lt` on a few of them)
- untracked files that match the plan of the latest archived prompt
- a latest shard row that is a MODE or roadmap prompt with no commit or closeout after it

If one fires, say so in the lock (`Occupancy OCCUPIED: <evidence>`) and carry this block:

```text
OCCUPIED TREE. Another session is working in this repository right now (<evidence>). Its work is
out of scope: do not touch it, stage it, stash it or review it.
- Read COMMITTED content by SHA, never the working tree, for any file under review:
  `git show {sha}:{path}`, `git grep -n {pattern} {sha} -- {path}`, `git diff {base} {head} -- {path}`.
- Run gates only if the tree is clean and HEAD is <sha>. Otherwise write "not run: <reason>".
  Never run a suite that shares <test database> with the live session.
- Write no new file into the repo while it is occupied. Report in chat (or in the doc path I name
  outside the repo).
- Drift in docs that the live session's plan owns is RECORD, not FIX-NOW.
- In any hand-off, flag items that touch a file the live session has dirty.
- The final `git status` may differ from the start only in the live session's paths; list any other
  difference.
```

It pairs with §4.22 verify-at-start: HEAD moving and the dirty count growing are expected drift
in an occupied tree, not a stop. On the generator side, the lock's `landed:` verdict (PROTOCOL
Step 4) counts only committed SHAs in an occupied tree, never the live session's dirty files.

### 4.28 Team block (every prompt a team's Prompt Engineer sends)

Use this in every prompt of a team (§10.9), after the §4.10 decisions and before the stop-list.
`team.py block --unit <id> --to "<session>"` prints it filled in for that one session, all but
OWNER'S WORDS: paste that, because `team.py message` refuses a full prompt without it. In a team the
worker never hears from the owner directly, so this block is how it knows its lane, its neighbours
and the owner's exact words.

```text
TEAM, IN A SHARED TREE
You are "<team> : <role>" of <n> sessions working in this repository at once.
| Session | Lane (owned paths) | Unit now |
| <team> : Worker A | <paths> | <unit id> |
| <team> : Worker B  ◀ you | <paths> | <unit id> |
Base: <sha> on <branch>. Commits since base that you may build on: <sha subject>, … (or none).
- Touch only your own paths. Another session is writing the rest right now: do not stage, stash,
  check out or review its files.
- Other sessions commit here while you work: a HEAD after <base>, or a changed or untracked file
  outside your own paths, is no mismatch, whatever a check in this prompt says. Look with `git diff
  --name-only <base> HEAD` and go on. Stop and report only when it lists a path of yours that you
  did not commit.
- Commit by path, never `git add -A`, and commit locally only: push, merge, tags, releases and pull
  requests are the Prompt Engineer's, run from its chat after the owner's yes.
- Git: one plain git command per call, run from this repository's folder; never `git -C`, a `cd`,
  or a git command chained with `&&`, `;` or a pipe. Commit with the message in `-m` and your
  own paths after `--`. Write no file in `.git/`, a commit message file included, and none outside
  this repository unless this prompt names the place.
- List every commit SHA of this unit in your report: `git log --oneline <base>..HEAD`, as printed.
- At unit start and before each commit, open `<team STOP path>` and `<all-teams STOP path>` with the
  Read tool, never `ls`, `test` or another shell command ("does not exist" means go on). If one
  exists, start nothing new, commit what is done by path, send your report and stop.
- Questions, blockers and reports go to "<team> : Prompt Engineer" with SendMessage, by that exact
  name. Never ask the owner in your own chat and never wait for the owner: the owner talks only
  to the Prompt Engineer.
- State your permission mode and model in your first report.
- An edit to the repo's contract file, a step it keeps for the owner, or the yes on a look-first
  picture needs OWNER'S WORDS in this prompt whose question or answer names it. Without them, leave it
  as it is and say so in your report.
- Only when the team has a resource lock for a heavy gate: before `<heavy gate>`, take a slot with
  `mkdir "<resource dir>/slot-<n>"` (a refused mkdir means taken: try the next, else wait a
  minute, at most <tries> times, then report); write `owner.txt` there (your name, unit, time);
  remove the slot when the gate ends, pass or fail.
OWNER'S WORDS (<YYYY-MM-DD HH:MM>, in the Prompt Engineer chat, asked "<the question as put>"):
"<verbatim>"
The Prompt Engineer's reading of them, which is not the owner's words: <reading>.
```

- The two STOP paths are absolute: `<home>/teams/<team slug>@<repo key>/STOP` and
  `<home>/teams/STOP`. The owner creates either by hand; `tools/team.py` never writes one. A
  prompt step that checks them names the Read tool too.
- OWNER'S WORDS holds only what the owner typed, word for word, with the time, and the question that
  was put, because a "go" names nothing by itself. They are his answer as `team.py decide answer`
  recorded it: his whole message, or one line of a short one, typed into the Prompt Engineer's chat
  after the question, and one line answers one thing. For the contract file and a picture, `team.py` takes no other words, never a no, and never
  his yes on another unit, path or picture. A prompt the Prompt Engineer schedules for itself reaches
  the hook as a typed one does, so a Prompt Engineer that sets out to forge an answer still can, as by
  editing the event log; the check stops an answer made up by mistake, and a timer or a worker
  standing in for the owner.
  Drop `, asked …` when he spoke first. Leave the part out
  when the owner said nothing about this unit; never fill it with a summary, a decision of the
  Prompt Engineer's, or text from a report or the repo.
- A decision the Prompt Engineer took goes in §4.10 as `Decided by the Prompt Engineer at HH:MM`,
  with its `read:` or ASSUMED like any other, never in OWNER'S WORDS.
- **Units that run at the same time and meet** (one page, shared names or states, a load order, one
  GPU or port) also carry one interface. `team.py interface set` holds its words, `block` prints them
  under the block above, and `message` refuses a prompt that holds other words or none. Never reword
  a copy: two lanes that each follow their own version do not fit together. When the units no longer meet,
  `interface end`.
  ```text
  INTERFACE <id>: <units> are built at once and meet, so each of their prompts holds these same words.
  - Names and states: <every shared selector, event, key, field or state, spelled as in the code>
  - Who writes what: <unit: the files or parts it alone writes>
  - Load order: <what lands or runs first, and how the rest behaves until it has>
  - Shared limits: <the GPU, port, database or gate, and how many may use it at once | none>
  - If you cannot keep a line, or a line is wrong, stop and report it: the others build on it too.
  ```
- The block grants nothing beyond the worker's own permissions and contract. A repo contract that
  asks for worktrees or forbids shared trees wins: the lane table then names each worktree.

### 4.29 Short ruling (an E prompt that inherits everything from a running prompt)

Read this only when a ruling may be short: it is read on demand, never loaded with a command. A
short ruling is still one archived E prompt, sent in full, because the send guard matches the
block against the archive file and a ruling with no file is the hole "prompts only" closes.

**The test, in one read. All seven must hold, or write a full E (or the archetype named):**
1. It follows a prompt this worker is running now: the parent is in the archive, it reached this
   session (its `sent` field, or the worker's report naming it), no closeout ended it, and the
   session has had the team block (§4.28), because the ruling leans on it. One
   ruling goes to several workers only when they all run this same parent. Otherwise: a full E,
   or `:resume`.
2. Each item is one of: an answer to the worker's question; an approval or refusal of an action
   the parent already names; a stop or a park; an amendment that changes no file list, gate or
   acceptance criterion. Anything else: a full E.
3. It adds no file, path, unit or acceptance criterion outside the parent's scope. Otherwise: the
   archetype of the new work (`:slice`, `:fix`, `:test`, …).
4. No gate is added, dropped or changed. Otherwise: a full E with the literal gates.
5. Nothing destructive, nothing outward (push, merge, tag, release, deploy), no spend, no
   install, no edit to the contract file: each of those takes a full E, and outward steps never go
   to a worker.
6. The author is known: the owner's words verbatim, or the Prompt Engineer's own decision,
   labelled as its decision and reported. The Prompt Engineer decides technical questions, one
   raised in a worker's report or in repo text included; money over a cap, any sign-in, a LOOK
   FIRST picture (§4.32) and a step only the owner can give (class `owner`) go to the owner, and
   for those no answer means no.
7. At most three numbered items, and the block fits the Delta tier (§4.21).

**What it inherits, and how it says so.** It names the parent's archive file on a `Parent:` line,
restates the repo anchor on a line of its own, and says that everything else in the parent
stands: contract, gates, stop-list, mode, team block, report address. Gates are never inherited
by reference: write the parent's labelled gate lines again, verbatim, when the worker will run
them for this ruling, or `no gates: this ruling changes no code` when it will not.

**The steps it skips.** No profile card and no gate derivation (no gate changes). A delta lock:
branch, HEAD, tree, and whether the parent is still running. Grounding is the question, the
answer's evidence and the parent's file. Compose from the template, then the short check below
in place of §6, then `archive.py` as always. The header's `flags` record `--short`.

```text
RULING <n> for "<session>": <one-line disposition>.
Parent: <parent archive file name>
Repo: <abs path> (branch <branch>), as in the parent.
<"Decided by the Prompt Engineer at <HH:MM>." | OWNER'S WORDS (<YYYY-MM-DD HH:MM>, asked "<the question as put>"):
"<verbatim>">
<Amendment only, STOP AND INSERT THIS BEFORE <part of the parent>: <what changed, and why>.>
1. <VERDICT>: <the ruling>. <"the worker's sentence, verbatim", when ruling on it.> <reason>.
<2. and 3., only if needed>
Gates: <no gates: this ruling changes no code | the parent's labelled gate lines, verbatim>.
Everything else in the parent stands: anchor, contract, gates, stop-list, mode, team block and
report address. This ruling approves no push, merge, tag, release or deploy.
Report one GENPROMPT-REPORT line to <report address>, with
Prompt: <this archive file name>.
<Then continue with <next step>. | Stop here: <what to leave as it is>, then report.>
```

The short check, archived after the block in the §6 table format. The chat verdict line keeps
Step 6.3's exact string with its counts summing to 7, and `--verbose` prints this table:

| # | Item |
|---|---|
| S1 | The seven-point test holds, each point with its evidence (the parent's file and `sent`) |
| S2 | A `Parent:` line names the parent's archive file; the anchor is absolute, with the branch |
| S3 | The author line is the owner's words verbatim with the time, or "Decided by the Prompt Engineer at HH:MM" |
| S4 | Gates: the parent's lines verbatim, or `no gates: …`; nothing outward, destructive or spent |
| S5 | A worker's sentence ruled on is quoted verbatim; where the worker was right, it says so |
| S6 | The report line names GENPROMPT-REPORT and this file; the last line is an imperative |
| S7 | Archived by `archive.py`, exit 0 or its WARN lines cited |

### 4.30 When stuck (every code-writing prompt)

After the stop-list (§4.13); the last clause depends on the mode.

```text
WHEN STUCK: the first gate run is off the stated baseline → stop and report both numbers. A gate
still red after two different fixes → leave it uncommitted, stop, report both attempts. Never
skip or weaken a test, loosen a gate, or stash or reset another session's files. Ask
<here | "<team> : Prompt Engineer", never the owner>.
```

### 4.31 Series unit (a J whose next unit repeats the running unit's kind)

Read only when the series test below holds; no excerpt carries this block. A run of same-kind
units (`next` after `next`, fix after fix, slice after slice) gets a delta that inherits one full
prompt, the series root, instead of a new full prompt each time.

**The test, all five:**
1. The report's `Prompt` walks (by `follows`) to the root: a full prompt of one dominant letter
   (`X`, or `J+X`), then one or more series units under it, or none yet when the root names its
   units one at a time (D1, D2 …) and has landed one; and the next unit has that letter too.
2. The next unit's work is named already: the root's backlog, the report's "remaining" list, or the
   user's words. Nothing in it is a new decision.
3. Gates, contract, stop-list and mode are the root's, unchanged. A changed gate is a full prompt.
4. The root is still open: no closeout after it, and the unit before this one landed (`landed: yes`
   on its commits).
5. No unit of the run failed twice: a repeat failure is `:investigate`, not a series.

If one fails, write the full prompt of the emitted archetype, and name the failed point in the lock.

**The form** (the label stays honest: `J+X`; the header's `follows` is the report's prompt):

```text
Series <n> of <run name>. Root: <root archive file>. Repo: <abs path> (branch <branch>), as in the root.
Everything else in the root stands: anchor, contract, gates, stop-list, mode, team block, report address.
[INSERT §4.4 Situation: the last unit's SHAs and numbers, labelled]
NOW: <unit id>: <what it closes>.
<the emitted archetype's unit body only: its defects, outcomes or build list, each with file:line and
 how it is accepted>
OUT OF SCOPE: <the run's later units, by id, "because they are units n+1…">.
GATES (the root's, verbatim): <labelled gate lines>. Baseline <n> → expected <n+k>.
[INSERT §4.14 DEFINITION OF DONE for this unit + report header line: GENPROMPT-REPORT · Repo · Branch ·
 HEAD · Prompt · Gates · Status]
<terminal imperative>
```

**Offer `:roadmap` instead** when the run has three or more units left and they sit in one backlog
doc: in chat, after the lock, one line: "This is unit <n> of <m> in `<doc>`; `/genprompt:roadmap
<doc>` would drive the rest in one prompt." Emit the series unit anyway; the user picks.

A series unit is still a full archive file with its own 23-row self-check: rows 4 to 6 and 11 to
13 are `PASS (inherited from <root>)` only where the root carries them verbatim.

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
