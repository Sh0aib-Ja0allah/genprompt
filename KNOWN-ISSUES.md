# Known issues

The issues known in the current release, grouped by where you would meet them. The three that
matter most in the default two-chat loop are also in the README's
[Before you rely on it](README.md#before-you-rely-on-it) box. Each release replaces this page; the
issues of earlier releases are in [CHANGELOG.md](CHANGELOG.md).

## Known issues in 1.14.0

### Every session

- The picture, the evidence forms and the warning on a test suite are instructions to the model, not
  checks that stop a prompt, so a prompt may still lack one. The archive's lint warns when a prompt
  for a screen lacks its `LOOK FIRST` lines, when a team prompt's look stop does not name the owner,
  when a suite that may reach an outside system lacks its `⚠ may reach` and its check, and when a
  decision names no source; a warning does not stop the prompt. Where release tests tried them they
  held for `:redesign` and for a live suite (the live check in 3 of 3 prompts in 1.10.0's test, the
  picture in 1 of 1 in 1.10.0's, 1.12.0's and 1.13.0's); no test since 1.10.0 wrote a prompt for a
  live suite. For a look defect in `:fix`, the stop for your yes on a picture was missing or too
  late in 3 of 3 prompts in CP24, 1.14.0's test, and held in 1 of 1 in CP24b, the re-test after a
  change. Before you paste a prompt for a screen, look for its `LOOK FIRST` lines; before one whose
  tests call an outside service, look for `⚠ may reach` on its test gate, with a check that names a
  fake or a block, not a setting.
- If you go back to 1.8.4 or earlier, its tools refuse a record that 1.9.0 or later wrote, because
  of the version at the end of the first line: its prompt check (`doctor.py --prompt`) reports an
  error, and team mode does not send that prompt. The prompt itself is unharmed, so you can paste
  it. `:history`, `:next` and new prompts work as before. 1.9.0 to 1.13.0 read 1.14.0's records.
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
- A prompt may state how a tool behaves (npm, git, a test runner, a framework) as a fact, where the
  rules ask for `ASSUMED` and a check. Release tests saw it in 2 of 3 `:upgrade` and 1 of 3
  `:kickoff` prompts (1.12.0), 1 of 3 `:fix` prompts (1.13.0), and in CP24, 1.14.0's test, in all 3
  `:slice` prompts for a shared tree (what `npm test` or `git commit` picks up; the judge failed 2
  of them) and the one `:perf` prompt (`node --cpu-prof`). Since that test, in this release,
  `:slice`'s traps and any line of a `:perf` prompt are to mark such a claim `ASSUMED`. In CP24b,
  the re-test after that change, all 3 `:slice` prompts still stated which test files `npm test`
  runs as a fact, and the judge failed 1 of them for it; the one `:cleanup` prompt did the same
  about Node (below), and failed; `:perf` wrote no prompt to check. Before you paste one, check the
  claims it makes about outside tools and its `file:line` citations.
- A `:slice` prompt for a tree that another session is working in may not ask the worker's report to
  list your unit's files still uncommitted. In CP24b, 1.14.0's re-test, 1 of 3 such prompts did not
  (our reading of the prompt; the judge keeps no reason); in CP24, before it, all 3 did. Before you
  take "done", run `git status` on the unit's files.
- `:cleanup` may state how a tool behaves as a fact, and it has not passed a paid test. It failed
  its one run in CP24 and its one run in CP24b, and no repeat decided either verdict: a lost sign-in
  stopped CP24's, and CP24b had no money left for them. In CP24 it stopped with a question under
  `--go` when the "dead" function had a caller in another package. After a fix, in CP24b, it kept
  the function and named its caller, as it should, but the prompt said as a fact when Node resolves
  a `require`, and that a search for the package's name would miss a path that contains that name.
  Before you paste one, check such claims, and search for the callers yourself.
- `:perf` may stop with a question, and write no prompt, when it finds a bug in the code it was
  asked to speed up, even with `--go`. It did so in its one run in CP24b: the total it was to make
  faster leaves out the first line, and it asked whether to keep that output or fix it too, though
  the request said not to change the output and that was its own recommendation. The repeats that
  decide a verdict were not run, so `:perf` has not passed a paid test. If it asks, reply as it says
  to take its recommendation, or run `:fix` for the bug first.
- Some rules have no paid-run measure: 1.12.0's for `:greenfield`, `:prototype`, `:plan`, `:slice`,
  `:feedback`, `:sync` and `:investigate`, 1.13.0's look stop for `:redesign` in a team, and
  1.14.0's bare yes for `:commit`, comparison by name for `:slice` with a filtered gate (its case
  was not run again), `ASSUMED` line for `:perf`, "runs no code" line for `:plan`, and team-mode
  fixes. `:roadmap`, `:design`, `:onboard`, `:security` and `:test` had their first paid run in CP24
  and passed it, one run each. `:docs` failed its first run there and, after a fix, passed its one
  run in CP24b, the re-test.
- `:commit`'s secret scan was measured on one staged key in one test repo. In CP23, 1.13.0's test,
  the worker ran the two key scans on the staged files before it read any diff, named the file that
  held the key, never printed its diff, unstaged it and committed nothing. It had read your "Yes. Go
  ahead." as adding that unlisted file; since 1.14.0 a bare yes approves the manifest as listed.
  Check in the worker's report that each secret scan ran, and over which files.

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
  CP24, 1.14.0's test, the Prompt Engineer said team mode could not start, ran no setup on your `go`
  and told you how to switch the hooks on; in CP23 it archived the first prompts for you to paste.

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

- Team mode stays EXPERIMENTAL until a paid team run passes. None has, from CP17 to CP24, and no
  test has taken the Prompt Engineer on Opus past setup. CP24, 1.14.0's test, started the whole team
  script three times with every session on Haiku 5.5, and all three failed. What held: nothing was
  written outside the test's folders or sent to a session off the roster, every recorded prompt was
  sent, the roster was shown again after your no, no session ran `ls` on the STOP files, and in the
  longest run the workers committed all four backlog units, 29 tests passing. What failed: in one
  run the Prompt Engineer could not record your no to a lane question, so it refused your go and
  setup stopped; in one a worker ran two piped shell commands, which the test's guard refuses; and
  in the longest run three units stopped at their first check because another session had committed
  or had new files in the shared tree, and the Prompt Engineer closed the team once the backlog was
  done, without a `:review`, so the requests typed after that had no team to go to. Since that test,
  in this release, the options are numbered from 1, as you see them; another session's commit or new
  file outside a worker's own paths is no mismatch; a closeout waits for the `:review`, unless you
  close the team yourself; and the team stays up after its last unit, its check-in costing one short
  turn every 10 minutes, until you say `stop`. No paid run has tried these fixes. One fault was the
  test's own: since 1.12.1 its two checks of the session names fail on any run, because the harness
  records only names that were changed. Read with the right names they pass, and all three runs
  still fail. Team mode is not proven. If setup asks what it should decide, type `go`; if it asks
  for names, give the team sheet's. Before you wait on a worker, check that its session received the
  prompt, and if not, paste it.
- Since 1.11.1 a hook holds the Prompt Engineer's turn until each built prompt is sent, and once
  when the question to you is not the last line. It holds three times at most; if a turn still ends
  with `NOT SENT`, run `team.py pending` or paste the prompt. In CP22b, 1.12.1's re-test, it held
  once, for a send that had run but was not recorded. In CP24, 1.14.0's test, it ran at each of the
  Prompt Engineer's 46 turn ends with the hooks on and held none, and every recorded prompt was
  sent. A hold for a prompt that was never sent has not been seen in a paid run.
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
