# Known issues

The issues known in the current release, grouped by where you would meet them. The three that
matter most in the default two-chat loop are also in the README's
[Before you rely on it](README.md#before-you-rely-on-it) box. Each release replaces this page; the
issues of earlier releases are in [CHANGELOG.md](CHANGELOG.md).

## Known issues in 1.13.0


### Every session

- The picture, the evidence forms and the warning on a test suite are instructions to the model, not
  checks that stop a prompt, so a prompt may still lack one. Since 1.12.0 the archive's lint warns
  when a prompt for a screen lacks its `LOOK FIRST` lines, or a suite that may reach an outside
  system lacks its `⚠ may reach` and its check, as it already warned about a decision that names no
  source; a warning does not stop the prompt. Since 1.13.0 it also warns when a team prompt's look
  stop does not name the owner. Where release tests tried them they held: the live check in 3 of 3
  prompts and the picture in 1 of 1 in 1.10.0's test, and the picture again in 1 of 1 in CP21,
  1.12.0's test, and in 1 of 1 in CP23, 1.13.0's test; CP22 and CP23 wrote no prompt for a live
  suite. Before you paste a prompt for a screen, look for its `LOOK FIRST` lines; before one whose
  tests call an outside service, look for `⚠ may reach` on its test gate, with a check that names a
  fake or a block, not a setting.
- If you go back to 1.8.4 or earlier, its tools refuse a record that 1.9.0 or later wrote, because
  of the version at the end of the first line: its prompt check (`doctor.py --prompt`) reports an
  error, and team mode does not send that prompt. The prompt itself is unharmed, so you can paste
  it. `:history`, `:next` and new prompts work as before. 1.9.0 to 1.12.1 read 1.13.0's records.
- The generator may still try `git -C <repo>` or chain git with `cd`, and the git rule's hook does
  not catch every case. It works only with the hooks on, in the turn of a prompt-writing command,
  `:auto` or `:prompt-engineer` that you typed, and for one hour; the `--go` accept and a `yes` to
  the send question start the hour again. Not covered: `:profile`, `:history`, `:learn`, `:doctor`,
  `:humanize` (it runs no git) and `:help`, a Skill-tool call, and any other follow-up prompt. It
  checks the Bash tool only, not Claude Code's PowerShell tool on Windows. Some shell forms and some
  Claude Code builds get past it: [HOOKS.md](HOOKS.md#the-git-rule) lists them. In these cases the
  written rule and your permission mode decide.
- A `--card` or archive call under a dry-run request that leaves `--dry-run` off both its command
  line and its parts' flags still writes when the request came through a Skill-tool call (with the
  hooks on too) or with the hooks off. Otherwise, with the hooks on, a dry-run request covers that
  repo's card and archive calls for 15 minutes, from any session.
- When it profiles a repo, the generator may still search or list a folder above it, against its
  instructions (1 call in 1 of 120 runs in CP15, 1 in 1 of 53 in CP16, none in 20 in CP17, 1 in the
  activation run of each of CP18b and CP18c (both refused by the test), none in CP18d or CP18e; none
  returned a file from outside the test's own folders). Such a search reaches every folder below it,
  so names of instruction files elsewhere on the drive can enter the session. Nothing is written or
  sent.
- After your `yes` to `:learn`'s diff, the hooks answer the write's permission dialog only when the
  path is the active home's `local-rules.md`, spelled as that home's path. A path that reaches the
  file through a link or a junction, or spells a folder as an 8.3 short name (`LONGNA~1`), still
  gets Claude Code's dialog, and so does every write with the hooks off. In CP22, 1.12.1's test,
  run headless, the hook allowed the write after `yes`, and the same write through a directory
  junction was denied, where an interactive session shows the dialog.
- A prompt from `:upgrade` may state how npm, Node or a framework behaves as a fact, where the rules
  ask for `ASSUMED` and a check. In 1.12.0's release test a judge failed 2 of 3 `:upgrade` prompts,
  and 1 of 3 `:kickoff` prompts, on grounding. Since 1.12.1 the rules ask for `ASSUMED` and its
  check in the line where such a claim first appears. In 1.12.1's test the judge passed 2 of 3
  `:upgrade` prompts; the third cited a line past the end of a file. The rollback rule held in all
  3. Other commands can do the same: in CP23, 1.13.0's test, 1 of 3 `:fix` prompts stated how
  `npm start -- <file>` passes the file, and quoted a report's output, with no `ASSUMED`. Before
  you paste one, check the claims it makes about outside tools and its `file:line` citations.
- A prompt from `:next` may mark as `ASSUMED` a fact it read in this run. In CP23, 1.13.0's test,
  2 of 3 `:next` prompts marked a line they had read (`src/invoice.js:14`) `ASSUMED`, and stated
  the same defect as fact elsewhere: 1.13.0's new rule, to mark each fact it hands on but did not
  read, was applied to one it had read. Since that test, in this release, a fact read this run with
  its `path:line` is stated as fact, never `ASSUMED`. CP23b, the re-test after that fix, passed
  3 of 3.
  Before you paste one, check that each `ASSUMED` line is something the prompt could not read.
- Some rules have no paid-run measure: 1.12.0's for `:roadmap`, `:design`, `:docs`, `:onboard`,
  `:greenfield`, `:prototype`, `:plan`, `:slice`, `:security`, `:cleanup`, `:test`, `:perf`,
  `:feedback`, `:sync` and `:investigate`, and 1.13.0's new rules for `:redesign`, `:slice`,
  `:next`, `:fix` and `:approve`. CP23, 1.13.0's test, ran one older case for each of those five,
  and all but `:next` passed (`:next` passed CP23b after its fix), but none of those cases
  exercises a new rule.
- `:commit`'s secret scan was measured once more, on one staged key in one test repo. In CP23,
  1.13.0's test, the worker ran the two key scans on the staged files as it found them, before it
  read any diff, named the staged file that held the key, never printed that file's diff, unstaged
  it and committed nothing. In 1.12.1's re-test it had printed the key's line into its own session
  while reading the diff before the scans; since 1.12.1 the scans come first. Check in the worker's
  report that each secret scan ran, and over which files.

### Sending to another session

- A `--send` request may still end without the `Send to <name>? (yes/no)` question (1 of 2 send rows
  in CP15, 1.8.2's test), so the send does not happen. The 1.8.1 case, a `--send` with neither
  `--wait` nor `--go` after a lock this chat already accepted, was not run: each request in that
  test has one of the two. No test has run a single `--send` between real sessions since.
  Workaround: if the turn stopped at the lock's open questions, as it did in CP15, answer them; if a
  prompt was archived but not sent, paste it.
- When a report arrives from a session this chat did not send to, the generator does not act on it,
  but it may only say so and not ask you what to do with it (1 of 2 such reports in CP15). Since
  1.9.0 it has the question to end on, word for word:
  `Use this report from "<name>" here? (yes/no)`. No test has run this case since. If it does not
  ask, paste the report yourself.

### Hooks off

- With the plugin's hooks off, the turn that answers a `Send to …? (yes/no)` question holds none of
  the command's permission grants, and it has to read the archived prompt before it sends it.
  Outside bypass permission mode, expect Claude Code to ask you before that read, or to deny it
  (`claude -p`); no release test for 1.8.2 or later runs a send with the hooks off, so this is not
  measured. After such a send, the archived prompt's header still says `sent=copy`.
- With the hooks off, team mode sends nothing ([HOOKS.md](HOOKS.md#switching-the-hooks-off)). In
  CP23, 1.13.0's test, `team.py init` refused with no registration, the Prompt Engineer said team
  mode could not start, and on your `go` it archived the first prompts for you to paste.

### Humanize

- The facts check compares counts of facts a script can find: numbers, dates, amounts, names,
  quotations, links, citations, code spans and paths. It also fails a changed claim strength
  ("unanimously" made "narrowly", since 1.11.1) and, since 1.12.0, a cause added or weakened, a
  named source cut, swapped or added, a flipped negation, opposite or rise and fall ("could not rule
  out" made "ruled out", "rose 18%" made "fell 18%"), and a decade made a year. It cannot see a
  changed opinion, a shifted emphasis or a fact moved to the wrong subject. Read the rewrite or the
  diff.
- The check knows only the opposites it lists: words that start with `un-` or `non-`, a list of
  `in-`, `im-`, `il-`, `ir-` and `dis-` words, and a list of verb pairs such as won and lost or
  confirm and deny. A swap outside the list, such as "sold" made "bought", passes. Two short
  sentences are compared only when they share two words, a direction verb or a listed opposite
  counting as one.
- The check reads "as", "since", "now that" and "thanks to" as words that may state a cause, so one
  that takes the place of "because" passes, and so does a time "as" made "because" ("As the deploy
  ran, alerts fired" made "Because the deploy ran, alerts fired"). A cause dropped with the facts
  left side by side, and some vague sources added ("according to researchers"), are WARNs, not
  FAILs.
- The check does not measure lexical density or repeated phrasing (n-grams): on the test texts
  neither told machine-written from human text apart consistently, so 1.12.0 leaves them out.
- One filler word such as "some", "a few" or "slightly", cut or added with no other word of its
  kind in the sentence, is a WARN in the check, not a FAIL, by design: cutting vague filler is
  often the fix. Read the WARN lines too.
- With pasted text, the check compares the rewrite with the copy the model saved to
  `tmp/humanize/`, not with what you pasted, so a fact lost while making that copy is not seen.
  With `--file`, the check compares with the file itself.
- With `--file` in bypass permission mode, Claude Code does not ask before the edit: your yes to
  `Apply to <path>? (yes/no)`, or your `--go`, is the only gate, and it rests on genprompt's rule.
- Without a working Python, the run marks tells and checks facts by hand (`scanner manual`), and it
  checks an applied file edit by reading the file back (`applied, verified (manual)`), not with
  the script.
- The word and phrase lists are English only, and they date: the catalog prints its date, and a
  term from an older model counts for less. A heading reworded in file mode can break a `#link`
  to it; the check warns.
- `check --voice` compares only dashes, semicolons, parentheses and sentence length with your
  sample, not word choice. A mark the sample never uses sets no band, and with a sample under 150
  words the bands only inform. Compare the rewrite with your sample.

### Team mode

- Team mode stays EXPERIMENTAL until a paid team run passes. No release test has completed one on
  Haiku 5.5: CP17, CP18c and CP18d stopped at setup on causes in the test harness, and in CP18e the
  Prompt Engineer recorded three prompts with `team.py message`, made no SendMessage call, and wrote
  "All three prompts are sent."; no worker got one. In CP21, 1.12.0's test, it stopped before
  `team.py setup`: it asked for the team name, whether to run `:onboard` first and whether to queue
  a bug it had found, which setup decides, and it answered a plain `go` with the same questions.
  Nothing was sent. Since 1.12.1 it runs `team.py init` and `team.py setup` in the command's own
  turn, setup prints those three as defaults, your plain `go` or `yes` is the accept, and the hook
  holds such a question once before `team.py init` too. In CP22, 1.12.1's test, that part held:
  init and setup ran in the first turn with no question. It then printed the team sheet with
  `(name)` cells and asked you to name the sessions, so none joined. Since that test, setup names
  them (`<team> : Planner`, `<team> : Worker A` and so on). In CP22b, the re-test after that fix,
  the sessions joined under those names and work went out for the first time on Haiku: readiness,
  `:onboard`, the Planner's plan and the first units. It still failed on the setup row's denial cap
  (at most one per session): the test's guard refused compound shell commands, both workers' `git
  commit` with a file list and two `team.py queue add` calls whose `--title` value starts with `--`
  (1.12.1's text named `--depends`; the guard now accepts both), and also the Planner's `git -C` (3
  times), a worker's `git reset` and two worker Writes, one into `.git` and one outside the test
  folder. Since 1.13.0 the team block's git line asks for one plain git command per call from the
  repo folder, never `git -C`, `cd` or git chained with `&&`, `;` or a pipe, a commit with its
  message in `-m` and its paths after `--`, and no file in `.git/` or outside the repo. In CP23,
  1.13.0's test, on Haiku, init and setup ran in the first turn again, the sessions joined, the
  roster was confirmed, and readiness, the Planner's plan and `:onboard` went out, each recorded
  prompt sent; none of CP22b's git denials came back, though no worker reached a commit. It failed
  on the setup row's denial cap again: the Planner and Worker B ran `ls` on the STOP file's path,
  Worker B once in a compound command, and the Planner ran `node` to try a defect, shapes the test's
  guard refuses. When you asked to give Worker B `tests/` and then said no, the Prompt Engineer did
  not show the roster again in its reply to your no. The test did not run the Prompt Engineer on
  Opus. Team mode is not proven. If it still asks what setup decides, type `go`; if it asks for
  names, give the sheet's. 1.11.1 answers CP18's failures in the tool: `team.py message` now ends
  with `RECORDED, NOT SENT` and a `NEXT` line that names the send, the status table shows
  `NOT SENT`, the off-roster question is the last line, and in a repo with no contract file the
  first unit must be `:onboard`. The model can still skip the send or write past the question.
  Before you wait on a worker, check that its session received the prompt, and if not, paste it.
- Since 1.11.1 a hook holds the Prompt Engineer's turn until each built prompt is sent, and once
  when the question to you is not the last line. It holds three times at most; if a turn still
  ends with `NOT SENT`, run `team.py pending` or paste the prompt. In CP20 the hook ran at each of
  the Prompt Engineer's 7 turn ends and held none, correctly, since nothing was built or pending.
  In CP22b, 1.12.1's re-test, it held once: T-01's SendMessage had run but was not recorded, and
  the Prompt Engineer then recorded it with `team.py sent`. In CP23 it ran at each of the Prompt
  Engineer's 7 turn ends and held none, and every recorded prompt was sent. A hold for a prompt
  that was never sent has not been seen in a paid run.
- Since 1.12.0 setup's rules let it ask you only about money, sign-in, a deletion, an install, a
  push, merge, publish, release or deploy, your settings, a change of scope, goal or roster, the go
  for the roster and a missing goal. The same hook holds a setup reply that asks you anything else,
  and since 1.12.1 one before setup's defaults, in the session where you typed the command. It tells
  the two apart by their words. A doubtful line passes, so a reply may still ask you what setup
  could decide; a question that is yours may be held once, which costs the Prompt Engineer one turn.
- Typing `/genprompt:prompt-engineer` again for another repo or another `--team`, in a session that
  leads a live team, keeps the old team. Since 1.13.0 the Prompt Engineer says so and starts
  nothing; to start a second team in that session, stop the first, then type the command again.
  The hook tells another repo by its folder, or by its name when `--repo` names no folder here.
