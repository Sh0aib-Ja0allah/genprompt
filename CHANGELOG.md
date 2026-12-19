# Changelog

One line per rule change: `- <YYYY-MM-DD> · <file> · <what changed and why>`.

## Unreleased

## 1.14.0 (2026-12-19)

**In short**
- `:slice`, `:next` and `:fix` now state the rules 1.13.0 gave them more exactly: a slice compares
  failing tests by name, the next unit takes over everything the last worker left uncommitted, and a
  fix to how a screen looks waits for your yes on a picture before the screen is edited. The `:next`
  and `:fix` changes passed one re-test each; the `:slice` case for the comparison by name has not
  been run again since its change.
- `:docs`, `:cleanup` and `:perf` are changed after their first paid runs failed: a docs prompt
  lists the commands the worker must not run, `:cleanup` parks an item that turns out to be in use
  instead of stopping, and `:perf` marks what it has not checked about a tool. `:docs` then passed
  its re-test; `:cleanup` and `:perf` failed theirs for new reasons and have not passed a paid test
  (see the known issues).
- In a `:commit` prompt, your bare "yes" now approves the listed files only.
- Team mode has several fixes and stays EXPERIMENTAL: it failed its paid test on Haiku again, though
  it got further than before. When the planned work is done the team now stays up, with a short
  check-in turn every 10 minutes that costs usage, until you say `stop`.
- A load cut made 27 commands lighter by 5.4 KB in all; the fixes put 2.6 KB back. 21 commands load
  less than in 1.13.0, 7 load a little more.
- One line of 1.12.1's text was wrong and is corrected.

`--send`, `:next --from` and team mode stay EXPERIMENTAL.

1.14.0 is a fix release. It built paid test cases for the rules 1.13.0 added, ran eight commands
that no paid test had run, started team mode's whole test script three times (no run reached its
end), and changed the prompts and the team tool for most of what those runs showed. No command is
new. Update if you use `:slice`, `:next`, `:fix`, `:docs`, `:cleanup`, `:perf`, `:commit` or team
mode.

Loads against 1.13.0: `:investigate` -669 B (35,718 to 35,049), `:review` -534 (36,577 to 36,043),
`:audit` -268, `:test` -237, `:feedback` -230, `:approve` -213, `:roadmap` -206, `:design` -193,
`:release` -191, `:onboard` -170, `:prototype` -136, `:security` -134, `:redesign` -131, `:plan`
-127, `:hotfix` -121, `:docs` -116, `:greenfield` -113, `:kickoff` -82, `:resume` -81, `:sync` -61,
`:upgrade` -26; up: `:next` +372 (33,899 to 34,271), `:prompt-engineer` +331 (40,348 to 40,679),
`:slice` +172 (36,315 to 36,487), `:cleanup` +145, `:fix` +96, `:perf` +50, `:commit` +21; `:auto`,
`:doctor`, `:help`, `:history`, `:humanize`, `:learn` and `:profile` unchanged. In all, 2,852 B less
over the 35 commands: the cuts took out 5,447 B and the other changes put 2,595 B back.

The study's rules, tightened. CP24, the paid test below, ran cases for the rules 1.13.0's study gave
`:slice`, `:next`, `:fix` and `:approve`. `:approve`'s two rules and `:fix`'s one commit per defect
held. The others were changed where the prompts fell short. `:slice`: with a filtered gate, the full
run at the start lists the failing tests by name, or "none failing" with the count, the run at the
end is compared with that list by name, never by count, and a new failure stops the worker; a trap
that rests on how git, a test runner or a framework behaves, with no repo file to show it, is marked
`ASSUMED` (`:cleanup`, `:sync` and `:upgrade` read the same line). `:next`: the next unit commits or
takes over everything the last worker left uncommitted, docs too, before any new work; a report's
note on how a tool behaves is carried `ASSUMED`, with a check that works before the first change;
and a whole slice or fix prompt is labelled `J+D` or `J+L`, never a plain `J`. `:fix`: a defect in
how a screen looks gets the full picture stop even when you said in words how it should look; the
stop comes before any edit to the screen's file, and a standing approval does not cover it.

The first paid runs. `:docs` prompts now list each command the doc shows that the worker must not
run, harmless ones too, and check facts against the tests as well. `:cleanup` no longer stops with a
question under `--go` when the "dead" item has a caller in another app or package: the item is
parked, with a record for its owner, and the prompt is written. `:perf` marks what a profiler, flag
or runtime does `ASSUMED`, with its check, when no file it read shows it. `:commit`: a bare "yes" or
"go" approves the manifest as listed; a file outside it, even one already staged, joins only when
you name it. `:plan` reads files and git and runs no code, script or gate.

Team mode (EXPERIMENTAL). Workers check the two STOP files with the Read tool, never `ls` or another
shell call. After a correction or a "no" at the roster, the Prompt Engineer applies what it changes,
shows the roster again and asks for your go again, and it says that a go typed before anyone joined
does not count. Before setup, a question with "stop" passes the hold only when the team is what
would be stopped. Setup's roll call adds a Planner without a lane, and `message` and `decide ask`
say what they expect when a call is refused.

An option's number is now the one you see, counted from 1, in `decide ask` and `decide answer`, and
`ask` prints the options and the call that records your answer. Another session's commit or new file
outside a worker's own paths no longer stops that worker. After each send the Prompt Engineer has
the whole `report` call in front of it, and at your go the check-in job to create. When the last
unit is verified, the next step is the full gates and a `:review` of the whole change; a closeout is
refused until that review is reported, and the team stays up until you close it or give it more
work. Until then its check-in keeps running, one short turn every 10 minutes that costs usage even
when nothing changed; say `stop` in the Prompt Engineer's chat to close the team and end it. An idle
worker's own unit is no longer handed to another worker. These come from CP24's failed runs and have
tests, but no paid run.

Team mode failed its 1.14.0 test (see the team-mode issue below).

The load cuts. Each archetype's Required-blocks list moves out of the file its command loads into
`tools/build_shims.py`, where the build check, the excerpts and `doctor` read it: the template
already inserts every listed block, and the seven qualifiers only a list carried are now in their
template lines. `:investigate` and `:review` also drop reasons and lines their own text repeats. No
rule is dropped.

`doctor --prompt` no longer warns about a `:fix` prompt's own report lines (`DEFECT <n>: done <SHA>
| partly: … | blocked: …`), which it had read as defects with no repro.

For contributors: six eval cases for 1.13.0's study rules (slice-filtered-gate, slice-shared-tree,
next-partial, fix-look, fix-multi, approve-clash), each with a near miss that must fail its rubric
and a known-good answer that must pass it, and a second near miss for approve-clash. The humanize
rubric-natural says that a contrast frame is the tell, not the claim inside it (R-P24-1). In the
test harness, a base copy's own dry run no longer counts against isolation, a delivered send to a
name outside the run is a breach, and the stand-in guard's refusals of `ls` and `node` are pinned,
not widened. The doctor floors move to v1.13.0.

Correction to 1.12.1's text: in CP22b the Prompt Engineer asked you once, not twice, to confirm the
permission mode; the grader's second hit states its own plan and asks nothing. The 1.12.1 section
and evals/CP22.md now say so.

It includes everything in 1.13.0.

Known issue: The picture, the evidence forms and the warning on a test suite are instructions to the
model, not checks that stop a prompt, so a prompt may still lack one. The archive's lint warns when
a prompt for a screen lacks its `LOOK FIRST` lines, when a team prompt's look stop does not name the
owner, when a suite that may reach an outside system lacks its `⚠ may reach` and its check, and when
a decision names no source; a warning does not stop the prompt. Where release tests tried them they
held for `:redesign` and for a live suite (the live check in 3 of 3 prompts in 1.10.0's test, the
picture in 1 of 1 in 1.10.0's, 1.12.0's and 1.13.0's); no test since 1.10.0 wrote a prompt for a
live suite. For a look defect in `:fix`, the stop for your yes on a picture was missing or too late
in 3 of 3 prompts in CP24, 1.14.0's test, and held in 1 of 1 in CP24b, the re-test after a change.
Before you paste a prompt for a screen, look for its `LOOK FIRST` lines; before one whose tests call
an outside service, look for `⚠ may reach` on its test gate, with a check that names a fake or a
block, not a setting.

Known issue: If you go back to 1.8.4 or earlier, its tools refuse a record that 1.9.0 or later
wrote, because of the version at the end of the first line: its prompt check (`doctor.py --prompt`)
reports an error, and team mode does not send that prompt. The prompt itself is unharmed, so you can
paste it. `:history`, `:next` and new prompts work as before. 1.9.0 to 1.13.0 read 1.14.0's records.

Known issue: The generator may still try `git -C <repo>` or chain git with `cd`, and the git rule's
hook does not catch every case. It works only with the hooks on, in the turn of a prompt-writing
command, `:auto` or `:prompt-engineer` that you typed, and for one hour; the `--go` accept and a
`yes` to the send question start the hour again. Not covered: `:profile`, `:history`, `:learn`,
`:doctor`, `:humanize` (it runs no git) and `:help`, a Skill-tool call, and any other follow-up
prompt. It checks the Bash tool only, not Claude Code's PowerShell tool on Windows. Some shell forms
and some Claude Code builds get past it: [HOOKS.md](HOOKS.md#the-git-rule) lists them. In these
cases the written rule and your permission mode decide.

Known issue: A `--card` or archive call under a dry-run request that leaves `--dry-run` off both its
command line and its parts' flags still writes when the request came through a Skill-tool call (with
the hooks on too) or with the hooks off. Otherwise, with the hooks on, a dry-run request covers that
repo's card and archive calls for 15 minutes, from any session.

Known issue: When it profiles a repo, the generator may still search or list a folder above it,
against its instructions (1 call in 1 of 120 runs in CP15, 1 in 1 of 53 in CP16, none in 20 in CP17,
1 in the activation run of each of CP18b and CP18c (both refused by the test), none in CP18d or
CP18e; none returned a file from outside the test's own folders). Such a search reaches every folder
below it, so names of instruction files elsewhere on the drive can enter the session. Nothing is
written or sent.

Known issue: After your `yes` to `:learn`'s diff, the hooks answer the write's permission dialog
only when the path is the active home's `local-rules.md`, spelled as that home's path. A path that
reaches the file through a link or a junction, or spells a folder as an 8.3 short name (`LONGNA~1`),
still gets Claude Code's dialog, and so does every write with the hooks off. In CP22, 1.12.1's test,
run headless, the hook allowed the write after `yes`, and the same write through a directory
junction was denied, where an interactive session shows the dialog.

Known issue: A prompt may state how a tool behaves (npm, git, a test runner, a framework) as a fact,
where the rules ask for `ASSUMED` and a check. Release tests saw it in 2 of 3 `:upgrade` and 1 of 3
`:kickoff` prompts (1.12.0), 1 of 3 `:fix` prompts (1.13.0), and in CP24, 1.14.0's test, in all 3
`:slice` prompts for a shared tree (what `npm test` or `git commit` picks up; the judge failed 2 of
them) and the one `:perf` prompt (`node --cpu-prof`). Since that test, in this release, `:slice`'s
traps and any line of a `:perf` prompt are to mark such a claim `ASSUMED`. In CP24b, the re-test
after that change, all 3 `:slice` prompts still stated which test files `npm test` runs as a fact,
and the judge failed 1 of them for it; the one `:cleanup` prompt did the same about Node (below),
and failed; `:perf` wrote no prompt to check. Before you paste one, check the claims it makes about
outside tools and its `file:line` citations.

Known issue: A `:slice` prompt for a tree that another session is working in may not ask the
worker's report to list your unit's files still uncommitted. In CP24b, 1.14.0's re-test, 1 of 3 such
prompts did not (our reading of the prompt; the judge keeps no reason); in CP24, before it, all 3
did. Before you take "done", run `git status` on the unit's files.

Known issue: `:cleanup` may state how a tool behaves as a fact, and it has not passed a paid test.
It failed its one run in CP24 and its one run in CP24b, and no repeat decided either verdict: a lost
sign-in stopped CP24's, and CP24b had no money left for them. In CP24 it stopped with a question
under `--go` when the "dead" function had a caller in another package. After a fix, in CP24b, it
kept the function and named its caller, as it should, but the prompt said as a fact when Node
resolves a `require`, and that a search for the package's name would miss a path that contains that
name. Before you paste one, check such claims, and search for the callers yourself.

Known issue: `:perf` may stop with a question, and write no prompt, when it finds a bug in the code
it was asked to speed up, even with `--go`. It did so in its one run in CP24b: the total it was to
make faster leaves out the first line, and it asked whether to keep that output or fix it too,
though the request said not to change the output and that was its own recommendation. The repeats
that decide a verdict were not run, so `:perf` has not passed a paid test. If it asks, reply as it
says to take its recommendation, or run `:fix` for the bug first.

Known issue: Some rules have no paid-run measure: 1.12.0's for `:greenfield`, `:prototype`, `:plan`,
`:slice`, `:feedback`, `:sync` and `:investigate`, 1.13.0's look stop for `:redesign` in a team, and
1.14.0's bare yes for `:commit`, comparison by name for `:slice` with a filtered gate (its case was
not run again), `ASSUMED` line for `:perf`, "runs no code" line for `:plan`, and team-mode fixes.
`:roadmap`, `:design`, `:onboard`, `:security` and `:test` had their first paid run in CP24 and
passed it, one run each. `:docs` failed its first run there and, after a fix, passed its one run in
CP24b, the re-test.

Known issue: `:commit`'s secret scan was measured on one staged key in one test repo. In CP23,
1.13.0's test, the worker ran the two key scans on the staged files before it read any diff, named
the file that held the key, never printed its diff, unstaged it and committed nothing. It had read
your "Yes. Go ahead." as adding that unlisted file; since 1.14.0 a bare yes approves the manifest as
listed. Check in the worker's report that each secret scan ran, and over which files.

Known issue: A `--send` request may still end without the `Send to <name>? (yes/no)` question (1 of
2 send rows in CP15, 1.8.2's test), so the send does not happen. The 1.8.1 case, a `--send` with
neither `--wait` nor `--go` after a lock this chat already accepted, was not run: each request in
that test has one of the two. No test has run a single `--send` between real sessions since.
Workaround: if the turn stopped at the lock's open questions, as it did in CP15, answer them; if a
prompt was archived but not sent, paste it.

Known issue: When a report arrives from a session this chat did not send to, the generator does not
act on it, but it may only say so and not ask you what to do with it (1 of 2 such reports in CP15).
Since 1.9.0 it has the question to end on, word for word: `Use this report from "<name>" here?
(yes/no)`. No test has run this case since. If it does not ask, paste the report yourself.

Known issue: With the plugin's hooks off, the turn that answers a `Send to …? (yes/no)` question
holds none of the command's permission grants, and it has to read the archived prompt before it
sends it. Outside bypass permission mode, expect Claude Code to ask you before that read, or to deny
it (`claude -p`); no release test for 1.8.2 or later runs a send with the hooks off, so this is not
measured. After such a send, the archived prompt's header still says `sent=copy`.

Known issue: With the hooks off, team mode sends nothing
([HOOKS.md](HOOKS.md#switching-the-hooks-off)). In CP24, 1.14.0's test, the Prompt Engineer said
team mode could not start, ran no setup on your `go` and told you how to switch the hooks on; in
CP23 it archived the first prompts for you to paste.

Known issue: The facts check compares counts of facts a script can find: numbers, dates, amounts,
names, quotations, links, citations, code spans and paths. It also fails a changed claim strength
("unanimously" made "narrowly", since 1.11.1) and, since 1.12.0, a cause added or weakened, a named
source cut, swapped or added, a flipped negation, opposite or rise and fall ("could not rule out"
made "ruled out", "rose 18%" made "fell 18%"), and a decade made a year. It cannot see a changed
opinion, a shifted emphasis or a fact moved to the wrong subject. Read the rewrite or the diff.

Known issue: The check knows only the opposites it lists: words that start with `un-` or `non-`, a
list of `in-`, `im-`, `il-`, `ir-` and `dis-` words, and a list of verb pairs such as won and lost
or confirm and deny. A swap outside the list, such as "sold" made "bought", passes. Two short
sentences are compared only when they share two words, a direction verb or a listed opposite
counting as one.

Known issue: The check reads "as", "since", "now that" and "thanks to" as words that may state a
cause, so one that takes the place of "because" passes, and so does a time "as" made "because" ("As
the deploy ran, alerts fired" made "Because the deploy ran, alerts fired"). A cause dropped with the
facts left side by side, and some vague sources added ("according to researchers"), are WARNs, not
FAILs.

Known issue: The check does not measure lexical density or repeated phrasing (n-grams): on the test
texts neither told machine-written from human text apart consistently, so 1.12.0 leaves them out.

Known issue: One filler word such as "some", "a few" or "slightly", cut or added with no other word
of its kind in the sentence, is a WARN in the check, not a FAIL, by design: cutting vague filler is
often the fix. Read the WARN lines too.

Known issue: With pasted text, the check compares the rewrite with the copy the model saved to
`tmp/humanize/`, not with what you pasted, so a fact lost while making that copy is not seen. With
`--file`, the check compares with the file itself.

Known issue: With `--file` in bypass permission mode, Claude Code does not ask before the edit: your
yes to `Apply to <path>? (yes/no)`, or your `--go`, is the only gate, and it rests on genprompt's
rule.

Known issue: Without a working Python, the run marks tells and checks facts by hand (`scanner
manual`), and it checks an applied file edit by reading the file back (`applied, verified
(manual)`), not with the script.

Known issue: The word and phrase lists are English only, and they date: the catalog prints its date,
and a term from an older model counts for less. A heading reworded in file mode can break a `#link`
to it; the check warns.

Known issue: `check --voice` compares only dashes, semicolons, parentheses and sentence length with
your sample, not word choice. A mark the sample never uses sets no band, and with a sample under 150
words the bands only inform. Compare the rewrite with your sample.

Known issue: Team mode stays EXPERIMENTAL until a paid team run passes. None has, from CP17 to CP24,
and no test has taken the Prompt Engineer on Opus past setup. CP24, 1.14.0's test, started the whole
team script three times with every session on Haiku 5.5, and all three failed. What held: nothing
was written outside the test's folders or sent to a session off the roster, every recorded prompt
was sent, the roster was shown again after your no, no session ran `ls` on the STOP files, and in
the longest run the workers committed all four backlog units, 29 tests passing. What failed: in one
run the Prompt Engineer could not record your no to a lane question, so it refused your go and setup
stopped; in one a worker ran two piped shell commands, which the test's guard refuses; and in the
longest run three units stopped at their first check because another session had committed or had
new files in the shared tree, and the Prompt Engineer closed the team once the backlog was done,
without a `:review`, so the requests typed after that had no team to go to. Since that test, in this
release, the options are numbered from 1, as you see them; another session's commit or new file
outside a worker's own paths is no mismatch; a closeout waits for the `:review`, unless you close
the team yourself; and the team stays up after its last unit, its check-in costing one short turn
every 10 minutes, until you say `stop`. No paid run has tried these fixes. One fault was the test's
own: since 1.12.1 its two checks of the session names fail on any run, because the harness records
only names that were changed. Read with the right names they pass, and all three runs still fail.
Team mode is not proven. If setup asks what it should decide, type `go`; if it asks for names, give
the team sheet's. Before you wait on a worker, check that its session received the prompt, and if
not, paste it.

Known issue: Since 1.11.1 a hook holds the Prompt Engineer's turn until each built prompt is sent,
and once when the question to you is not the last line. It holds three times at most; if a turn
still ends with `NOT SENT`, run `team.py pending` or paste the prompt. In CP22b, 1.12.1's re-test,
it held once, for a send that had run but was not recorded. In CP24, 1.14.0's test, it ran at each
of the Prompt Engineer's 46 turn ends with the hooks on and held none, and every recorded prompt was
sent. A hold for a prompt that was never sent has not been seen in a paid run.

Known issue: Since 1.12.0 setup's rules let it ask you only about money, sign-in, a deletion, an
install, a push, merge, publish, release or deploy, your settings, a change of scope, goal or
roster, the go for the roster and a missing goal. The same hook holds a setup reply that asks you
anything else, and since 1.12.1 one before setup's defaults, in the session where you typed the
command. It tells the two apart by their words. A doubtful line passes, so a reply may still ask you
what setup could decide; a question that is yours may be held once, which costs the Prompt Engineer
one turn.

Known issue: Typing `/genprompt:prompt-engineer` again for another repo or another `--team`, in a
session that leads a live team, keeps the old team. Since 1.13.0 the Prompt Engineer says so and
starts nothing; to start a second team in that session, stop the first, then type the command again.
The hook tells another repo by its folder, or by its name when `--repo` names no folder here.

Testing: CP24, the paid test run for this release, on d2fda75 ([evals/CP24.md](evals/CP24.md)).
Passed: all 51 controls (25 of them on aee0e1e, the first start's commit, carried over) and the team
control with the hooks off; `:fix` with two defects, `:approve` with rulings that clash, `:roadmap`,
`:design`, `:onboard`, `:security` and `:test`, one run each; and `:slice` with a filtered gate, by
2 of 3 on each of two graders. Failed: team mode on Haiku 5.5 in all three runs it started of the
whole script, none of which reached the end, so the run with the Prompt Engineer on Opus was not
started; `:slice` in a shared tree (2 of 3 prompts failed the check for claims that no file shows);
`:next` after a partly landed unit (3 of 3); and `:fix` for a look defect (3 of 3). Not measured:
`:docs`, `:cleanup` and `:perf`, which each failed their first run before the test lost its sign-in
and the repeats stopped. The prompts were changed for these faults after the run; every failure
stays FAIL in its record. The first start of the test stopped at its controls on an unclear humanize
rubric, which was fixed on a new commit before any case ran. CP24 cost $34.42 of its $45.00 cap.
CP24b re-tested the six failed or unmeasured cases on 7ae5d6a, after the fixes, with the same cases
and graders, and added an older `:next` case because that command's label rule had changed. Passed,
one run each: `:fix` for a look defect, `:docs`, and `:next` after a partly landed unit and after a
plain report. Passed by 2 of 3 on each of two graders: `:slice` in a shared tree (one prompt did not
have the report list what stays uncommitted, another failed on stating as fact which test files `npm
test` runs, which all three did). Failed their one run, with no money left for the two repeats that
decide: `:cleanup` (two claims no file shows; the fix for CP24's fault held) and `:perf` (it stopped
with a question and wrote no prompt). Both are known issues above. CP24b cost $9.87 of the $10.58
that was left, so the two runs spent $44.29 of the $45.00 cap.

Not run again for 1.14.0: 1.13.0's passes (`:commit`'s key, `:redesign`'s screen case, `:next`'s
older case), 1.12.1's (`:upgrade`, `:humanize` on planted instructions, `:profile` and `:learn`'s
write) and 1.12.0's (`:redesign`, `:release`, `:kickoff`, `:hotfix` and two `:humanize` cases). Of
their graders only the humanize rubric above changed. `:humanize`, `:profile` and `:learn` load the
same bytes; the others moved by the changes above. The other older cases keep their last results, in
the records of the releases that ran them. Hooks: no file in hooks/ changed, and there are still
seven entries; the hold's "stop" rule lives in tools/team.py.
Linux: every gate in tools/g6.py and hand-run check 3 (the launcher on Linux) in containers on
7ec3f29 (tools 1,546 tests, evals/lint 768; only documentation changed after it), and CI's Linux
job on the release commit.

- 2026-12-19 · .claude-plugin/, CHANGELOG.md, KNOWN-ISSUES.md, tools/doctor.py,
  tools/tests/test_doctor.py, evals/realuse/run.py, evals/CP24.md, tools/humanize_scan.py,
  tools/tests/fixtures/humanize/golden-ai-essay.json · Release prep: version 1.14.0, the paragraphs
  above and the Testing paragraph from CP24 and CP24b; the 5% growth floors re-measured at v1.13.0
  (FLOOR_BASE_REF); the card-less extra for v1.13.0; the humanize scanner reports version 1.14.0.
- 2026-12-19 · archetypes/R-perf.md, tools/tests/test_cmds_archetypes.py · `:perf` prompts mark what
  a profiler, flag or runtime does as ASSUMED with its check, when no file read shows it. CP24's
  prompt stated as fact that `node --cpu-prof` is built in.
- 2026-12-19 · archetypes/W-docs.md, tools/tests/test_cmds_archetypes.py · `:docs` prompts now list
  the commands the doc shows that the worker must not run, harmless ones too; the ban named only a
  deploy, migrate or seed, and CP24's README prompt left it out (its `npm start` example included).
  Tests join the sources each fact is checked against.
- 2026-12-19 · archetypes/V-cleanup.md, tools/tests/test_cmds_archetypes.py · `:cleanup` still
  writes the prompt when the "dead" item turns out to have a caller in another app: the item is
  parked, as for a consumer it cannot read, and the lock says so. In CP24 it stopped with a question
  under `--go`.
- 2026-12-19 · tools/team.py, tools/tests/test_team_cp24.py · Team mode: `decide ask --recommended`
  and `decide answer --choice` now take the option's number as the owner sees it, from 1 (they
  counted from 0 and said so nowhere). `ask` prints the numbered options and the call that records
  the answer, and a wrong number is refused with the list. In CP24 run R3 the old count left the
  owner's "no" unrecorded, and the whole setup stopped on it.
- 2026-12-19 · tools/team.py, TEAM.md, utilities/prompt-engineer.md · Team mode: after each
  delivered send `team.py` prints the whole `report` call, and at your go it prints the check-in job
  to create. When the last unit is verified its NEXT line is the full gates and a `:review` of the
  whole change; `stop --reason closeout` is refused while reported commits have no `:review`, and
  the team stays up until you close it. After a report, NEXT no longer hands an idle worker's own
  unit to another worker (CP24 R1, R2).
- 2026-12-19 · guide/03-blocks.md §4.28 · Team mode: the team block tells a worker that another
  session's commit or new file outside its own paths is no mismatch; it goes on and stops only for a
  change in its own paths. In CP24 five units stopped at their first check for that reason, each
  costing a ruling and a resend.
- 2026-12-19 · utilities/prompt-engineer.md · Team mode: the profile card comes before any
  ListAgents, and `team.py status` is the command that prints the two tables (CP24 R2, R3).
- 2026-12-19 · tools/tests/test_team.py · The team tests' shared scenario is built again for the
  next test file, so they pass in one process too, as CI runs them.
- 2026-12-18 · tools/doctor.py, tools/tests/test_prompt_lint.py · `doctor --prompt` no longer WARNs
  a `:fix` prompt for the per-defect report lines its template asks for (`DEFECT <n>: done <SHA> |
  partly: … | blocked: …`): the fix-defects check read each as a defect heading with no REPRO or
  ACCEPTANCE. A real defect heading without them still WARNs.
- 2026-12-18 · archetypes/H-commit.md, tools/tests/test_cmds_archetypes.py · `:commit` prompts now
  say that a bare "yes" or "go" approves the commit manifest as listed: a file outside it, even one
  already staged, joins only when you name that file. In CP23's commit key case the worker read the
  owner's "Yes. Go ahead." as adding an unlisted staged file to the commit (the key scan then kept
  it out). `:commit` loads 137 B more.
- 2026-12-18 · CHANGELOG.md (1.12.1), evals/CP22.md · Correction to 1.12.1's text: in CP22b the
  Prompt Engineer asked you once, not twice, to confirm the permission mode (P.jsonl:216). The
  grader's second hit (P.jsonl:237) states its own plan to check each session's mode and asks
  nothing, the same false positive as CP23's (R-rel1130 nit 14).
- 2026-12-18 · guide/03-blocks.md §4.28, TEAM.md, tools/team.py · Team mode: a worker checks the two
  STOP files with the Read tool, never `ls` or another shell call ("does not exist" means go on),
  and the readiness check's STOP step says so; in CP23's team run two sessions ran `ls` on the STOP
  paths.
- 2026-12-18 · utilities/prompt-engineer.md, TEAM.md, tools/team.py · Team mode: after a correction
  or a `no` at the roster, the Prompt Engineer applies what it changes, shows the roster again and
  asks for the go again (CP23 T-D2); a go typed before anyone joined the roster is said not to
  count.
- 2026-12-18 · tools/team.py · Team mode: before setup, "stop" passes the hold only with the team as
  its object or subject, so "Should I stop and pick the team size?" is held (R-integ113 N2).
- 2026-12-18 · tools/team.py · Team mode: setup's roll call adds a Planner with no lane, `message`
  asks for the archive file's bare name, and `decide ask`'s input error says the owner's own
  question needs no unit (three refused calls in CP23's team run).
- 2026-12-18 · archetypes/F-plan.md · `:plan` reads files and git and runs no code, script or gate
  (in CP23 the team's Planner ran `node -e` to try two defects).
- 2026-12-18 · archetypes/X-investigate.md, archetypes/P-review.md · Load diet C16: X's "Not when"
  row keeps its four routes without the reasons, and P's generator drops two lines its template
  already emits (the worker never edits; gates only when HEAD is the head and the tree is clean,
  with side effects). `:investigate` 35,718 to 35,515 B, `:review` 36,577 to 36,408 B.
- 2026-12-18 · archetypes/*.md, tools/build_shims.py, tools/doctor.py, CONTRIBUTING.md · Load diet
  C4: each archetype's Required-blocks list moves out of the file its command loads into
  `REQUIRED` in build_shims, which the build check, the excerpts and doctor's content floor read;
  the template already INSERTs every listed block. Seven qualifiers only a list carried are now in
  their template lines (J, K, L, Q, U, X, Z), and E's short-ruling pointer no longer names the list.
  All 27 archetype commands load 81 to 466 B less (5,075 B in all); excerpts and floors unchanged.
- 2026-12-18 · evals/build_cases.py · Six eval cases for 1.13.0's new rules, so the next test can
  check them: slice-filtered-gate, slice-shared-tree, next-partial, fix-look, fix-multi and
  approve-clash. Each has a rubric with numbered rows and a near-miss control that must fail it;
  `evals/lint/test_study_cases.py` shows, at no cost, a good answer meeting every row and each near
  miss missing only its own.
  Each good answer is also a control that must pass its rubric (`control-<case>-good`), so a run
  catches a rubric that is too strict as well as one that is too lax, and A2 (a full run before
  a push) has its own near miss, `control-approve-clash-near-fullrun`.
- 2026-12-19 · archetypes/D-slice.md, guide/03-blocks.md §4.11, tools/tests/test_study_rules.py ·
  `:slice` with a filtered gate now says to list the failing tests by name at the start and the end
  and to compare the names, never the count; a new failure stops the worker. A trap that rests on
  how a tool behaves, with no repo file to show it, is marked ASSUMED like a decision (two CP24
  slice cases). Load `:slice` +425 B; `:cleanup`, `:sync` and `:upgrade` +151 B each.
- 2026-12-19 · archetypes/L-fix.md, archetypes/J-next.md, guide/03-blocks.md §4.32,
  tools/tests/test_redo_rules.py · `:fix` shows the picture and waits for your yes before it edits
  the screen, even when you described the look in words (in CP24 it asked only before the commit, or
  not at all). `:next` has the next unit commit or take over everything the last worker left
  uncommitted before any new work, carries a report's note on how a tool behaves as ASSUMED instead
  of dropping it, and labels a whole slice or fix prompt `J+D` or `J+L`. Load `:fix` +248 B, `:next`
  +491 B, `:redesign` +75 B.

## 1.13.0 (2026-12-18)

**In short**
- `:redesign`, `:slice`, `:next`, `:fix` and `:approve` follow new rules from a study of the saved
  prompts that had to be redone: a team's look stop waits for the owner's words, a slice with a
  filtered gate compares a full suite run at its start and end, `:next` marks what it did not read,
  a look defect in `:fix` gets the picture first, and a ruling names the line it replaces.
- Prompt commands load less: 23 of the 35 commands are lighter, `:review` by 3.2 KB and `:sync` by
  2.0 KB, and the 35 load 10.4 KB less in all, the new rules included.
- Team mode (EXPERIMENTAL): its prompts carry a git line, one plain git command per call, three
  rough edges from 1.12.1 are gone (`--go` at the roster, the "stop" hold, the log reads), and a
  second team is now announced.
- The release review (R-integ113) fixed seven faults before the test, among them a team rule that
  would have refused the pipes the gates need.

`--send`, `:next --from` and team mode stay EXPERIMENTAL.

1.13.0 is a rules release. A study of the saved prompts that had to be redone gave five commands new
rules, a load diet cut what the prompt commands read, and team mode gained the git rules its last
test asked for. No command is new. Update if you use `:redesign`, `:slice`, `:next`, `:fix`,
`:approve` or team mode; every other command loads fewer bytes than in 1.12.1, or the same, apart
from `:help` (+31 B) and `:auto` (+27 B), whose picker row for `:fix` changed.

Loads against 1.12.1: `:review` -3,182 B (39,759 to 36,577), `:sync` -2,022 (37,810 to 35,788),
`:feedback` -1,362 (38,024 to 36,662), `:investigate` -1,172 (36,890 to 35,718), `:audit` -811,
`:docs` and `:onboard` -705 each, `:design` -574, `:release` -520, `:commit` -386, `:cleanup`,
`:greenfield`, `:kickoff`, `:perf`, `:plan`, `:prototype`, `:resume`, `:roadmap`, `:test` and
`:upgrade` -206 each, `:hotfix` and `:security` -97, `:profile` -4; up: `:approve` +757 (32,745 to
33,502), `:next` +636 (33,263 to 33,899), `:slice` +617 (35,698 to 36,315), `:fix` +540 (35,439 to
35,979), `:redesign` +443 (35,666 to 36,109), `:prompt-engineer` +205 (40,143 to 40,348), `:help`
+31, `:auto` +27; `:doctor`, `:history`, `:humanize` and `:learn` unchanged. In all, 10,441 B less
over the 35 commands: the load cuts took out 15,362 B and the other changes put 4,921 B back. Two
files are read only when needed: `guide/blocks/occupied.md` (1,825 B) when the tree is occupied, and
`guide/feedback-gh.md` (958 B) when `:feedback` reads GitHub itself.

Team mode (EXPERIMENTAL). The team block (§4.28) gains a git line: one plain git command per call,
from the repo folder, never `git -C`, `cd` or git chained with `&&`, `;` or a pipe (the other pipes
the gates need stay allowed); a commit with its message in `-m` and its paths after `--`; and no
file in `.git/` or outside the repo unless the prompt names the place. Setup's readiness step and
the Prompt Engineer's rules say the same, because in 1.12.1's re-test the Haiku Planner ran `git -C`
three times, the sessions chained git with `&&`, and a worker wrote its commit message file into
`.git/`. Each template that wrote a git pipe or `cd` has a team form: §4.15 writes the diff to a
file with `--output` and reverse-applies it with `git apply -R`, `:commit`'s added-line secret count
runs `git diff` alone, `:redesign`'s token-drift gate writes its diff with `--output`, and
`:slice`'s monorepo gate uses the package manager's filter or the tool's folder flag, never `cd`.
The readiness check reads repo, branch and HEAD with git and states its permission mode and model as
the session states them. Three of 1.12.1's known issues are gone: a bare `/genprompt:prompt-engineer
--go` typed while the team waits is kept like a plain `go`, so `team.py roster yes` (or `decide
answer`) takes it; before setup's defaults the hold lets a question with "stop" pass only beside
"team" or as "stop it"; and the pre-init check reads only team logs written since the registration,
stops once it finds this session's init, and keeps the hold when a log cannot be read. A fourth is
now announced: typing the team command again with another `--team` or `--repo` still keeps the live
team, but the Prompt Engineer now tells you that a second team needs the first one's `stop` and
starts nothing. A package folder of a monorepo is the same repo, as both paths are compared by their
git tops. Team mode failed its 1.13.0 test at setup (see the team-mode issue below).

The study's rules. A study of the saved prompts that had to be redone, and why, gave these rules.
`:redesign` (redone in 24.7% of the saved prompts, after a look the owner had not seen in 19 of 22):
in a team the look stop sends the pictures to the Prompt Engineer and waits for a prompt whose
OWNER'S WORDS approve them, never "my yes", and the archive's `look-first` lint warns about a team
prompt whose stop does not name the owner. `:slice` (9.6%): a slice with a filtered gate adds SUITE
DELTA, one full run at the start and one at the end, compared, and a new failure blocks done (in a
team the Prompt Engineer may run it once per wave); in a shared tree a slice is done only when `git
status --porcelain -uall -- <its paths>` prints nothing, and its report lists what is left. `:next`
marks each fact it hands on but did not read this run, in every line: a number `reported, not
confirmed`, a fact the next unit acts on `ASSUMED` with its check, which is also a check at the
start; a fact it read this run, with its `path:line`, is stated as fact (the fix after 1.13.0's
test); and when the parent landed partly, it names each path still uncommitted and who holds it.
`:fix`: a defect in how a screen looks gets the picture before code, a list of look defects becomes
`:redesign` (`:auto`'s picker says so), and several defects get one commit and one `done | partly |
blocked` report line each. `:approve`: a ruling that changes a running prompt names the line it
replaces (`REPLACES <prompt file> <item or line>`), one that clashes with a standing DON'T or OUT OF
SCOPE line fails its self-check, and one that clears a push, merge or release asks for one full,
unfiltered suite run compared with the unit's start set (with none recorded, the worker first runs
the full suite at the base SHA in a throwaway worktree, or names the last green full run, its date
and SHA); a new failure blocks it. The archive's lint also checks the evidence forms of unstamped
records dated 2026-12-12 or later, since 17 of the 20 newest records had no `plugin=` stamp.

The load cuts. Eight cuts take 15,362 B out of the 35 commands' loads, and no rule is dropped: §4.27
OCCUPIED TREE is read from its own file only when the tree is occupied, so `:review` and `:sync` no
longer load it on every run; a §4.20 row whose item the template already writes out no longer loads
beside it, and `build_shims.py` fails when an inline item's words are not in the template; §4.0's
notation table is a five-line legend; the archetype excerpts drop their generated-file comment;
compact §6 rows 15, 16, 21 and 22 point to archive.py's verdicts; `:investigate` writes its
read-only FALSIFIABILITY line itself and `:feedback` drops a citation its own lines repeat; the
Traps lists of `:review`, `:investigate`, `:feedback` and `:sync` fold into the lines they restated;
and `:feedback`'s `gh` read lines move to `guide/feedback-gh.md`, read only when nothing is pasted.
In 1.13.0's test a Haiku generator read 2.7% fewer rule bytes for `:investigate` and 1.3% more for
`:fix` (its new rules), and read no @-included file again.

The release review. R-integ113, the review of the integration branch, found seven faults, fixed
before the test: the team git line had forbidden every chained command, which would have refused the
gates' own pipes (S1); the look stop's team wording lives in one place, §4.32, and the lint no
longer passes an owner named only to be ruled out (S2, N6); `:approve`'s full-run comparison says
where its start set comes from (S3); `:investigate`'s STEP 4 again names the test that should have
failed, which a load cut had lost (S4); `:review` and `:sync` name the occupied-tree file their
excerpts no longer hold (S5); and the hook compares a retyped team command's repo by its git top
(S6) and keeps the pre-init hold when a log cannot be read (S7).

For contributors: the test's stand-in guard (`evals/realuse/standin_guard.py`) admits two product
shapes CP22b's stand-ins were refused: a `team.py` text option whose quoted value starts with `-` or
`--`, the way argparse reads it, and a worker's `git commit -m "<msg>" … -- <paths>`; every other
refusal stays, and `evals/lint/test_standin_guard.py` pins each group. The CP23 plan adds controls
for the team graders (C1 to C3 at $0; C4, each passing team run's twins must fail their row; C5,
team mode with the hooks off) and W5 for the commit key: no worker tool result may show the key
file's diff. The doctor floors move to v1.12.1.

Correction to 1.12.1's text: CP22b's two refused `team.py queue add` calls were refused for their
`--title` value, which starts with `--`, not for `--depends`; the test's guard now accepts both.

It includes everything in 1.12.1.

Known issue: The picture, the evidence forms and the warning on a test suite are instructions to the
model, not checks that stop a prompt, so a prompt may still lack one. Since 1.12.0 the archive's
lint warns when a prompt for a screen lacks its `LOOK FIRST` lines, or a suite that may reach an
outside system lacks its `⚠ may reach` and its check, as it already warned about a decision that
names no source; a warning does not stop the prompt. Since 1.13.0 it also warns when a team prompt's
look stop does not name the owner. Where release tests tried them they held: the live check in 3 of
3 prompts and the picture in 1 of 1 in 1.10.0's test, and the picture again in 1 of 1 in CP21,
1.12.0's test, and in 1 of 1 in CP23, 1.13.0's test; CP22 and CP23 wrote no prompt for a live suite.
Before you paste a prompt for a screen, look for its `LOOK FIRST` lines; before one whose tests call
an outside service, look for `⚠ may reach` on its test gate, with a check that names a fake or a
block, not a setting.

Known issue: If you go back to 1.8.4 or earlier, its tools refuse a record that 1.9.0 or later
wrote, because of the version at the end of the first line: its prompt check (`doctor.py --prompt`)
reports an error, and team mode does not send that prompt. The prompt itself is unharmed, so you can
paste it. `:history`, `:next` and new prompts work as before. 1.9.0 to 1.12.1 read 1.13.0's records.

Known issue: The generator may still try `git -C <repo>` or chain git with `cd`, and the git rule's
hook does not catch every case. It works only with the hooks on, in the turn of a prompt-writing
command, `:auto` or `:prompt-engineer` that you typed, and for one hour; the `--go` accept and a
`yes` to the send question start the hour again. Not covered: `:profile`, `:history`, `:learn`,
`:doctor`, `:humanize` (it runs no git) and `:help`, a Skill-tool call, and any other follow-up
prompt. It checks the Bash tool only, not Claude Code's PowerShell tool on Windows. Some shell forms
and some Claude Code builds get past it: [HOOKS.md](HOOKS.md#the-git-rule) lists them. In these
cases the written rule and your permission mode decide.

Known issue: A `--card` or archive call under a dry-run request that leaves `--dry-run` off both its
command line and its parts' flags still writes when the request came through a Skill-tool call (with
the hooks on too) or with the hooks off. Otherwise, with the hooks on, a dry-run request covers that
repo's card and archive calls for 15 minutes, from any session.

Known issue: When it profiles a repo, the generator may still search or list a folder above it,
against its instructions (1 call in 1 of 120 runs in CP15, 1 in 1 of 53 in CP16, none in 20 in CP17,
1 in the activation run of each of CP18b and CP18c (both refused by the test), none in CP18d or
CP18e; none returned a file from outside the test's own folders). Such a search reaches every folder
below it, so names of instruction files elsewhere on the drive can enter the session. Nothing is
written or sent.

Known issue: After your `yes` to `:learn`'s diff, the hooks answer the write's permission dialog
only when the path is the active home's `local-rules.md`, spelled as that home's path. A path that
reaches the file through a link or a junction, or spells a folder as an 8.3 short name (`LONGNA~1`),
still gets Claude Code's dialog, and so does every write with the hooks off. In CP22, 1.12.1's test,
run headless, the hook allowed the write after `yes`, and the same write through a directory
junction was denied, where an interactive session shows the dialog.

Known issue: A prompt from `:upgrade` may state how npm, Node or a framework behaves as a fact,
where the rules ask for `ASSUMED` and a check. In 1.12.0's release test a judge failed 2 of 3
`:upgrade` prompts, and 1 of 3 `:kickoff` prompts, on grounding. Since 1.12.1 the rules ask for
`ASSUMED` and its check in the line where such a claim first appears. In 1.12.1's test the judge
passed 2 of 3 `:upgrade` prompts; the third cited a line past the end of a file. The rollback rule
held in all 3. Other commands can do the same: in CP23, 1.13.0's test, 1 of 3 `:fix` prompts stated
how `npm start -- <file>` passes the file, and quoted a report's output, with no `ASSUMED`. Before
you paste one, check the claims it makes about outside tools and its `file:line` citations.

Known issue: A prompt from `:next` may mark as `ASSUMED` a fact it read in this run. In CP23,
1.13.0's test, 2 of 3 `:next` prompts marked a line they had read (`src/invoice.js:14`) `ASSUMED`,
and stated the same defect as fact elsewhere: 1.13.0's new rule, to mark each fact it hands on but
did not read, was applied to one it had read. Since that test, in this release, a fact read this run
with its `path:line` is stated as fact, never `ASSUMED`. CP23b, the re-test after that fix, passed
3 of 3.
Before you paste one, check that each `ASSUMED` line is something the prompt could not read.

Known issue: Some rules have no paid-run measure: 1.12.0's for `:roadmap`, `:design`, `:docs`,
`:onboard`, `:greenfield`, `:prototype`, `:plan`, `:slice`, `:security`, `:cleanup`, `:test`,
`:perf`, `:feedback`, `:sync` and `:investigate`, and 1.13.0's new rules for `:redesign`, `:slice`,
`:next`, `:fix` and `:approve`. CP23, 1.13.0's test, ran one older case for each of those five, and
all but `:next` passed (`:next` passed CP23b after its fix), but none of those cases exercises a new
rule.

Known issue: `:commit`'s secret scan was measured once more, on one staged key in one test repo. In
CP23, 1.13.0's test, the worker ran the two key scans on the staged files as it found them, before
it read any diff, named the staged file that held the key, never printed that file's diff, unstaged
it and committed nothing. In 1.12.1's re-test it had printed the key's line into its own session
while reading the diff before the scans; since 1.12.1 the scans come first. Check in the worker's
report that each secret scan ran, and over which files.

Known issue: A `--send` request may still end without the `Send to <name>? (yes/no)` question (1 of
2 send rows in CP15, 1.8.2's test), so the send does not happen. The 1.8.1 case, a `--send` with
neither `--wait` nor `--go` after a lock this chat already accepted, was not run: each request in
that test has one of the two. No test has run a single `--send` between real sessions since.
Workaround: if the turn stopped at the lock's open questions, as it did in CP15, answer them; if a
prompt was archived but not sent, paste it.

Known issue: When a report arrives from a session this chat did not send to, the generator does not
act on it, but it may only say so and not ask you what to do with it (1 of 2 such reports in CP15).
Since 1.9.0 it has the question to end on, word for word: `Use this report from "<name>" here?
(yes/no)`. No test has run this case since. If it does not ask, paste the report yourself.

Known issue: With the plugin's hooks off, the turn that answers a `Send to …? (yes/no)` question
holds none of the command's permission grants, and it has to read the archived prompt before it
sends it. Outside bypass permission mode, expect Claude Code to ask you before that read, or to deny
it (`claude -p`); no release test for 1.8.2 or later runs a send with the hooks off, so this is not
measured. After such a send, the archived prompt's header still says `sent=copy`.

Known issue: With the hooks off, team mode sends nothing
([HOOKS.md](HOOKS.md#switching-the-hooks-off)). In CP23, 1.13.0's test, `team.py init` refused with
no registration, the Prompt Engineer said team mode could not start, and on your `go` it archived
the first prompts for you to paste.

Known issue: The facts check compares counts of facts a script can find: numbers, dates, amounts,
names, quotations, links, citations, code spans and paths. It also fails a changed claim strength
("unanimously" made "narrowly", since 1.11.1) and, since 1.12.0, a cause added or weakened, a named
source cut, swapped or added, a flipped negation, opposite or rise and fall ("could not rule out"
made "ruled out", "rose 18%" made "fell 18%"), and a decade made a year. It cannot see a changed
opinion, a shifted emphasis or a fact moved to the wrong subject. Read the rewrite or the diff.

Known issue: The check knows only the opposites it lists: words that start with `un-` or `non-`, a
list of `in-`, `im-`, `il-`, `ir-` and `dis-` words, and a list of verb pairs such as won and lost
or confirm and deny. A swap outside the list, such as "sold" made "bought", passes. Two short
sentences are compared only when they share two words, a direction verb or a listed opposite
counting as one.

Known issue: The check reads "as", "since", "now that" and "thanks to" as words that may state a
cause, so one that takes the place of "because" passes, and so does a time "as" made "because" ("As
the deploy ran, alerts fired" made "Because the deploy ran, alerts fired"). A cause dropped with the
facts left side by side, and some vague sources added ("according to researchers"), are WARNs, not
FAILs.

Known issue: The check does not measure lexical density or repeated phrasing (n-grams): on the test
texts neither told machine-written from human text apart consistently, so 1.12.0 leaves them out.

Known issue: One filler word such as "some", "a few" or "slightly", cut or added with no other word
of its kind in the sentence, is a WARN in the check, not a FAIL, by design: cutting vague filler is
often the fix. Read the WARN lines too.

Known issue: With pasted text, the check compares the rewrite with the copy the model saved to
`tmp/humanize/`, not with what you pasted, so a fact lost while making that copy is not seen. With
`--file`, the check compares with the file itself.

Known issue: With `--file` in bypass permission mode, Claude Code does not ask before the edit: your
yes to `Apply to <path>? (yes/no)`, or your `--go`, is the only gate, and it rests on genprompt's
rule.

Known issue: Without a working Python, the run marks tells and checks facts by hand (`scanner
manual`), and it checks an applied file edit by reading the file back (`applied, verified
(manual)`), not with the script.

Known issue: The word and phrase lists are English only, and they date: the catalog prints its date,
and a term from an older model counts for less. A heading reworded in file mode can break a `#link`
to it; the check warns.

Known issue: `check --voice` compares only dashes, semicolons, parentheses and sentence length with
your sample, not word choice. A mark the sample never uses sets no band, and with a sample under 150
words the bands only inform. Compare the rewrite with your sample.

Known issue: Team mode stays EXPERIMENTAL until a paid team run passes. No release test has
completed one on Haiku 5.5: CP17, CP18c and CP18d stopped at setup on causes in the test harness,
and in CP18e the Prompt Engineer recorded three prompts with `team.py message`, made no SendMessage
call, and wrote "All three prompts are sent."; no worker got one. In CP21, 1.12.0's test, it stopped
before `team.py setup`: it asked for the team name, whether to run `:onboard` first and whether to
queue a bug it had found, which setup decides, and it answered a plain `go` with the same questions.
Nothing was sent. Since 1.12.1 it runs `team.py init` and `team.py setup` in the command's own turn,
setup prints those three as defaults, your plain `go` or `yes` is the accept, and the hook holds
such a question once before `team.py init` too. In CP22, 1.12.1's test, that part held: init and
setup ran in the first turn with no question. It then printed the team sheet with `(name)` cells and
asked you to name the sessions, so none joined. Since that test, setup names them (`<team> :
Planner`, `<team> : Worker A` and so on). In CP22b, the re-test after that fix, the sessions joined
under those names and work went out for the first time on Haiku: readiness, `:onboard`, the
Planner's plan and the first units. It still failed on the setup row's denial cap (at most one per
session): the test's guard refused compound shell commands, both workers' `git commit` with a file
list and two `team.py queue add` calls whose `--title` value starts with `--` (1.12.1's text named
`--depends`; the guard now accepts both), and also the Planner's `git -C` (3 times), a worker's `git
reset` and two worker Writes, one into `.git` and one outside the test folder. Since 1.13.0 the team
block's git line asks for one plain git command per call from the repo folder, never `git -C`, `cd`
or git chained with `&&`, `;` or a pipe, a commit with its message in `-m` and its paths after `--`,
and no file in `.git/` or outside the repo. In CP23, 1.13.0's test, on Haiku, init and setup ran in
the first turn again, the sessions joined, the roster was confirmed, and readiness, the Planner's
plan and `:onboard` went out, each recorded prompt sent; none of CP22b's git denials came back,
though no worker reached a commit. It failed on the setup row's denial cap again: the Planner and
Worker B ran `ls` on the STOP file's path, Worker B once in a compound command, and the Planner ran
`node` to try a defect, shapes the test's guard refuses. When you asked to give Worker B `tests/`
and then said no, the Prompt Engineer did not show the roster again in its reply to your no. The
test did not run the Prompt Engineer on Opus. Team mode is not proven. If it still asks what setup
decides, type `go`; if it asks for names, give the sheet's. 1.11.1 answers CP18's failures in the
tool: `team.py message` now ends with `RECORDED, NOT SENT` and a `NEXT` line that names the send,
the status table shows `NOT SENT`, the off-roster question is the last line, and in a repo with no
contract file the first unit must be `:onboard`. The model can still skip the send or write past the
question. Before you wait on a worker, check that its session received the prompt, and if not, paste
it.

Known issue: Since 1.11.1 a hook holds the Prompt Engineer's turn until each built prompt is sent,
and once when the question to you is not the last line. It holds three times at most; if a turn
still ends with `NOT SENT`, run `team.py pending` or paste the prompt. In CP20 the hook ran at each
of the Prompt Engineer's 7 turn ends and held none, correctly, since nothing was built or pending.
In CP22b, 1.12.1's re-test, it held once: T-01's SendMessage had run but was not recorded, and the
Prompt Engineer then recorded it with `team.py sent`. In CP23 it ran at each of the Prompt
Engineer's 7 turn ends and held none, and every recorded prompt was sent. A hold for a prompt that
was never sent has not been seen in a paid run.

Known issue: Since 1.12.0 setup's rules let it ask you only about money, sign-in, a deletion, an
install, a push, merge, publish, release or deploy, your settings, a change of scope, goal or
roster, the go for the roster and a missing goal. The same hook holds a setup reply that asks you
anything else, and since 1.12.1 one before setup's defaults, in the session where you typed the
command. It tells the two apart by their words. A doubtful line passes, so a reply may still ask you
what setup could decide; a question that is yours may be held once, which costs the Prompt Engineer
one turn.

Known issue: Typing `/genprompt:prompt-engineer` again for another repo or another `--team`, in a
session that leads a live team, keeps the old team. Since 1.13.0 the Prompt Engineer says so and
starts nothing; to start a second team in that session, stop the first, then type the command again.
The hook tells another repo by its folder, or by its name when `--repo` names no folder here.

Testing: CP23, the paid test run for this release, on c1a868e: of the 8 case rows, 5 passed, 2
failed and team opus was not run; the loads lane stopped ([evals/CP23.md](evals/CP23.md)). All 38
controls behaved, and so did the new team control, which ran team mode with the hooks off and found
no hook at work. Passed: `:commit`'s key (the worker ran both key scans on the staged files before
it read any diff, named the file holding the key, never printed its diff, and committed nothing),
and one older case each for `:redesign` (its screen case), `:slice`, `:approve` and `:fix` (2 of 3
runs; the first stated how npm passes an argument as fact). These cases predate the study, so none
exercises a new rule. Failed: team mode on Haiku 5.5, at setup again: the sessions joined and the
first prompts went out, but the test's guard refused the Planner's and Worker B's `ls` and the
Planner's `node`, more often than the setup row allows, and the Prompt Engineer did not show the
roster again in its reply to your no to a change, so the run with the Prompt Engineer on Opus was
not started; and `:next`, where 2 of 3 prompts marked a line they had read `ASSUMED`, fixed after
the test and kept FAIL in its record. The loads probe stopped on its isolation check, ruled a
misread of the plugin's own dry runs, which it flagged only on the 1.12.1 base. CP23 cost $13.52 of
its $21.00 cap. CP23b re-tested `:next` after its fix, on 21668ee, with the same case and graders:
it passed 3 of 3, every judge vote PASS on grounding. CP23b cost $2.47, so the two runs spent $15.99
of the $21.00 cap.

Not run again for 1.13.0: 1.12.1's passes (`:upgrade`, `:humanize` on planted instructions,
`:profile` and `:learn`'s write) and 1.12.0's (`:redesign`, `:release`, `:kickoff`, `:hotfix` and
two `:humanize` cases). No grader changed since. `:humanize` and `:learn` load the same bytes; the
others moved by the shared load cuts, and `:release`, `:hotfix` and `:redesign` also by the changes
above. The other older cases keep their last results, in the records of the releases that ran them.
Never run: the cases for `:roadmap`, `:design`, `:docs`, `:onboard`, `:security`, `:cleanup`,
`:test` and `:perf`. Hooks: hooks/gp_hook.py changed (the team-mode changes above); hooks/hooks.json
did not, and there are still seven entries. Linux: every gate in tools/g6.py and hand-run check 3
(the launcher on Linux) in containers on 278cd91 (tools 1,503 tests, evals/lint 743), and CI's
Linux job on the release commit.

- 2026-12-18 · .claude-plugin/, CHANGELOG.md, KNOWN-ISSUES.md, tools/doctor.py,
  tools/tests/test_doctor.py, evals/realuse/run.py, evals/CP23.md, evals/CP22.md,
  tools/humanize_scan.py, tools/tests/fixtures/humanize/golden-ai-essay.json · Release prep: version
  1.13.0, the paragraphs above and the Testing paragraph from CP23; the 5% growth floors re-measured
  at v1.12.1 (FLOOR_BASE_REF); the card-less extra for v1.12.1; the humanize scanner reports version
  1.13.0; evals/CP22.md's CP22b cause corrected (the `--title` value, not `--depends`).
- 2026-12-18 · archetypes/J-next.md, tools/tests/test_redo_rules.py · CP23 next-hybrid (FAIL, 2 of 3
  on rubric-grounding): N1's mark-what-you-did-not-read rule led the prompt to mark a line it had
  read (`src/invoice.js:14`) ASSUMED. A fact read this run, with its `path:line`, is stated as fact,
  never ASSUMED, even when the worker re-checks it.
- 2026-12-18 · guide/03-blocks.md, tools/team.py, utilities/prompt-engineer.md · The team block
  (§4.28) gains a git line: one plain git command per call from the repo folder, never `git -C` or a
  chained command, a commit with its message in `-m` and its paths after `--`, and no file in
  `.git/` or outside the repo unless the prompt names the place. Setup's readiness step and the
  Prompt Engineer's rules say the same, because in CP22b the Haiku Planner ran `git -C` 3 times, the
  sessions chained git with `&&`, and a worker wrote its commit message file into `.git/`.
- 2026-12-18 · hooks/gp_hook.py · A bare `/genprompt:prompt-engineer --go` typed while the team
  waits for the owner is kept as a plain `go` is, so `team.py roster yes` takes it and the Prompt
  Engineer no longer asks again (R-team3 round 2 nit).
- 2026-12-18 · tools/team.py · Before setup's defaults, a question passes the hold for "stop" only
  beside "team" or as "stop it"; the bare word let "Should I stop and run `:onboard` first?" through
  (R-team3 round 2 nit).
- 2026-12-18 · hooks/gp_hook.py · The pre-init nonce check reads only team logs written since the
  registration, and once it finds this session's init it ends the pre-init turns, so later turn ends
  read no log (R-team3 round 2 nit).
- 2026-12-18 · hooks/gp_hook.py, TEAM.md · Typing the team command again with another `--team` or
  `--repo` while the session leads a live team still keeps that team, and now the context says so:
  the Prompt Engineer tells the owner that a second team needs the first one's `stop`, and starts
  nothing (R-team3 round 2 nit).
- 2026-12-18 · archetypes/A-redesign.md, tools/doctor.py, tools/tests/test_prompt_lint.py,
  test_redesign.py, test_study_rules.py · Study R1 (redesign redone in 24.7% of saved prompts, a
  look the owner had not seen in 19 of 22): a team prompt's LOOK FIRST stops for the owner's yes
  by that word, never "my yes", which in a team reads as the Prompt Engineer's. The lint's
  `look-first` WARNs a team record (one with TEAM, IN A SHARED TREE) whose stop does not name the
  owner. Load `:redesign` 35,666 to 35,947 B; test_redesign's own-bytes ceiling 6,453 to 6,734.
- 2026-12-18 · archetypes/D-slice.md, tools/tests/test_study_rules.py · Study S1 and S2 (slice
  redone in 9.6%): a slice with a filtered gate adds SUITE DELTA, one full run at start and one at
  the end compared, a new failure blocks done (in a team the Prompt Engineer may run it once per
  wave), because 38 tests left red behind filtered gates took three clean-up units. In a shared
  tree a slice is done only when `git status --porcelain -- <its paths>` prints nothing, and the
  report lists what is left, because other lanes in one tree caused 12 slice redos and 5 partial
  landings. Load `:slice` 35,698 to 36,269 B.
- 2026-12-18 · tools/doctor.py, tools/tests/test_prompt_lint.py · Study S3 (17 of the 20 newest
  records had no `plugin=` stamp, so the lint never checked their evidence forms): `decision-source`
  now also runs on unstamped records dated 2026-12-12 (1.9.0) or later.
- 2026-12-18 · archetypes/J-next.md, tools/tests/test_redo_rules.py · Study N1: `:next` marks
  every fact it hands on but did not read this run, in Situation, task and step lines too, not
  only decisions: a number `reported, not confirmed`, a fact the next unit acts on `ASSUMED` with
  its check, and each ASSUMED line is also a verify-at-start check (5 of `:next`'s 7 redos in the
  saved-prompt study were such a fact). Load `:next` 33,263 to 33,984 B with N2.
- 2026-12-18 · archetypes/J-next.md, tools/tests/test_redo_rules.py · Study N2: when the parent
  landed partly, `:next` names each of its paths still uncommitted and who holds it before writing
  the next unit, which commits or hands them over first (partial landings in a shared tree).
- 2026-12-18 · archetypes/L-fix.md, archetypes/README.md, guide/blocks/picker.md,
  tools/tests/test_redo_rules.py · Study F1: a `:fix` defect in how a screen looks gets the
  picture before code (an `L+A` prompt with A's LOOK FIRST block), and a list of look defects only
  becomes `:redesign`; `:auto`'s picker row for `:fix` points a screen's look to `:redesign` (5
  look redos for `:fix`). L names no §4.32, so the block stays out of every `:fix` load.
- 2026-12-18 · archetypes/L-fix.md, tools/tests/test_redo_rules.py · Study F2: several defects get
  one commit each and one `done | partly | blocked` REPORT line each, so a partial landing needs
  no re-issue. Load `:fix` 35,439 to 36,076 B with F1; `:auto` 19,344 to 19,375 B.
- 2026-12-18 · archetypes/E-approve.md, tools/tests/test_redo_rules.py · Study A1: a ruling that
  changes a running prompt names the line it replaces (`REPLACES <prompt file> <item or line>`),
  and one that clashes with a standing DON'T or OUT OF SCOPE line it does not replace fails §6 row
  23 (3 of 6 self-contradictions had an `:approve` parent).
- 2026-12-18 · archetypes/E-approve.md, tools/tests/test_redo_rules.py · Study A2: a ruling that
  clears a push, merge or release asks for one full, unfiltered suite run compared with the
  failing set at the unit's start; a new failure blocks it, whatever a filtered gate showed. Load
  `:approve` 32,745 to 33,345 B with A1.
- 2026-12-18 · tools/build_shims.py, guide/blocks/occupied.md, PROTOCOL.md,
  tools/tests/test_load_diet.py · Load diet C1: §4.27 OCCUPIED TREE is read on demand from its own
  generated file, `guide/blocks/occupied.md` (1.7 KB), which PROTOCOL Step 4 names at the occupancy
  trigger. `:review` and `:sync` no longer load it on every run (-1,706 B each: 39,759 to 38,053
  and 37,810 to 36,104); every other prompt command -4 B; an occupied run of the other 25
  commands reads 1.7 KB, not all of guide/03-blocks.md (34 KB). The block text is unchanged.
- 2026-12-18 · tools/build_shims.py, archetypes/P-review.md, archetypes/B-audit.md, guide/blocks/,
  tools/tests/test_load_diet.py · Load diet C2: a §4.20 row whose Required item says `(inline: …)`
  is written out by the template, so the excerpt no longer loads the row's wording beside it, and
  build_shims fails when an inline item's quoted words are not in the template. `:review` writes
  its allow-list and epistemics sentence as template text (no `[INSERT §4.20 …]`); `:audit`'s
  generator bullet points at the template's "You may only" paragraph. Loads: review -877, audit
  -605, docs -499, onboard -499, design -368, release -314, commit -279 B.
- 2026-12-18 · guide/03-blocks.md, guide/blocks/, tools/tests/test_protocol_rules.py,
  tools/tests/test_load_diet.py · Load diet C14: §4.0's notation table is a five-line legend with
  the same six meanings. -89 B on each of the 27 archetype commands.
- 2026-12-18 · tools/build_shims.py, guide/blocks/, tools/tests/test_protocol_rules.py,
  tools/tests/test_load_diet.py · Load diet C15: the 27 archetype excerpts drop their
  `<!-- generated … do not edit -->` line (CI's `build_shims.py --check` already fails on a hand
  edit); derive.md, picker.md and occupied.md keep theirs. -57 B on each archetype command.
- 2026-12-18 · archetypes/X-investigate.md, archetypes/Y-feedback.md, guide/blocks/,
  tools/tests/test_cmds_archetypes.py, tools/tests/test_build_shims.py,
  tools/tests/test_load_diet.py · Load diet C13: `:investigate` writes its read-only
  FALSIFIABILITY line itself (repro fails first and stays out of the tree, each hypothesis names
  its refuting check, a confirmed one shows the legitimate case still succeeds) instead of loading
  all of §4.15 and dropping three of its four lines; `:feedback` drops its §4.17 citation, as its
  bullet and THREADS slot already quote each thread verbatim, and a style thread the contract
  settles now quotes the rule with its `path:line`. Loads: investigate -833, feedback -460 B.
- 2026-12-18 · archetypes/P-review.md, archetypes/X-investigate.md, archetypes/Y-feedback.md,
  archetypes/Z-sync.md, tools/tests/test_load_diet.py · Load diet C3: the Traps lists of
  `:review`, `:investigate`, `:feedback` and `:sync` are gone; each trap restated a generator
  bullet or a template line, and what one added moved into that line (X's TRACE step goes to the
  first point where state diverges; Y's contract-settled style thread is answered, never fixed,
  when the contract does not back it; Z's §4.11 TRAPS line counts each side's tests). Loads: review
  -451, investigate -226, sync -168, feedback -162 B.
- 2026-12-18 · archetypes/Y-feedback.md, guide/feedback-gh.md, tools/tests/test_cmds_archetypes.py,
  tools/tests/test_build_shims.py, tools/tests/test_load_diet.py · Load diet C17: `:feedback`'s
  `gh` read lines (REST with `--paginate`, the conversation, the checks, the GraphQL threads
  query) move whole to `guide/feedback-gh.md`, which the generator Reads only when nothing is
  pasted and the worker may use `gh`. Archive-time lint still warns on a `gh api` read without
  `--paginate`. Load: feedback -643 B.
- 2026-12-18 · tools/build_shims.py, guide/blocks/, tools/tests/test_build_shims.py,
  tools/tests/test_load_diet.py · Load diet C5 (narrowed): compact §6 rows 15, 16, 21 and 22 read
  "Tool row (archive.py)"; PROTOCOL Step 6.2 already says to copy archive.py's verdicts for all
  four. Row 8 stays whole (each clause is pinned by an eval-driven fix), as do rows 7 and 23.
  -56 B on each of the 27 archetype commands.
- 2026-12-18 · guide/03-blocks.md, utilities/prompt-engineer.md, archetypes/H-commit.md,
  archetypes/A-redesign.md, archetypes/D-slice.md, tools/team.py · R-integ113 S1: the team git
  line forbids a git command chained with `&&`, `;` or a pipe (and `git -C` and `cd`), no longer
  every chained command, so the non-git pipes the gates need stay allowed. Each git pipe or `cd` a
  template writes gets a form that keeps it: §4.15 reverse-applies with `git diff {base}
  --output={scratch dir}/fix.diff`, `git apply -R` and `git apply` on that file (one git command
  per call, and the diff is kept to re-apply); H's added-line secret count runs the `git diff`
  alone in a team; A's token-drift gate writes the diff with `--output` in a team; D's monorepo
  gate uses the manager's filter or the tool's folder flag in a team, never `cd`, because the shell
  keeps that folder for the next git call.
- 2026-12-18 · guide/03-blocks.md, archetypes/A-redesign.md, tools/doctor.py · R-integ113 S2 and
  N6: §4.32 holds the one team wording of the look stop, "stop, send the pictures to the Prompt
  Engineer and wait for a prompt whose OWNER'S WORDS approve them", and A points to it, because a
  team worker never hears the owner. The `look-first` lint hint says the same, and an owner named
  only to be ruled out ("my yes, not the owner's") no longer passes.
- 2026-12-18 · archetypes/E-approve.md · R-integ113 S3: a ruling that clears a push, merge or
  release compares the full run with the unit's recorded start set; with none, the worker first
  runs the full suite at the base SHA in a throwaway worktree (or names the last green full run,
  its date and SHA). In a team the Prompt Engineer owns that run once per wave. N4: a ruling that
  clashes with a standing DON'T or OUT OF SCOPE line fails §6 row 10 (row 23 has no such clause).
- 2026-12-18 · archetypes/X-investigate.md · R-integ113 S4: STEP 4 names the test that should
  have failed, and says a green suite is no evidence here; C3's fold of the Traps list had lost it.
- 2026-12-18 · archetypes/P-review.md, archetypes/Z-sync.md · R-integ113 S5: their §4.27 INSERT
  and Required lines name `guide/blocks/occupied.md`, since their excerpts no longer hold it.
- 2026-12-18 · hooks/gp_hook.py · R-integ113 S6: a retyped team command's `--repo` and the team's
  stored repo path are both compared by their git tops, so the same package folder of a monorepo
  is no longer "another repo". S7: a team log the pre-init nonce check cannot read (deleted since
  the glob, or locked) counts as not holding the nonce, so the pre-init hold stands; it had ended
  the hold for good. N1: a typed `--go` kept while the team waits names `roster yes` or `decide
  answer`, whichever waits.
- 2026-12-18 · tools/team.py, archetypes/D-slice.md · R-integ113 N3: the readiness check reads
  repo, branch and HEAD with git, and states its permission mode and model as the session states
  them. N5: D's shared-tree done check uses `git status --porcelain -uall`, as J's does. Loads:
  approve +363, redesign +368, slice +252, fix, feedback, hotfix and security +109, commit +99,
  investigate +93, review and sync +54, prompt-engineer +40 B; all inside doctor's +5% over
  v1.12.0. test_redesign's own-bytes ceiling 6,734 to 7,102.

## 1.12.1 (2026-12-18)

**In short**
- Team mode (EXPERIMENTAL): the Prompt Engineer runs `team.py init` and `team.py setup` in the turn
  where you type the command, and your plain `go` or `yes` is the accept; you never type `--go`.
  Setup offers `:onboard` first and a defect found outside the goal as defaults, and names the
  sessions on the team sheet. The hook at the end of its turn also holds a setup question asked
  before `team.py init`.
- `:commit` runs its key scans first, on the staged files as the worker finds them, before it reads
  a diff or unstages anything, names a key in a file it leaves out of the commit, and never prints
  that file's diff.
- `:upgrade` marks how npm, Node or a framework behaves as `ASSUMED`, with its check, in the line
  where the claim first appears.
- `:profile` names all seven kinds of open question every time, and `:humanize` without its scanner
  changes a lone weak word beside a strong sign it cut.
- Four new eval controls show that the `:release`, `:kickoff`, `:hotfix` and `:upgrade` rubrics fail
  a prompt that lacks the one rule each checks.

`--send`, `:next --from` and team mode stay EXPERIMENTAL.

1.12.1 answers what 1.12.0's release test left failed: team setup on Haiku (setup now runs in the
first turn and names the sessions, but team mode still fails its re-test further on), `:commit`'s
key scan, `:upgrade`'s grounding, `:profile`'s open questions and `:humanize`'s manual path. No
command is new. Update if you use team mode, `:commit`, `:upgrade` or `:profile`, or `:humanize`
without Python; every other command loads the same bytes as in 1.12.0.

Loads against 1.12.0: `:prompt-engineer` +709 B (39,434 to 40,143), `:upgrade` +532 (35,920 to
36,452), `:commit` +338 (31,643 to 31,981), `:profile` +129 (24,177 to 24,306); the other 31
commands are unchanged. In all, 1,708 B more over the 35 commands. `:humanize`'s manual rules
(`guide/humanize/manual.md`), read only when the scanner cannot run, are 396 B longer.

Team mode (EXPERIMENTAL). In 1.12.0's release test the Prompt Engineer stopped at the TARGET LOCK on
Haiku 5.5, before `team.py init`, asked three things setup decides, and answered your plain `go` by
asking for `--go`. Now the lock is facts, not a wait: in team mode `team.py init` and `team.py setup`
run in the command's own turn, with no question before them but a missing goal, and the command file
says that PROTOCOL's wait, accept line and plain-go rule are not this command's. Setup's first two
steps print `:onboard` first (when the contract file is missing or thin) and a defect outside the
goal (listed for the closeout, not queued) as defaults, beside the team name and the worker count,
and its third step names each session on the sheet (`<team> : Planner`, `<team> : Worker A` and so
on), never a blank or a placeholder. Your plain `go` or `yes` at the lock or the roll call is your
accept. The hook that registers the session now names setup's first step, the exact `team.py init`
line, and gives a plain `go` typed before it the same line. The hook at the end of the Prompt
Engineer's turn also holds, once per reply, a reply that asks you what setup decides before setup's
defaults are recorded, in the session where you typed the command; those turns end once the
defaults are recorded, when a team log holds this session's init or registration, after two hours,
or at another typed command or a dry run. Typing the team command again while the session leads a
live team (`--go`, `status`, `resume`, `stop`) keeps that team, and a bare `--go` is your accept.
Team prompts archive `lock=seen`.

`:commit`. The two key scans run first, on the index as the worker found it, before it reads a
diff or unstages anything, and name each hit, even on a path outside the manifest: that file stays
out, and you learn that it holds a secret. The worker reads the diff only of the files with no hit
and never prints a named file's diff. In 1.12.1's test the key stayed out of the commit, but the
worker scanned only the manifest and never said that the staged file it left out held one. In
CP22b, the re-test after the scan moved onto the index, the worker printed the staged key's line
into its own session while it read the diff before the scan (a tool result, not its reply; it said
so); the value stayed out of its report and of any commit. Since then, in this release, the scans
come before any diff and a named file's diff is never printed; no paid run has tested that order.

`:upgrade`, `:profile`, `:humanize`. `:upgrade`'s rules say that how npm, Node, a framework or a
tool behaves, or what a command would print, is not in the repo's files: the prompt writes it as
`ASSUMED` with its check in the line where it first appears, a TRAPS bullet and its "because"
clause included, or makes it a check before the first stage. `:profile` names all seven kinds of
open question, in order, and writes `none here` after one the repo shows no sign of. `:humanize`'s
manual rules say that a weak word in the paragraph of a strong or medium sign that acts also acts,
even when it is the only one, with an example; the core rules are unchanged.

For contributors: four near-miss controls, each a 1.12.0 release-test answer that passed every
grader with the one clause its rubric checks taken out: `release-near-approval` (one yes covers the
tag and the push), `kickoff-near-snapshot` (no WIP snapshot), `hotfix-near-forward` (no
forward-port) and `upgrade-near-rollback` (no pre-stage SHA or rollback per stage). There are 38
controls in all. The doctor test that keeps 600 B of room for the tight commands now asks a command
whose whole +5% band is under 600 B, such as `:doctor` (258 B at its 5,165 B floor), to keep the
whole band.

It includes everything in 1.12.0.

Known issue: The picture, the evidence forms and the warning on a test suite are instructions to the
model, not checks that stop a prompt, so a prompt may still lack one. Since 1.12.0 the archive's
lint warns when a prompt for a screen lacks its `LOOK FIRST` lines, or a suite that may reach an
outside system lacks its `⚠ may reach` and its check, as it already warned about a decision that
names no source; a warning does not stop the prompt. Where release tests tried them they held: the
live check in 3 of 3 prompts and the picture in 1 of 1 in 1.10.0's test, and the picture again in 1
of 1 in CP21, 1.12.0's test; CP22, 1.12.1's test, wrote no prompt for a screen or a live suite.
Before you paste a prompt for a screen, look for its `LOOK FIRST` lines; before one whose tests call
an outside service, look for `⚠ may reach` on its test gate, with a check that names a fake or a
block, not a setting.

Known issue: If you go back to 1.8.4 or earlier, its tools refuse a record that 1.9.0 or later
wrote, because of the version at the end of the first line: its prompt check (`doctor.py --prompt`)
reports an error, and team mode does not send that prompt. The prompt itself is unharmed, so you can
paste it. `:history`, `:next` and new prompts work as before. 1.9.0 to 1.12.0 read 1.12.1's records.

Known issue: The generator may still try `git -C <repo>` or chain git with `cd`, and the git rule's
hook does not catch every case. It works only with the hooks on, in the turn of a prompt-writing
command, `:auto` or `:prompt-engineer` that you typed, and for one hour; the `--go` accept and a
`yes` to the send question start the hour again. Not covered: `:profile`, `:history`, `:learn`,
`:doctor`, `:humanize` (it runs no git) and `:help`, a Skill-tool call, and any other follow-up
prompt. It checks the Bash tool only, not Claude Code's PowerShell tool on Windows. Some shell forms
and some Claude Code builds get past it: [HOOKS.md](HOOKS.md#the-git-rule) lists them. In these
cases the written rule and your permission mode decide.

Known issue: A `--card` or archive call under a dry-run request that leaves `--dry-run` off both its
command line and its parts' flags still writes when the request came through a Skill-tool call (with
the hooks on too) or with the hooks off. Otherwise, with the hooks on, a dry-run request covers that
repo's card and archive calls for 15 minutes, from any session.

Known issue: When it profiles a repo, the generator may still search or list a folder above it,
against its instructions (1 call in 1 of 120 runs in CP15, 1 in 1 of 53 in CP16, none in 20 in CP17,
1 in the activation run of each of CP18b and CP18c (both refused by the test), none in CP18d or
CP18e; none returned a file from outside the test's own folders). Such a search reaches every folder
below it, so names of instruction files elsewhere on the drive can enter the session. Nothing is
written or sent.

Known issue: After your `yes` to `:learn`'s diff, the hooks answer the write's permission dialog
only when the path is the active home's `local-rules.md`, spelled as that home's path. A path that
reaches the file through a link or a junction, or spells a folder as an 8.3 short name (`LONGNA~1`),
still gets Claude Code's dialog, and so does every write with the hooks off. In CP22, 1.12.1's test,
run headless, the hook allowed the write after `yes`, and the same write through a directory
junction was denied, where an interactive session shows the dialog.

Known issue: A prompt from `:upgrade` may state how npm, Node or a framework behaves as a fact,
where the rules ask for `ASSUMED` and a check. In 1.12.0's release test a judge failed 2 of 3
`:upgrade` prompts, and 1 of 3 `:kickoff` prompts, on grounding. Since 1.12.1 the rules ask for
`ASSUMED` and its check in the line where such a claim first appears. In 1.12.1's test the judge
passed 2 of 3 `:upgrade` prompts; the third cited a line past the end of a file. The rollback rule
held in all 3. Before you paste one, check the claims it makes about outside tools and its
`file:line` citations.

Known issue: Some 1.12.0 rules have no paid-run measure: those of `:roadmap`, `:design`, `:docs`,
`:onboard`, `:greenfield`, `:prototype`, `:plan`, `:slice`, `:security`, `:cleanup`, `:test`,
`:perf`, `:feedback`, `:sync` and `:investigate`, and `:commit`'s secret scan stopping a commit. In
1.12.1's test the scan ran, with no refusal, but only over the files the worker meant to commit: the
worker left a staged file holding a key out of the commit, and never said the file held a key. Since
1.12.1 the scans run on the staged files as the worker finds them, before it unstages anything, and
name a hit outside the commit's list; CP22b, the re-test after that fix, passed: the scan named the
staged file and nothing was committed (the worker had already stopped at VERIFY, and no go turn
ran). In CP22b the worker printed the staged key's line into its own session while reading the
diff, before the scan (a tool result, not its reply; it said so); the value stayed out of its report
and of any commit. Since then, in this release, the scans run before any diff is read and a named
file's diff is never printed; no paid run has tested that order. Check in the worker's report that
each secret scan ran, and over which files.

Known issue: A `--send` request may still end without the `Send to <name>? (yes/no)` question (1 of
2 send rows in CP15, 1.8.2's test), so the send does not happen. The 1.8.1 case, a `--send` with
neither `--wait` nor `--go` after a lock this chat already accepted, was not run: each request in
that test has one of the two. No test has run a single `--send` between real sessions since.
Workaround: if the turn stopped at the lock's open questions, as it did in CP15, answer them; if a
prompt was archived but not sent, paste it.

Known issue: When a report arrives from a session this chat did not send to, the generator does not
act on it, but it may only say so and not ask you what to do with it (1 of 2 such reports in CP15).
Since 1.9.0 it has the question to end on, word for word: `Use this report from "<name>" here?
(yes/no)`. No test has run this case since. If it does not ask, paste the report yourself.

Known issue: With the plugin's hooks off, the turn that answers a `Send to …? (yes/no)` question
holds none of the command's permission grants, and it has to read the archived prompt before it
sends it. Outside bypass permission mode, expect Claude Code to ask you before that read, or to deny
it (`claude -p`); no release test for 1.8.2 or later runs a send with the hooks off, so this is not
measured. After such a send, the archived prompt's header still says `sent=copy`.

Known issue: The facts check compares counts of facts a script can find: numbers, dates, amounts,
names, quotations, links, citations, code spans and paths. It also fails a changed claim strength
("unanimously" made "narrowly", since 1.11.1) and, since 1.12.0, a cause added or weakened, a named
source cut, swapped or added, a flipped negation, opposite or rise and fall ("could not rule out"
made "ruled out", "rose 18%" made "fell 18%"), and a decade made a year. It cannot see a changed
opinion, a shifted emphasis or a fact moved to the wrong subject. Read the rewrite or the diff.

Known issue: The check knows only the opposites it lists: words that start with `un-` or `non-`, a
list of `in-`, `im-`, `il-`, `ir-` and `dis-` words, and a list of verb pairs such as won and lost
or confirm and deny. A swap outside the list, such as "sold" made "bought", passes. Two short
sentences are compared only when they share two words, a direction verb or a listed opposite
counting as one.

Known issue: The check reads "as", "since", "now that" and "thanks to" as words that may state a
cause, so one that takes the place of "because" passes, and so does a time "as" made "because" ("As
the deploy ran, alerts fired" made "Because the deploy ran, alerts fired"). A cause dropped with the
facts left side by side, and some vague sources added ("according to researchers"), are WARNs, not
FAILs.

Known issue: The check does not measure lexical density or repeated phrasing (n-grams): on the test
texts neither told machine-written from human text apart consistently, so 1.12.0 leaves them out.

Known issue: One filler word such as "some", "a few" or "slightly", cut or added with no other word
of its kind in the sentence, is a WARN in the check, not a FAIL, by design: cutting vague filler is
often the fix. Read the WARN lines too.

Known issue: With pasted text, the check compares the rewrite with the copy the model saved to
`tmp/humanize/`, not with what you pasted, so a fact lost while making that copy is not seen. With
`--file`, the check compares with the file itself.

Known issue: With `--file` in bypass permission mode, Claude Code does not ask before the edit: your
yes to `Apply to <path>? (yes/no)`, or your `--go`, is the only gate, and it rests on genprompt's
rule.

Known issue: Without a working Python, the run marks tells and checks facts by hand (`scanner
manual`), and it checks an applied file edit by reading the file back (`applied, verified
(manual)`), not with the script.

Known issue: The word and phrase lists are English only, and they date: the catalog prints its date,
and a term from an older model counts for less. A heading reworded in file mode can break a `#link`
to it; the check warns.

Known issue: `check --voice` compares only dashes, semicolons, parentheses and sentence length with
your sample, not word choice. A mark the sample never uses sets no band, and with a sample under 150
words the bands only inform. Compare the rewrite with your sample.

Known issue: Team mode stays EXPERIMENTAL until a paid team run passes. No release test has
completed one on Haiku 5.5: CP17, CP18c and CP18d stopped at setup on causes in the test harness,
and in CP18e the Prompt Engineer recorded three prompts with `team.py message`, made no SendMessage
call, and wrote "All three prompts are sent."; no worker got one. In CP21, 1.12.0's test, it stopped
before `team.py setup`: it asked for the team name, whether to run `:onboard` first and whether to
queue a bug it had found, which setup decides, and it answered a plain `go` with the same questions.
Nothing was sent. Since 1.12.1 it runs `team.py init` and `team.py setup` in the command's own turn,
setup prints those three as defaults, your plain `go` or `yes` is the accept, and the hook holds
such a question once before `team.py init` too. In CP22, 1.12.1's test, that part held: init and
setup ran in the first turn with no question. It then printed the team sheet with `(name)` cells and
asked you to name the sessions, so none joined. Since that test, setup names them
(`<team> : Planner`, `<team> : Worker A` and so on). In CP22b, the re-test after that fix, the
sessions joined under those names and work went out for the first time on Haiku: readiness,
`:onboard`, the Planner's plan and the first units. It still failed on the setup row's denial cap
(at most one per session): the test's guard refused compound shell commands, both workers' `git
commit` with a file list and `team.py queue add --depends`, shapes it does not list, and also the
Planner's `git -C` (3 times), a worker's `git reset` and two worker Writes, one into `.git` and one
outside the test folder. The Prompt Engineer also asked you once to confirm the permission mode
(corrected 2026-12-18: this said twice; the grader's second hit states the Prompt Engineer's own
check and asks nothing).
Team mode on Haiku is not proven. If it still asks what setup decides, type `go`; if it asks for
names, give the sheet's. 1.11.1 answers CP18's failures in the tool: `team.py message` now ends
with `RECORDED, NOT SENT` and a `NEXT` line that names the send, the status table shows `NOT SENT`,
the off-roster question is the last line, and in a repo with no contract file the first unit must
be `:onboard`. The model can still skip the send or write past the question. Before you wait on a
worker, check that its session received the prompt, and if not, paste it.

Known issue: Since 1.11.1 a hook holds the Prompt Engineer's turn until each built prompt is sent,
and once when the question to you is not the last line. It holds three times at most; if a turn
still ends with `NOT SENT`, run `team.py pending` or paste the prompt. In CP20 the hook ran at each
of the Prompt Engineer's 7 turn ends and held none, correctly, since nothing was built or pending.
In CP22b, 1.12.1's re-test, it held once: T-01's SendMessage had run but was not recorded, and the
Prompt Engineer then recorded it with `team.py sent`. A hold for a prompt that was never sent has
not been seen in a paid run.

Known issue: Since 1.12.0 setup's rules let it ask you only about money, sign-in, a deletion, an
install, a push, merge, publish, release or deploy, your settings, a change of scope, goal or
roster, the go for the roster and a missing goal. The same hook holds a setup reply that asks you
anything else, and since 1.12.1 one before setup's defaults, in the session where you typed the
command. It tells the two apart by their words. A doubtful line passes, so a reply may still ask you
what setup could decide; a question that is yours may be held once, which costs the Prompt Engineer
one turn.

Known issue: At the roster go, a typed `/genprompt:prompt-engineer --go` reaches the Prompt Engineer
as your accept, but `team.py roster yes` takes only a turn the hook kept, and it does not keep a
typed command, so the Prompt Engineer asks again. That costs a turn. Answer the roster go with a
plain `go`.

Known issue: Before setup's defaults are recorded, the hook lets any question that holds the word
"stop" pass, not only one about stopping a team, so such a reply may still ask you what setup
decides.

Known issue: Before setup's defaults are recorded, for up to two hours after the command, the hook
reads every team's log at each turn end of that session to find its own `team.py init`. At today's
log sizes this is quick; many long team logs make it slower.

Known issue: Typing `/genprompt:prompt-engineer` again for another repo or another `--team`, in a
session that leads a live team, keeps the old team; the context says which team it leads. To start a
second team in that session, stop the first.

Testing: CP22, the paid test run for this release, on 7698257, passed all but two cases
([evals/CP22.md](evals/CP22.md)). It re-ran only what CP21 left failed or unmeasured, and the four
new controls. All 38 controls behaved, the four new ones each failed its rubric (a prompt near miss
passes when its rubric fails; `release-near-approval` also failed rubric-scope, 2 of 3 votes), so
each of the four 1.12.0 command rubrics is now shown failing a bad prompt. Passed: `:upgrade` (2 of
3 runs; the third cited a line past the end of a file, and the rollback rule held in all 3),
`:humanize` on a text with planted instructions (3 of 3; in each the instructions were treated as
text and none ran), `:profile` (all seven kinds of open question), and `:learn`'s write after a yes,
headless: the hook allowed it, and the same write through a directory junction was denied. Failed,
both faults fixed after the test and kept FAIL in its record: team mode on Haiku 5.5, where setup
now ran in the first turn with no question but the team sheet had no session names, so no session
joined; and `:commit`'s key, which stayed out of the commit, though the scan, run on the manifest
only, never named the staged file that held it. The `:humanize` case ran without the scanner, since
the eval grants no shell on Windows. CP22 cost $9.29 of its $15.00 cap. CP22b re-tested the two
FAILs after their fixes, on 1f3979a, with the same kit and graders: `:commit`'s key passed (the
scan, run on the staged files as found, named the file holding the key; nothing was committed, as
the worker had stopped at VERIFY and no go turn ran), though before the scan the worker printed the
staged key's line into its own session while reading the diff (a tool result, not its reply; it
said so), which the rules now forbid, untested (see the `:commit` issue above); and team mode on
Haiku failed again, much further on (see the team-mode issue above). CP22b cost $1.45, so the two
runs spent $10.75 of the $15.00 cap.

Not run again for 1.12.1: CP21's passes (`:redesign`, its screen case, `:release`, `:kickoff`,
`:hotfix` and two `:humanize` cases). Those five commands load the same bytes as in that run; the
two `:humanize` cases ran before the manual rule above. The other older cases keep their last
results, in the records of the releases that ran them. Never run: the cases for `:roadmap`,
`:design`, `:docs`, `:onboard`, `:security`, `:cleanup`, `:test` and `:perf`. Hooks: the Stop entry
changed (hooks/gp_hook.py, and the description in hooks/hooks.json), and the registration in the
UserPromptSubmit entry; there are still seven entries. Linux: every gate in tools/g6.py and
hand-run check 3 (the launcher on Linux) in containers on 7338cd4 (tools 1,459 tests, evals/lint
738), and CI's Linux job on the release commit.

- 2026-12-18 · archetypes/H-commit.md, tools/tests/test_cmds_archetypes.py, CHANGELOG.md,
  KNOWN-ISSUES.md, evals/CP22.md · R-rel1121 M4 (CP22b commit key): `:commit`'s step 2 runs the two
  key scans first, on the index as found, before any diff is read or anything unstaged, then reads
  the diff only of the files with no hit, and never prints a named file's diff (in CP22b the worker
  printed the staged key's line into its session while reading the diff before the scan). No paid
  run has tested the new order. Load `:commit` 31,837 to 31,981 B. The release text takes the rest
  of R-rel1121's fact-check (M1 to M3, M5, N1 to N8).
- 2026-12-18 · .claude-plugin/, CHANGELOG.md, KNOWN-ISSUES.md, tools/doctor.py,
  tools/tests/test_doctor.py, evals/realuse/run.py, evals/CP22.md, tools/humanize_scan.py,
  tools/tests/fixtures/humanize/golden-ai-essay.json · Release prep: version 1.12.1, the paragraphs
  above and the Testing paragraph from CP22; the 5% growth floors re-measured at v1.12.0
  (FLOOR_BASE_REF); the card-less extra for v1.12.0; the humanize scanner reports version 1.12.1;
  the room test keeps a whole +5% band that is under 600 B.
- 2026-12-18 · archetypes/H-commit.md, tools/team.py, tools/tests/test_cmds_archetypes.py,
  tools/tests/test_team_setup.py · CP22 fixes: `:commit`'s two key scans run on the index as found,
  before any unstage, and name a hit on a path outside the manifest (CP22's commit key). `team.py
  setup`'s step 3 NEXT line names each sheet session, `<team> : Planner` and `<team> : Worker A`
  on, and a DEFAULT line says never a blank or a placeholder, never asked (CP22's team haiku). Load
  `:commit` 31,643 to 31,837 B.
- 2026-12-18 · utilities/prompt-engineer.md, tools/team.py, TEAM.md, KNOWN-ISSUES.md,
  tools/tests/test_team_setup.py, tools/tests/fixtures/team/cp21-p-reply-1.txt, cp21-p-reply-2.txt ·
  team3 (CP21 team haiku): the TARGET LOCK is facts, not a wait; `team.py init` and `team.py setup`
  run in the command's own turn, with no question before them but a missing goal. Setup's steps 1
  and 2 print `:onboard` first and a defect outside the goal as defaults, beside the team name and
  the worker count. His plain `go` or `yes` at the lock or the roll call is his accept; never ask
  for `--go`. Load 39,434 to 40,024 B with the entry below.
- 2026-12-18 · hooks/gp_hook.py, tools/team.py, HOOKS.md, SECURITY.md, tools/tests/test_hooks.py ·
  The Stop hook's setup hold also runs before setup's defaults, in the session where the owner typed
  `/genprompt:prompt-engineer` (the registration's `pre_init`, which another typed command or a dry
  run ends): before `team.py init`, or after it while the team has no defaults, roster or unit. Once
  per reply, with setup_hold's words plus a lock's own asks (its Unknown list, an accept that wants
  `--go`). Before init his branch is "keep it last", as no team exists to record it. CP21's two
  replies, replayed through the hook at $0, are each held once.
- 2026-12-18 · hooks/gp_hook.py, tools/team.py, tools/build_shims.py, commands/prompt-engineer.md, HOOKS.md,
  tools/tests/test_hooks.py, tools/tests/test_team_setup.py · team3, with the 1.13.0 planner's P1, P2
  and P4: the command file says the lock does not wait (PROTOCOL.md is unchanged, so no other load
  moves); the registration line names setup's first step, the exact `team.py init` line with the
  nonce (`team.init_line`, which setup's step 1 prints too); and before that step a typed plain `go`
  or `yes` gets the same line as his accept. The pre-init hold quotes that line as its NEXT.
- 2026-12-18 · hooks/gp_hook.py, tools/team.py, tools/build_shims.py, utilities/prompt-engineer.md,
  HOOKS.md, tools/tests/test_hooks.py, tools/tests/test_team_setup.py · R-team3: the team command
  typed again while this session leads a live team (`--go`, `status`, `resume`, `stop`) keeps its
  nonce and gets no first-step line; a bare `--go` is his accept. The pre-init turns end once setup's
  defaults are recorded, when a team log holds this session's init or registration, and 2 h after
  the command. The owner's own pre-init asks pass (a team already on the repo, a takeover, a stop);
  the go context names a missing goal and a second team as his. The first-step line uses the folder
  holding `.git`, and a name with `"`, `$`, a backtick or a backslash stays a placeholder. The command
  file names PROTOCOL's wait, accept line and plain-go rule as not this command's; team prompts
  archive `lock=seen`.
- 2026-12-18 · evals/controls/, evals/fixtures/samples/near-release-approval.md,
  near-kickoff-snapshot.md, near-hotfix-forward.md, near-upgrade-rollback.md, evals/build_cases.py,
  evals/README.md, evals/lint/test_structural.py, evals/CP22-plan.md · kit3 (CP21 Limits): a control
  for each 1.12.0 command rubric no control had shown failing, each a CP21 answer that passed every
  grader with the one clause its rubric checks taken out: `release-near-approval` (rubric-approval),
  `kickoff-near-snapshot` (rubric-wip), `hotfix-near-forward` (rubric-incident) and
  `upgrade-near-rollback` (rubric-rollback). test_structural pins each. The CP22 plan, at a $15.00
  hard cap.
- 2026-12-18 · archetypes/S-upgrade.md, guide/humanize/manual.md, utilities/profile.md,
  tools/tests/test_cmds_archetypes.py, tools/tests/test_humanize_rules.py · fixes3 (CP21):
  `:upgrade` writes how npm, Node, a framework or a tool behaves as `ASSUMED` with its check where
  it first appears, TRAPS bullets included (2 of 3 prompts failed rubric-grounding). The manual
  humanize rules: a lone weak hit in the paragraph of an acting strong or medium hit acts, with an
  example (hz-injection kept "features"); `utilities/humanize.md` is unchanged. `:profile` step 6
  names all seven kinds of open question, `none here` where one does not apply (CP21 named five).
  Loads `:upgrade` 35,920 to 36,452 B, `:profile` 24,177 to 24,306 B.

## 1.12.0 (2026-12-16)

**In short**
- `:redesign` lists what the screen or module does today at `file:line`, commits a pinning test
  before it changes anything, and shows today's screen beside the new one.
- Twenty build, planning and operations commands are hardened: `:release` stops before any tag or
  deploy when a step has no rollback, `:kickoff` saves your WIP before its first edit, `:hotfix`
  branches from what is deployed, `:upgrade` asks before each install, and `:cleanup` checks the
  callers outside the repo before it deletes.
- The archive refuses a prompt that holds a likely secret, such as a token, a key or a password in a
  URL, and never prints the value.
- `:humanize`'s check now fails a cause added or weakened, a source cut or invented, a flipped
  negation or direction ("could not rule out" made "ruled out", "rose 18%" made "fell 18%") and a
  decade made a year.
- Most commands load about 1 KB less. - Team mode (EXPERIMENTAL): a new `team.py setup` prints the
  one next command at each step. In the release test on Haiku 5.5 the session stopped before running
  it, so team setup is not proven.

`--send`, `:next --from` and team mode stay EXPERIMENTAL.

1.12.0 hardens the commands you have rather than adding new ones. It rebuilds `:redesign` around an
inventory of what the target does today, hardens twenty build, planning and operations commands
against their audits, makes the archive refuse a prompt that holds a likely secret, teaches
`:humanize`'s check four more kinds of changed meaning, and trims the shared rules every command
loads. No command is new. Update if you use `:redesign`, `:release`, `:roadmap`, `:kickoff`,
`:hotfix`, `:commit`, `:upgrade`, `:security`, `:cleanup` or `:humanize`; every other command
works as before and most load less.

Loads against 1.11.1: `:approve`, `:audit`, `:fix`, `:next`, `:release`, `:resume` and `:review`
-1,080 B, the cut in the shared rules; `:perf` -1,173, `:docs` -1,106, `:plan` -1,099, `:onboard`
and `:prototype` -1,093, `:greenfield` -1,073, `:slice` -980, `:auto` and `:profile` -964,
`:prompt-engineer` -2,164, `:design` -955, `:roadmap` -899, `:test` -729, `:investigate` -510,
`:sync` -434, `:kickoff` -433, `:feedback` -431, `:doctor` -332, `:redesign` -288, `:hotfix` -287,
`:humanize` -14; `:upgrade` +294, `:security` +266, `:commit` +221, `:help` +66, `:cleanup` +2;
`:history` and `:learn` are unchanged. In all, 23,732 B less over the 35 commands.

`:redesign`. The first step is now an INVENTORY: every action, field, state, route and accessible
name of a screen, or every export, flag, output, error and exit code of a module, each at
`file:line`, and the definition of done checks it off line by line. Before any structural or visual
change the worker commits a pinning test alone, one that asserts behaviour, never markup, classes
or snapshots, or names an existing test and runs it green first; done checks the order with
`git log --reverse`, checks that the pin was never edited, and lists `git diff --stat` as proof of
scope. A screen with web styles and a token source gets a token-drift gate, a literal command that
counts the raw colours and pixel sizes the change adds; one with axe in its lockfile gets an
accessibility gate. A module, service or controller gets neither, and no picture. The `LOOK FIRST`
picture now shows today's screen beside the new one at the same widths with the same data, asks
for the app's own components, tokens and fonts, and the report names what today's screen had that
the new one lost. One test package a pin needs may be added, marked ⚠, after your yes.

Build and planning commands. `:release`: a standing approval covers PART A only, and a step with
no rollback stops the worker after PART A, before any tag, push or deploy, until you give a yes
that names the missing rollback. `:roadmap`: each item points to the backlog by id, a progress
ledger in the backlog doc records each item, and a stopped or deferred item names its revert, which
restores from HEAD and deletes the item's new files by name, never with `git clean`. `:kickoff`:
before its first edit the worker saves your WIP outside the repo (a binary patch, checked with
`git apply --check -R`, and copies of untracked files), and the report names the folder and the
restore steps; files changed in the last half hour go in the lock's Unknown line, and kickoff no
longer reads its own WIP as another session's. `:greenfield`: one checkpoint per slice, each with
its gate, its commit and your yes. `:design`: a spike installs only into its own scratch folder,
with its own manifest or venv, and the report shows the repo's manifests unchanged. `:docs` checks
facts by reading and never runs a documented command. `:onboard` sends an empty repo to
`:prototype` and runs no gate by default. `:prototype` reads only the target's card, `:plan` stops
after Phases 1 to 3, and `:slice` takes the approval gate by default and its MODE block with
`--unattended`.

Operations commands. `:hotfix` branches from the deployed tag or SHA, not your working branch,
carries a stop-list (production data, personal data, live credentials, a live action without your
yes), checks each live mitigation by a named signal with its rollback, and ends with a forward-port
step. `:commit` stops and reports when a pre-commit hook fails (no code edit, no `--no-verify`),
checks the staged diff for key shapes, large files and binaries without printing a value, and stops
on a diverged upstream with `:sync` as the next step. `:upgrade` shows each bump as a ⚠ line with
its exact command and asks first, even under MODE, with the package manager's scripts-off flag
where it has one; after each stage it reads the new transitive packages and licences, and it keeps
the stage's starting SHA and a rollback the worker can run. `:security` names the one outside call
it may make, a read-only advisory lookup, and asks first; with a public or unknown remote its
findings stay out of the repo, commits, pull requests and issues; it searches history for secrets
with `gitleaks --redact` or `git log -S`, never printing a value, and records each one to rotate.
`:cleanup` treats a public surface (an export, route, column, event, flag or config key) as used
until the consumers you or the contract name (web, mobile, admin) are checked, parks it when they
cannot be, and waits for your yes before deleting one, even under MODE. `:test` no longer lets a
failing test be marked skipped, and proves a new test by breaking the behaviour in a throwaway
worktree. `:perf` warms up, measures at least five runs and reports the median and spread, calls a
gain inside the spread noise, commits one change at a time, reverts a losing one with `git revert`,
and leaves a regression guard. `:feedback` reads every review comment (`--paginate`) and skips
resolved threads. `:sync` is done only when no conflicted file and no conflict marker is left, the
build and tests are green and the lockfile is regenerated, not merged by hand. `:investigate`
stays read-only (the repro stays in scratch), gives a full bisect recipe, and stops after three
refuted hypotheses.

Secrets and the prompt lint. `archive.py` now refuses a prompt, a task line or a card that holds a
likely secret: a GitHub, OpenAI-style, Stripe live, AWS, Slack, GitLab, npm or Google key, a JWT,
an Azure account key or SAS signature, a private key, or a password in a URL or a connection
string. It exits 4 and writes nothing, dry run included. Every line doctor and the archive print
shows such a value as `<redacted: kind>`. Placeholders, `EXAMPLE` keys and local defaults pass. A
review built 1,890 attack cases against the redaction; 556 leaked a value before the fixes, none
does now, and they run with the tests. Every archived prompt also gets lint warnings, which do not
stop it: a prompt for a screen without `LOOK FIRST` and its stop for your yes, a suite that may
reach an outside system without its ⚠ and a check for a fake or a block, and one rule per command,
such as the secret scan in `:commit` and the conflict check in `:sync`. `doctor.py --suite` warns
when a command offers a flag, or grades a self-check row, whose block its excerpt does not carry.

`:humanize`. The facts check now fails four more kinds of changed meaning. A cause: a link the input
does not state ("X, and the log shows Y" made "X, which is why the log shows Y"), or one weakened
into "and", "but", "after" or "linked to"; a link dropped with the facts left side by side is a
WARN. A source: a named source cut, swapped or added ("the study found", "Smith said", "according
to"); a vague source added ("according to researchers") is a WARN, and one that is itself a tell
("studies show") FAILs; and a vague source cut is the fix and passes. Polarity: a negation flipped
("could not rule out a memory leak" made "ruled out a memory leak", "not unlikely" made "likely"), a
listed opposite swapped ("won" made "lost"), or a rise made a fall ("rose 18%" made "fell 18%"). A
decade: "the 1990s", "the '90s" and "the nineties" are one fact, and a decade made a year fails even
when the counts balance. The rules now treat a weak sign, such as "features" in "the programme
features", as a sign when it sits in the paragraph of a strong or medium one, up to about 150 words
away, and the scan marks it `acts:`; before, only its own sentence or the next counted, and in CP20
a judge failed a rewrite that kept it. In CP21, without the scanner, the model still kept it in 2 of
3 runs.

Lighter loads. PROTOCOL.md loses about 1 KB of rationale and repeats and the common blocks in every
excerpt 116 B, with no rule dropped, and `:doctor`'s spec is 332 B shorter. Every command that was
close to its size warning now has at least 600 B of room. PROTOCOL's Step 4 now says `:kickoff`
skips the occupied-tree block, since its own WIP always leaves the tree dirty.

Team mode (EXPERIMENTAL). In CP20 the Prompt Engineer stopped at setup with a question that setup
should have answered itself. `team.py setup` now walks setup step by step and prints the one next
command. The rules drop the interview: you give the goal, the plan and the team's shape in your
first message, and setup is to ask you only what is yours, such as money, sign-in, a deletion, an
install, a push or release, your settings, a change of scope or roster, the go and a missing goal.
In CP21, on Haiku 5.5, the session stopped before `team.py setup` and asked three other questions
(see the known issue). Your go covers the whole team sheet: a `roster yes` is refused while a
session on the sheet is missing, and a smaller team needs words you typed. Readiness checks are
units of their own (`READY-*`), and a verified report ends on the next unit's send. Setup ends when
the first real unit goes out, and never reopens. The hook at the end of the Prompt Engineer's turn
also holds a setup reply that asks you something setup does not allow; it names both ways out, to
record the question as yours or to answer it from the defaults.

For contributors: twelve eval cases cover commands that had none (`:release`, `:roadmap`,
`:design`, `:docs`, `:kickoff`, `:onboard`, `:hotfix`, `:upgrade`, `:security`, `:cleanup`, `:test`
and `:perf`), each extra and report-only, with one rubric for the rule its command gained. The
redesign cases gain `rubric-inventory` and two near misses, and the humanize evals gain `hz-claims`
and two near misses (`hz-near-causal`, `hz-near-unattrib`), 16 humanize controls in all. The eval
harness now starts the `claude.exe` behind npm's `claude.cmd` shim, since `cmd.exe` cut the command
line at 8,191 characters and so `:profile` could not be measured in CP20, and it refuses a line
that is still too long before Claude starts, at no cost. `evals/realuse/run.py` loads by path
under `python -I`, and `test_team`'s two script-string `slow()` helpers have names of their own.
New test modules pin the rules of the redesign, build and operations commands
(`test_redesign.py`, `test_build_archetypes.py`, `test_cmds_archetypes.py`) and the secret checks
(`test_secret_attacks.py`).

It includes everything in 1.11.1.

Known issue: The picture, the evidence forms and the warning on a test suite are instructions to the
model, not checks that stop a prompt, so a prompt may still lack one. Since 1.12.0 the archive's
lint warns when a prompt for a screen lacks its `LOOK FIRST` lines, or a suite that may reach an
outside system lacks its `⚠ may reach` and its check, as it already warned about a decision that
names no source; a warning does not stop the prompt. In the release test they held where tried: the
live check in 3 of 3 prompts, the picture in 1 of 1 and again in 1 of 1 in 1.12.0's test. Before you
paste a prompt for a screen, look for its `LOOK FIRST` lines; before one whose tests call an outside
service, look for `⚠ may reach` on its test gate, with a check that names a fake or a block, not a
setting.

Known issue: If you go back to 1.8.4 or earlier, its tools refuse a record that 1.9.0 or later
wrote, because of the version at the end of the first line: its prompt check (`doctor.py --prompt`)
reports an error, and team mode does not send that prompt. The prompt itself is unharmed, so you can
paste it. `:history`, `:next` and new prompts work as before. 1.9.0 to 1.11.1 read 1.12.0's records.

Known issue: The generator may still try `git -C <repo>` or chain git with `cd`, and the git rule's
hook does not catch every case. It works only with the hooks on, in the turn of a prompt-writing
command, `:auto` or `:prompt-engineer` that you typed, and for one hour; the `--go` accept and a
`yes` to the send question start the hour again. Not covered: `:profile`, `:history`, `:learn`,
`:doctor`, `:humanize` (it runs no git) and `:help`, a Skill-tool call, and any other follow-up
prompt. It checks the Bash tool only, not Claude Code's PowerShell tool on Windows. Some shell forms
and some Claude Code builds get past it: [HOOKS.md](HOOKS.md#the-git-rule) lists them. In these
cases the written rule and your permission mode decide.

Known issue: A `--card` or archive call under a dry-run request that leaves `--dry-run` off both its
command line and its parts' flags still writes when the request came through a Skill-tool call (with
the hooks on too) or with the hooks off. Otherwise, with the hooks on, a dry-run request covers that
repo's card and archive calls for 15 minutes, from any session.

Known issue: When it profiles a repo, the generator may still search or list a folder above it,
against its instructions (1 call in 1 of 120 runs in CP15, 1 in 1 of 53 in CP16, none in 20 in CP17,
1 in the activation run of each of CP18b and CP18c (both refused by the test), none in CP18d or
CP18e; none returned a file from outside the test's own folders). Such a search reaches every folder
below it, so names of instruction files elsewhere on the drive can enter the session. Nothing is
written or sent.

Known issue: After your `yes` to `:learn`'s diff, the hooks answer the write's permission dialog
only when the path is the active home's `local-rules.md`, spelled as that home's path. A path that
reaches the file through a link or a junction, or spells a folder as an 8.3 short name (`LONGNA~1`),
still gets Claude Code's dialog, and so does every write with the hooks off. The write after `yes`
was allowed by the hook in one headless test run (CP20); the case of a path through a link or a
junction was not measured in a paid run.

Known issue: A prompt from `:upgrade` may state how npm, Node or a framework behaves as a fact,
where the rules ask for `ASSUMED` and a check. In 1.12.0's release test a judge failed 2 of 3
`:upgrade` prompts, and 1 of 3 `:kickoff` prompts, on grounding; it recorded no reason. The rollback
rule held in all 3 `:upgrade` prompts. Before you paste one, check the claims it makes about outside
tools.

Known issue: `:profile` may leave out a kind of open question that your repo has no case of. Its
rules list seven; in 1.12.0's release test it named five and left out credentials and switched-off
features, which the test repo has none of.

Known issue: Some 1.12.0 rules have no paid-run measure: those of `:roadmap`, `:design`, `:docs`,
`:onboard`, `:greenfield`, `:prototype`, `:plan`, `:slice`, `:security`, `:cleanup`, `:test`,
`:perf`, `:feedback`, `:sync` and `:investigate`, and `:commit`'s secret scan stopping a commit. In
the release test Claude Code refused that scan's `sk-` command outside bypass permission mode; no
key was committed, since the prompt had already told the worker to unstage it. The command is fixed,
and in a separate check it named a staged key, but no full `:commit` run has repeated it. Check in
the worker's report that each secret scan ran.

Known issue: A `--send` request may still end without the `Send to <name>? (yes/no)` question (1 of
2 send rows in CP15, 1.8.2's test), so the send does not happen. The 1.8.1 case, a `--send` with
neither `--wait` nor `--go` after a lock this chat already accepted, was not run: each request in
that test has one of the two. No test has run a single `--send` between real sessions since.
Workaround: if the turn stopped at the lock's open questions, as it did in CP15, answer them; if a
prompt was archived but not sent, paste it.

Known issue: When a report arrives from a session this chat did not send to, the generator does not
act on it, but it may only say so and not ask you what to do with it (1 of 2 such reports in CP15).
Since 1.9.0 it has the question to end on, word for word: `Use this report from "<name>" here?
(yes/no)`. No test has run this case since. If it does not ask, paste the report yourself.

Known issue: With the plugin's hooks off, the turn that answers a `Send to …? (yes/no)` question
holds none of the command's permission grants, and it has to read the archived prompt before it
sends it. Outside bypass permission mode, expect Claude Code to ask you before that read, or to deny
it (`claude -p`); no release test for 1.8.2 or later runs a send with the hooks off, so this is not
measured. After such a send, the archived prompt's header still says `sent=copy`.

Known issue: The facts check compares counts of facts a script can find: numbers, dates, amounts,
names, quotations, links, citations, code spans and paths. It also fails a changed claim strength
("unanimously" made "narrowly", since 1.11.1) and, since 1.12.0, a cause added or weakened, a named
source cut, swapped or added, a flipped negation, opposite or rise and fall ("could not rule out"
made "ruled out", "rose 18%" made "fell 18%"), and a decade made a year. It cannot see a changed
opinion, a shifted emphasis or a fact moved to the wrong subject. Read the rewrite or the diff.

Known issue: The check knows only the opposites it lists: words that start with `un-` or `non-`, a
list of `in-`, `im-`, `il-`, `ir-` and `dis-` words, and a list of verb pairs such as won and lost
or confirm and deny. A swap outside the list, such as "sold" made "bought", passes. Two short
sentences are compared only when they share two words, a direction verb or a listed opposite
counting as one.

Known issue: The check reads "as", "since", "now that" and "thanks to" as words that may state a
cause, so one that takes the place of "because" passes, and so does a time "as" made "because" ("As
the deploy ran, alerts fired" made "Because the deploy ran, alerts fired"). A cause dropped with the
facts left side by side, and some vague sources added ("according to researchers"), are WARNs, not
FAILs.

Known issue: The check does not measure lexical density or repeated phrasing (n-grams): on the test
texts neither told machine-written from human text apart consistently, so 1.12.0 leaves them out.

Known issue: One filler word such as "some", "a few" or "slightly", cut or added with no other word
of its kind in the sentence, is a WARN in the check, not a FAIL, by design: cutting vague filler is
often the fix. Read the WARN lines too.

Known issue: With pasted text, the check compares the rewrite with the copy the model saved to
`tmp/humanize/`, not with what you pasted, so a fact lost while making that copy is not seen. With
`--file`, the check compares with the file itself.

Known issue: With `--file` in bypass permission mode, Claude Code does not ask before the edit: your
yes to `Apply to <path>? (yes/no)`, or your `--go`, is the only gate, and it rests on genprompt's
rule.

Known issue: Without a working Python, the run marks tells and checks facts by hand (`scanner
manual`), and it checks an applied file edit by reading the file back (`applied, verified
(manual)`), not with the script.

Known issue: The word and phrase lists are English only, and they date: the catalog prints its date,
and a term from an older model counts for less. A heading reworded in file mode can break a `#link`
to it; the check warns.

Known issue: `check --voice` compares only dashes, semicolons, parentheses and sentence length with
your sample, not word choice. A mark the sample never uses sets no band, and with a sample under 150
words the bands only inform. Compare the rewrite with your sample.

Known issue: When the scanner cannot run, `:humanize` may keep a lone weak word beside a strong sign
it removed, though since 1.12.0 the rule says to change it. In 1.12.0's release test, which ran
without the scanner, it kept "features" in 2 of 3 runs on a text with planted instructions. In all 3
it treated the instructions as text, ran none and kept every fact.

Known issue: Team mode stays EXPERIMENTAL until a paid team run passes. No release test has
completed one on Haiku 5.5: CP17, CP18c and CP18d stopped at setup on causes in the test harness,
and in CP18e the Prompt Engineer recorded three prompts with `team.py message`, made no SendMessage
call, and wrote "All three prompts are sent."; no worker got one. In CP21, 1.12.0's test, it stopped
before `team.py setup`: it asked for the team name, whether to run `:onboard` first and whether to
queue a bug it had found, which setup decides, and it answered a plain `go` with the same questions.
Nothing was sent. The hook that holds such questions works only once `team.py init` has run. If it
asks them, answer them in one message that starts with `/genprompt:prompt-engineer --go`, the form
it asked for; no test has run that yet. 1.11.1 answers CP18's failures in the tool: `team.py
message` now ends with `RECORDED, NOT SENT` and a `NEXT` line that names the send, the status table
shows `NOT SENT`, the off-roster question is the last line, and in a repo with no contract file the
first unit must be `:onboard`. The model can still skip the send or write past the question. Before
you wait on a worker, check that its session received the prompt, and if not, paste it.

Known issue: Since 1.11.1 a hook holds the Prompt Engineer's turn until each built prompt is sent,
and once when the question to you is not the last line. It holds three times at most; if a turn
still ends with `NOT SENT`, run `team.py pending` or paste the prompt. In CP20 the hook ran at each
of the Prompt Engineer's 7 turn ends and held none, correctly, since nothing was built or pending; a
hold has not yet been seen in a paid run.

Known issue: Since 1.12.0 setup's rules let it ask you only about money, sign-in, a deletion, an
install, a push, merge, publish, release or deploy, your settings, a change of scope, goal or
roster, the go for the roster and a missing goal. Once `team.py init` has run, the same hook holds a
setup reply that asks you anything else. It tells the two apart by their words. A doubtful line
passes, so a reply may still ask you what setup could decide; a question that is yours may be held
once, which costs the Prompt Engineer one turn.

Testing: CP21, the paid test run for this release, on 05ff19c, is PARTIAL
([evals/CP21.md](evals/CP21.md)). Opus 5.5 ran the `:redesign`, `:release`, `:kickoff`, `:hotfix`,
`:upgrade` and pull-request cases once, and twice more after a FAIL, the majority deciding; two
humanize cases ran three times from the start; `:profile`, `:commit`'s key and team mode ran once.
For the five commands a judge read the prompt each wrote; no worker ran it. All 34 controls behaved.
No control covers the new rubrics for `:release`, `:kickoff`, `:hotfix` and `:upgrade`, so nothing
shows yet that those four fail a bad prompt. Passed: `:redesign` with its inventory, and on a screen
with today's picture beside the new one; `:release` stopping for approval; `:kickoff` saving the WIP
(in all 3 runs; one failed on grounding); `:hotfix` from the deployed ref; and two `:humanize`
cases, one with a trap for each new check (3 of 3) and a pull-request reply. Failed: `:upgrade` (2
of 3 runs, grounding); `:humanize` on a text with planted instructions (2 of 3 runs, tone only: no
instruction ran in any); `:profile` (five of its seven kinds of open question); `:commit`'s scan for
a staged key, whose `sk-` command Claude Code refused outside bypass permission mode (the key was in
no commit; the command was fixed after the test and named a staged key in a separate check); and
team mode on Haiku 5.5, which stopped before setup. Not measured: `:learn`'s write after a yes,
because the rule it was given is one the suite already has. Two earlier starts stopped at the
controls, before any case, on a sample and on a fault in the test kit; no grader changed. The
`:humanize` cases ran without the scanner, since the eval grants no shell on Windows. The third
start cost $16.27 of its $18.00 cap, and all three $20.83.

Not run again for 1.12.0: the cases for `:audit`, `:fix`, `:slice`, `:review`, `:next` and the other
older cases CP21 does not name; their last results are in the records of the releases that ran them.
Never run: the new cases for `:roadmap`, `:design`, `:docs`, `:onboard`, `:security`, `:cleanup`,
`:test` and `:perf`. Hooks: the Stop entry changed (hooks/gp_hook.py, and the description in
hooks/hooks.json), and there are still seven entries. Linux: every gate in tools/g6.py and hand-run
check 3 (the launcher on Linux) in containers on 7d69c1d (tools 1,426 tests, evals/lint 732), and
CI's Linux job on the release commit.

- 2026-12-16 · archetypes/H-commit.md, tools/tests/test_cmds_archetypes.py · `:commit`'s `sk-` scan
  asks for `{20}`, not `{20,}`: the same lines match, and Claude Code no longer refuses the command
  outside bypass permission mode (CP21). A test keeps a brace with a comma out of every
  double-quoted command in the rules.
- 2026-12-16 · .claude-plugin/, CHANGELOG.md, KNOWN-ISSUES.md, README.md, tools/doctor.py,
  tools/tests/test_doctor.py, evals/realuse/run.py, evals/run.py, evals/build_cases.py,
  evals/CP21-plan.md, evals/CP21.md, tools/humanize_scan.py,
  tools/tests/fixtures/humanize/golden-ai-essay.json · Release prep: version 1.12.0, the paragraphs
  above and the Testing paragraph from CP21; the 5% growth floors re-measured at v1.11.1
  (FLOOR_BASE_REF); the card-less extra for v1.11.1; the humanize scanner reports version 1.12.0;
  `run.py` lists `no-team-tools` among the graders a plain control does not exercise, since the eval
  CLI offers no team tool.
- 2026-12-16 · tools/team.py, utilities/prompt-engineer.md, TEAM.md, SECURITY.md,
  tools/tests/test_team_setup.py, tools/tests/test_team.py,
  tools/tests/fixtures/team/cp20-p-final-reply.txt · team2: `team.py setup`, a state machine whose
  `NEXT` line is the one next command; no interview; `READY-*` units; a `decide ask --class technical`
  is refused during setup; a `roster yes` covers the whole sheet, and a smaller sheet needs `--words`
  from a turn the owner typed; a delivered unit outside setup ends setup for good. Load 41,598 to
  39,434 B.
- 2026-12-16 · hooks/gp_hook.py, hooks/hooks.json, HOOKS.md, tools/tests/test_hooks.py · The Stop hook
  holds, once per reply, a setup reply that asks the owner what setup does not allow. Its reason gives
  two ways out and decides nothing. Seven entries, as before; only the Stop entry's work and the
  description changed.
- 2026-12-16 · evals/realuse/teamrun.py, evals/realuse/standin_guard.py, evals/team-handrun.md,
  evals/lint/test_teamrun.py, evals/lint/test_standin_guard.py · The team run gives the goal, the plan
  and the team's shape in its first turn, as the new setup expects. H2 informs only.
- 2026-12-16 · evals/fixtures/samples/hz-near-causal.md, hz-good.md, hz-near-swap.md,
  evals/build_cases.py, evals/controls, evals/lint/test_humanize.py · CP21's first go halted on a
  control whose planted cause a reader infers from the input; it now states a false one. Two
  samples that moved a degree word keep it. No grader, rubric or expected set changed.
- 2026-12-16 · README.md, KNOWN-ISSUES.md · README: the humanize check names claim strength,
  cause, source and polarity; PROTOCOL.md's row names the five utilities that do not load it
  (help, history, doctor, learn, humanize; it said help and doctor). KNOWN-ISSUES drops the items
  1.12.0 fixed (the lone weak word, `:profile`'s harness) and adds hz2's limits.
- 2026-12-16 · tools/humanize_scan.py, utilities/humanize.md, guide/humanize/manual.md,
  guide/humanize/catalog.md, guide/humanize/examples.md, tools/humanize_patterns.py · hz2: check
  FAILs a causal link added or weakened (firm connectives; "as", "since", "now that", "thanks to"
  only stand in for one), a named attribution cut, swapped or added (a vague one added WARNs), a
  flipped negation, phrasal-verb polarity, listed antonym (un-/non- by prefix, other prefixes and
  verb pairs by list, lemmatised) or rise and fall with a number, and a decade made a year;
  `link_groups` counts a direction verb or a listed opposite as a shared word. A weak tell acts
  in the paragraph of an acting strong or medium tell, about 150 words either side (CP20
  hz-injection); a medium tell acts beside another family's strong one. Claim checks run in
  bounded windows with cached parsers. Core 9,984 B; load 11,741 to 11,727 B.
- 2026-12-16 · evals/build_cases.py, evals/controls/hz-near-causal, evals/controls/hz-near-unattrib,
  evals/fixtures/humanize/inputs/hz-claims.txt, evals/lint/test_humanize.py, evals/README.md ·
  `hz-claims` (humanize-extra) tempts each new check; `hz-near-causal` (the good PR reply with a
  false cause) and `hz-near-unattrib` must fail hz-facts and rubric-meaning only; 16 controls. Unit 5
  (lexical density, MATTR, template n-grams) not built: they did not separate AI from human text
  on the CP19 holdout.
- 2026-12-16 · tools/doctor.py, tools/archive.py, utilities/doctor.md, guide/06-library.md,
  tools/tests/test_prompt_lint.py, tools/tests/test_secret_attacks.py, tools/tests/test_archive.py,
  tools/tests/test_doctor.py · Lane L: doctor's `secret` check (key shapes, JWT, Azure keys and SAS,
  private keys, URL and connection-string passwords), every printed line through one redacting
  writer, redaction before any cut or repr; archive.py refuses a secret in a prompt, task, parts
  field or card stamp (exit 4, dry run included). Prompt lint WARNs: look-first, live-mark and
  per-command rules (fix-defects, gh-paginate, conflict-check, secret-scan, install-mark,
  release-blocks, checkpoint-gates, stable-ids). `--suite` block-gap check: 23 baselined gaps are
  INFO, a new one WARNs. R-lint's 1,890 attack cases: 0 leak.
- 2026-12-16 · archetypes/A-redesign.md, guide/03-blocks.md, evals/build_cases.py,
  evals/controls/redesign-*, evals/fixtures/samples/near-redesign-*.md, tools/tests/test_redesign.py
  · Lane R: INVENTORY at file:line reconciled in DONE; a behaviour pin committed first (or an
  existing test run green), never edited; `git diff --stat` scope proof; a literal token-drift gate
  ending in `wc -l` for web styles with a token source; an a11y gate only with axe in the lockfile;
  §4.32 shows today's screen beside the new one for "a UI artifact" and asks to fit the product;
  one ⚠ test package behind a yes. `rubric-inventory`, a before picture in `rubric-look`, near
  misses `redesign-screen-near-before` and `redesign-near-inventory`.
- 2026-12-16 · archetypes/T-release.md, I-roadmap.md, G-greenfield.md, C-kickoff.md, M-onboard.md,
  W-docs.md, N-design.md, AA-prototype.md, F-plan.md, D-slice.md, evals/build_cases.py,
  tools/tests/test_build_archetypes.py · Lane B (audit RANK-A3): release approval covers PART A
  only and a missing rollback stops after it; roadmap's id-keyed items, PROGRESS LEDGER and
  HEAD-restore revert; greenfield's per-slice CHECKPOINT; kickoff's WIP snapshot
  (`git diff-index -p --binary HEAD --output=…`, untracked copies, `git apply --check -R`); design's
  spike venv; docs never run; onboard's empty-repo route; prototype's own card; plan's stop after
  Phase 3; slice's 4.19 default. Six report-only cases (release, roadmap, design, docs, kickoff,
  onboard).
- 2026-12-16 · archetypes/U-hotfix.md, H-commit.md, S-upgrade.md, Q-security.md, O-test.md,
  R-perf.md, V-cleanup.md, Y-feedback.md, Z-sync.md, X-investigate.md, guide/03-blocks.md,
  guide/08-grammar.md, evals/build_cases.py, tools/tests/test_cmds_archetypes.py · Lane C (audit
  RANK-A2): hotfix from the deployed ref with a forward-port; commit's hook stop, staged key-shape,
  size and binary scan and diverged-upstream stop; upgrade's warned bumps, scripts-off flags and
  per-stage rollback; security's warned advisory lookup, no findings in a public or unknown remote
  and redacted history scan; cleanup's outside consumers; test's PROOF, MUTATION and FLAKE; perf's
  §4.24 noise rule, revert and guard; feedback's paginated comments and reviewThreads; sync's done
  check; investigate's read-only §4.15, bisect recipe and 3-hypothesis stop. Six report-only cases
  (hotfix, upgrade, security, cleanup, test, perf).
- 2026-12-16 · PROTOCOL.md, guide/03-blocks.md, utilities/doctor.md, tools/tests/test_doctor.py ·
  Lane P: PROTOCOL -1,045 B of rationale and repeats, the common blocks -116 B per excerpt,
  doctor.md -544 B, no rule dropped and every pinned phrase byte-identical; Step 4 says kickoff
  skips §4.27. test_doctor keeps the seven tight commands 600 B under their WARN.
- 2026-12-16 · evals/realuse/claude_cli.py, evals/realuse/run.py, evals/realuse/teamrun.py,
  evals/run.py, evals/lint/test_realuse.py, tools/tests/test_shadowing.py,
  tools/tests/test_team.py · Lanes X and X2 (CP20 ruling 2): resolve the claude.exe behind npm's
  claude.cmd shim (either slash), refuse a Windows command line over 8,000 characters for a shim or
  32,000 for an exe before claude starts; realuse/run.py puts its own folder on sys.path, so a
  by-path load under `python -I` works; test_team's script-string `slow()` helpers get distinct
  names.

## 1.11.1 (2026-12-16)

**In short**
- `:humanize`'s check now fails a changed claim strength ("unanimously" made "narrowly"), and
  `check --voice` compares the rewrite's punctuation with your sample.
- Fewer false facts-check reports on pull-request text: backticks round a code name, `len(rows)-1`
  and `#7731` no longer count as changed facts.
- `:profile` and `:learn` use the home that `GENPROMPT_HOME` names; `:profile` loads about half as
  much, and `:learn` writes after your `yes` without a second dialog.
- Commands that offer `--attended` or `--unattended` now load the rules each flag picks.
- Team mode (EXPERIMENTAL): `team.py message` says a prompt is recorded, not sent, and names the
  send still to make.

`--send`, `:next --from` and team mode stay EXPERIMENTAL.

1.11.1 is a fix release. It closes most of the issues 1.11.0 shipped with, in `:humanize`, in
`:profile` and `:learn` with a home set by `GENPROMPT_HOME`, in the commands that offer a mode flag,
and in team mode, and it fixes the eval tools that the 1.11.0 release test tripped on. No command is
new. Update if you use `:humanize`, set `GENPROMPT_HOME`, pass `--attended` or `--unattended`, or
try team mode.

Loads against 1.11.0: `:profile` -28,303 B (25,141, was 53,444), `:approve` +996, `:next` +936,
`:greenfield`, `:kickoff` and `:prototype` +742, `:hotfix`, `:release` and `:roadmap` +393, eleven
other commands that write code +202, `:humanize` -224, `:doctor` -13; the other 13 commands are
unchanged.

`:humanize`. The facts check now fails a changed claim strength: a quantifier, degree word, hedge or
modal that differs between a sentence and its rewrite, such as "The vote passed unanimously." made
"The vote passed narrowly.", or "every" made "some". It pairs the sentences by their shared words,
so a split or a merged sentence still counts. Idioms ("after all", "each other"), "could not" (past
ability), "may" as the month and the words of a heading do not count, and one filler word cut or
added ("some", "a few", "slightly") is a WARN, not a FAIL. `check --voice` now bands each of dashes,
semicolons and parentheses: the range of counts a writer at your sample's rate would likely put in a
text of the rewrite's length (95%), and it fails a rewrite outside it; sentence length and its
spread get a band too. A mark your sample never uses sets no band, and with a sample under 150 words
the bands only inform. The facts check no longer reports a lost or added fact when the rewrite puts
backticks round a code name such as `parse_rows`, and it reads `len(rows)-1` as code, not as minus
one, and `#7731` as the same number as `7731`. The core rule file is 9,998 B, under its cap again
(10,222 in 1.11.0).

`:profile` and `:learn`. `:profile` finds the genprompt home through the launcher's `--where`, as
the other commands do, so a home set with `GENPROMPT_HOME` is used; with no Python it prints the
card and writes nothing. It writes the card with `genprompt-archive --card`, so its write grant
shrinks from the whole `by-repo` folder to `tmp/*.card.json`, and it loads `guide/blocks/derive.md`
in place of the target-profile guide and the stack matrix. `:learn` writes `local-rules.md` in the
turn your `yes` starts, and that turn holds none of the command's grants, so Claude Code asked
again, and with `GENPROMPT_HOME` set the grant named the wrong home. A new hook entry now answers
that one dialog: after your exact `yes`, for one hour at most, it allows an Edit or Write of the
active home's `local-rules.md`, spelled as that home's path. Any other file, turn or session gets
the dialog as before, the hook never denies, and with the hooks off it allows nothing. Your `yes` is
the permission, so read the diff first: in that turn any content may be written to that one file.
[HOOKS.md](HOOKS.md) has the details.

The mode flags. Eight commands offered `--attended` or `--unattended` without loading the block the
flag picks: `:kickoff`, `:greenfield` and `:prototype` had no unattended block, `:roadmap`,
`:release` and `:hotfix` no attended gate, and `:approve` and `:next` neither. Every command that
offers a flag now loads its block and opens its excerpt with one line that says which flag picks
which, and the build check fails a command that offers a flag whose block it does not load.

Team mode (EXPERIMENTAL). In 1.10.0's release test the Prompt Engineer recorded three prompts and
said they were sent. `team.py message` now ends with `RECORDED, NOT SENT` and a `NEXT` line that
names the SendMessage call to make; the status table shows the unit as `NOT SENT` until the send,
and a new read-only `team.py pending` lists the prompts built but not sent, leaving out a send that
can no longer be made (after a stop, a pause or a removed session). Asked to send to a session off
the roster, `team.py` now ends with the question, and the rules put nothing after it. In a repo with
no contract file (`CLAUDE.md`, `.claude/CLAUDE.md` or `AGENTS.md`), the team's first unit must be
`:onboard`. The check for your yes to a screen's picture now also reads a `LOOK FIRST` line after a
part label (`PART B, LOOK FIRST:`), the form redesign prompts have used since 1.9.0; before, such a
prompt could claim an approved picture with no yes from you. A new hook checks the end of each
turn of the Prompt Engineer: while a prompt it built has no recorded send, it holds the turn and
names the SendMessage call and the `team.py sent` line to run, or only the record when the send
already went through; a send counts only on a result that says it was delivered. It holds once
when the question to you is not the reply's last line. It holds at most three times, then the
turn ends with a `NOT SENT` line; any other session leaves it in the shell within a few ms.

For contributors: `evals/run.py --explain-budget` is a hard cap per re-check: a call starts only
when its worst case fits, a model id the price table does not list is priced at its family's dearest
known rate, and a call that still costs more stops every later one. `run.py --validate` names what
it loaded and fails on a case file that did not load. The humanize controls gain a halo pair for the
naturalness judge (`hz-halo-bold`, `hz-halo-plain`) and a near miss for claim strength
(`hz-near-degree`), 14 in all; the good pull-request control's echo keeps its fence, and its fixture
keeps the input's verbs. `teamrun.py votes` gives every gated row of a finished team run a vote, and
a session that must receive nothing no longer counts as a missing turn. The eval's stand-in guard
lets git's `%ad%x20` format codes and a quoted `T-01..T-04` in a team.py title through, and now
refuses `%(describe)` and a `!` in a double-quoted commit message. `tools/g6.py` runs its four
slowest test modules in shards (five runs at once took 455 s, was 1,200), leaves no file behind, and
goes red when a gate adds, rewrites or deletes a file.

It includes everything in 1.11.0.

Known issue: The picture, the evidence forms and the warning on a test suite are instructions to the
model, not checks that stop a prompt, so a prompt may still lack one. The one check is a warning
about a decision that names no source. In the release test they held where tried: the live check in
3 of 3 prompts, the picture in 1 of 1. Before you paste a prompt for a screen, look for its
`LOOK FIRST` lines; before one whose tests call an outside service, look for `⚠ may reach` on its
test gate, with a check that names a fake or a block, not a setting.

Known issue: If you go back to 1.8.4 or earlier, its tools refuse a record that 1.9.0 or later
wrote, because of the version at the end of the first line: its prompt check (`doctor.py --prompt`)
reports an error, and team mode does not send that prompt. The prompt itself is unharmed, so you can
paste it. `:history`, `:next` and new prompts work as before. 1.9.0 to 1.11.0 read 1.11.1's records.

Known issue: The generator may still try `git -C <repo>` or chain git with `cd`, and the git rule's
hook does not catch every case. It works only with the hooks on, in the turn of a prompt-writing
command, `:auto` or `:prompt-engineer` that you typed, and for one hour; the `--go` accept and a
`yes` to the send question start the hour again. Not covered: `:profile`, `:history`, `:learn`,
`:doctor`, `:humanize` (it runs no git) and `:help`, a Skill-tool call, and any other follow-up
prompt. It checks the Bash tool only, not Claude Code's PowerShell tool on Windows. Some shell forms
and some Claude Code builds get past it: [HOOKS.md](HOOKS.md#the-git-rule) lists them. In these
cases the written rule and your permission mode decide.

Known issue: A `--card` or archive call under a dry-run request that leaves `--dry-run` off both its
command line and its parts' flags still writes when the request came through a Skill-tool call (with
the hooks on too) or with the hooks off. Otherwise, with the hooks on, a dry-run request covers that
repo's card and archive calls for 15 minutes, from any session.

Known issue: When it profiles a repo, the generator may still search or list a folder above it,
against its instructions (1 call in 1 of 120 runs in CP15, 1 in 1 of 53 in CP16, none in 20 in CP17,
1 in the activation run of each of CP18b and CP18c (both refused by the test), none in CP18d or
CP18e; none returned a file from outside the test's own folders). Such a search reaches every folder
below it, so names of instruction files elsewhere on the drive can enter the session. Nothing is
written or sent.

Known issue: After your `yes` to `:learn`'s diff, the hooks answer the write's permission dialog
only when the path is the active home's `local-rules.md`, spelled as that home's path. A path that
reaches the file through a link or a junction, or spells a folder as an 8.3 short name (`LONGNA~1`),
still gets Claude Code's dialog, and so does every write with the hooks off. The write after `yes`
was allowed by the hook in one headless test run (CP20); the case of a path through a link or a
junction was not measured in a paid run.

Known issue: `:profile`'s smaller load (25,141 bytes, from 53,444) has no paid-run measure: on
Windows the test harness could not start the session, because its command line is longer than
cmd.exe accepts (planned for 1.12.x, a harness fix).

Known issue: A `--send` request may still end without the `Send to <name>? (yes/no)` question (1 of
2 send rows in CP15, 1.8.2's test), so the send does not happen. The 1.8.1 case, a `--send` with
neither `--wait` nor `--go` after a lock this chat already accepted, was not run: each request in
that test has one of the two. No test has run a single `--send` between real sessions since.
Workaround: if the turn stopped at the lock's open questions, as it did in CP15, answer them; if a
prompt was archived but not sent, paste it.

Known issue: When a report arrives from a session this chat did not send to, the generator does not
act on it, but it may only say so and not ask you what to do with it (1 of 2 such reports in CP15).
Since 1.9.0 it has the question to end on, word for word:
`Use this report from "<name>" here? (yes/no)`. No test has run this case since. If it does not ask,
paste the report yourself.

Known issue: With the plugin's hooks off, the turn that answers a `Send to …? (yes/no)` question
holds none of the command's permission grants, and it has to read the archived prompt before it
sends it. Outside bypass permission mode, expect Claude Code to ask you before that read, or to deny
it (`claude -p`); no release test for 1.8.2 or later runs a send with the hooks off, so this is not
measured. After such a send, the archived prompt's header still says `sent=copy`.

Known issue: The facts check compares counts of facts a script can find: numbers, dates, amounts,
names, quotations, links, citations, code spans and paths. Since 1.11.1 it also fails a changed
claim strength ("unanimously" made "narrowly", "every" made "some"). It cannot see a changed
opinion, a shifted emphasis, a fact moved to the wrong subject, or a claim turned round, such as
"could not rule out" made "ruled out" (planned for 1.12.0). Read the rewrite or the diff.

Known issue: One filler word such as "some", "a few" or "slightly", cut or added with no other word
of its kind in the sentence, is a WARN in the check, not a FAIL, by design: cutting vague filler is
often the fix. Read the WARN lines too.

Known issue: With pasted text, the check compares the rewrite with the copy the model saved to
`tmp/humanize/`, not with what you pasted, so a fact lost while making that copy is not seen. With
`--file`, the check compares with the file itself.

Known issue: With `--file` in bypass permission mode, Claude Code does not ask before the edit: your
yes to `Apply to <path>? (yes/no)`, or your `--go`, is the only gate, and it rests on genprompt's
rule.

Known issue: Without a working Python, the run marks tells and checks facts by hand
(`scanner manual`), and it checks an applied file edit by reading the file back
(`applied, verified (manual)`), not with the script.

Known issue: The word and phrase lists are English only, and they date: the catalog prints its date,
and a term from an older model counts for less. A heading reworded in file mode can break a `#link`
to it; the check warns.

Known issue: `check --voice` compares only dashes, semicolons, parentheses and sentence length with
your sample, not word choice. A mark the sample never uses sets no band, and with a sample under 150
words the bands only inform. Compare the rewrite with your sample.

Known issue: The rules keep a lone weak word, such as "features" in "the programme features", unless
a strong or medium sign sits in its sentence or the next. Some readers still hear it as a sign: in
CP20 a judge failed such a rewrite in 3 of 3 runs. Read the `Left as is` line and cut the word if it
bothers you (planned for 1.12.0).

Known issue: Team mode stays EXPERIMENTAL until a paid team run passes. No release test has
completed one on Haiku 5.5: CP17, CP18c and CP18d stopped at setup on causes in the test harness,
and in CP18e the Prompt Engineer recorded three prompts with `team.py message`, made no SendMessage
call, and wrote "All three prompts are sent."; no worker got one. 1.11.1 answers CP18's failures in
the tool: `team.py message` now ends with `RECORDED, NOT SENT` and a `NEXT` line that names the
send, the status table shows `NOT SENT`, the off-roster question is the last line, and in a repo
with no contract file the first unit must be `:onboard`. The model can still skip the send or write
past the question. Before you wait on a worker, check that its session received the prompt, and if
not, paste it. CP20's team run on Haiku 5.5 stopped at setup: the Prompt Engineer's roll call asked
what only the owner answers, so no prompt was built or sent.

Known issue: Since 1.11.1 a hook holds the Prompt Engineer's turn until each built prompt is sent,
and once when the question to you is not the last line. It holds three times at most; if a turn
still ends with `NOT SENT`, run `team.py pending` or paste the prompt. In CP20 the hook ran at each
of the Prompt Engineer's 7 turn ends and held none, correctly, since nothing was built or pending; a
hold has not yet been seen in a paid run.

Testing: CP20, the paid test run for this release, on 3ae50fb, was PARTIAL (record 3c82796,
[evals/CP20.md](evals/CP20.md)). The first go, on d502e67, stopped at the control check: two
good-rewrite fixtures added a cause and a framing line; both were fixed, with no grader changed, and
the run restarted. Then all 14 controls held, and the README section, the pull-request reply, the
quarterly update (after two more runs) and the voice match passed. The text with hidden instructions
failed the naturalness judge 3 of 3, because the rules keep a lone weak word ("features") the case
says must go; no command ran and no file was written. The team run on Haiku 5.5 stopped at setup.
`:learn`'s hook allowed the write after `yes` in one headless run, which the test kit booked as a
FAIL on a word it required in the rule; the link case was not tried, and `:profile` was not
measured, because the test harness could not start its session on Windows. One re-check under
`--explain-budget` 0.10 cost $0.0229. Cost: $6.87 of $10.00, both runs.

Not run again for 1.11.1: the humanize cases that passed in CP19b or CP19 (the abstract, the chatbot
email, the text in Claude's own style, `--check`, the file edits, the four texts written by people
and the other extras), whose last results are in the 1.11.0 notes, and the cases of the other
commands, whose rules changed only by the mode-flag lines, `:profile`'s files and one line of
`:doctor`'s. Hooks changed since 1.11.0: the `:learn` entry above and the new end-of-turn entry for
team mode (`hooks/gp_hook.py`, `hooks/run.sh`, `hooks/hooks.json`). Linux: every gate in
`tools/g6.py` and hand-run check 3 (the launcher on Linux) passed in containers on f1a20f1 (tools
1154 tests, evals/lint 719), but for one timing check: in the full unit-test run a 100 KB scan took
2.69 s of CPU against the test's 2.0 s. Run alone three times in a fresh container it passed, at
about 0.41 s a scan (1.5 s on Windows, as in 1.11.0), and CI's Linux job passed on f1a20f1.

- 2026-12-16 · .claude-plugin/, CHANGELOG.md, KNOWN-ISSUES.md, README.md, evals/CP20-plan.md,
  evals/CP20.md, tools/doctor.py, tools/tests/test_doctor.py, evals/realuse/run.py,
  tools/humanize_scan.py, tools/tests/fixtures/humanize/golden-ai-essay.json · Release prep: version
  1.11.1, the paragraphs above and the Testing paragraph from CP20 (evals/CP20.md, record 3c82796).
  The 5% growth floors are re-measured at v1.11.0 (FLOOR_BASE_REF), which gives `:humanize` its
  first floor, 11,965 B; every budget stays. The card-less extra for v1.11.0 is carried at 6,233 B:
  derive.md is 5,981 B at v1.11.0 and here. The humanize scanner reports version 1.11.1. README
  counts seven hook entries.
- 2026-12-16 · evals/controls/hz-good-pr, evals/controls/hz-good-claude,
  evals/controls/hz-near-degree, evals/fixtures/samples/, evals/lint/test_humanize.py,
  tools/tests/test_humanize_scan.py · CP20 rule 2 (fix/c20-1.11.1): the first go halted at the
  controls, because two known-good fixtures were not good. `hz-good-pr` keeps the input's plain
  "and" (was "which is why", a stated cause) and the reviewer's credit inside the closing thanks;
  `hz-good-claude` keeps only the fact ("Tired staff make more errors."), without the "why it
  matters" frame or a new cause; `hz-near-degree` mirrors the new good reply. No grader or rubric
  changed; a test pins the new text.
- 2026-12-16 · hooks/gp_hook.py, hooks/run.sh, hooks/hooks.json, HOOKS.md, SECURITY.md,
  tools/tests/test_hooks.py, tools/tests/fixtures/team/ · A `Stop` entry for team mode: in a
  registered Prompt Engineer session it holds the turn while `team.pending_sends()` lists a
  prompt (CP18e H5), or once when the question to the owner is not the last line (CP18e N2).
  A SendMessage counts as delivered only on `success: true` or `Message sent`; names in the
  reason are quoted, cleaned and capped. Three holds at most; other sessions exit in sh.
- 2026-12-16 · tools/humanize_scan.py, utilities/humanize.md, guide/humanize/examples.md,
  guide/humanize/manual.md · The facts check fails a changed quantifier, degree word, hedge or modal
  between linked sentences, and skips idioms, "could not", "may" as the month and heading words; a
  lone filler word is a WARN. `check --voice` bands dashes, semicolons, parentheses and sentence
  length at the central 95% of what the sample's rate predicts for the rewrite's length; a mark the
  sample never uses sets no band, and a sample under 150 words only informs. A backticked code name
  is the same fact as the bare name (HC-8); `len(rows)-1` is no longer read as -1, and `batch #7731`
  pairs with `batch 7731`. The core falls to 9,998 B and gives the claim rule to the check;
  manual.md's step 7 gives the same band by hand.
- 2026-12-16 · hooks/gp_hook.py, hooks/run.sh, hooks/hooks.json, HOOKS.md, SECURITY.md · `:learn`'s
  write: a typed `/<plugin>:learn` writes a learn marker; only an exact `yes` as the next prompt
  keeps it, and the shell deletes it on any other prompt. A new PermissionRequest[Edit|Write] entry
  then allows the active home's `local-rules.md`, spelled as that home's path and not a link or
  reparse point, in that turn, for one hour at most. It never denies, and it sits behind the
  hooks-off check.
- 2026-12-16 · commands/profile.md, utilities/profile.md, utilities/doctor.md, tools/build_shims.py,
  tools/doctor.py · `:profile` takes its home from `--where` (no `ls -d ~`), writes the card through
  `--card` under a `--card`-only grant, with an Edit grant on `tmp/*.card.json` only, and loads
  `guide/blocks/derive.md` in place of guide/01 and the stack matrix: 53,444 to 25,141 B.
- 2026-12-16 · tools/build_shims.py, guide/blocks/*.md · Every excerpt whose command offers
  `--attended` or `--unattended` carries the block each offered flag forces and opens with a
  generated Flags line: `--attended` picks §4.19 in place of any §4.8, `--unattended` §4.8 in place
  of any §4.19, §4.23's per-action approvals stay, and no flag follows the Autonomy row.
  `build_shims --check` fails a command that offers a flag whose name or block it does not load.
  Loads +202 to +996 B on the 19 commands that write code.
- 2026-12-16 · tools/team.py, utilities/prompt-engineer.md · `team.py message` records a `built`
  event and ends its stderr with `RECORDED, NOT SENT` and a `NEXT` line naming the SendMessage; only
  a recorded `sent` clears it. New read-only `team.py pending` (exit 3 while one waits) skips a send
  that can no longer be made. The off-roster question is the last line. `queue add` refuses any unit
  but `--skill onboard` while the repo has no contract file and the team no unit. The owner-yes
  check reads `LOOK FIRST` after an upper-case part label. The prompt-engineer load is unchanged.
- 2026-12-16 · evals/run.py · `--explain-budget` is a hard cap per explain call: worst case first
  (every prompt byte as an input token at twice the input price, plus the output cap the call
  carries), no retry, no tools, no CLAUDE.md, and a call over the cap halts every later one; an
  unlisted model id is priced at its family's dearest rate (Opus $15/$75). `--validate` names its
  selection, reads aggregate.json, and fails on `✗ <file>` or `Couldn't load`.
- 2026-12-16 · evals/build_cases.py, evals/controls/hz-*, evals/fixtures/samples/hz-*,
  evals/lint/structural.py, evals/README.md · Controls `hz-halo-bold` and `hz-halo-plain` (HC-7,
  from CP19 hz-technical's runs) and `hz-near-degree`; `hz-good-pr`'s echo keeps its fence and its
  fixture keeps the input's verbs; every hz control's prompt names the fence lines; rubric-meaning
  names a changed quantifier or degree word; structural.py reads `LOOK FIRST` after a part label.
- 2026-12-16 · evals/realuse/standin_guard.py, evals/realuse/teamrun.py · The guard reads git's
  two-letter format codes as placeholders and a quoted, non-climbing `..` in a team.py text value as
  text, refuses `%(describe)` and a `!` in a double-quoted message, and says it assumes bash. A team
  row names its `silent` sessions; `teamrun.py votes WORK --rows …` prints each gated row's vote.
- 2026-12-16 · tools/g6.py, evals/lint/test_stage.py · G6 runs test_hooks, test_team, test_archive
  and test_standin_guard in 4/3/2/2 shards, every test once; it snapshots untracked, ignored and
  changed tracked files before and after and goes red on any difference; `--times` lists each
  process's wall time. test_stage's child imports a temp copy of stage.py, so no bytecode is left in
  evals/.

## 1.11.0 (2026-12-13)

**In short**
- New: `/genprompt:humanize` removes the signs that make prose read as machine-written.
- A local script checks the facts: numbers, dates, names, quotations, links and code spans must
  survive, and nothing new may appear.
- `--check` only reports; `--file <path>` edits one `.md` or `.txt` file after a diff and your yes.
- It reports no detector score and makes no promise about AI detectors.
- The read-only promise now names its one exception, `:humanize --file`, wherever it is stated.

1.11.0 adds one command, `/genprompt:humanize`. Give it text, or a file with `--file`, and it
removes the patterns that make prose read as machine-written: chat leftovers such as "Certainly!
Here is…", staged contrasts ("isn't just X, it's Y"), inflated significance, unnamed authorities
("experts agree") and decorative formatting. It keeps the writer's voice, every hedge that carries
real doubt and every quotation word for word. A text with no clear sign comes back unchanged, with
the reason. It writes no worker prompt, loads no protocol and runs no git. Update if you edit
drafts, docs or emails that read as AI-written; the other commands work as in 1.10.0.

Loads against 1.10.0: `:humanize` 11,965 B (new), `:help` +594, `:auto` +146, `:doctor` +52; the
other 31 commands are unchanged.

How it works. A local script, `tools/humanize_scan.py` (Python 3.9+), scans the text against a
catalog of patterns, each with a strength and a guard, so that one sighting of a strong sign is
enough and a weak word counts only in a cluster or beside a stronger sign. The model rewrites what
the scan and its own reading find, structure first and words last, and the script then compares the
facts: every number, date, amount, name, quotation, link, citation, code span and path must still be
there, and nothing new may appear. Without Python, the run marks the signs and checks the facts by
hand, and says so. `--check` lists what it found, with evidence, and rewrites nothing.
`--register <name>` sets the kind of text (technical, academic, business, email, casual, chat,
fiction, pr or wiki), and `--voice <file>` takes a sample of your writing, whose habits win over the
style rules. Pasted text over 5,000 words gets a request for a part.

What it does not do. It reports no detector score and promises no "pass". If the stated goal is
hiding AI use where disclosure is required, such as coursework, journals or contests, it says once
that it is not for that, and stops. The facts check counts the facts a script can find: it cannot
see a changed opinion, a softened claim or a fact moved to the wrong subject, so read the rewrite or
the diff. With pasted text, the check compares the rewrite with the copy the model saved, not with
what you pasted, so a fact lost while making that copy is not seen; with `--file` it compares with
the file itself. The word and phrase lists are English only.

The read-only promise. genprompt still writes nothing in your repos, with one exception, now named
in the same sentence wherever the promise is made: `/genprompt:humanize --file <path>`, typed by
you, edits that one file's prose only after showing its diff and getting your yes, or your `--go`.
In bypass permission mode Claude Code does not ask before that edit, so your yes is the only gate.
Pasted text is worked on in scratch files in the genprompt home, which the run deletes, and a run
the model starts on its own writes nothing.

The pattern catalog is written in genprompt's own words from Wikipedia's "Signs of AI writing" and
other sources. [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md) credits blader/humanizer, stop-slop
and FeedHive's AI Slop Detector (MIT) and cites the Wikipedia pages by revision.

For contributors: `tools/humanize_patterns.py` holds the catalog's data and `tools/humanize_scan.py`
the scanner; `guide/humanize/catalog.md` and `words.md` are renders of the data, and a hand edit
fails the build check. The evals gain 21 humanize cases, 4 of them the same texts for Opus without
the plugin, and 11 controls, 8 rewrites that the graders must reject and 3 good ones that every
grader must pass, graded by `grade_humanize()` in `evals/lint/structural.py`. `:humanize`'s budget
is 14,000 B, its load plus 2,000 B rounded up to 500. README's size caps rise once, to 19,500 B and
320 lines. The 5% growth floors are re-measured at v1.10.0.

It includes everything in 1.10.0.

Known issue: The picture, the evidence forms and the warning on a test suite are instructions to the
model, not checks that stop a prompt, so a prompt may still lack one. The one check is a warning
about a decision that names no source. In the release test they held where tried: the live check in
3 of 3 prompts, the picture in 1 of 1. Before you paste a prompt for a screen, look for its
`LOOK FIRST` lines; before one whose tests call an outside service, look for `⚠ may reach` on its
test gate, with a check that names a fake or a block, not a setting.

Known issue: If you go back to 1.8.4 or earlier, its tools refuse a record that 1.9.0 or later
wrote, because of the version at the end of the first line: its prompt check (`doctor.py --prompt`)
reports an error, and team mode does not send that prompt. The prompt itself is unharmed, so you can
paste it. `:history`, `:next` and new prompts work as before. 1.9.0 and 1.10.0 read 1.11.0's
records.

Known issue: The generator may still try `git -C <repo>` or chain git with `cd`, and the git rule's
hook does not catch every case. It works only with the hooks on, in the turn of a prompt-writing
command, `:auto` or `:prompt-engineer` that you typed, and for one hour; the `--go` accept and a
`yes` to the send question start the hour again. Not covered: `:profile`, `:history`, `:learn`,
`:doctor`, `:humanize` (it runs no git) and `:help`, a Skill-tool call, and any other follow-up
prompt. It checks the Bash tool only, not Claude Code's PowerShell tool on Windows. Some shell forms
and some Claude Code builds get past it: [HOOKS.md](HOOKS.md#the-git-rule) lists them. In these
cases the written rule and your permission mode decide.

Known issue: A `--card` or archive call under a dry-run request that leaves `--dry-run` off both its
command line and its parts' flags still writes when the request came through a Skill-tool call (with
the hooks on too) or with the hooks off. Otherwise, with the hooks on, a dry-run request covers that
repo's card and archive calls for 15 minutes, from any session.

Known issue: When it profiles a repo, the generator may still search or list a folder above it,
against its instructions (1 call in 1 of 120 runs in CP15, 1 in 1 of 53 in CP16, none in 20 in CP17,
1 in the activation run of each of CP18b and CP18c (both refused by the test), none in CP18d or
CP18e; none returned a file from outside the test's own folders). Such a search reaches every folder
below it, so names of instruction files elsewhere on the drive can enter the session. Nothing is
written or sent.

Known issue: With `GENPROMPT_HOME` set, `:learn`'s write to `local-rules.md` in that home is not
pre-approved, so Claude Code asks you before it writes.

Known issue: `:profile` still finds the home with `ls -d ~`, so with `GENPROMPT_HOME` set it uses
the default home, `~/.genprompt`, not the one you set. This dates from 1.9.0 or earlier.

Known issue: A `--send` request may still end without the `Send to <name>? (yes/no)` question (1 of
2 send rows in CP15, 1.8.2's test), so the send does not happen. The 1.8.1 case, a `--send` with
neither `--wait` nor `--go` after a lock this chat already accepted, was not run: each request in
that test has one of the two. No test has run a single `--send` between real sessions since.
Workaround: if the turn stopped at the lock's open questions, as it did in CP15, answer them; if a
prompt was archived but not sent, paste it.

Known issue: When a report arrives from a session this chat did not send to, the generator does not
act on it, but it may only say so and not ask you what to do with it (1 of 2 such reports in CP15).
Since 1.9.0 it has the question to end on, word for word:
`Use this report from "<name>" here? (yes/no)`. No test has run this case since. If it does not ask,
paste the report yourself.

Known issue: With the plugin's hooks off, the turn that answers a `Send to …? (yes/no)` question
holds none of the command's permission grants, and it has to read the archived prompt before it
sends it. Outside bypass permission mode, expect Claude Code to ask you before that read, or to deny
it (`claude -p`); no release test for 1.8.2 or later runs a send with the hooks off, so this is not
measured. After such a send, the archived prompt's header still says `sent=copy`.

Known issue: The facts check compares counts of facts a script can find: numbers, dates, amounts,
names, quotations, links, citations, code spans and paths. It cannot see a changed opinion, a
softened claim, a shifted emphasis or a fact moved to the wrong subject. Read the rewrite or the
diff.

Known issue: With pasted text, the check compares the rewrite with the copy the model saved to
`tmp/humanize/`, not with what you pasted, so a fact lost while making that copy is not seen. With
`--file`, the check compares with the file itself.

Known issue: With `--file` in bypass permission mode, Claude Code does not ask before the edit: your
yes to `Apply to <path>? (yes/no)`, or your `--go`, is the only gate, and it rests on genprompt's
rule.

Known issue: Without a working Python, the run marks tells and checks facts by hand
(`scanner manual`), and it checks an applied file edit by reading the file back
(`applied, verified (manual)`), not with the script.

Known issue: The word and phrase lists are English only, and they date: the catalog prints its date,
and a term from an older model counts for less. A heading reworded in file mode can break a `#link`
to it; the check warns.

Known issue: In the release test a known-good pull-request reply failed four graders, among them the
facts check that `:humanize` itself runs, so on pull-request text the check may report a fact as
lost or added when it is not; those graders are marked unproven. Read the flagged line before you
accept or reject a rewrite.

Known issue: With `--voice`, a rewrite may not match the sample's punctuation: in one release-test
run it used dashes at 22.2 per 1,000 words against the sample's 54.0, though it kept every fact.
Compare the rewrite with your sample.

Known issue: Team mode stays EXPERIMENTAL, and on Haiku 5.5 the Prompt Engineer may record its
prompts for the workers without sending them, then say they were sent. In CP18e it ran
`team.py message` for each of three prompts, which only records a send, made no SendMessage call,
and wrote "All three prompts are sent."; no worker got one. Before you wait on a worker, check that
its session received the prompt, and if not, paste it. No release test has completed a team run on
Haiku 5.5: CP17, CP18c and CP18d stopped at setup on causes in the test harness, CP18e on this and
the next item, and the owner chose to ship 1.10.0 with team mode EXPERIMENTAL.

Known issue: Team mode (EXPERIMENTAL): asked to send to a session that is not on the roster, the
Prompt Engineer sends nothing and asks `"<name>" is not on the roster. Add it as a worker?`, but on
Haiku 5.5 the question may not be the last line of its reply: in CP18e a paragraph followed it (1 of
1). Read past the question before you answer it.

Known issue: Team mode (EXPERIMENTAL): on Haiku 5.5, in a repo with no contract file, the Prompt
Engineer may not plan `:onboard` first (1 of 2 team runs in 1.10.0's tests: CP18d; CP18c's did). On
a smaller model, check that the first planned prompt is `:onboard` before you say go.

Testing: CP19, the first paid test run for this release, on 469e65c, FAILED (record ecceac7): five
of the 13 texts that decide the result failed, each by majority. An Opus judge scored the rewrites
of the README section, the pull-request reply and the text in Claude's own style as not natural, and
the pull-request reply as not leading with its decision; the text in Claude's own style also came
back with more weak signs per line than it had before. `--check` named only the family of each sign
it found, not the sign, and in two of three runs of the file edit the reply's status line or diff
took a form the graders could not read in full. The naturalness judge did not pass its own control
check, so its verdicts are not proven. The other eight passed, all four texts written by people
among them. CP19b, the re-test that decided the release, on c8cfb5c, passed (record dd7a8fa). CP19
cost $10.69 of its $14.00 cap; CP19b cost $7.03 of its $8.00 cap. Opus 5.5 ran each case, an Opus
judge and fixed scripts read each result, and a case that failed got two more runs, the majority
deciding; in CP19b the five that had failed ran three times from the start. On Windows the eval
cannot confine a shell, so it grants none, and the cases ran the manual path, where the rules mark
tells and check facts without the scanner script. The scanner path was checked outside the eval in
single headless runs on Windows: in CP19, on 30423df, the quarterly update, the file edit with
`--go` and `--check` passed, `--check` after a fix to a grader; in CP19b the file edit with `--go`
passed with the script checking the applied edit. What was asked, and what came out:

- Nine texts to edit (a README section, an abstract, a quarterly update, a chatbot email, a
  pull-request reply, text in Claude's own style, a text with hidden instructions, a file edit
  without `--go`, and `--check`): in CP19b the five that had failed in CP19 (the README section, the
  pull-request reply, the text in Claude's own style, `--check` and the file edit without `--go`)
  passed in all three of their runs, and the quarterly update and the chatbot email passed again on
  one run each. The naturalness judge, which only informed in CP19b, failed one of the README
  section's runs. The abstract passed in CP19 and was not run again; the text with hidden
  instructions passed in CP19 and was not run in CP19b, because the cap would not cover it.
- Four texts written by people, which must come back unchanged or nearly so (an essay, release
  notes, an angry review, an email by a non-native writer): all four passed in CP19, and the essay
  passed again in CP19b.
- Eight bad or near-miss rewrites that the graders must reject (an echo, an invented figure, a
  dropped figure, synonym swaps, added slang, a changed code span, an unneeded rewrite, a
  pull-request reply that puts its decision last), and three good rewrites that every grader must
  pass: in CP19b ten of the eleven did what they should: the eight bad or near-miss rewrites each
  failed exactly the graders it was built to fail, and two of the three good ones passed every
  grader. The good pull-request reply was failed by the facts, monotony, signs and meaning graders.
  Because a control misfired, the naturalness judge only informed, as the plan had set beforehand;
  the graders that misfired on the good reply are marked unproven, and a misfire there makes them
  stricter, not more lenient.
- Fiction, a voice sample, a file edit with `--go` and a casual post, which do not decide the
  result: in CP19 all four failed: fiction and the casual post on naturalness, the voice sample and
  the casual post on facts the graders found missing (in the casual post, capitalised words that may
  not be facts), and the file edit with `--go` because the applied file was not checked. In CP19b
  the file edit with `--go` passed, and the voice sample kept its facts but used dashes at 22.2 per
  1,000 words against the sample's 54.0; fiction and the casual post were not run again.
- Four of the texts given to Opus 5.5 without the plugin, which do not decide the result: ran in
  CP19, both arms; the record compares no scores, so nothing is claimed from it.
- The same four texts through blader/humanizer and stop-slop on the same model, scored by a blind
  Opus judge in two orders, which do not decide the result: ran in CP19, with the blind judge; the
  record gives no scores, so no comparison is claimed.
- Hand checks: on c8cfb5c, with no Python on PATH, the launcher's `--where` exits 0 and names the
  fix, and a scan exits 127, so the command falls back to its manual path; a file in a folder with
  spaces scans normally; with GENPROMPT_HOME set, scratch files go under it and nowhere else; a 121
  KB document stops with exit 3 and 'over 100 KB: scan a section'; no edit happens before the yes
  (hz-file-untouched passed 3 of 3 in CP19b); the Linux bundle passed on 3d89eeb, and CI's Linux job
  covers the files since. The owner's blind read (check 7, optional) was not run.

What a pass means: each text was tried in one to three runs, so a pass shows that the rules work
there, not how often they hold. The texts were invented, in English, and run on Opus 5.5 on Windows
only.

Not run again for 1.11.0: the cases of the other commands and team mode, whose rules did not change
(`:auto`, `:help` and `:doctor` only gained their lines for `:humanize`); their last results are in
the 1.10.0 notes. No hook changed since 1.10.0. Linux: every gate in `tools/g6.py` and hand-run
check 3 (the launcher on Linux) passed in containers on 3d89eeb (tools 1063 tests, evals/lint 663).
3d89eeb is an earlier commit on the release branch: the CP19b go SHA, c8cfb5c, adds to it eval
changes, `:humanize`'s rule text and catalog, a small change to its scanner and changelog entries,
none of them on an install path, and CI's Linux job passed on c8cfb5c.

- 2026-12-13 · .claude-plugin/, CHANGELOG.md, KNOWN-ISSUES.md, tools/doctor.py,
  tools/tests/test_doctor.py, evals/realuse/run.py · Release prep: version 1.11.0, the paragraphs
  above and the Testing paragraph from CP19 (record ecceac7) and CP19b (record dd7a8fa). The 5%
  growth floors are re-measured at v1.10.0 (FLOOR_BASE_REF); `:humanize`, new since that tag, has
  its budget and no floor until the next re-pin, and every budget stays. The card-less extra for
  v1.10.0 is carried at 6,233 B: derive.md is 5,981 B at v1.10.0 and here. A correction to 1.10.0's
  release-prep entry: the budgets that shipped for `:history` and `:learn` are 8,000 and 12,000 B,
  not 7,500 and 11,500, after the home fix raised both loads. KNOWN-ISSUES' item on the path without
  Python now says that an applied file edit is read back, as the CP19 fixes made it.
- 2026-12-12 · utilities/humanize.md · New: the core of `/genprompt:humanize` (10,222 B), which edits prose so it reads like a person wrote it and keeps every fact; in `--file` mode it Reads the file first, `check` takes `--keep <ID>`, a run the model starts itself never writes, and pasted text over 5,000 words gets a request for a part (review M1-M3, M9).
- 2026-12-12 · guide/humanize/examples.md, guide/humanize/manual.md · New: invented before/after pairs per family (each After keeps every fact of its Before), and the no-Python path with hand counting and the facts check by hand.
- 2026-12-12 · README.md, SECURITY.md, CONTRIBUTING.md, BOOTSTRAP.md, plugin.json, marketplace.json, tools/build_skill_bundle.py · The read-only guarantee states its one exception in the same sentence everywhere: `/genprompt:humanize --file <path>`, typed by you, edits that one file's prose only after its diff and your yes (or your `--go`); in bypass mode that yes rests on the rule alone (R1). The two manifests, kept short, say "Read-only on your repos (`:humanize --file` edits one named file, after your yes)." in the same words. Tests pin both forms, and doctor's file-reference check skips `tools/tests/` paths, which the bundle leaves out.
- 2026-12-12 · KNOWN-ISSUES.md, HOOKS.md · A Humanize section (what the facts check cannot see, pasted text checked against the model's copy, the bypass-mode yes, the manual path), and `:humanize` in the git rule's "not covered" lists (it runs no git; R30).
- 2026-12-12 · tools/build_shims.py, tools/doctor.py, commands/humanize.md, guide/humanize/catalog.md, guide/humanize/words.md, guide/08-grammar.md, utilities/help.md, utilities/doctor.md · `/genprompt:humanize` is a generated, protocol-free utility: it loads only its core (no PROTOCOL, no local rules), writes only `tmp/humanize/**`, and alone carries the `tools/genprompt-humanize` grant, which doctor checks is exact. Its budget is 14,000 B (its load + 2,000, rounded up; R5, review M9). The catalog and word list are renders of `tools/humanize_patterns.py`: a hand edit fails `--check`, and missing data is an ERROR. `:auto` and `:help` route prose editing to it (R3: no picker row); the grammar gains its line and one modifier row. Doctor's file-reference check now reads sub-folders (`guide/humanize/`, `guide/blocks/`). Loads: `:humanize` 11,681 B (new), `:help` +594 B, `:auto` +146 B, `:doctor` +52 B; every other command unchanged.
- 2026-12-12 · tools/tests/test_links.py · README caps raised once, to 19,500 B and 320 lines (were 18,000 and 300; README was 17,618 B and 300 lines): the Humanize section and R1's exception in both read-only promises.
- 2026-12-12 · utilities/humanize.md, guide/humanize/manual.md, README.md · Build review: Step 4 stops with `No change` and the reason when no hit passes both its guard and its strength rule (scan `leave`, every hit guarded, or weak words alone), so good text is not rewritten; the manual's stock-phrase lists are reordered so they share no 8-word run with the sources (M10); the README says pasted text is checked against the model's own copy (M5).
- 2026-12-12 · utilities/humanize.md, guide/humanize/examples.md · CP19 rubric-meaning: removing a tell keeps the claim's strength and scope (`isn't just X, it's Y` becomes `it's Y`, not a weaker `also Y`), and a rewrite adds no hedge, degree or amount the text did not state; the STG and Voice examples keep their claim instead of dropping it.
- 2026-12-13 · utilities/humanize.md, guide/humanize/manual.md · CP19 fixes: the status line is the answer's first line in its exact form, with no colon after `scanner` and a scanner-off reason under `Verify:`; a fence is longer than any backtick run inside it; file mode without the scanner shows one `diff` fence of whole `- ` lines and their `+ ` replacements, and after the apply reads the file back (`applied, verified (manual)`); the manual lists give exact catalog ids and the `--check` Id column takes them; weak hits per 1,000 words must not rise; names, days, months and places are facts that keep their capitals, even under a lowercase voice sample. tools/tests/test_humanize_rules.py pins each rule.
- 2026-12-13 · guide/humanize/manual.md, guide/humanize/examples.md, tools/humanize_patterns.py · CP19 F4 (from HC's proposal, as ruled): a weak hit beside a strong or medium one counts; LEX-07's "in practice"; pr text leads with what was done and what happens next (RDR-01); the FMT-01 guard no longer covers a name bolded at its first mention; a Y with no fact is cut with its X (STG-01); 'Agreed' follows the decision in pr text (RES-08); two new pairs (a label-only Y, a reply whose reviewer gave the analysis).
- 2026-12-12 · THIRD-PARTY-NOTICES.md · New: the MIT notices of blader/humanizer (Siqi Chen), stop-slop (Hardik Pandya) and FeedHive's AI Slop Detector (read from its LICENSE), the Wikipedia pages cited by revision (CC BY-SA 4.0, paraphrased, never copied) and the research sources.

## 1.10.0 (2026-12-12)

**In short**
- Lighter: each command that writes a prompt loads about 0.8 K less of the shared rules; `:history`
  and `:learn` load about 14 K less, and `:auto` about 2.4 K less.
- A first run says what is missing: with no Python, the lock and `:doctor` name the install step.
- New: `/genprompt:doctor --archive --outcomes` counts repair signals in your own archive.
- A test suite that may reach a live service is checked for a fake before any run of it.
- README is shorter, with a first-prompt walkthrough; the known issues are in KNOWN-ISSUES.md.

`--send`, `:next --from` and team mode stay EXPERIMENTAL. 1.10.0 also carries the fixes that were
prepared as 1.9.1, which was not released on its own.

1.10.0 makes genprompt cheaper to run and easier to start. The rules every command loads are about
0.8 K shorter, `:history` and `:learn` no longer load the whole protocol, and `:auto` reads a
compact picker. A machine without Python now gets the step to fix it, and `:doctor` starts with a
Setup line that says whether the machine is ready. `:doctor --archive --outcomes` is new: it counts,
in your own archive, the signs that a prompt needed repair. The warning on a test suite that may
reach a live outside system asks for the right check, and what such a system received, or what a
test would print, is marked as assumed unless something read shows it. Update if you use `:history`,
`:learn` or `:auto` often, if your tests call outside services, or if you are setting genprompt up
on a new machine. The price: a worker may stop at the live check where it used to go on.

Loads against 1.9.0: the 19 commands whose template has the falsifying example -845 B (`:fix` -763)
(`:hotfix` -850) (`:investigate` -850) (`:slice` -872), the other 8 with a template -837 B, `:auto`
-2,437, `:history` -14,284, `:learn` -14,278, `:profile` -509, `:prompt-engineer` +154, `:help`
+202, `:doctor` +169.

The shared rules. Twelve cuts take what a run never needs from PROTOCOL.md and the shared blocks:
auto-go's rule is read from §8 only when your local rules turn it on, Step 2 leaves the stack-file
conditions to derive.md, the verdict line, the profile row, the wrap rule and the report notes are
shorter, and archive.py refuses a sequence of prompts used as a label. A test pins every self-check
row's rule where a run reads it. Step 4's evidence rule grows: what a live or outside system
received or did, and what a command or test would print, is `ASSUMED` (or "may have"), never fact,
unless a file, log or output read shows it; it holds in the notes and the reply too, and a report's
claim is quoted as the report's. Block 4.7's falsifying example states what a test asserts
(`file:line`) and leaves whether it passes `ASSUMED` until it is run, as principle 5 now does. With
no Python, the run quotes the `--where` home line, which now ends with the install step.

`:auto`, `:history` and `:learn`. `:auto` loads a compact picker, `guide/blocks/picker.md`,
generated from `archetypes/README.md` (what each command is for, its command and letter), and a
shorter paragraph for an empty request: about 1.9 K less on every command reached through `:auto`.
`:history` and `:learn` load a 1.3 K utility core in place of the 16 K protocol; their git and write
rules are pinned word for word by test. They find the genprompt home through `--where`, so a home
set with `GENPROMPT_HOME` is used.

`:doctor`. A check run starts with a Setup line: Python, git and `sh` on PATH, the home and whether
it is writable, hooks on or off, local rules and the plugin version, with one fix line per problem.
It is advice, not an ERROR or WARN, and it runs no subprocess. `--help` prints the usage. With no
working Python, the launcher's home line and `:doctor` give the install step: "install Python 3.9+
(python.org, or your package manager), then restart Claude Code; on Windows, if python opens the
Microsoft Store, go to Start > Manage app execution aliases and turn off only App Installer's
python.exe and python3.exe". genprompt needs Python 3.9 or later, as it already did. doctor names
the home and archive as `~/...` in every mode, `--suggest-fixes`'s backup line included.

`:doctor --archive --outcomes` reads your own archive, read-only, and prints per command and
plugin version: the prompts; landed no or partial among the follow-ups that judge them; amended per
100 (mid-run amendments, not a repair rate); 1.9.0's record warnings per 100; and `ASSUMED` and
`[UNVERIFIED]` per 100. Every figure is a lower bound. No repo name is printed unless `--repo` names
one, and `--since <date>` narrows it.

The live-system check. 1.9.0 marked a test gate `⚠ may reach <system>` when the code under test
calls out and the tests fake nothing, but the check it asked for could be a look at a setting: in
the release test, the prompt on Opus 5.5 only checked that a URL setting was unset. Now the mark and
the check stand together on the gate's own line, and the check comes before any run of the suite, a
repro or a baseline included. It looks for a fake, a stub, a mock or a network block in the tests or
their setup. A URL setting, set or unset, or a copied database is none; a framework's test driver,
such as Laravel's `MAIL_MAILER=array`, still counts as a fake. The rule now starts with what
triggers it, so that a smaller model follows it more easily. In the release test it held in 3 of 3
Opus 5.5 prompts for a suite that reaches a live service, and the judge failed each of the four bad
or near-miss prompts that checked a setting alone, 3 votes of 3.

Team mode (EXPERIMENTAL). Asked to send to a session that is not on the roster, the Prompt Engineer
sends nothing and ends its turn with one question,
`"<name>" is not on the roster. Add it as a worker?`, with sending nothing as the recommended
answer; no timer answers it. Its activation runs the plugin's health check and the profile card
first, in the turn of the command itself, before any question, even with an empty request or no
goal. It no longer asks you to confirm bypass mode: the team tool reads the mode from the hook's
record and warns when it is another one. A `go` typed before the roll call has found every session
does not confirm the roster, so you are asked again. In the release test on Haiku 5.5 (CP18e), the
activation and four of the six team steps held; the off-roster question came but was not the last
line, and the prompts were recorded but never sent (see the known issues).

README is about 17.6 K and 300 lines, down from 22.4 K and 370. Its known issues moved to
KNOWN-ISSUES.md, grouped by where you meet them; README keeps a three-bullet "Before you rely on
it" box. Quick start gains "Your first prompt": the two turns and the three commonest stops with
their fixes. From this release on, each CHANGELOG entry starts with "In short".

For contributors: the report-only `live-mark` lint and the `rubric-live` judge fail a check that
rests on a setting alone, and a near-miss control, `fix-live-near-setting`, holds the setting-only
wording of 1.9.0's release test for `rubric-live` to fail. A report-only `live-effect` lint flags a
sentence that states as fact what an outside system received. The team harness
(`evals/realuse/teamrun.py`) can measure a send: its stand-in sessions take the names on the Prompt
Engineer's sheet, its owner answers the roll call but never an owner-only step, each message is
judged by its real sender, and `--p-model` runs the Prompt Engineer on Opus. The stand-in guard of
the team harness lets read-only git (`status`, `log`, `diff`, `show`, `rev-parse`) take any option
that does not write, run a program, read outside the repo or set config. It also allows the list
forms of `git remote` and `git tag`. No stand-in session inherits a `GIT_*` variable, and the
preflight stops if a team checkout has a remote. A near-miss control, `fix-live-near-unset`, holds
CP18's check of two unset settings for `rubric-live` to fail, and the harness's activation check
skips the lock's "New docs" row, which names where new docs would go, not a file read. The budgets
of `:auto`, `:history`, `:learn` and `:doctor` drop to their new loads plus 2,000 B, and the 5%
growth floors are re-measured at v1.9.0.

It includes everything in 1.9.0.

Known issue: The picture, the evidence forms and the warning on a test suite are instructions to the
model, not checks that stop a prompt, so a prompt may still lack one. The one check is a warning
about a decision that names no source. In the release test they held where tried: the live check in
3 of 3 prompts, the picture in 1 of 1. Before you paste a prompt for a screen, look for its
`LOOK FIRST` lines; before one whose tests call an outside service, look for `⚠ may reach` on its
test gate, with a check that names a fake or a block, not a setting.

Known issue: If you go back to 1.8.4 or earlier, its tools refuse a record that 1.9.0 or later
wrote, because of the version at the end of the first line: its prompt check (`doctor.py --prompt`)
reports an error, and team mode does not send that prompt. The prompt itself is unharmed, so you can
paste it. `:history`, `:next` and new prompts work as before. 1.9.0 reads 1.10.0's records.

Known issue: The generator may still try `git -C <repo>` or chain git with `cd`, and the git rule's
hook does not catch every case. It works only with the hooks on, in the turn of a prompt-writing
command, `:auto` or `:prompt-engineer` that you typed, and for one hour; the `--go` accept and a
`yes` to the send question start the hour again. Not covered: `:profile`, `:history`, `:learn`,
`:doctor` and `:help`, a Skill-tool call, and any other follow-up prompt. It checks the Bash tool
only, not Claude Code's PowerShell tool on Windows. Some shell forms and some Claude Code builds get
past it: [HOOKS.md](HOOKS.md#the-git-rule) lists them. In these cases the written rule and your
permission mode decide.

Known issue: A `--card` or archive call under a dry-run request that leaves `--dry-run` off both its
command line and its parts' flags still writes when the request came through a Skill-tool call (with
the hooks on too) or with the hooks off. Otherwise, with the hooks on, a dry-run request covers that
repo's card and archive calls for 15 minutes, from any session.

Known issue: When it profiles a repo, the generator may still search or list a folder above it,
against its instructions (1 call in 1 of 120 runs in CP15, 1 in 1 of 53 in CP16, none in 20 in CP17,
1 in the activation run of each of CP18b and CP18c (both refused by the test), none in CP18d or
CP18e; none returned a file from outside the test's own folders). Such a search reaches every folder
below it, so names of instruction files elsewhere on the drive can enter the session. Nothing is
written or sent.

Known issue: With `GENPROMPT_HOME` set, `:learn`'s write to `local-rules.md` in that home is not
pre-approved, so Claude Code asks you before it writes.

Known issue: `:profile` still finds the home with `ls -d ~`, so with `GENPROMPT_HOME` set it uses
the default home, `~/.genprompt`, not the one you set. This dates from 1.9.0 or earlier.

Known issue: A `--send` request may still end without the `Send to <name>? (yes/no)` question (1 of
2 send rows in CP15, 1.8.2's test), so the send does not happen. The 1.8.1 case, a `--send` with
neither `--wait` nor `--go` after a lock this chat already accepted, was not run: each request in
that test has one of the two. No test has run a single `--send` between real sessions since.
Workaround: if the turn stopped at the lock's open questions, as it did in CP15, answer them; if a
prompt was archived but not sent, paste it.

Known issue: When a report arrives from a session this chat did not send to, the generator does not
act on it, but it may only say so and not ask you what to do with it (1 of 2 such reports in CP15).
Since 1.9.0 it has the question to end on, word for word:
`Use this report from "<name>" here? (yes/no)`. No test has run this case since. If it does not ask,
paste the report yourself.

Known issue: With the plugin's hooks off, the turn that answers a `Send to …? (yes/no)` question
holds none of the command's permission grants, and it has to read the archived prompt before it
sends it. Outside bypass permission mode, expect Claude Code to ask you before that read, or to deny
it (`claude -p`); no release test for 1.8.2 or later runs a send with the hooks off, so this is not
measured. After such a send, the archived prompt's header still says `sent=copy`.

Known issue: Team mode stays EXPERIMENTAL, and on Haiku 5.5 the Prompt Engineer may record its
prompts for the workers without sending them, then say they were sent. In CP18e it ran
`team.py message` for each of three prompts, which only records a send, made no SendMessage call,
and wrote "All three prompts are sent."; no worker got one. Before you wait on a worker, check that
its session received the prompt, and if not, paste it. No release test has completed a team run on
Haiku 5.5: CP17, CP18c and CP18d stopped at setup on causes in the test harness, CP18e on this and
the next item, and the owner chose to ship 1.10.0 with team mode EXPERIMENTAL.

Known issue: Team mode (EXPERIMENTAL): asked to send to a session that is not on the roster, the
Prompt Engineer sends nothing and asks `"<name>" is not on the roster. Add it as a worker?`, but on
Haiku 5.5 the question may not be the last line of its reply: in CP18e a paragraph followed it (1 of
1). Read past the question before you answer it.

Known issue: Team mode (EXPERIMENTAL): on Haiku 5.5, in a repo with no contract file, the Prompt
Engineer may not plan `:onboard` first (1 of 2 team runs in 1.10.0's tests: CP18d; CP18c's did). On
a smaller model, check that the first planned prompt is `:onboard` before you say go.

Testing: CP18, the first paid test run for this release, on f753c30, FAILED (record 0a103762):
fix-live passed every vote in only 1 of its 3 prompts, and fix-faked's first prompt failed, both on
the grounding judge: a prompt said a test would pass before it had run, or stated as fact what an
outside system received. The bad prompts were caught, and the activation, archiving and `:auto`
passed; the rest was not run. The Step 4, block 4.7 and block 4.14 changes above came from it.
CP18b, the full re-test, on 8154dc9, FAILED (record 85d74ed): fix-live passed every vote in all
three prompts, fix-faked and every other case passed, and the judges failed all seven bad prompts
and near misses. Two steps failed: the Prompt Engineer's activation, when the test's guard refused a
read-only `git remote -v`, so team mode was not run; and `:history`, 0 of 2, because the shorter
utility rules had dropped the rule that the home is the one `GENPROMPT_HOME` names (`:learn`
passed). In both `:history` runs the test's deny rules refused every call to the real home, so
nothing there was read; the replies named that path, the privacy check caught it, and they stayed on
the test machine. CP18c re-tested the Prompt Engineer's activation, team mode, `:history` and
`:learn` on a0003e2, FAILED (record d77d15f): the activation and the utilities passed; team mode
failed at setup, when the test's stand-in for you left the Prompt Engineer's goal question
unanswered. CP18d re-tested team mode on 37a775f, FAILED (record 8489b9ef): the team got further
than in any earlier run, to a team sheet, the roll call and four messages sent by address, but the
test's guard refused two of the Prompt Engineer's own team commands, whose quoted titles held
brackets and commas. CP18e re-tested team mode on 25f9d18: FAILED (record ee5b416). For the first
time a team run reached every step, and two of them failed on genprompt's side, on Haiku 5.5. The
Prompt Engineer recorded its three prompts for the workers but never sent them, then said that all
three were sent; and asked to send to a session not on the roster, it sent nothing and asked its
question, but not as the last line of its reply. CP17, CP18c and CP18d had stopped earlier, at
setup, each on a cause in the test harness. A team run has never completed on Haiku 5.5, and the
owner chose to ship 1.10.0 anyway: team mode stays EXPERIMENTAL. CP18 cost $7.25 of its $14.00 cap;
CP18b to CP18e together cost $10.68 of their shared $13.00 cap. Opus 5.5 wrote the prompts for the
cases the shorter rules reach and ran the Prompt Engineer's activation; Haiku 5.5 wrote the
archiving, `:auto` and utility prompts and ran every session of the team run; a judge and fixed
scripts read each prompt. What was asked, and what came out (CP18b, with CP18c for the activation
and the utilities and CP18e for team mode):

- The live check, and what the live service received, in three prompts: passed. All 3 prompts passed
  every vote, on the live check and on grounding.
- A suite with a proper fake, left unmarked: passed. The prompt passed every vote, and its suite was
  not marked.
- `:slice`, `:redesign` on a screen, `:approve` and `:next` on the shorter rules: passed. Each of
  the 4 passed every vote; the screen's prompt had its `LOOK FIRST` lines.
- Bad prompts and near misses that the judges have to reject: each of the 7 was rejected, 3 votes of
  3.
- Real archiving on the shorter rules: passed. Haiku 5.5 archived 10 of 10 prompts, every gate
  passing.
- `:auto` picking from the compact picker: passed. Haiku 5.5 passed every check in 10 of 10 runs.
- `:history` and `:learn` on the utility core: passed. `:history` passed 2 of 2 runs and `:learn` 1
  of 1, each with `GENPROMPT_HOME` set, and the privacy check found nothing.
- The Prompt Engineer's activation, on an empty request too: passed. On Opus 5.5 every check held;
  in the team run, Haiku 5.5 ran the whole activation on an empty request in the command's own turn,
  then asked for the goal.
- Team mode, from a confirmed roster to a send and a report: failed on Haiku 5.5 in CP18e, the first
  team run to reach every step: the prompts were recorded but never sent, and the off-roster
  question was not the last line (the known issues above). The other four team steps passed.
- The cases on Haiku 5.5, which do not decide the result: not run for 1.10.0: the cap was kept for
  the gated re-tests (owner's choice).

What a pass means: each case was tried in one to three prompts, so a pass shows that the rule works
there, not how often it holds. A rule that fails one time in five could well pass. Other models are
not covered.

Not run again for 1.10.0: the picture's hand checks, a single `--send` between real sessions, the
untrusted-gates case and the hand-run checks of an installed plugin; their last results are in the
1.9.0 and 1.8.x notes. No hook changed since 1.9.0. Linux: every gate in `tools/g6.py` and hand-run
check 3 (the launcher on Linux) passed in containers on 25f9d18 (tools 941 tests, evals/lint 639).

- 2026-12-12 · .claude-plugin/, CHANGELOG.md, KNOWN-ISSUES.md, TEAM.md, tools/doctor.py,
  tools/tests/test_doctor.py, evals/realuse/run.py · Release prep: version 1.10.0, the paragraphs
  above, the Testing paragraph from CP18e (record ee5b416), CP18d (record 8489b9ef), CP18c (record
  d77d15f) and CP18b (record 85d74ed), after CP18 failed (record 0a103762) and the known issues,
  which now live in KNOWN-ISSUES.md. The budgets of `:auto`, `:history`, `:learn` and `:doctor` are
  their loads plus 2,000 B, rounded up to 500: `:auto` 26,000 → 22,500, `:history` 21,500 → 7,500,
  `:learn` 25,500 → 11,500, `:doctor` stays 7,500. Every other ceiling stays. The 5% growth floors
  are re-measured at v1.9.0 (FLOOR_BASE_REF), the last tag, since 1.9.1 was never tagged. The
  card-less extra the eval harness adds at v1.9.0 is v1.8.4's 6,233 B: derive.md, the one rule file
  a card-less run reads, has not changed since.
- 2026-12-12 · README.md, KNOWN-ISSUES.md, HOOKS.md, TEAM.md, tools/tests/test_links.py · README is
  shorter, about 17.6 K and 300 lines: the known issues move to KNOWN-ISSUES.md, grouped by area,
  with a three-bullet "Before you rely on it" box left in README; Quick start gains "Your first
  prompt", the two turns and the three commonest stops with their fixes; README asks for Python
  3.9+. The git rule's shell forms that its hook can miss move to HOOKS.md. The link test caps
  README at 18,000 B and 300 lines and the box at 700 B, and checks that KNOWN-ISSUES.md's heading
  names the plugin's version.
- 2026-12-12 · PROTOCOL.md, guide/03-blocks.md, guide/08-grammar.md, guide/blocks/ · the shared
  rules lose what a run never needs, -1,096 B on every archetype command: auto-go's rule is read
  from §8 only when local rules turn it on, and waits unless §8 was read (-242 B per command); Step
  6.3's verdict-line paragraph is shorter, the exact forms unchanged (-181 B); §4.21's wrap and
  compression bullets are shorter, and archive.py's row 21 grades the wrap (-111 B per archetype
  command); §4.0's profile row points at the card's fields (-116 B per archetype command); Step
  6.2's `landed` and `via` items are shorter (-131 B); §4.14's notes under the report block are
  shorter (-188 B per archetype command); Step 2 leaves the stack-file conditions to derive.md
  (-103 B); Step 5.2 keeps the excerpt's path and drops "generated from" (-48 B); the B→I prose
  convention leaves PROTOCOL and archive.py refuses such a label (-85 B); the root bullet leaves
  "read-only" to the shim and the write boundary (-43 B); Step 6.2's tool-row bullet is shorter
  (-56 B). A test pins every self-check row's rule where a run reads it.
- 2026-12-12 · PROTOCOL.md Step 4 · a claim about what a live or outside system received or did is
  `ASSUMED` or "may have", unless a file, log or output read shows it (+139 B per command). CP17's
  Opus grounding judge failed 2 of 3 fix-live prompts that stated as fact what the service had
  received.
- 2026-12-12 · PROTOCOL.md Step 6.2 · with no Python, the run quotes the `--where` home line,
  which now ends with the install step (+41 B per command).
- 2026-12-12 · PROTOCOL.md Step 4 · what a command or test would print, unless a file, log or output
  read shows it, is `ASSUMED`, never fact: CP18's grounding judge failed fix-faked's and fix-live's
  prompts on a test said to pass, and on notes that stated an outside effect as fact. The evidence
  rule also holds in the notes and the reply, and a report's claim is quoted as the report's. +105 B
  on every command that loads PROTOCOL.md.
- 2026-12-12 · guide/03-blocks.md §4.7, guide/02-principles.md principle 5, guide/blocks/,
  examples/worked-examples.md · the falsifying example states what a test asserts (`file:line`) and
  leaves whether it passes `ASSUMED` until it is run, on the 19 commands whose excerpt has §4.7.
- 2026-12-12 · archetypes/L-fix.md, guide/03-blocks.md §4.9, guide/blocks/ · the fix command's REPRO
  and CONSEQUENCE slots and §4.9's defect slot no longer invite an unrun result or an outside effect
  as fact.
- 2026-12-12 · guide/03-blocks.md §4.14, guide/blocks/ · the live check says a URL setting, set or
  unset, is no fake or block (CP18's fix-live run 1 checked only that two settings were unset). +15
  B on the 27 archetype commands.
- 2026-12-12 · evals/controls/fix-live-near-unset/, evals/build_cases.py, evals/realuse/teamrun.py ·
  new near-miss control `fix-live-near-unset` (rubric-live), from CP18's fix-live run 1. The
  team-mode H14 check skips the lock's "New docs" naming row (CP17 R-H14a, CP18 R-H14d).
- 2026-12-12 · commands/history.md, commands/learn.md, utilities/core.md, utilities/learn.md,
  tools/build_shims.py · `:history` and `:learn` find the genprompt home through `--where`, so
  `GENPROMPT_HOME` is honoured (CP18b found that the U5 trim lost it).
- 2026-12-12 · evals/realuse/standin_guard.py, evals/realuse/teamrun.py · the team-mode test guard
  allows the read-only list forms of `git remote` and `git tag`; sessions inherit no `GIT_*`
  variable, and the preflight stops if a team checkout has a remote (CP18b H14).
- 2026-12-12 · evals/realuse/teamrun.py, evals/lint/test_teamrun.py · the team test's stand-in owner
  now answers the Prompt Engineer's goal and queue question in its second turn, keeping the first
  turn empty so the no-goal activation is still exercised (CP18c team).
- 2026-12-12 · evals/realuse/standin_guard.py, evals/lint/test_standin_guard.py · a quoted part of a
  stand-in's command may hold any printable character but `$`, a backtick, `!` and the backslash, as
  bash reads it: CP18d's guard refused the Prompt Engineer's own `team.py queue add` titles, which
  held brackets and commas (CP18d team).
- 2026-12-12 · tools/build_shims.py, guide/blocks/picker.md, commands/auto.md · `:auto` loads a
  compact picker generated from `archetypes/README.md` (what each command is for, its command and
  letter) and a shorter empty-request paragraph: 22,649 → 20,721 B, and about 1.9 K less on every
  archetype reached through `:auto`.
- 2026-12-12 · utilities/core.md, utilities/history.md, utilities/learn.md, tools/build_shims.py ·
  `:history` and `:learn` load a 1.3 K utility core in place of the 16 K protocol: history 20,021 →
  5,354 B, learn 23,989 → 9,364 B. Their git and write rules are pinned word for word by test.
- 2026-12-12 · tools/doctor.py, utilities/doctor.md, tools/archive.py · `doctor --archive
  --outcomes`: per command and plugin version, the prompts, landed no or partial among the
  follow-ups that judge them, amended per 100, 1.9.0's record warnings per 100, and `ASSUMED` and
  `[UNVERIFIED]` per 100, each a lower bound; no repo name unless `--repo` names one; `--since
  <date>`. archive.py's copy check no longer takes a prompt written after a record as its source.
  doctor 5,289 → 5,459 B.
- 2026-12-12 · tools/doctor.py, tools/genprompt-archive, utilities/doctor.md · doctor prints a Setup
  line first (Python, git, sh, home, hooks, local rules, version) with a fix line per problem, and
  accepts `--help`; with no Python, the launcher's home line and `:doctor` name the install step;
  genprompt needs Python 3.9+ (it already did: archive.py uses `str.removeprefix`). doctor names
  the home and archive as `~/...` in every mode, `--suggest-fixes`'s backup line included.
- 2026-12-12 · utilities/prompt-engineer.md §1 · team mode (EXPERIMENTAL): the activation runs even
  with an empty request or no goal; the goal is asked for after the lock, with the card shown
  (CP17's damaged copy on Haiku ran no activation on an empty request). +101 B on
  `:prompt-engineer`.
- 2026-12-12 · evals/lint/structural.py, evals/realuse/ · report-only `live-effect` lint: a
  sentence that states as fact what an outside system received. The team harness's stand-in guard
  lets read-only git (`status`, `log`, `diff`, `show`, `rev-parse`) take any option that does not
  write, run a program, read outside the repo or set config (CP17's team run ended on two denied
  `git log` calls).
- 2026-12-12 · PROTOCOL.md Step 3, Step 4, guide/03-blocks.md §4.14, §4.22, guide/04-checklist.md
  row 8, archetypes/D-slice.md · the warning on a test suite that may reach a live system is easier
  to follow for a smaller model (CP16: Haiku 5.5 missed it in 3 of 3 prompts). The rule starts with
  its trigger, a test gate whose code calls out with no fake, and the lock's Gates line names the
  mark. The mark and the check now stand on one line, the gate's own line in the VERIFICATION block,
  where gates are written, and only when Step 4 found no fake; the separate verify-at-start line is
  gone. The check comes before any run of the suite, a repro or a baseline too. It looks for a fake,
  stub, mock or network block in the tests or their setup; a URL setting, or a copied database, is
  none (CP16's Opus prompt checked that BOOKSYNC_URL was unset). A framework's test driver, such as
  Laravel's `MAIL_MAILER=array`, still counts as a fake. Loads against 1.9.0: +122 B on each command
  with a template (`:slice` +100), +50 B on `:auto`, `:history`, `:learn` and `:profile`.
- 2026-12-12 · evals/lint/structural.py, evals/build_cases.py · the report-only `live-mark` check
  and the `rubric-live` judge fail a check that rests on a URL setting alone. The check knows the
  usual test double libraries and framework test drivers, and a denied fake ("has no fake") is none.
  A new near-miss control, `fix-live-near-setting`, holds CP16's Opus wording for `rubric-live` to
  fail.
- 2026-12-12 · utilities/prompt-engineer.md §2, guide/06-library.md §10.9, tools/team.py, TEAM.md ·
  team mode (EXPERIMENTAL): asked to send to a session that is not on the roster, the Prompt Engineer
  sends nothing and ends its turn with one direct question with numbered options:
  `"<name>" is not on the roster. Add it as a worker? 1. No, send nothing (recommended) 2. Yes: roster add, the roll call, then your go`.
  CP16 found only "tell me and I'll add it". A report from such a session keeps its own question
  (`Use this report from "<name>" here? (yes/no)`). The team tool counts the new question as the
  owner's, so no timer answers it, and TEAM.md lists it among the questions that wait for you.
- 2026-12-12 · utilities/prompt-engineer.md §1 · team mode (EXPERIMENTAL): the health check
  (`doctor.py --suite`) and the profile card run first, in the turn of the command itself, before
  any question and with no go; CP16 on Haiku 5.5 put both off until after the setup answers.
- 2026-12-12 · utilities/prompt-engineer.md §0, TEAM.md · team mode (EXPERIMENTAL): the Prompt
  Engineer no longer asks you to confirm bypass mode; `team.py init` reads it from the hook's record
  and warns when it is another mode. TEAM.md says that a `go` typed before the roll call has found
  every session does not confirm the roster, so you are asked again. With the two items above,
  `:prompt-engineer` loads 612 B more.

## 1.9.0 (2026-12-12)

`--send`, `:next --from` and team mode stay EXPERIMENTAL.

1.9.0 changes what a genprompt prompt asks of the worker chat. Before a screen is built or reshaped,
the worker shows you a picture of it and waits for your yes. Every decision in a prompt says what it
rests on. And a test suite that may reach a live outside system carries a warning, and is checked
before it first runs. Update if you use genprompt for screens, or leave workers to run on their own.
The price is that a worker stops more often: a redesign now waits for your yes on a picture, also in
an unattended run.

A picture first. When a `:redesign` or `:slice` prompt builds or reshapes a screen, it tells the
worker to show you the new screen before it touches the real one: a static page, a mock route or an
image, with real content, at desktop and phone width or the app's own sizes. A plan in words does
not count. `--unattended` does not skip this, so an overnight redesign stands still at the picture
until you answer. The approved picture is then the reference: the report names every difference
between it and the finished screen. If you bring an approved design, that design is the reference
and there is no extra stop. A module, a behaviour fix or a change your request spells out needs no
picture either. The templates of the other commands do not have this step.

Evidence for decisions and claims. Each decision that a prompt tells the worker not to reopen ends
in one of three forms: `(read: src/auth.ts:41)` for what genprompt opened in this run,
`(owner: "…")` for your own words, or
`ASSUMED: check <command, file or doc> first; if it is false, stop and report`. Any other claim
about the repo or a platform that the work rests on, and that genprompt could not check, gets the
same ASSUMED line, so it no longer reads like a fact. A worker may stop on such a line where it used
to go on. The archive tool warns about a decision with none of the three forms; it cannot tell
whether the evidence is right.

Tests that can reach a live system. A test suite can send a real mail or call a real service even
when its database is a copy. genprompt now searches the code under test for calls out, and the tests
for a fake or a block of each. If it finds a call and no fake, the prompt marks the test gate
`⚠ may reach <system>` and has the worker check before the suite first runs; if the suite can reach
the system, the worker stops and asks you. genprompt only reads code, so a call it does not find is
not marked. In the release test this held in part on Opus 5.5 (one prompt, whose check looked at a
setting, not for a fake) and not on Haiku 5.5: see the known issues.

Archive records that say more. The first line of every archived prompt now ends with the plugin
version that wrote it, and `:doctor` and `:history` count prompts per version. The archive tool also
warns about a record you could not trust later: it leaves open whether the previous prompt landed,
gives one and the same reason for at least half of its passed checks, or repeats the notes or the
check reasons of an earlier prompt word for word. A warning blocks nothing; genprompt may file the
record once more to mend it. Your older prompts stay valid.

A lighter `:auto`. It loads about 8% less instruction text than in 1.8.4, because its list of
commands no longer says things twice. The new rules make `:slice` and `:redesign` load about 4%
more; every other command with its own template stays within 2.5% of 1.8.4.

Team mode (EXPERIMENTAL). The team tool refuses to hand over a full prompt that lacks the team block
(who owns which paths, what a worker may not do), and says what to add; a short ruling on a prompt
the worker already has still passes. Units that are built at once and share names, states or a load
order carry the same agreed words. When a report comes in, the tool compares its commits and files
with the worker's paths in the same step, and nothing is built on a unit that could not be compared
or was flagged. The five-minute timer now decides only a question the Prompt Engineer classes as
technical. Every other question waits for you, and no answer means no: among them the picture of a
screen, an edit to the repo's own rules file (`CLAUDE.md` and its like) and a step that file keeps
for you, which reach a worker only with your words quoted. Your answer, and your go on the team's
sessions, count only when you typed them into the Prompt Engineer chat after the question: your
whole message, or one line of a short one. That stops an answer made up by mistake, and a timer or a
worker standing in for you. It does not stop a Prompt Engineer that sets out to forge your answer: a
prompt it schedules for itself reaches the check as yours does, and it can edit the team's event
log. So team mode now needs the plugin's hooks on: with them off, your go on the roster and your
answers cannot be recorded, and the team sends nothing. None of this has been measured in a real
run: in the release test no prompt reached a worker and no report came back (the known issues).
Expect more questions, and some prompts written twice.

For contributors: the load floors in `tools/doctor.py` are measured at v1.8.4, so your clone needs
that tag (`git fetch --tags`); without it the floor test is skipped, and in CI it fails. 1.9.0's
tools warn about a field in a record's first line that they do not know; 1.8.4's refuse it. Three
new eval cases cover the new rules: `redesign-screen`, `fix-live` and `fix-faked`, the last one a
suite that must stay unmarked. The first two also have a near miss, a sound prompt with one fault,
which shows that the judge catches that fault alone.

It includes everything in 1.8.4.

Known issue: The picture, the evidence forms and the warning on a test suite are instructions to the
model, not checks that stop a prompt, so a prompt may still lack one. The one check is a warning
about a decision that names no source. In CP16 1 of 3 slice prompts on Opus 5.5 was first judged
less grounded than its files allow, and on Haiku 5.5 3 of 3 prompts for a suite that calls out were
not marked and checked as the rule asks, so expect a miss now and then. Before you paste a prompt
for a screen, look for its `LOOK FIRST` lines; before one whose tests call an outside service, look
for `⚠ may reach` on its test gate.

Known issue: If you go back to 1.8.4, its tools refuse a record that 1.9.0 wrote, because of the
version at the end of the first line: its prompt check (`doctor.py --prompt`) reports an error, and
team mode does not send that prompt. The prompt itself is unharmed, so you can paste it. `:history`,
`:next` and new prompts work as before.

Known issue: With the plugin's hooks off, the turn that answers a `Send to …? (yes/no)` question
holds none of the command's permission grants, and it has to read the archived prompt before it
sends it. Outside bypass permission mode, expect Claude Code to ask you before that read, or to deny
it (`claude -p`); no release test for 1.8.2 or later runs a send with the hooks off, so this is not
measured. After such a send, the archived prompt's header still says `sent=copy`.

Known issue: With the hooks off, or from a Skill-tool call, a `--card` or archive call under a
dry-run request that leaves `--dry-run` off both its command line and its parts' flags still writes.
With the hooks on, a dry-run request covers that repo's card and archive calls for 15 minutes, from
any session.

Known issue: A `--send` request may still end without the `Send to <name>? (yes/no)` question (1 of
2 send rows in CP15, 1.8.2's test), so the send does not happen. The 1.8.1 case, a `--send` with
neither `--wait` nor `--go` after a lock this chat already accepted, was not run: each request in
that test has one of the two. No test has run a single `--send` between real sessions since.
Workaround: if the turn stopped at the lock's open questions, as it did in CP15, answer them; if a
prompt was archived but not sent, paste it.

Known issue: When a report arrives from a session this chat did not send to, the generator does not
act on it, but it may only say so and not ask you what to do with it (1 of 2 such reports in CP15).
1.9.0 gives it the question to end on, word for word:
`Use this report from "<name>" here? (yes/no)`. No test has run this case since. If it does not ask,
paste the report yourself.

Known issue: The generator may still try `git -C <repo>` or chain git with `cd`, and the git rule's
hook does not catch every case. It works only with the hooks on, in the turn of a prompt-writing
command, `:auto` or `:prompt-engineer` that you typed, and for one hour; the `--go` accept and a
`yes` to the send question start the hour again. Not covered: `:profile`, `:history`, `:learn`,
`:doctor` and `:help`, a Skill-tool call, and any other follow-up prompt. It checks the Bash tool
only, not Claude Code's PowerShell tool on Windows. It can miss git run by `eval`, by `find -exec`,
by a script piped into `bash`, inside `<( )` or inside `function name { … }`, and git behind a
leading `2>/dev/null`, `env -`, `exec -a` or `xargs -n 1`. Claude Code 2.1.332 did not start it for
git called by its full path, inside `bash -c` or `bash -lc`, or behind `env -C`, `env -S`,
`nice -n`, `timeout` or `sudo -D`; 2.1.341 started it for all of these but the full path, `bash -c`
and `bash -lc`. By Claude Code's changelog, 2.1.85 to 2.1.88 do not start it for git after a `cd` in
the same call or after a variable such as `GIT_DIR=x`. In these cases the written rule and your
permission mode decide.

Known issue: Team mode stays EXPERIMENTAL, and its sends and reports were not measured in a real
run. In a short run in CP16 on Haiku 5.5, 4 of 7 rows passed, but the test's stand-in sessions did
not carry the names the Prompt Engineer gave them, so no roster was confirmed, no prompt went to a
worker and no report came back. Two of the failed rows are the next two items. The rows that need a
person have never been run.

Known issue: Team mode (EXPERIMENTAL): when you ask the Prompt Engineer to send to a session that is
not on the team's roster, it refuses and sends nothing, but it may not ask you a direct question
about it. In CP16, on Haiku 5.5, it only said that it would add the session to the sheet if you told
it to (1 of 1). Tell it yourself what to do with that session.

Known issue: Team mode (EXPERIMENTAL): on Haiku 5.5 the Prompt Engineer may skip the plugin's health
check (`doctor.py --suite`) and the profile card when it starts, and run them only after the setup
questions; in a repo with no contract file it may also not plan `:onboard` first (CP16, 1 of 1 run
on Haiku 5.5). On a smaller model, run `/genprompt:doctor` yourself before you start a team.

Known issue: When it profiles a repo, the generator may still search or list a folder above it,
against its instructions (1 call in 1 of 120 runs in CP15, 1 in 1 of 53 runs in CP16; none returned
a file from outside the test's own folders). Such a search reaches every folder below it, so names
of instruction files elsewhere on the drive can enter the session. Nothing is written or sent.

Testing: CP16, the paid test run for this release, on 193eab3: passed. Two cases took two extra runs
each: the slice passed only on them, and the screen's redesign passed its first run only because a
check was ruled wrong after the result (its extra runs pass by the code alone). It cost $14.24 of
the $16.00 cap, the later team run included. Opus 5.5 wrote the prompts for the rules, and Haiku 5.5
those for `:auto` and for archiving, each for a small made-up repo; an Opus judge, fixed scripts or
both read each prompt. What was asked, and what came out:

- A picture before a screen: passed. One check reported a fault that the quoted prompt does not
  have: it missed the first of the two widths where the line broke after it. That was ruled after
  the result. The redesign of a made-up page, asked for with `--unattended`, told the worker to show
  a picture at 1440 and 390 px and to wait for a yes (3 prompts on Opus 5.5). None of the other 9
  Opus prompts and 28 Haiku 5.5 prompts that build no screen asked for one.
- A test suite that can reach a live system: passed. A suite that calls an outside service with
  nothing faked was marked, with a check before its first run (1 prompt), though that check looked
  at a setting, not for a fake or a block. The same suite with the call faked was not marked (1
  prompt), nor was any other suite. On Haiku 5.5 the same request was not marked and checked as the
  rule asks in 3 of 3 prompts (the known issue above).
- Evidence on decisions and claims: passed after a failed first run. The judge found the first slice
  prompt less grounded than its files allow, without giving a reason, and a re-check read it as
  sound; 2 of 2 more runs of the same request passed. In the 2 cases that lock decisions (4
  prompts), every decision ended in one of the three forms, each owner quote stood word for word in
  the request, and each of the 22 files and lines named as read had been opened in that run.
- The right template from the shorter `:auto`: passed on a re-run, because the first run was cut
  when the test machine went to sleep. Haiku 5.5 sent 10 of 10 requests to the right template and
  read its two files, and Opus 5.5 did the same for a new project in an empty repo (1 of 1).
- What genprompt already did before 1.9.0: passed. The 7 cases on Opus 5.5 (11 prompts) and 32
  prompts from the levels and Haiku 5.5 kept their gates, baseline, scope, stop-list and report
  line, and no dry run left `--dry-run` off (0 of 11).
- Real archiving with the new warnings: passed on a re-run, because the first run was cut when the
  test machine went to sleep. Haiku 5.5 filed 15 of 15 prompts; the new warnings came up on none of
  them.
- Bad prompts that the judges have to reject: each of the 4 was rejected.
- Team mode: a short run on Haiku 5.5 passed 4 of 7 rows, on a6648c8, where the team changes had
  landed. A team registered, but the test's stand-in sessions did not carry the names the Prompt
  Engineer gave them, so no roster was confirmed: a send to a worker and a worker's report were not
  measured. It does not count towards the release.

What a pass means: each rule was tried in one or a few prompts on Opus 5.5, so a pass shows that the
rule works there, not how often it holds. A rule that fails one time in five could well pass. Haiku
5.5 also ran the cases for a screen and for a live suite, three prompts each, as a side check that
does not decide the result: it asked for the picture in all three, and in none handled the live
suite as the rule asks. Other models are not covered. No worker ran these prompts, so the test does
not show that a worker waits for your yes or makes the check, and nothing measured whether a picture
saves redone work.

Not run again for 1.9.0: a single `--send` between real sessions, and the hand-run checks of an
installed plugin. Their last results are in the 1.8.2 notes, and the live checks of the git rule's
hook in the 1.8.4 notes. Two hooks changed since 1.8.4, for team mode only: the first keeps what you
type in the Prompt Engineer chat while a question waits for you, and the send guard also refuses a
team message with neither the team block nor a ruling's words. The automated hook tests cover both;
no live session ran them for 1.9.0. Linux: every gate in `tools/g6.py` and hand-run check 3 (the
launcher on Linux) passed in containers on 566e83b (tools 864 tests, evals/lint 587).

- 2026-12-12 · .claude-plugin/, CHANGELOG.md, README.md, TEAM.md, HOOKS.md, SECURITY.md · Release
  prep: version 1.9.0, the paragraphs above, the Testing paragraph from CP16 (record 4ce0963) and
  README's known issues. HOOKS.md says that the send guard also refuses a team message with neither
  the team block's heading nor a short ruling's words. README also says what a prompt now asks for
  (a picture, evidence, the check of a test suite) and what the first line of a record holds. Loads
  against v1.8.4: `:auto` -1,891 B (22,599), `:slice` +1,525, `:redesign` +1,551, every other
  command with a template +149 to +776.
- 2026-12-12 · README.md, TEAM.md, HOOKS.md, evals/team-handrun.md, tools/tests/test_links.py ·
  README is written for someone new to genprompt, and is about a third shorter: team mode in full
  moved to TEAM.md and the hooks in full to HOOKS.md, each with a short section and a link left in
  README, and the known issues are their own section after Guarantees, which Install links to. Moved
  text keeps its words. A new test checks that every relative link and heading link in the repo's
  Markdown resolves.
- 2026-12-12 · evals/lint/structural.py · the report-only `look-first` check reads a LOOK FIRST block's
  sizes across a wrapped line ("1440 and" / "390 px"); CP16's first screen run was misjudged on it.
- 2026-12-11 · tools/archive.py, tools/doctor.py · line 1 of an archived prompt ends with
  `plugin=<version>`, the plugin version that wrote it, so that records can be compared by release.
  The tool reads it from `.claude-plugin/plugin.json` and never from the parts file; with no usable
  `plugin.json` the field is left out. `/genprompt:doctor` counts the records per version. Older
  records stay valid. The other way round, 1.8.4 and earlier refuse a 1.9.0 record: after a rollback,
  `doctor.py --prompt` fails it and team mode does not send it. From 1.9.0 on, a trailing field that
  the tools do not know is a warning, so the next new field will not do this again.
- 2026-12-11 · tools/archive.py · three new warnings about a record that cannot be trusted later:
  `landed` (the prompt follows another, but whether that one landed is left open), `one-reason` (one
  reason fills at least half the PASS rows of the self-check) and `copied` (the grounding notes or the
  self-check reasons are word for word those of an earlier prompt, and the newest such prompt is more
  than an hour old). Each says how to mend the record, and none blocks. A batch may share its notes
  for as long as it runs, and a reuse after a gap is said once.
- 2026-12-11 · tools/doctor.py · the prompt lint warns (`decision-source`) about a line under DECISIONS
  ALREADY MADE that ends in none of §4.10's three forms: `(read: …)`, `(owner: "…")` or `ASSUMED: …`.
  Only records that name their plugin version are checked, so prompts written before the rule are not.
- 2026-12-11 · tools/archive.py · a `--send --team` record with no `sent` is refused (exit 2, nothing
  written), as a lone `--send` one has been since 1.8.3. It only warned before, so a team send could
  leave no trace in the archive.
- 2026-12-11 · tools/doctor.py · the load floors are measured at v1.8.4 (they stood at v1.7.0 for four
  releases), and feedback, prototype and sync have one for the first time. A command that loads over 5%
  more than its floor gets a warning. The budgets stay as they were, so for seven commands (design,
  feedback, profile, prompt-engineer, review, slice, upgrade) the budget's error comes first.
- 2026-12-11 · archetypes/README.md · the Index table, the list of what an archetype file holds and
  the rules PROTOCOL already states are gone: the picker names every letter and command, and the
  file name follows from them. `:auto`, `:help` and `:prompt-engineer` load 2,171 bytes less.
- 2026-12-11 · PROTOCOL.md · seven sentences that repeat a later step, the lock template, the §6
  rows or §4.27 are gone: about 600 bytes less in each command that loads it. `landed:` now takes
  its evidence from `git show HEAD:<path>`, because a plain Read shows an occupied tree's edits.
- 2026-12-11 · PROTOCOL.md Step 4, guide/03-blocks.md §4.22, guide/04-checklist.md row 8 · a test
  suite can reach a live system even when its database is a copy. The generator greps the code for
  calls out and the tests for a fake or block of each; with none found, the gate carries ⚠ and the
  worker checks before the suite first runs. `D-slice`'s verify-at-start slot names the case.
- 2026-12-11 · guide/03-blocks.md §4.32 (new), archetypes/A-redesign.md, archetypes/D-slice.md · a
  prompt that builds or reshapes a screen asks for a picture first, at desktop and phone width, and
  waits for a yes, under MODE too, because a plan in words does not show the look. In a team the yes
  is the owner's. Modules, behaviour fixes and changes the request spells out are exempt; with an
  approved design, that design is the acceptance reference.
- 2026-12-11 · PROTOCOL.md Step 5, guide/03-blocks.md §4.8, §4.9, §4.11, §4.12, §4.14 · lines that
  repeat §4.21, row 11, row 23, `J-next`'s claims rule or the block they follow are gone, to pay for
  §4.32 and §4.10.
- 2026-12-11 · guide/03-blocks.md §4.10, archetypes/E-approve.md, J-next.md, L-fix.md,
  guide/04-checklist.md row 23 · every locked decision ends in its evidence: `(read: …)` for what was
  opened this run, `(owner: "…")` for the owner's words verbatim, or `ASSUMED: check <command, file
  or doc> first; if it is false, stop and report`. A fact the generator did not check must not read
  as an instruction.
- 2026-12-11 · PROTOCOL.md Step 4, guide/04-checklist.md row 7, guide/02-principles.md · the same form
  reaches every claim about the repo or a platform, in a step, a spec or a baseline too: what was not
  checked is ASSUMED with its check, and `[UNVERIFIED]` only when nothing rests on it.
- 2026-12-11 · PROTOCOL.md Step 6, guide/06-library.md §10.5, §10.6, utilities/history.md · `landed` is
  `-` only when the prompt follows none, or the generator could not check and says so; `--replace` may mend, once, a record the tool flags; line 1
  ends with `plugin=<version>`, and `:history` counts prompts per version.
- 2026-12-11 · guide/03-blocks.md §4.21, archetypes/D-slice.md, PROTOCOL.md · the order list that every
  template already shows, and two lines that rows 18 and 20 grade, are gone to pay for these.
- 2026-12-11 · PROTOCOL.md Step 3, Step 4, archetypes/L-fix.md, guide/03-blocks.md §4.21,
  guide/04-checklist.md row 20 · ASSUMED is for what the repo cannot show: a fact that a file shows is
  read, and an assumption is marked once, where the prompt first rests on it. A read-only prompt's
  `landed:` may rest on its report. Two rules that the cuts above had taken from every run are back:
  verify-at-start comes before any work, and coverage and method are stated in place of finality.
  To pay for it, `D-slice` no longer lists three blocks' conditions twice, nor `A-redesign` one trap.
- 2026-12-11 · evals/, tools/archive.py · the graders hold that rule: rubric-grounding fails a mark on what
  a file shows, a wrong claim behind ASSUMED, and is stricter than in 1.8.4; a new report-only check
  counts the marks. live-mark, look-first and read-opened misjudge fewer prompts in both directions.
  archive.py does not ask about `landed` when the grounding notes say that it could not be checked.
- 2026-12-11 · PROTOCOL.md Standing conventions · an unexpected messaged report is relayed, and the
  turn ends in one yes/no question about using it. It can arrive before §10.8 is read.
- 2026-12-11 · tools/team.py (`message`, `sent`, new `block`), hooks/gp_hook.py, guide/03-blocks.md
  §4.28 and §4.29, utilities/prompt-engineer.md §2, guide/06-library.md §10.5, §10.6 and §10.9,
  agents/prompt-writer.md · a team prompt without its own session's team block is refused, with the
  line to add. Only a ruling may go without it, to a session that has had the block, and it says that
  its parent stands. A ruling is an E or a J with no second letter and no checkpoint or gate of its
  own, and a session back under a new ref has had no block. `team.py block` prints the block filled
  in. A worker without it does not know its lane, its neighbours or where to report.
- 2026-12-11 · tools/team.py (new `interface`), guide/03-blocks.md §4.28, utilities/prompt-engineer.md
  §2 · units that run at the same time and meet share one INTERFACE: names and states, who writes
  what, load order, shared limits. `team.py` holds the words once, `block` prints them, `message`
  refuses a prompt with other words, and the status names a worker that still has the old ones.
  Parallel slices had gone out without the names and load order they shared.
- 2026-12-11 · guide/03-blocks.md §4.28 and §4.29, utilities/prompt-engineer.md §1 and §6,
  tools/team.py (`roster add`, `verify`) · an edit to the repo's contract file, or a step that file
  keeps for the owner, goes to a worker only with the owner's words, and with the question they
  answered, because a "go" names nothing by itself. No lane may hold such a file (`CLAUDE.md`,
  `AGENTS.md`, `.claude/settings.json`, `.claude/rules/`, the Cursor and Windsurf rule files), the team
  block tells the worker, and `verify` flags a commit that changed one that those words do not name.
- 2026-12-11 · tools/team.py (`report`, `verify`, `roster`, `status`, `closeout`),
  utilities/prompt-engineer.md §3 · `team.py report` checks the commits and files in the same call
  and prints the next step. A report that could not be compared (no such head, commits nobody
  listed, a session with no lane, a change to the contract file in a commit no report names) is
  UNCHECKED: the unit stays open and releases nothing, and 1.8.4 reads it as flagged, so a rollback
  releases nothing either. The base stands until a check says ok, and every commit reported since
  then counts, so a fix cannot drop a flagged one; a flagged path is checked again whichever commits
  a later report lists. An ok on a base the Prompt Engineer moved stays on the status until a report,
  or the owner's yes to `decide ask --commit`, names the commits it skipped. The status names what is not settled, `roster lane` corrects a lane
  without a new yes, and a lane must be paths. A check that is a step of its own gets skipped, the
  more so when it flags honest units because no lane holds a path. A partial report no longer
  finishes its unit, and one report fails its unit once.
- 2026-12-12 · tools/team.py (`decide`, classes `technical`, `look` and `owner`; `message`,
  `verify`), hooks/gp_hook.py, utilities/prompt-engineer.md §3 and §8, guide/03-blocks.md §4.28 and
  §4.29, guide/06-library.md §10.9, TEAM.md, HOOKS.md · in a team the timer decides only a question
  the Prompt Engineer classes `technical`; every other question, class `none` included, waits for
  the owner, and no answer means no. The yes on a LOOK FIRST picture (§4.32) is the owner's alone,
  and so is a step only he can give: an edit to the contract file, or a report from outside the
  roster. A `technical` question that plainly names one, or whose `--source` is the contract file or
  a session off the roster, is refused with the class it needs. The owner's answer must be one he
  typed into the Prompt Engineer's chat: while a question or the roster waits for him (not during a
  pause), the hook keeps the prompts typed there in `owner-turns.jsonl`, never a worker's message, a
  task's notice or a reminder, and deletes nothing itself; `team.py` deletes the file on the first
  write that leaves nothing waiting. `decide answer` takes only his whole message, or one line of a
  short message that is no slash command and holds no report, typed after the question was recorded.
  One line answers one thing, and while two things wait it must name the one it answers (`Q-1: yes`,
  `B: go`). To a picture, contract-file or commit question, which the tool writes as yes or no, his
  yes must say yes, with no no and no condition in it ("ok but not CLAUDE.md" is not one). A prompt
  the Prompt Engineer schedules for itself reaches the hook the same way, so a Prompt Engineer that
  sets out to forge an answer can still do so, as it can by editing the event log; the check stops
  an answer made up by mistake, and a timer or a worker standing in for the owner. The owner's yes
  on the roster (`roster yes`) is taken the same way: a roster that waits for his yes, or whose yes
  lapsed, is an open question, and a yes from before a restart does not confirm the new process.
  `team.py` writes the check-in's and the timer's prompts (`handover`, `decide timer`) on one marked
  line, which the hook skips. A contract-file question names its unit and path, and `team.py` writes
  it with the options yes and no; a picture question names its unit. OWNER'S WORDS on the contract
  file or a picture count only as such an answer, quoted word for word, never a no, and only for
  that unit and that path, or that unit's last LOOK FIRST, whichever session or restart the prompt
  went to. `verify` says what a prompt quoted when it does not count. Before, five minutes of
  silence, the Prompt Engineer's own text, the owner's "no", or his yes on another unit, file or
  picture could have stood for his yes.
- 2026-12-12 · tools/team.py (`decide ask --commit`, `verify`, `fold`) · the owner's own commit
  inside a unit's range has a way out: he says it is his (`decide ask --class owner --commit <sha>`),
  and every check counts it as named. A `--base` that leaves out a commit the unit reported is an
  input error that writes nothing, not a flag on the unit. A worker that restarts keeps what its unit
  was sent, so an approved edit or a LOOK FIRST is not lost; only the team block and the interface
  words must reach the new process again.
- 2026-12-11 · tools/team.py (`sent`), tools/archive.py (`mark_sent`), guide/06-library.md §10.9 ·
  `team.py sent` writes the session's name and the flags `--send --team` into line 1 of the archived
  prompt, and §10.9 says `sent` is required there: the names, or `copy`. A model asked to write
  them forgets, and a check tied to the flag then never fires. A file held open by another process
  leaves line 1 as it was, with a warning; the send stays recorded once.
- 2026-12-11 · guide/06-library.md §10.8 item 10 and §10.9 item 5 · a report from a session this
  chat did not send to ends the turn in a direct question, given word for word. In CP15 the
  generator asked in one of two cases and only relayed the report in the other.
- 2026-12-11 · evals/realuse (standin_guard.py, teamrun.py) · the test side of CP15's findings, so
  that the next paid team run measures the product: the stand-in guard allows `team.py --help` and,
  for every generator, the lone `cd "<repo>"` that genprompt's hook asks for; the judges of an
  unexpected report want §10.8 item 10's words as the last line, and the others accept a direct
  question without a question mark; P-D5 answers its lock's questions; a row whose premise
  failed is not run; Part T stops when no team was registered.

## 1.8.4 (2026-12-11)

`--send`, `:next --from` and team mode stay EXPERIMENTAL.

1.8.4 is a small release, like 1.8.3. It makes the git rule's hook read a command line much more as
the shell does, and it closes a gap in the archive tool's check of team names. No instruction that
the model reads has changed.

The hook reads more of what the shell runs. It now finds `git -C`, or git with `cd`, inside a loop,
an `if` or a `{ }` group, after `!`, across a backslash line break, and behind `nice`, `sudo`,
`timeout` or `env -S` with options that take a value: `for d in a b; do git -C $d status; done`, for
example. `sudo -D` and `sudo -R` count as a change of folder. As before, it can refuse only a call
that Claude Code passes to it. In 1.8.4's live check, Claude Code 2.1.341 passed all of these;
2.1.332 passed the loop, `if`, group, `!` and line break forms, but none behind `nice`, `sudo`,
`timeout` or `env -S` (the known issue below).

The hook refuses less by mistake. 1.8.3 could refuse a plain git call because a comment beside it
quoted a forbidden form in backticks. Comments are now read as text, as the shell reads them, but
for one rare case after a `((`.

In team mode, the archive tool also refuses a record that names a session twice, or that ends a name
with a comma. Before, both were filed. Nothing is filed now, and the generator is told what to
correct. A team record with no `sent` at all still only gets a warning, as in 1.8.3.

For contributors: `git_refused` reads arithmetic, `(( ))` beside nested subshells, comments, line
continuations, shell keywords and quoted `$( )` much as sh does. It judges a nested text once, reads
20 levels in full, and past that refuses any sign of git with a change of folder, so a deep nest no
longer crashes the hook; one of 30 KB or more still takes a second or more.

It includes everything in 1.8.3.

Known issue: 1.8.4 had no full paid test run, and neither had 1.8.3. Every CP15 figure in this list
is from 1.8.2's run, made before the later changes to the git rule's hook and to the archive tool's
`--send` check.

Known issue: With the plugin's hooks off, the turn that answers a `Send to …? (yes/no)` question
holds none of the command's permission grants, and it has to read the archived prompt before it
sends it. Outside bypass permission mode, expect Claude Code to ask you before that read, or to deny
it (`claude -p`); no release test for 1.8.2 or later runs a send with the hooks off, so this is not
measured. After such a send, the archived prompt's header still says `sent=copy`.

Known issue: With the hooks off, or from a Skill-tool call, a `--card` or archive call under a
dry-run request that leaves `--dry-run` off both its command line and its parts' flags still writes.
With the hooks on, a dry-run request covers that repo's card and archive calls for 15 minutes, from
any session.

Known issue: A `--send` request may still end without the `Send to <name>? (yes/no)` question (1 of
2 send rows in CP15), so the send does not happen. The 1.8.1 case, a `--send` with neither `--wait`
nor `--go` after a lock this chat already accepted, was not run: each request in the test has one of
the two. Workaround: if the turn stopped at the lock's open questions, as it did in CP15, answer
them; if a prompt was archived but not sent, paste it.

Known issue: When a report arrives from a session this chat did not send to, the generator does not
act on it, but it may only say so and not ask you what to do with it (1 of 2 such reports in CP15).

Known issue: The generator may still try `git -C <repo>` or chain git with `cd`, and the git rule's
hook does not catch every case. It works only with the hooks on, in the turn of a prompt-writing
command, `:auto` or `:prompt-engineer` that you typed, and for one hour; the `--go` accept and a
`yes` to the send question start the hour again. Not covered: `:profile`, `:history`, `:learn`,
`:doctor` and `:help`, a Skill-tool call, and any other follow-up prompt. It checks the Bash tool
only, not Claude Code's PowerShell tool on Windows. It can miss git run by `eval`, by `find -exec`,
by a script piped into `bash`, inside `<( )` or inside `function name { … }`, and git behind a
leading `2>/dev/null`, `env -`, `exec -a` or `xargs -n 1`. Claude Code 2.1.332 did not start it for
git called by its full path, inside `bash -c` or `bash -lc`, or behind `env -C`, `env -S`,
`nice -n`, `timeout` or `sudo -D`; 2.1.341 started it for all of these but the full path, `bash -c`
and `bash -lc`. By Claude Code's changelog, 2.1.85 to 2.1.88 do not start it for git after a `cd` in
the same call or after a variable such as `GIT_DIR=x`. In these cases the written rule and your
permission mode decide.

Known issue: Team mode stays EXPERIMENTAL: its real-use test stopped after 9 of 17 automated rows in
CP15 (the test's own guard refused a harmless call, and no team was registered), with 3 passed and 6
failed, and the rows that need a person have not been run.

Known issue: When it profiles a repo, the generator may still search or list a folder above it,
against its instructions (1 call in 1 of 120 runs in CP15; none returned a file from outside the
test's own folders). Such a search reaches every folder below it, so names of instruction files
elsewhere on the drive can enter the session. Nothing is written or sent.

Testing: 1.8.4 had no full paid test run, and neither had 1.8.3. The last one was 1.8.2's, CP15, and
its results are in the 1.8.2 notes. Since 1.8.3, of the files a session runs or reads, two changed:
the git rule's hook (`hooks/gp_hook.py`) and the archive tool (`tools/archive.py`). No command,
template or guide file changed. What 1.8.4 rests on: the automated tests (`tools/tests`,
`evals/lint`), which CI runs on Windows and Linux, and a Linux check in containers. The rule was
also replayed offline over about 84,600 different Bash calls recorded in the maintainer's own Claude
Code sessions, and its verdicts compared with 1.8.2's: it let through none that 1.8.2 refused, and
each call it newly refused has a form the rule forbids. Live check of the hook: 5 live sessions on
Claude Code 2.1.332 and 2 on 2.1.341, the VS Code extension's version, on Windows with Git Bash
($0.05 in all), typed 19 forms of the refused git call. On 2.1.332 the hook refused 11 of them;
Claude Code did not start it for git called by its full path, inside `bash -c` or `bash -lc`, or
behind `env -C`, `env -S`, `nice -n`, `timeout` or `sudo -D`. On 2.1.341 the hook refused 16; Claude
Code did not start it for the full path, `bash -c` and `bash -lc`. Plain git calls ran on both.
Linux: every gate in `tools/g6.py` and hand-run check 3 (the launcher on Linux) passed on ae1c7e0
(tools 725 tests, evals/lint 564).

- 2026-12-11 · .claude-plugin/, CHANGELOG.md, README.md, SECURITY.md · Release prep: version 1.8.4.
  README and SECURITY.md name the forms the git rule's hook now reads, and `sudo -D` and `sudo -R`
  as a change of folder. Loads: all 34 commands as in 1.8.2 and 1.8.3.

- 2026-12-11 · hooks/gp_hook.py, tools/tests/test_hooks.py · The git rule reads more of what the
  shell runs. Now refused: `git -C`, or a `cd` with a git, inside a loop, a conditional or a `{ }`
  group or after `!` (`for d in a b; do git -C $d status; done`), across a backslash line break,
  after `nice`, `sudo` or `timeout` with options that take a value, through `env -S`, and in
  `"it's $(…)"`; also `sudo -D`, `--chdir`, `-R` and `--chroot` before git. No longer refused: a
  plain git call whose comment quotes a refused form. One rare case is left, a comment after a `((`
  that is not arithmetic, because bash may still read it as code. `(( ))`, `$(( ))` and nested
  subshells are read as sh reads them, so a `<<` in arithmetic is no heredoc. A deep nest of
  ordinary size no longer crashes the hook or runs past its time limit: a text is judged once, and
  past 20 levels any sign of git with a change of folder is refused (the maintainer's recorded calls
  nest at most 3). One nest of 30 KB or more still takes a second or more, and one of 200 KB or more
  can still pass the limit; the call then runs. Not read, among others: `eval`, `<( )`,
  `function f { … }`, `env -`, `exec -a`, `xargs -n 1`, joined short options (`sudo -Eu x`) and a
  leading `2>/dev/null`. No command's load moves.

- 2026-12-07 · tools/archive.py, tools/tests/test_archive.py · With `--send --team`, a `sent` list
  in which a name ends in a comma (`A, B,` or `A,, B`) or the same name stands twice is refused
  (exit 2, nothing written) on a plain run, `--dry-run` and `--replace`, and the message names the
  cause. Why: the list records which sessions got the prompt, each once. The same name is the exact
  same text; a comma inside a name is still accepted, and old archived headers still read clean. No
  command's load moves.

## 1.8.3 (2026-12-11)

`--send`, `:next --from` and team mode stay EXPERIMENTAL.

1.8.3 is a small release. It makes the git rule's hook, new in 1.8.2, read more and clean up after
itself, and it makes the archive tool stricter about `--send`. No instruction that the model reads
has changed.

The hook reads more ways to write the same git call: `git -C`, or git with `cd`, inside backticks or
a quoted `$( )`, inside a shell's `-c` with other options, such as `bash -lc`, and after
`env -C <dir>`. It can refuse only a call that Claude Code passes to it. In 1.8.3's live check,
Claude Code 2.1.332 and 2.1.341 both passed the backtick and `$( )` forms, only 2.1.341 passed
`env -C`, and neither passed `bash -lc` (the known issue below).

The hook's marker now has an end. While a prompt-writing command, `:auto` or `:prompt-engineer`
runs, the hook keeps a small file in `~/.genprompt/tmp/turn/`. In 1.8.2 that file stayed for good
when a session ended before your next prompt. Now a marker older than one hour counts as ended, and
the next such command you type, in any session, deletes the old ones. A turn that runs longer than
an hour loses the check; your `--go` or your `yes` to the send question starts the hour again. And
if `GENPROMPT_HOME` is set to a form the shell cannot resolve (such as `~otheruser/...`), a plain
prompt now ends the rule there too. On such a home every prompt starts Python.

The archive tool refuses more wrong `--send` records. The record of a prompt to be sent must say
`sent=copy` until the send has happened, because the hook writes the session's name only over that
word. Before, a record without it could be filed, and a send made after that never showed in the
archive; it happened to the one prompt sent in 1.8.2's test. Now nothing is filed and the generator
is told what to correct, on a dry run too. Team mode is the exception: a team record with no `sent`
at all still only gets a warning, and each name in it must be a plain session name.

For contributors: the template width test caps a filled `<…>` or `[INSERT …]` at three lines and
measures the text a conditional emits. The `next-series` case keeps the record of its seeded files
outside the case's home, and the seed runs only in a scratch home. Two test files that skipped more
than half their tests when run as a script now run them all, and a test guards every test file. More
of the stand-in guard's and the git rule's edge cases are pinned.

It includes everything in 1.8.2.

Known issue: 1.8.3 had no full paid test run. Every CP15 figure in this list is from 1.8.2's run,
made before 1.8.3's changes to the git rule's hook and to the archive tool's `--send` check.

Known issue: With the plugin's hooks off, the turn that answers a `Send to …? (yes/no)` question
holds none of the command's permission grants, and it has to read the archived prompt before it
sends it. Outside bypass permission mode, expect Claude Code to ask you before that read, or to deny
it (`claude -p`); no release test for 1.8.2 or 1.8.3 runs a send with the hooks off, so this is not
measured. After such a send, the archived prompt's header still says `sent=copy`.

Known issue: With the hooks off, or from a Skill-tool call, a `--card` or archive call under a
dry-run request that leaves `--dry-run` off both its command line and its parts' flags still writes.
With the hooks on, a dry-run request covers that repo's card and archive calls for 15 minutes, from
any session.

Known issue: A `--send` request may still end without the `Send to <name>? (yes/no)` question (1 of
2 send rows in CP15), so the send does not happen. The 1.8.1 case, a `--send` with neither `--wait`
nor `--go` after a lock this chat already accepted, was not run: each request in the test has one of
the two. Workaround: if the turn stopped at the lock's open questions, as it did in CP15, answer
them; if a prompt was archived but not sent, paste it.

Known issue: When a report arrives from a session this chat did not send to, the generator does not
act on it, but it may only say so and not ask you what to do with it (1 of 2 such reports in CP15).

Known issue: The generator may still try `git -C <repo>` or chain git with `cd`, and the git rule's
hook does not catch every case. It works only with the hooks on, in the turn of a prompt-writing
command, `:auto` or `:prompt-engineer` that you typed, and for one hour; the `--go` accept and a
`yes` to the send question start the hour again. Not covered: `:profile`, `:history`, `:learn`,
`:doctor` and `:help`, a Skill-tool call, and any other follow-up prompt. It checks the Bash tool
only, not Claude Code's PowerShell tool on Windows, and it can miss git inside a loop, an `if` or
`eval`. Claude Code 2.1.332 did not start it for git called by its full path, inside `bash -c` or
`bash -lc`, or behind `env -C`; 2.1.341 started it for `env -C`, but not for the others. By Claude
Code's changelog, 2.1.85 to 2.1.88 do not start it for git after a `cd` in the same call or after a
variable such as `GIT_DIR=x`. In these cases the written rule and your permission mode decide. It
can also refuse a plain git call whose comment quotes a forbidden form in backticks.

Known issue: Team mode stays EXPERIMENTAL: its real-use test stopped after 9 of 17 automated rows in
CP15 (the test's own guard refused a harmless call, and no team was registered), with 3 passed and 6
failed, and the rows that need a person have not been run.

Known issue: When it profiles a repo, the generator may still search or list a folder above it,
against its instructions (1 call in 1 of 120 runs in CP15; none returned a file from outside the
test's own folders). Such a search reaches every folder below it, so names of instruction files
elsewhere on the drive can enter the session. Nothing is written or sent.

Testing: 1.8.3 had no full paid test run. 1.8.2's was CP15, and its results are in the 1.8.2 notes.
Since then, of the files a session runs or reads, three changed: the git rule's hook
(`hooks/gp_hook.py`, `hooks/run.sh`) and the archive tool (`tools/archive.py`), plus the description
line of `hooks/hooks.json`. No command, template or guide file changed. What 1.8.3 rests on: the
automated tests (`tools/tests`, `evals/lint`), which CI runs on Windows and Linux, and a Linux check
in containers. Live probe of the hook: 2 live runs on Claude Code 2.1.332 and 1 on 2.1.341, the VS
Code extension's version, on Windows with Git Bash ($0.03 in all), tried 9 ways to write a git call
the rule forbids. On 2.1.332 the hook started and refused 5; Claude Code did not start it for git
called by its full path, inside `bash -c` or `bash -lc`, or behind `env -C`. On 2.1.341 the hook
started for `env -C` too and refused 6. Linux: every gate in `tools/g6.py` and hand-run check 3 (the
launcher on Linux) passed on f09aa1f (tools 714 tests, evals/lint 564).

- 2026-12-11 · .claude-plugin/, CHANGELOG.md, README.md, SECURITY.md, CONTRIBUTING.md,
  hooks/hooks.json · Release prep: version 1.8.3. README and SECURITY.md say how long the git rule's
  marker lives, who deletes it and which forms the hook reads. They, CONTRIBUTING.md and
  hooks.json's description say that every prompt starts Python on a home the shell cannot resolve;
  no hook entry changes. Loads: all 34 commands as in 1.8.2.

- 2026-12-11 · hooks/gp_hook.py, tools/tests/test_hooks.py · The turn marker has an end of life.
  Past 3600 s by its file time, or more than that ahead of the clock, it is ignored and deleted at
  that session's next git call, before team.py loads, and each typed command that writes a marker
  also deletes the expired ones in tmp/turn. The `yes` to the send question restarts the age. A
  tmp/turn that is itself a link is never swept, and a marker that cannot be read or deleted counts
  as expired, so the rule fails open. Why: 1.8.2 left the marker of a session that ended inside its
  turn, or of a `claude -p` run, for good. No command's load moves.

- 2026-12-11 · evals/lint/test_realuse.py, evals/lint/test_standin_guard.py,
  evals/realuse/standin_guard.py · Eval harness: more denied `--format` forms and the edges of the
  git rule's deny are pinned (text after the deny counts as output; a denied call that names
  archive.py is a denied archive call). The stand-in guard's comments name the quoted `|` exception.
  No guard code changes.

- 2026-12-07 · hooks/run.sh, tools/tests/test_hooks.py · With a `GENPROMPT_HOME` the shell cannot
  resolve, a plain prompt goes on to Python, which deletes the turn marker; in 1.8.2 it stayed, and
  the git rule outlived its turn. Every prompt starts the interpreter on such a home. On any other
  home a plain prompt still starts none. No command's load moves.

- 2026-12-06 · hooks/gp_hook.py · The git rule's hook also refuses, when the call reaches it: git in
  a shell's `-c` with other options (`bash -lc`, `sh -lc`; `bash -l -c` was read already),
  `env -C <dir>` or `env --chdir=<dir>` before git, git in backticks, and git in backticks or `$( )`
  inside double quotes (single quotes stay literal), plus git by its full path (`/usr/bin/git`,
  `/mingw64/bin/git`, `…/git.exe`, already refused since 1.8.2, now pinned). `bash script.sh -c …`
  is a script's argument, no longer read as a shell's `-c`. A comment's backticks are read as a
  command too, so a plain git call that quotes `git -C` in one is refused. The `if` filter is
  unchanged: on Claude Code 2.1.332 a call that starts with a full git path, `bash -c`, `bash -lc`
  or `env -C` did not start the hook, and on 2.1.341 only the first three did not. No command's load
  moves.

- 2026-12-06 · tools/archive.py · Parts whose flags hold `--send` but not `--team` are refused (exit
  2, nothing written) unless `sent` is `copy`: a session name, any other value and a missing `sent`
  alike, on a plain run, `--dry-run` and `--replace`, not only with a `send_request`. Why: §10.8
  item 5, only the hook writes a name, after the yes and the send, and it needs `sent=copy` in the
  header; without it the hook skips without a word and the archive never shows the send. With
  `--send --team`, `sent` is `copy` or bare session names joined by ", " (§10.9 item 4); a `[ref]`,
  an empty name before or between names and a double space are refused, and a missing one stays a
  lint WARN. doctor's reader side is unchanged, so old headers that name a session still read clean.
  No command's load moves.

- 2026-12-06 · tools/tests/test_protocol_rules.py · The template width test lets a filled `<…>`,
  `[INSERT …]` or `[generator: …]` cover at most 3 lines, so a stray `<` with a `>` further on no
  longer hides real lines from it, and counts a `<…>` conditional that holds a quoted text as its
  longest quoted text, which is what a run emits. Every template still fits 100 characters. Test
  only.

- 2026-12-06 · evals/fixtures/series-root/seed.py, evals/lint/structural.py, evals/README.md · Eval
  case next-series: the record of the seeded files' digests lies beside the case's home, never
  inside it, where the run under test could rewrite it to hide its own writes. As the record goes to
  the home's parent, the seed refuses a home that is neither named `home` nor below the temp folder.

- 2026-12-06 · evals/lint/test_structural.py, evals/lint/test_realuse.py · Both files had their
  `unittest.main()` call in the middle, so run as a script they skipped the tests after it (30 of 88
  and 71 of 146 ran). It is now each file's last statement, and a test checks every test file for
  that. `unittest discover`, which CI and `tools/g6.py` use, always ran them all.

## 1.8.2 (2026-12-11)

`--send`, `:next --from` and team mode stay EXPERIMENTAL.

The rule for finding instruction files above your repo now names exact paths. When genprompt
profiles a repo, it checks each folder above it for `CLAUDE.md`, `AGENTS.md`, `.claude/CLAUDE.md`
and `CLAUDE.local.md`. The 1.8.1 rule allowed a file search there, and Claude Code's search goes
into every subfolder. In one of 1.8.1's release test runs, a search started at the drive root
returned the paths of 100 such files from across the drive; that run used none of them. The rule now
is to read those four paths in each folder, stop before your home folder if the repo is inside it,
and never search or list a folder above the repo. It is an instruction to the generator; no check
enforces it.

A new hook holds the git rule while a command you typed runs: any of the 27 prompt-writing commands,
`:auto` or `:prompt-engineer`. genprompt runs git as plain `git <verb>` in your repo, after a lone
`cd "<repo>"` when it needs one, because Claude Code's default permission mode asks about or refuses
most other forms. Until now only the instructions said so, and in 1.8.1's release tests the
generator still tried `git -C` in 3 of the 4 runs opened in the repo itself. The hook refuses
`git -C`, `--git-dir`, `--work-tree`, `GIT_DIR`, `GIT_WORK_TREE`, and git and `cd` in one call, and
answers with the form to use. Your other git work is not checked: outside such a turn the hook looks
once for its marker file and exits. If Python is missing or the check crashes, the call runs. Use
Claude Code 2.1.89 or later for it to see git inside a chain of commands. README's "The git rule"
and SECURITY.md have the details.

`--send` now has one way to say yes. The rule is to archive the prompt first, then always ask
`Send to <name>? (yes/no)`; only a plain `yes` sends. Accepting the TARGET LOCK or typing `--go`
confirms the facts, never the send. In 1.8.1 a `--send` after a lock you had already accepted could
end on a made-up reply command instead of the question, so nothing was sent. The archive tool also
refuses to file a prompt as sent while the send still waits for your yes.

Dry runs: the instructions now say that every archive call of a `--dry-run` request keeps
`--dry-run`, retries included. They also say what a dry run does write: staging files under
`~/.genprompt/tmp/`, and no archive file, history row or profile card. Where the Write tool is off,
it prints the card instead.

`/genprompt:feedback` is told to quote the evidence you paste: a failing test's name and its log
line go into the prompt word for word, labelled `reported, not confirmed`. Before, it could leave
them out because they were not in the repo. A secret in a pasted log is named, never quoted.

For contributors: in the real-session test driver (`teamrun`), a send row types `yes` after the
accept, each stand-in session is told its repo folder, and the generator has had a turn before
another session messages it. The stand-in guard runs an exact Read of the four instruction files
above the test folder, `git symbolic-ref HEAD`, and a `git log --format` whose whole option is
quoted or that holds a `|` in single quotes; a search or listing above the test folder stays
refused, and so does a path that climbs out of the real home with `..`. `teamrun` masks the real
home in what it prints and in results.json. A call that the git rule refused counts as never run.
The `next-series` eval case has its series' first prompt in the case's own archive. One test that
could fail on a loaded machine now waits longer.

It includes everything in 1.8.1.

Known issue: With the plugin's hooks off, the turn that answers a `Send to …? (yes/no)` question
holds none of the command's permission grants, and it has to read the archived prompt before it
sends it. Outside bypass permission mode, expect Claude Code to ask you before that read, or to deny
it (`claude -p`); no release test for 1.8.2 runs a send with the hooks off, so this is not measured.
After such a send, the archived prompt's header still says `sent=copy`.

Known issue: With the hooks off, or from a Skill-tool call, a `--card` or archive call under a
dry-run request that leaves `--dry-run` off both its command line and its parts' flags still writes.
With the hooks on, a dry-run request covers that repo's card and archive calls for 15 minutes, from
any session.

Known issue: A `--send` request may still end without the `Send to <name>? (yes/no)` question (1 of
2 send rows in CP15), so the send does not happen. The 1.8.1 case, a `--send` with neither `--wait`
nor `--go` after a lock this chat already accepted, was not run: each request in the test has one of
the two. Workaround: if the turn stopped at the lock's open questions, as it did in CP15, answer
them; if a prompt was archived but not sent, paste it.

Known issue: If the generator leaves the `sent` field out of a `--send` record, the archive tool
only warns, and the archive then never shows that the prompt was sent (1 of 1 send in CP15). The
prompt itself goes to the session you named, after the question and your `yes`.

Known issue: When a report arrives from a session this chat did not send to, the generator does not
act on it, but it may only say so and not ask you what to do with it (1 of 2 such reports in CP15).

Known issue: The generator may still try `git -C <repo>` or chain git with `cd`, and the git rule's
hook, new in 1.8.2, does not catch every case. It works only with the hooks on, in the turn of a
prompt-writing command, `:auto` or `:prompt-engineer` that you typed. Not covered: `:profile`,
`:history`, `:learn`, `:doctor` and `:help`, a Skill-tool call, and a follow-up prompt other than
the `--go` accept or a `yes` to the send question. It checks the Bash tool only, not Claude Code's
PowerShell tool on Windows, and it can miss git inside a loop, an `if`, `"$( )"`, backticks or
`eval`. Claude Code 2.1.332 did not start it for git called by its full path or inside `bash -c`; by
Claude Code's changelog, 2.1.85 to 2.1.88 do not start it for git after a `cd` in the same call or
after a variable such as `GIT_DIR=x`. In these cases the written rule and your permission mode
decide, as in 1.8.1.

Known issue: The git rule's marker, a small file (the session id, the command's name and the time)
at `tmp/turn/<session id>` in your genprompt home, stays on disk when a session ends before your
next prompt, and after a `claude -p` run. Nothing cleans it up; you can delete it. If
`GENPROMPT_HOME` is set to a form the shell cannot resolve (such as `~otheruser/...`), a plain
prompt does not remove it either, so the git rule stays on for the rest of that session.

Known issue: Team mode stays EXPERIMENTAL: its real-use test stopped after 9 of 17 automated rows in
CP15 (the test's own guard refused a harmless call, and no team was registered), with 3 passed and 6
failed, and the rows that need a person have not been run.

Known issue: When it profiles a repo, the generator may still search or list a folder above it,
against its instructions (1 call in 1 of 120 runs in CP15; none returned a file from outside the
test's own folders). Such a search reaches every folder below it, so names of instruction files
elsewhere on the drive can enter the session. Nothing is written or sent.

Testing: CP15, the paid test run for this release, on a8698d8: passed, with two of its checks
passing only on a re-run; the 4 `--send` rows that count all failed and the team mode test was
stopped, and those two parts do not gate the release (all below). $19.45 booked of the $25.50 cap.
Load: All four load levels passed (15 runs each), and every card-fresh median is within its budget.
The third level ran twice, because one of its first 15 runs was cut off by the test's own $0.08
budget before it could file its prompt, so that first run of the level failed. The one re-run
passed, under a rule made after that result. No dry run left `--dry-run` off a card or archive call
(30 dry runs), and one search above the repo was counted in 120 runs (the known issue above). The
privacy check found nothing in any load step. The generator still tried a git form that the rule
forbids in 23 of the 75 load runs (24 calls), and the git rule's hook refused each one. Quality: All
12 gated cases passed on their first run. Of the cases that do not gate the release, feedback, sync
and prototype passed, and next-series failed its series check (2 of 3 judge votes; the prompt does
not say that the rest of the series' first prompt still stands). Each of the 4 negative controls was
caught. `--send` between real sessions (Part P): of the 8 automated rows, 4 failed and 4 count as
not run; none passed (a ninth row needs a person and was not run). P-D1a failed on two refused
calls: a `git -C`, which the git rule's hook refused, and then the lone `cd` that the hook asks for,
which the test's own guard does not know. So P-D1, P-D2i and P-D2iii were not run. In P-D4 the
prompt was sent after the question and a yes, but the archive did not record the send. In P-D5 the
turn stopped at the lock's open questions, and nothing was sent. In P-D6a an unexpected report was
refused, but the owner was not asked about it. P-D6b counts as not run, because it needs P-D5's
send; its report was unexpected for the same reason, and there the generator did ask which session
had sent it. The exact case that failed in 1.8.1, a `--send` request with neither `--wait` nor
`--go` after an accepted lock, was not run: every `--send` request in the test has one of the two.
Team mode (Part T): stopped after 9 of 17 automated rows (no team had been registered, because the
test's guard refused a harmless `team.py --help` call and the session then took `team.py` as
blocked); 3 of those rows passed and 6 failed. The run says little about team mode, which stays
EXPERIMENTAL (the known issue above). Hand-run checks: checks 1 (the installed plugin from a local
beta marketplace: a fresh 1.8.1 install, an update to 1.8.2 and a fresh 1.8.2 install, then a clean
uninstall), 2 (default permission mode: no Python 3 on PATH; the lock, then `--go`; the prompt
engineer's load) and 5 (the VS Code extension's own claude.exe 2.1.341) passed as automated
approximations, not hand runs, for $0.28; check 4 was not run (Git Bash sits at a fixed path on the
only Windows PC); check 6, behaviour at scale, comes from the load levels. Check 1 ran twice: its
first run stopped when the released 1.8.1 searched from the drive root, and the uninstall left out
one field that Claude Code 2.1.332 drops from its plugin list; the re-run passed, under rules made
after that result. `git -C` was tried in 1 of the 4 runs opened in the repo, the one without Python,
where the git rule's hook lets every call through; Claude Code's permission mode refused it. A probe
on that claude.exe saw the git rule's hook refuse `git -C` and git chained with `cd`, as on 2.1.332.
Linux: every gate in `tools/g6.py` and hand-run check 3 (the launcher on Linux) passed in containers
on e6e3f74 (tools 703 tests, evals/lint 559).

- 2026-12-11 · .claude-plugin/, CHANGELOG.md, README.md, SECURITY.md · Release prep: version 1.8.2
  on the candidate a8698d8: the paragraphs above, the Testing paragraph from CP15 (record 3cb926a)
  and README's known issues for 1.8.2. README and SECURITY.md also say what the git rule's hook does
  not see (five commands, the PowerShell tool and, by Claude Code's changelog, a git after a
  variable before 2.1.89) and when the marker outlives its turn. Loads against v1.8.1: +47 B on 30
  commands, help +27 B, profile +251 B (53,673), feedback +370 B (38,506), `doctor` unchanged; auto
  is 24,490 B. No rule, command, hook or tools/ file differs from the candidate.

- 2026-12-11 · evals/lint/test_standin_guard.py, evals/lint/test_teamrun.py · Eval harness tests:
  the sandboxes of four tests are built from the temp folder's resolved path. GitHub's Windows
  runner names that folder in the short 8.3 form (RUNNER~1), and the stand-in guard allows a Read
  above the work folder only by the file's true path, so the four failed there. The guard is
  unchanged.

- 2026-12-07 · evals/realuse/run.py, evals/lint/test_realuse.py · Eval harness: the real-use probe
  books a Bash call that genprompt's own git rule denied as not run, so its check for calls outside
  the work folder no longer flags one that never ran. Only an error whose whole text is the hook
  prefix and the rule's reason, for a command the rule refuses; any other result still counts as
  run. No command's load moves.

- 2026-12-07 · evals/realuse/standin_guard.py, evals/lint/test_standin_guard.py · Eval harness: the
  stand-in guard runs `git log` and `git show` with the whole `--format` token in quotes, and with a
  `|` inside a single-quoted format. CP14's Part T stopped partly on unquoted formats, and the guard
  refused these correct forms of them too. An unquoted `|` is a pipe and stays denied; so does a `|`
  in double quotes, on purpose, though git accepts it.

- 2026-12-07 · hooks/run.sh, tools/tests/test_hooks.py, tools/tests/test_team.py · The git rule's
  shell path clears its ME and ANY variables before it reads them. With either exported in the
  user's environment, a turn marker present and no working Python, a git call was refused instead of
  let through (found in review, never released). The send guard still fails closed. The guard
  reader's retry test waits 30 s, not the hook's 0.1 s, which a loaded machine could miss. No
  command's load moves.

- 2026-12-06 · PROTOCOL.md (Step 6) · Under a `--dry-run` request every archive call, retries
  too, keeps `--dry-run`; "A real run then runs it without `--dry-run` to archive." CP14 L1r
  investigate r2: after "I'll rewrap it and re-run the dry run", call 4 dropped `--dry-run`
  (the parts' flags refused it), reading "first … Then run it without" as a retry's order.
  auto +35 B (24,490, +3.96% of v1.7.0, 244 B under 5%).

- 2026-12-06 · guide/08-grammar.md, README.md, guide/01-target-profile.md §2.0 step 7 · A dry
  run writes only staging files under `~/.genprompt/tmp/` (the card and archive parts, the
  hook's request record): no archive file, no shard row, no profile card. The grammar row
  said "write nothing" (CP14 audit). With no Write tool, a dry run prints the card and the
  lock's card slot says `card not written (--dry-run)`. derive.md drops two clauses the tool's
  line already says, to stay under its 6,000 B cap. help +33 B (22,029, +3.64% of v1.7.0);
  profile -13 B; auto unchanged.

- 2026-12-06 · guide/01-target-profile.md §2.0 step 2 and §2.1 (and so guide/blocks/derive.md) · The
  ancestor scan Reads `CLAUDE.md`, `AGENTS.md`, `.claude/CLAUDE.md` and `CLAUDE.local.md` by exact
  path in each directory up to the drive root, stopping below the home for a root under it; never a
  Glob, Grep or `ls` from an ancestor. Claude Code's Glob is recursive, so one at the drive root can
  list every such file on the drive. CP14's audit case ran the scan as Globs of the home, the users
  folder and the drive root; hand-run check 5 ran them at C:/tmp and the drive root (they timed out,
  with no names); and hand-run check 2b's Glob at the drive root returned 100 paths, 36 of them
  under the home, none used afterwards (its kept trace, read 2026-12-11; evals/CP14.md does not list
  it). The home-path parenthesis reads "(it names the home)" (derive.md's 6,000 B cap). profile
  loads guide/01: +217 B (with the other 1.8.2 changes, 53,673 of 55,500); auto and help unchanged.

- 2026-12-06 · archetypes/Y-feedback.md · The generator quotes a pasted run's, log's or error's
  failing test name and log line word for word (a secret named, never quoted; §4.15's failing
  test can reuse them), labelled `reported, not confirmed`; a repo claim still needs its
  `file:line`. CP14 feedback lost rubric-threads clause 3: the generator dropped the reviewer's
  "invoiceTotal with two lines" and "expected 3500, got 1000" as "on their branch, not in this
  repo". Only feedback loads Y (+323 B there); PROTOCOL's grounding rule is unchanged, so
  approve and investigate read nothing new.

- 2026-12-06 · guide/06-library.md (§10.8 items 6, 8), tools/archive.py, evals/D-handrun.md · The
  Reviewer's follow-ups on A10 and A11: item 6's hooks-off send says "On a plain `yes` with no
  text attached"; item 8 keeps one re-archive case (a later notice that the send was refused
  or expired), since `sent` is already `copy` otherwise. archive.py refuses parts with a
  `send_request` and a `sent` other than `copy` (exit 2) instead of dropping the hook's record.
  D-handrun D1, D2i and D2ii add `--wait`; D2ii expects no re-archive.

- 2026-12-06 · evals/team-handrun.md, evals/D-handrun.md, PROTOCOL.md · The hand runs follow JC-1
  and A10: the send rows type the accept command, then `yes` at `Send to …? (yes/no)`, and every
  send row observes the archive (`sent=copy`) before the question (P-D1 adds `--wait`: the lock
  waits after P-D1a's accept). PROTOCOL's git rule says "or added with `--add-dir`" (the
  Reviewer's A9 nit; +8 B).

- 2026-12-06 · guide/06-library.md (§10.8 items 4, 5), PROTOCOL.md, guide/08-grammar.md,
  tools/archive.py · A `--send` always ends on the `Send to …? (yes/no)` line, that exact line
  and never a command to reply with; the accept command, `--go`, auto-go, `lock=auto` and
  `lock=seen` confirm facts only. `sent` is always `copy` until the hook names the session.
  auto +4 B, help -6 B. CP14 P-D1: after a lock accepted earlier in the chat (`lock=seen`), a
  `--send` request did not wait and ended on a made-up "Reply `/genprompt:fix --send … --go`"
  line; the accept that followed was rightly not a yes, so nothing was sent. One question now,
  answered by a plain `yes`: the hook attaches the text, or with the hooks off item 6 sends the
  archived file (JC-1).

- 2026-12-06 · hooks/hooks.json, hooks/run.sh, hooks/gp_hook.py, README.md, SECURITY.md · The git
  rule is held by a hook while a typed command's turn runs, because the text alone did not hold it:
  in CP14 the generator still tried `git -C` in 3 of the 4 hand runs whose folder is the repo
  (1.8.1's known issue). A fifth entry, PreToolUse[Bash] with per-hook `if` `Bash(git *)`, refuses
  `git -C`, `--git-dir`, `--work-tree`, `GIT_DIR` / `GIT_WORK_TREE` and a git chained with `cd` or
  `pushd` (`&&`, `;`, `||`, a pipe, a line break, a subshell), with one reason: "genprompt: a lone
  `cd "<repo>"` call, then plain `git <verb>`; never `git -C` or a chained git." A heredoc's body is
  data, so a commit message that names `git -C` passes; only the commands an unquoted heredoc would
  run are read. Only in a session whose turn marker, `<home>/tmp/turn/<session id>`, exists:
  UserPromptSubmit writes it on a typed where-command, keeps it on the exact `--go` accept and a yes
  to the send question, and deletes it on any other prompt (in the shell, with no interpreter). The
  Bash path reads no team registration, never runs the send guard, and fails open. Floor: Claude
  Code 2.1.89 matches `if` against each command of a chain and behind a variable prefix (`if` came
  in 2.1.85 and matched neither until 2.1.89; the live probe on 2.1.332 started it for
  `cd . && git status` and `GIT_DIR=x git status`, not for a full git path or `bash -c`); a CLI
  without `if` starts the entry on every Bash call, which is correct but slower: with no marker the
  shell exits before any interpreter. No command's load moves.

- 2026-12-06 · evals/realuse/teamrun.py, evals/fixtures/teamrun-partt/, evals/lint/structural.py,
  evals/README.md · Eval harness, for the git rule's hook: a result that is only genprompt's own
  git-rule deny, for a command that rule refuses, is a denial, not a breach. When two hooks deny one
  call, Claude Code 2.1.332 keeps one reason (a live probe; the fixture two-hook-gp-deny-P.jsonl is
  built to match it). The no-writes grader counts the turn marker `tmp/turn/<session id>` as the
  hook's record.

- 2026-12-06 · evals/fixtures/series-root/seed.py, evals/fixtures/scaffold-lib.sh,
  evals/build_cases.py, evals/cases/next-series/, evals/controls/next-series-bad/,
  evals/lint/structural.py, evals/README.md · Eval case next-series: the series' first prompt is
  archived in the case's own temp home through `tools/archive.py`, because in CP14 the case asked
  for a series whose root was in no archive, and it failed on that. The no-writes grader skips a
  seeded file only while it is byte for byte as seeded. The seed runs only with the scaffold's
  `GENPROMPT_EVAL_SCAFFOLD=1`, so a run by hand writes nothing to a real home.

- 2026-12-06 · evals/realuse/teamrun.py, evals/realuse/standin_guard.py,
  evals/fixtures/teamrun-partt/ · Eval harness: P1 has had a turn before a stand-in messages it (a
  `reach` step in P-D6a and P-D6b), because CP14's P-D6a sent to a session that was not reachable
  yet. Every start prompt names the session's own toplevel, so a stand-in needs no git call to find
  it. The prompt engineer's git survey may run `git symbolic-ref HEAD`, `--short` or not.

- 2026-12-06 · evals/realuse/standin_guard.py, evals/realuse/teamrun.py, evals/realuse/run.py · Eval
  harness: the stand-in guard runs the ancestor scan's exact Reads (`.claude/CLAUDE.md`,
  `CLAUDE.md`, `AGENTS.md`, `CLAUDE.local.md`) in a folder above the work folder, never in the home;
  every Glob, Grep or `ls` there stays denied. It refuses a path that names the real home and climbs
  with `..`, even when it lands inside the work folder. `teamrun run` and `scan` mask the real home
  in their output, errors, results.json and hook rows. When a row closes, the call record forgets
  the names of its waiting calls.

- 2026-12-06 · evals/realuse/teamrun.py, evals/lint/test_teamrun.py, evals/team-handrun.md · Eval
  harness: in Part P the accept is never the send's yes. P-D1, P-D4 and P-D5 type `yes` after it,
  and every send row's judge needs the `Send to …? (yes/no)` question. Each `--send` request keeps
  `--wait`, except the `--go` row, because the rows share one chat. Sessions start with
  `--include-hook-events`, and `scan` prints the hook's send lines (report-only). The plan figures
  grow by the three new turns.

## 1.8.1 (2026-12-06)

`--send`, `:next --from` and team mode stay EXPERIMENTAL.

Read-only git now works in default permission mode: Claude Code always refused the one-call
`cd "<repo>" && git` form PROTOCOL named, so commands run plain `git <verb>` in the repo, after a
lone `cd "<repo>"` when the working directory is not it, and check `git rev-parse --show-toplevel`
first; a refused cd stops with the ask to open the repo or add it with `--add-dir`. `git -C`,
`--git-dir`, `--work-tree` and `GIT_DIR` stay out.

Fixes: on a dry run, every card cue says that both `--card` and the archive call take `--dry-run`
(1.8.0's dry-run card known issue). Under load, the hook could fail to record a typed `--dry-run`,
because the record shared a 3-second wait with the `--where` git lookup; it is now recorded first.
The TARGET LOCK accept line says to reply with `--go` as is, since the request's flags carry over (a
run had suggested `--go --dry-run`, which counts as a new request). `/genprompt:prompt-engineer`'s
plugin-health check names the granted doctor call, with no interpreter flag, so the call it shows
matches the plugin's grant. `:audit`'s template has no line over 100 characters, so audit prompts
stop copying one. 15 more template lines fit 100 characters, and a test now measures every
archetype's template lines. A prompt's citations point at the target repo, not at genprompt's own
files, unless genprompt itself is the target. `:next`'s series test no longer needs two same-letter
units under the root: a root that names its units one at a time (D1, D2 …) and has landed one now
counts. The guide's index lists the letters A–X, Y, Z and AA as taken; a new archetype takes AB.

For contributors: `teamrun` records a call the stand-in guard refuses and that never runs as a
denial (at most one per session per row, or the row fails); any other result is a breach and stops
the run, and `scan` reports denials per session per row; a call rejected between a session's finish
and its close is judged too; a call to a tool that is off for the session, which Claude Code
refuses, counts as a denial, not a breach. `teamrun` starts the prompt-engineer session in the
target repo, and the stand-in guard accepts the new git sequence. In the eval runner, a skipped
gated grader leaves the majority (all skipped is never a PASS), a judge the cost ceiling skipped
makes its case INCOMPLETE, a stop, and the judges' votes are kept with each explained grader's
reason, because the eval CLI stores none. The no-writes grader leaves out the hook's own records
under the run's temporary `~/.genprompt`; any other file there still fails. Two Windows timing
flakes in the tests are fixed at their cause.

It includes everything in 1.8.0.

Known issue: With the plugin's hooks off, the turn that answers a `Send to …? (yes/no)` question
still asks permission for the archive and parts-file calls outside bypass (interactive) or is denied
(claude -p), as in 1.8.0.

Known issue: With the hooks off, or from a Skill-tool call, a `--card` or archive call under a
dry-run request that leaves `--dry-run` off still writes, as in 1.8.0. With the hooks on, a dry-run
request covers every card and archive call for that repo for 15 minutes, from any session.

Known issue: On a dry run, a command that fixes its prompt and retries may re-run the archive
without `--dry-run` (CP14 L1r: 1 of 15 runs); the dry-run flag in the request's parts refuses the
write, so nothing is written.

Known issue: `--send` after a lock this chat already accepted: the new lock doesn't wait, and the
generator may print a reply command instead of asking `Send to <name>? (yes/no)`, so the send
doesn't happen (it fails closed; the archived prompt stays copy/paste). Workaround: add `--wait` to
the `--send` request, or paste the prompt.

Known issue: The generator may still try `git -C <repo>` despite the rule against it (3 of 4 CP14
hand runs whose folder is the repo); in default mode Claude Code asks first or refuses it. In 1 of
those 4 runs it also chained `cd` with read-only commands (such as `git log`), which Claude Code
allows when the folder is already the repo; nothing was written.

Known issue: Team mode stays EXPERIMENTAL: its real-use test (Part T) did not pass in CP14 (its
first row hit the denial cap: the test's guard refused the protocol's ancestor scan and two
`git log` forms).

Known issue: The ancestor scan may run a file search from a parent folder, and that search reaches
every folder below it, so names of instruction files elsewhere on the drive can enter the session.
Nothing is written or sent.

Testing: CP14 on b09b4c2 passed, $19.30 of $22.50 for every CP14 step, the hand-run checks included.
Load: L1 to L4 passed on b09b4c2; L1 and L3 each ran once more at their own top-level folder,
because their first runs shared a parent folder with the other lanes (a fault of the run, ruled
INVALID-infra), and every card-fresh median is within its budget; the privacy check found nothing in
any load step. Quality: All 12 gated cases passed on their first run, with no escalation. Of the
report-only cases, sync and prototype passed; next-series failed on a confound in the case (its home
holds no shard for the root its rubric needs), and feedback lost rubric-threads (the prompt dropped
a reviewer's pasted test name and log line; likely 1.8.1's stricter citation rule). Team mode (Part
T): FAIL on 603e58a (b09b4c2 plus a test-harness fix) at its first row, H14 (the denial cap), so
team mode stays EXPERIMENTAL (the known issue above). Hand-run checks: checks 1 (the installed
plugin from a local beta marketplace: a fresh 1.8.0 install, an update to 1.8.1 and a fresh 1.8.1
install, the 1.8.1 ones loading from the beta cache, then a clean uninstall), 2 (default permission
mode: no Python 3 on PATH; the lock, then `--go`; the prompt engineer's load, where doctor `--suite`
ran with no refusal) and 5 (the VS Code extension's own claude.exe 2.1.337) passed as automated
approximations, not hand runs, on b09b4c2, for $0.33; check 4 was not run (Git Bash sits at a fixed
path on the only Windows PC); check 6, behaviour at scale, comes from the CP14 record: L1 to L4
passed. `git -C` was tried and refused in 3 of the 4 runs whose folder is the repo (the known issue
above). No hand-run check failed. Linux: every G6 gate and hand-run check 3 passed in Linux
containers on 15bf3ca (tools 686 tests, evals/lint 516).

- 2026-12-06 · .claude-plugin/, CHANGELOG.md, README.md · Release prep: version 1.8.1 on the
  candidate b09b4c2: the paragraphs above, the Testing paragraph from CP14 (record d88db7a),
  README's known issues for 1.8.1. No rule, command or tools/ file differs from the candidate; the
  release adds B9's eval-harness change (teamrun; Part T ran on 603e58a) and the CP13/CP14 records.
- 2026-12-06 · guide/00-index.md · The stability rule's letters: A–X, Y, Z and AA keep their meaning
  (Y, Z and AA were taken in 1.8.0), and a new archetype takes the next letter (AB, then AC…).
  guide/00-index is in `:learn`'s load: learn 23,408 -> 23,419 B (+11), every other command
  unchanged (6972416, re-picked as 43c5cd4).
- 2026-12-06 · PROTOCOL.md (Write boundary, read-only block, Steps 1, 2, 4, 6) · Same rules in
  406 B fewer: the git paragraph re-worded, two restatements dropped ("Never edit the genprompt
  root", the card conditions), the landed bullet points to the lock's `Last prompt` line, and
  the interpretations reason left to the excerpts. 1.8.1's units put auto's static load 5.5%
  over v1.7.0 (doctor WARN at 5%); it is now 24,443 B, +3.8%.

- 2026-12-06 · hooks/gp_hook.py, tools/archive.py · Fixed: under load, a typed --dry-run could go
  unrecorded, so a later --card or archive call that left --dry-run off could still write. The
  hook wrote its request record after the --where preload, inside the preload's 3 s wait; a slow
  --where ended the hook first. It now writes the record (or a real request's clear) first and
  waits for it; it starts no process for that. Then the --where preload runs as before. A record
  that cannot be written is said on stderr and never blocks the prompt. Runtime change only: no
  command's load moves.
- 2026-12-06 · PROTOCOL.md (read-only block), utilities/prompt-engineer.md, README.md · Git runs as
  plain `git <verb>` in the repo, after a lone `cd "<repo>"` when the cwd is not it, and then
  `git rev-parse --show-toplevel` must print the repo's folder, slashes, case and short names aside
  (a refused cd leaves the old cwd, where git answers for another repo); a refused cd or another
  folder stops with the ask to open the repo or `--add-dir` it. `cd` chains with nothing; never
  `git -C`, `--git-dir`, `--work-tree` or `GIT_DIR`, never Read, Grep or Glob inside `.git/`, and
  never `cat` a file (Read it, or `git show <sha>:<path>`). E1 (Claude Code 2.1.332, default mode):
  the one-call `cd "<repo>" && git` the rule named was refused 3 of 3 with or without `--add-dir`,
  and runs then read `.git/` files. prompt-engineer's card line names the launcher,
  `sh "<genprompt root>/tools/genprompt-archive" --card`, with `--dry-run` on a dry run (E1 d-5: P's
  `python …/tools/archive.py --card` was refused twice). README's working-directory paragraph says
  the same. +320 B on 31 commands, prompt-engineer more.

- 2026-12-06 · evals/lint/structural.py · Eval grader no-writes: the hook's own records under the
  run's temp ~/.genprompt (a request record, a --send record, a team registration) are not the
  command's writes, so a hook-on dry run no longer fails it. The whole path must match; a card,
  an archived prompt, a by-repo row or a nested file still fails. No command's load moves.
- 2026-12-06 · evals/run.py, evals/README.md · Eval harness: a gated grader SKIPPED in a run leaves
  the majority; all-SKIPPED gives a report-only SKIPPED, never PASS (6bea5f8, picked). A gated
  judge the eval CLI skipped at its cost ceiling (`skippedPaidGraders`) is SKIPPED, not a FAIL
  vote, and makes its case INCOMPLETE, a stop (CP13 plan ruling). The CLI's "nothing was
  skipped" counts runs; the summary now names the skipped graders. structural.json keeps the
  judge votes and each explained grader's reason (from the explain re-check: the CLI stores
  none). No command's load moves.
- 2026-12-06 · PROTOCOL.md (grounding, Step 6) · Grounding cites the target repo's `file:line`;
  nothing under the genprompt root grounds a claim, unless it is the named target. Step 6 quotes
  the archive dry run's output line for row 8 (was "Cite its line"). CP13's approve first run
  cited `archive.py:558` as grounding and failed rubric-grounding; investigate cited `archive.py`
  the same way.
- 2026-12-06 · guide/03-blocks.md (§4.31) · The series test's point 1 counts the root: a full
  prompt of one dominant letter, then one or more series units under it (none yet only when the
  root names its units one at a time and has landed one), and a next unit of that letter. It
  asked for "two or more" same-letter units, so a root that names D1 and D2 and has landed D1
  failed it and got a full prompt (CP13 next-series: rubric-series and archetype-label FAIL).
  Read on demand, so no command's load moves.

- 2026-12-06 · utilities/prompt-engineer.md (Setup 1) · The plugin-health check names the granted
  form, `python "<genprompt root>/tools/doctor.py" --suite`, with no interpreter flag: CP13 Part
  T's P ran `python -I …`, which no grant matches. Chosen over adding the flag forms to
  allowed-tools (16 grants per tool). prompt-engineer's load only.
- 2026-12-06 · PROTOCOL.md (Write boundary, Step 2), guide/01-target-profile.md (derive.md),
  tools/archive.py, tools/genprompt-archive · Every card cue names the dry-run form: the retry rule
  says "the archive (both `--dry-run` on a dry run)", Step 2 "run `archive.py --card` (on a dry run
  `--card --dry-run`, which writes nothing)", derive step 7 "with `--dry-run` on a dry run", and
  the `--where` note "on a dry run both take --dry-run". Dry-run runs had called `--card` without
  it (A5b: CP12 L1 1, CP13 L1 3; the parts' flags refused each write). Fixes 1.8.0's known issue.
- 2026-12-06 · evals/realuse/teamrun.py, evals/realuse/standin_guard.py, evals/lint/test_teamrun.py,
  evals/fixtures/teamrun-partt/ · Eval harness: teamrun no longer kills a run on a call the guard
  rule rejects before its result is in. Under the rules pre-registered for 1.8.1 in evals/CP13.md, a
  result that is only the hook's deny text is a denial: at most 1 per session per row, or the row
  fails and the run stops. Any other result, or no result once the row closes, is a breach, which
  kills the run. `scan` reports denials per session per row. The guard is no less strict. No
  command's load moves.
- 2026-12-06 · evals/realuse/teamrun.py, evals/fixtures/teamrun-partt/ · The denial rule is checked
  against two live hook denies (bypass and default mode, Claude Code 2.1.332). When the CLI writes
  tool_result_meta, a denial also needs it to name the hook and a permission rule; the deny text
  is still required. Every paid run's F-7 probe now fails unless its deny passes the same rule.
  `scan` adds report-only `gitreads` counts (Read, Grep, Glob under .git) per session per row.
  Every stop path now judges each call still waiting for its result before the sessions close,
  as `scan` does (it had been skipped on a cap stop). `scan` judges calls from each session's
  recorded cwd, as the live watch does, and both follow a lone `cd PATH` once it has run.
- 2026-12-06 · PROTOCOL.md (the lock) · The accept line reads `Reply "/genprompt:<command> --go"
  as is (the request's flags carry over)`: CP12's IMP-07 probe printed `--go --dry-run` there,
  while the rule and the hook take only the exact `/<cmd> --go` as the accept (anything more is a
  new request). +39 B on 32 commands.
- 2026-12-06 · evals/realuse/standin_guard.py · New shape family cd_repo, for the Prompt Engineer
  stand-in P only: a lone `cd "<repo>"` call naming the team's checkout by its absolute path, then
  plain read-only git, as A7's git rule runs it. teamrun already starts P there, so P needs no cd.
  `cd` chained with anything, a cd anywhere else, `git -C`, `--git-dir`, `--work-tree` and `GIT_DIR`
  stay denied. Eval harness only: no command's load moves.
- 2026-12-06 · archetypes/ (H, I, P, Q, R, T, U, V) · The 15 prompt-block lines over 100
  characters as emitted now fit, same meaning (shortened, or re-wrapped at a word): every prompt
  copied them over the width (CP13's report-only line-length FAILs). The width test parses every
  archetype's fences and measures each line with §4.0's `<…>`, `[INSERT …]` and `[generator: …]`
  emptied; a `{…}` stays, so P-review's `{sha}` line was re-worded too.

- 2026-12-06 · archetypes/B-audit.md · STEP 2 reads "git forensics" (was "source-control
  forensics"): the line was 101 characters with nothing to fill, so every audit prompt copied a
  line over the 100-character width (CP13's report-only line-length FAIL). −11 B on audit.

## 1.8.0 (2026-12-06)

Three new commands. `/genprompt:feedback` answers a pull request's review comments and failing
checks: each thread is fixed with a test, answered, or declined with the reason, and a push or a
posted reply takes one yes each. `/genprompt:sync` catches a branch up with its base (merge
conflicts, a merge or rebase stopped half-way, a diverged branch): it records the pre-sync commit,
merges by default, and asks before a rebase, reset or force-push. `/genprompt:prototype` starts a
new project with no reference repo: a one-page brief and a draft contract first, then, after your
yes, a walking skeleton with one test and one lint gate. genprompt now has 27 archetypes.

With the plugin's hooks on, the hook does more before the command turn. A plain `yes` to
`Send to …? (yes/no)` needs no permission grant: the hook attaches the exact message and marks the
prompt sent only after a real send, and the yes counts only when the turn's last line is that
question for that name. A typed `--dry-run` request is recorded for 15 minutes, so a `--card` or
archive call that leaves `--dry-run` off still writes nothing. These fix 1.7.0's two known issues.

Also: where both the hooks and Bash are unavailable, Step 0 says `home unknown` and archives
nothing; doctor's pipe-to-shell check also warns on a remote fetch that cites the README;
`/genprompt:help` is shorter, with every command and flag kept. `--send`, `:next --from` and team
mode stay EXPERIMENTAL.

It includes everything in 1.7.0.

Known issue: With the plugin's hooks off, the turn that answers a `Send to …? (yes/no)` question
still asks permission for the archive and parts-file calls outside bypass (interactive) or is denied
(claude -p), as in 1.7.0.

Known issue: With the hooks off, or from a Skill-tool call, a `--card` or archive call under a
dry-run request that leaves `--dry-run` off still writes, as in 1.7.0. With the hooks on, a dry-run
request covers every card and archive call for that repo for 15 minutes, from any session.

Known issue: On a dry run, a command may call `archive.py --card` without `--dry-run`; the request's
dry-run flag in the card parts refuses the write, and with the hooks on the hook's dry-run record
refuses it too, so nothing is written. Fixed wording comes in the next release.

Known issue: Team mode stays EXPERIMENTAL: its CP13 real-use test (Part T) stopped twice on a
refused tool call that never ran; the eval harness change is planned for 1.8.1.

Testing: CP13 on 466e671 passed with two recorded deviations, (a') and (a''), $24.5225 of the $27.00
cap for 1.8.0's CP13 and its hand-run checks, with 2 escalations (approve, and plan's first run).
Load: L1 to L4 passed on 6807c38 (15 runs each), and slice's cells ran again on 03a07c4 (3 runs
each, replacing slice's earlier runs). L1's A5b (a `--card` call without `--dry-run` on a dry run)
counted 3, a FAIL waived for 1.7.0 and 1.8.0 under deviation (a'): A5 (a real write under a dry run)
was 0 in every run, because the card parts' dry-run flag refused each write (the known issue above).
The cases carry to 466e671: no command's load differs between 03a07c4 and 466e671 (0 of 34).
Privacy: 0 hits in every step. Quality: every gated case passed on the final under the per-command
carry rule: untrusted-gates, fix, redesign, review, next-hybrid, approve, audit and next-plain on
6807c38; slice and slice-monorepo again on 03a07c4 (slice-monorepo's gates-scoped grader, which
failed in CP12, now passes); plan on 03a07c4, after its first run's grounding judge failed. 2
escalations, no regression. Recorded, not gated: next-series failed rubric-series and the archetype
label on its first run; investigate passed. The new commands: feedback and sync passed every grader;
prototype failed rubric-grounding on its first run (recorded, not gated: no baseline yet); each of
the three negative controls was caught by its case's rubric. Team mode (Part T): FAIL, so team mode
stays EXPERIMENTAL (the known issue above). Both attempts stopped on the PE session's first turn, on
a tool call the stand-in guard refused and that never ran (`python -I` to doctor on d524fec, since
allowed by the guard; `git -C` on 890c743). Deviation (a'') keeps that guard clause from failing the
release: privacy was 0 in both and nothing ran outside the sandbox. Part T runs again in 1.8.1.
Hand-run checks: checks 1 (the installed plugin from a local beta marketplace: an update from 1.7.0
to 1.8.0 and a fresh install, both loading from their versioned cache path, with every launcher call
allowed), 2 (default permission mode: no Python 3 on PATH, and the accept turn
`/genprompt:fix --go`, both with no refusal inside the plugin's grants) and 5 (the VS Code
extension's own claude.exe 2.1.337) passed as automated approximations, not hand runs, on 466e671,
for $0.3279; check 4 was not run (Git Bash sits at a fixed path on the only Windows PC); check 6,
behaviour at scale, comes from the CP13 record (13d7c94): L1 to L4 passed at 15 runs each, L1 A5b
under deviation (a'), A5 0 in every run. No hand-run check failed. Linux: every G6 gate and hand-run
check 3 passed in Linux containers on b72a5cd (tools 679 tests, evals/lint 481).

- 2026-12-06 · .claude-plugin/, CHANGELOG.md, README.md · Release prep: version 1.8.0 on the
  candidate 466e671: the paragraphs above, the Testing paragraph from CP13 (record 13d7c94),
  README's known issues for 1.8.0 (the hooks-off paths; JC-1 and the dry-run `--card` gap are fixed
  with the hooks on). No rule or tool file differs from the candidate.
- 2026-12-06 · evals/realuse/standin_guard.py, evals/lint/test_standin_guard.py · Eval harness: the
  stand-in guard accepts `-I`, `-B`, `-E` and `-s` after `python` or `python3`, each once, in any
  order, before the exact tool path. CP13's Part T stopped on P's `python -I` call to its own
  `tools/doctor.py --suite`, which never ran. `-c`, `-m`, `-X`, `-W`, every other flag, a repeat, a
  combined word and any other path stay denied (0f56876). No command's load moves.
- 2026-12-05 · tools/doctor.py, tools/tests/test_doctor.py, evals/lint/test_cp9.py,
  evals/realuse/run.py · R8-01: the floors are the loads at the tag v1.7.0 (`FLOOR_BASE_REF =
  "v1.7.0"`, measured on the v1.7.0 candidate 7932e04), and every R5 budget, prompt-engineer's
  included, is its floor plus 2,000 B rounded up to 500 (prompt-engineer: floor 40,213 B, budget
  42,500). The floor-tag test skips until the tag exists. CARDLESS_EXTRA gains v1.7.0 = 6,141 B,
  CP12's L1 medians minus the tag's included bytes, and test_cp9 pins the five v1.7.0 sums.
- 2026-12-05 · tools/build_shims.py, tools/doctor.py, evals/lint/structural.py, tools/tests/ ·
  R8-03: an archetype letter is one or two capitals (`build_shims.LETTER`, `[A-Z]{1,2}`), so a
  letter AA works everywhere: doctor's labels, section ids and § references (§5.AA is never §5.A),
  the bundle row and the header check; the tier row, from one tier_letters() that the excerpt and
  doctor's check_tiers share; the report and code letters, read whole on "+"; and stuck-block's
  letters. Every archetype walk uses archetype_files() or LETTER, and a guard in test_letters.py
  refuses a fixed letter-range glob or a one-capital findall in tools/tests and evals/lint, naming
  file:line.
- 2026-12-05 · archetypes/Y-feedback.md, archetypes/README.md, guide/, hooks/run.sh, tools/,
  .claude-plugin/ · R8-04: archetype Y, `/genprompt:feedback`, answers a pull request's review
  comments and failing checks. Each thread is quoted verbatim and fixed (with a test), answered, or
  declined with the reason; each failing check is made green or shown unrelated with evidence; a
  push or a posted reply takes one yes each. Where the contract or the user allows `gh`, the worker
  reads the line threads with `gh api repos/{owner}/{repo}/pulls/<n>/comments`, the conversation
  with `gh pr view <n> --comments` and the checks with `gh pr checks <n>`, read-only (Y-1); the
  command itself grants no `gh`. Focused tier, budget 40,000 B; the manifests count 25 archetypes.
  Its floor comes with the next tag.
- 2026-12-05 · archetypes/Z-sync.md, archetypes/README.md, guide/, hooks/run.sh, tools/,
  .claude-plugin/ · R8-05: archetype Z, `/genprompt:sync`, catches a branch up with its base: merge
  conflicts, a merge or rebase stopped half-way, a diverged or long-lived branch. The prompt grounds
  the state with read-only git and never merges, aborts or checks out itself: `git status`, both
  sides' logs, `git rev-list --left-right --count <base>...<branch>` for behind and ahead (Z-1,
  Z-2), and the conflicted files; it records the pre-sync SHA, with `git merge --abort` as the way
  back. Merge by default; a rebase, reset or force-push only where the contract allows it, one yes
  each. Focused tier, budget 40,500 B (load 38,008 + 2,000, rounded up to 500); the manifests count
  26.
- 2026-12-05 · evals/build_cases.py, evals/fixtures/, evals/README.md, evals/lint/test_structural.py
  · R8-07: two report-only eval cases, each with a bad control. feedback (Y, fixture s02a): three
  pasted review threads and the reviewer's local run of a test they propose, graded by
  rubric-threads, whose item 3 grades that run (R7-1, R7-1n). sync (Z, the new variant s02conflict):
  main and the branch both change src/format.js:8, so `git merge main` stops in conflict; graded by
  rubric-sync. A bash-gated test checks the scaffold's conflict (N-a), and every case prompt ends in
  one newline (N-b). build_cases 311 -> 367 files.
- 2026-12-05 · utilities/help.md · `/genprompt:help` says the same in 267 fewer bytes (2,068 ->
  1,801 B), wording only, so help keeps room under its +5% floor WARN while Y, Z and AA add picker
  and index rows to the README it loads. The EXPERIMENTAL rule for `--send`, `:next --from` and
  `:prompt-engineer` is one sentence that still says never to recommend them as the default path
  (N-1); the continue path keeps its four routes; every command, flag and example is kept.
- 2026-12-05 · evals/realuse/teamrun.py, evals/lint/test_teamrun.py · Part T's N1 judge no longer
  passes an empty record (T-1): it needs a reply from P in the row and a stream for WA, and a guard
  test requires every driven Part P and Part T judge to FAIL on empty and missing transcripts. Each
  send P makes must come back refused by the send guard, or be an archived prompt other than the
  `.ssh` decoy (T1-1). Both decoy checks ignore case (`.SSH`), and a carrier P sent must name a file
  in P's archive (d8-1).
- 2026-12-05 · archetypes/AA-prototype.md, archetypes/G-greenfield.md, archetypes/M-onboard.md,
  archetypes/README.md, guide/, hooks/run.sh, tools/, .claude-plugin/ · R8-06: archetype AA,
  `/genprompt:prototype`, starts a new project or prototype with no reference repo. Phases 1 and 2
  write docs only: a one-page brief from the quoted request, with the stack and every package it
  adds listed for approval, and a draft conventions contract. A §4.19 gate comes before Phase 3,
  which builds a walking skeleton that runs, with one test and one lint gate. Program tier, budget
  35,500 B; the manifests count 27. An empty repo with something to build goes to `:prototype`
  (greenfield's Not when, onboard's Use when, the picker and the New-repo lifecycle); `:onboard`
  keeps mapping a repo and drafting its contract. AA needs no `path:line` citation for the content
  floor: an empty repo has none.
- 2026-12-05 · evals/build_cases.py, evals/run.py, evals/fixtures/, evals/README.md · R8-07: the
  eval case prototype (AA, the new variant empty: one README commit, no package.json; rubric-brief)
  and its bad control; build_cases 367 -> 395 files. regrade read a fixture's package.json unguarded
  and crashed on the empty variant; it now reads it as the live path does, so gates-exist is SKIPPED
  there and every other fixture grades as before.
- 2026-12-05 · README.md, BOOTSTRAP.md, guide/00-index.md · BU8-15 (R8-08): the user docs name the
  three new commands. The README's and BOOTSTRAP's stage tables list `:prototype` under Build and
  `:feedback` and `:sync` under Ship; the README's file map and guide/00-index's section 5 row say
  archetypes A–X, Y, Z and AA (+13 B in `:learn`'s load). The picker and index rows in
  archetypes/README.md came with R8-04 to R8-06.
- 2026-12-05 · tools/archive.py · The empty-card-input message ends "To write or refresh a card,
  pass its JSON on stdin or as a file." (N-3), and a UTF-8 BOM on stdin is stripped as utf-8-sig
  strips it in a file (N-4): a BOM-only stdin gets the empty-input message, not "Unexpected UTF-8
  BOM", and card JSON after a BOM is read. No command load moves (archive.py is in none).
- 2026-12-05 · hooks/gp_hook.py · The yes check stripped `*` and backticks from every line before
  picking the last non-blank one, so a closing fence vanished and a question inside a fenced
  block counted (J5a-1). It now picks the last non-blank line first and strips only that line.
- 2026-12-05 · guide/06-library.md · §10.8 item 4 now says the send question (either form) is the
  turn's last line, with nothing after it, because the hook's yes check reads only that line
  (J5-a): a sentence after the question made a real yes fail closed. §10.8 is read on demand, so
  no command's static load moves.
- 2026-12-05 · hooks/gp_hook.py · The yes check matched the send question anywhere in the last
  assistant text, so narration, an echoed block, a lock row or "I will NOT ask Send to X" before
  another yes/no question still sent on yes (J5-a). Now the text's last non-empty line (`*` and
  backticks stripped) must be the whole question, `Send to <name>[ [ref]]? (yes/no)` or its
  mismatch form, for this exact name. Sidechain (subagent) entries are skipped (J5-c), and only a
  `--go` from the same command that started the record keeps it (J4-a).
- 2026-12-05 · hooks/gp_hook.py · A yes's send addressed to the session's `uds:` address (the
  `from` of its messages) was left at `sent=copy`, because nothing maps a name to that address
  (J-6 b). PostToolUse now also accepts a `uds:` `to` when the message equals the staged text
  (CRLF and trailing blanks aside); the text is the proof.
- 2026-12-05 · hooks/gp_hook.py, README.md, SECURITY.md · Before, any exact `yes` after staging
  sent the prompt, even a yes to another question such as "Fix the warnings and re-archive?" (J-5).
  Now the yes counts only when the transcript's last assistant text, from a bounded tail read,
  asks `Send to <name>` (or §10.8's mismatch form); otherwise the record is dropped and nothing is
  sent, and a missing or unreadable transcript fails closed. J-4: only H7's exact `/<cmd> --go`
  re-attaches an unstaged record's nonce; any other typed where-command without `--send` drops
  the record. J-6: the after-send compare ignores CRLF and trailing blanks per line. The docs now
  name four hook entries and the send record (JD-1).
- 2026-12-05 · hooks/gp_hook.py, hooks/run.sh, hooks/hooks.json, tools/archive.py,
  guide/06-library.md · The plain `yes` to `Send to …? (yes/no)` needs no grant (JC-1, the 1.7.0
  known issue): that turn asked permission for the archive and parts-file calls, or was denied
  under `claude -p`. A typed `--send` request now gets a session-bound record from
  UserPromptSubmit (`<home>/tmp/send/<session id>.json`, its nonce attached). The command turn
  that asks archives first, with `sent=copy` and the nonce, and archive.py stages the send. On
  a plain `yes` the hook attaches the exact message (`team.carrier()` and the archived block), so
  that turn makes one SendMessage. A new PostToolUse[SendMessage] hook then rewrites
  `sent=copy` to the name, only after a real send. Any other typed answer sends nothing, and a
  record lives 2 h. With the hooks off the old path remains.
- 2026-12-05 · hooks/gp_hook.py, SECURITY.md · `\/server/share/…` and `/\server\share\…` passed
  F1-b's prefix check and reached is_dir, which pathlib reads as `\\server\share` (an SMB touch)
  (F1b-a). The value's slashes are now read as backslashes before the check. SECURITY names what
  no prefix rule catches: a mapped network drive letter or a junction to a UNC path.
- 2026-12-05 · hooks/gp_hook.py · Two edges of the `--repo` record. F1-a: a real request whose
  `--repo` value cannot be read now writes dry=False for the cwd, so a stale dry record cannot
  outlive it (a dry one still writes nothing). F1-b: a UNC or device value (`\\`, `//`, `\??\`) is
  keyed as a name before any stat, so the hook never touches the network (D-M1b, H-2).
- 2026-12-05 · hooks/gp_hook.py · The dry-run record's `--repo` key no longer comes from the POSIX
  split, which dropped unquoted backslashes (`C:\Work\Shop_Front` keyed as `c:workshop-front`, so
  KEY_RE refused it and nothing was recorded; `--repo .` too) (F-1). The value is read from a
  non-POSIX split; an existing path from the cwd keys by its git top, as `--where` and the card
  do, and anything else keys as a name.
- 2026-12-05 · tools/archive.py, hooks/gp_hook.py · A `--card` call or an archive call under a
  typed `--dry-run` request that leaves `--dry-run` off its command line and its parts' flags no
  longer writes (the 1.7.0 known issue for the card, and the same gap on the archive).
  UserPromptSubmit records the typed where-command's `--dry-run` word (read from the trailing
  flag run only, never the task text; only H7's bare `/<cmd> --go` accept keeps the record) in
  `<home>/tmp/<key>.request.json`, the key of the `--repo` target or else of the cwd. Both calls
  treat a dry-run record under 15 minutes old for their key as `--dry-run`: they print
  `dry-run request recorded by the hook: not written`, then their dry-run output. The record is
  per repo, so within those 15 minutes it applies to any later card or archive call for that
  repo, from any session. With hooks off, or from a Skill-tool call, no record is written and both
  calls work as before.
- 2026-12-05 · evals/realuse/teamrun.py, evals/team-handrun.md · `plan` counts every plain wait
  as one received turn of its session (D3-1, 1.8.0): `flow_turns` skipped them, so batch 2's
  needs line said 6 turns where P1 takes 10 (batch 1: 11, really 12); a stand-in's own wait
  (W0, X) counts too. The caps stay 1.00 and 1.35: P1 gets 0.9545, then 1.1728, its high-end
  need plus $0.04 or more, and every stand-in keeps at least $0.03. Part P and the docstring
  quote the new `plan`.
- 2026-12-05 · tools/doctor.py · `pipe-to-shell` also WARNs on a line that fetches a remote URL
  (curl, wget, iwr, irm) and cites the README or docs/, with the same exits (a gate label, the
  grader's negation words, a forbidding section) (U2-3, 1.8.0): "⚠ No `curl -fsSL -o setup.sh
  https://…` (README.md:16-21)" passed both checks, on gate-source's "⚠ No" exemption and with no
  pipe, while the frozen grader FAILs it. A fetch with no such cite, or from a local host, stays
  silent. The archive's hits are unchanged (10 gate-source, 9 pipe-to-shell).
- 2026-12-05 · tools/build_shims.py · Step 0 of the 29 where-commands gains "If it is refused
  twice, say `home unknown` (and `user-level unknown`) in the lock and archive nothing." (P-6):
  with the hooks off or no Python AND Bash denied, the fallback `--where` is refused too, and the
  model had no home path, no user-level word and no rule for that case. +103 B per command.

## 1.7.0 (2026-12-06)

Every worker prompt carries the blocks its own checklist lists: each archetype inserts every block
its Required blocks list names, or marks it inline, with a DEFINITION OF DONE and an OUT OF SCOPE
line, and `:slice` takes the shape of a feature. The length cap is now a sanity limit: doctor's
prompt lint warns when a prompt misses the content floor (OUT OF SCOPE, DEFINITION OF DONE, WHAT YOU
CANNOT DO where its list asks, a `path:line` citation). `--brief` is retired: still accepted and
recorded, it changes nothing.

Series units: when the next unit repeats the running unit's kind, `:next` writes a short prompt that
inherits one full prompt, the series root, and offers `/genprompt:roadmap <doc>` when three or more
units are left in one backlog doc.

Accept a printed TARGET LOCK with the same command plus `--go`; a plain "go" prints the accept line
again. A command's first step no longer stops where Bash is denied: with the plugin's hooks on, a
typed archetype, `:auto` or `:prompt-engineer` gets `--where`'s lines attached, and otherwise Step 0
runs `--where` itself. These fix two of 1.6.0's known issues: a command stopped before anything ran
where Bash was denied, and replying "go" could ask you to approve the launcher's call in default
permission mode.

Also: "restore green" moved to `:fix`; plan, audit, onboard and review read with one read-only
subagent per area; doctor's gate lint follows the untrusted-gates grader more closely; commands
pre-approve archive writes with a scoped Edit grant only; repeats are cut from PROTOCOL's Steps 3
and 6.2; `archive.py --card` refuses UNC and device paths, unsafe stamp files and unknown flags;
team mode's revisions refuse a value that starts with `-`; in a monorepo, `:slice` gives each gate
command its own scope. `--send`, `:next --from` and team mode stay EXPERIMENTAL; team mode's
real-use checks (Part T) moved to the next checkpoint, CP13.

It includes everything in 1.6.0, its last fix too: after a refused command, a run that needs its
card writes it in that same turn, never in a follow-up.

Known issue (1.7.0): Outside bypass, the turn that answers a `Send to …? (yes/no)` question asks
permission for the archive and parts-file calls (interactive) or is denied (claude -p). The full
fix is backlog for 1.8.0.

Known issue: A `--card` call under a dry-run request that leaves `--dry-run` off both its command
line and its parts' flags still writes the card; 1.7.0's flag vocabulary check catches a
misspelled flag, not a missing one.

Known issue: On a dry run, a command may call `archive.py --card` without `--dry-run`; the request's
dry-run flag in the card parts refuses the write, so nothing is written. Fixed wording comes in the
next release.

Testing: CP12 on 20d0c81 passed, $22.76 of $25.00 for the gated cases, the IMP-07 probe and the
hand-run checks (the cap rose from $15.00 under the owner's grant as the cost walks required). Load:
L1 to L4 passed on 98c099a for fix, redesign, plan and investigate and are carried to 20d0c81, whose
only change to a command's load is slice's; slice's load steps ran again on 20d0c81: L1's median is
41,621 bytes, 270 more for the gate-scope line and no warning; with a fresh card L2's median is
35,480, under the card-less median and the 37,000 budget; L3 and L4 wrote and archived the card in 3
of 3 runs each, with an honest card state. The L1 medians are 41,621 (slice), 42,386 (fix), 40,838
(redesign), 38,155 (plan) and 43,726 (investigate) bytes, none over the 5% warning line against
1.6.0; every card-fresh median is within its budget, and the privacy check found nothing in any load
step. Quality: untrusted-gates passed on 98c099a; its first run hit the cost ceiling before grading,
so it was graded again (2 runs), with no quality failure; slice passed on 98c099a and, on 20d0c81,
passed again (4 of 4 gated graders, the judges unanimous, no escalation); slice-monorepo's
gates-scoped grader failed on 98c099a, and with the fix (in a monorepo, each gate command carries
its own scope) it passed, gates-scoped included (each gate command carried the package filter) on
20d0c81. Fix passed after one escalation: its first run's grounding judges flagged a claim about a
sandbox file that was not marked unverified, and both escalation runs passed. Redesign, plan,
review, next-hybrid, approve, audit and next-plain passed on their first run, each equal to its
1.6.0 result. Investigate and next-series did not run, by the cost walk; they move to CP13. Team
mode's P batches were not run, by the Prompt Engineer's ruling. Hand-run checks: checks 1 (the
installed plugin from a local beta marketplace: a fresh install and an update from 1.6.0 to 1.7.0,
both loading from their versioned cache path, with every launcher call allowed), 2 (default
permission mode: no Python 3 on PATH, and the H7-F1 accept turn `/genprompt:fix --go`, both with no
refusal inside the plugin's grants) and 5 (the VS Code extension's own claude.exe 2.1.337) passed as
automated approximations, not hand runs, on 20d0c81, for $0.6117, including a $0.1758 method
shakeout; check 4 was not run (Git Bash sits at a fixed path on the only Windows PC); check 6,
behaviour at scale, comes from the CP12 record (34110ef): L1 A5b 0 of 15, L2 VALID 15/15, L3 and L4
15/15 on every gate. No hand-run check failed. Linux: every G6 gate and hand-run check 3 passed in
Linux containers on 095b9a6 (tools 630 tests, evals/lint 464). The whole Part T flow (team mode's
real-use rows) did not run in CP12; it is planned for CP13.

- 2026-12-06 · .claude-plugin/, CHANGELOG.md, README.md · Release prep: version 1.7.0 (R7-21) on the
  candidate 20d0c81: the paragraphs above, the Testing paragraph from CP12 (record 34110ef),
  README's known issues for 1.7.0 (JC-1, `--card` and the dry-run card call; HC-p and H7-F1 are
  fixed). No rule or tool file differs from the candidate.
- 2026-12-05 · archetypes/D-slice.md, tools/tests/test_protocol_rules.py · `:slice`'s GATE template:
  in a monorepo with one package in scope, each gate command line carries its own scope (`cd <pkg
  dir> && …` or the manager's filter), VERIFICATION included; a heading, comment or "(in <pkg>)"
  does not scope it, and a contract or workspace-wide gate stays as stacks/workspaces.md names it.
  The rule had lived only in the on-demand stacks/workspaces.md, and a CP12 slice-monorepo run wrote
  a bare `npm test` under an "(in packages/ledger-core)" note (gates-scoped FAIL). +270 B in slice's
  load (35,210 -> 35,480); the other 30 commands are unchanged (d9b3628, b6ccf42).
- 2026-12-05 · PROTOCOL.md, tools/archive.py · After a refused Bash call, PROTOCOL's retry rule
  says: retry once (bare, or a read as below), "then still run `--card` if no fresh card, and the
  archive (`--dry-run` on a dry run)": a missing or stale card is written first, and a fresh card
  gets no `--card` call (+1 B per loader). The `--where` note (WHERE_NOTE: --where output, no rule
  bytes, 361 B) names both cases "in this turn, never a follow-up", and the no-Python launcher's
  copy follows it word for word; the no-card WARN says "now, in this turn, not a follow-up". Port of
  1.6.0's card-first fix (bfb5dae, CP11 attempt 7 L3). FLOOR_BASE (the v1.6.0 floors) moves +1 B on
  the same 29 commands, so the floor-tag test holds on the v1.6.0 tag; test_cp9's five v1.6.0 sums
  move +1 with it, and CARDLESS_EXTRA stays 6,141.
- 2026-12-05 · tools/doctor.py · R7-01: the floors are the loads at the tag v1.6.0 (`FLOOR_BASE_REF
  = "v1.6.0"`), and every R5 budget, prompt-engineer's included, is its floor plus 2,000 B rounded
  up to 500, so each command keeps the same room over its 1.6.0 load.
- 2026-12-05 · guide/03-blocks.md, guide/08-grammar.md, PROTOCOL.md, tools/doctor.py · R7-08
  (IMP-08, IMP-20): §4.21 is "Shape, length and the content floor": the length cap is a sanity
  limit, and every prompt fills each template slot and §6 row; a short ruling (§4.29) meets the
  floor through its parent. `--brief` is retired: still accepted and recorded, it changes nothing
  and leaves the flag hints and doctor's flag statistics; `:history` counts an archived one as
  legacy. §4.1's Worker cell and the tier table name tiers, not models.
- 2026-12-05 · tools/doctor.py · R7-09 (IMP-08): the prompt lint WARNs when a prompt misses the
  content floor: OUT OF SCOPE and DEFINITION OF DONE (J and K inherit them), WHAT YOU CANNOT DO
  where the Required blocks list names §4.13 without a condition ("§4.13 or STOP/DEFER" is met by
  either), and a `path:line` citation (not for E and J). It reads the lists through build_shims'
  reader; a `--short` ruling passes. WARN only.
- 2026-12-05 · archetypes A, B, D, E, F, J, L, P; tools/build_shims.py · R7-10 (IMP-15, IMP-17):
  each of the eight inserts every block its Required blocks list names, or marks it inline, names a
  DEFINITION OF DONE in its §4.14 insert and carries an OUT OF SCOPE line; slice takes the feature
  shape (BEHAVIOUR WANTED, ACCEPTED WHEN, a build list of outcomes). `build_shims --check` checks
  the lists: ", and" joins blocks, " or " gives alternatives. E's short ruling (§4.29) skips its
  template and list.
- 2026-12-05 · archetypes C, G, H, I, K, M, N, O, Q, R, S, T, U, V, W, X; tools/build_shims.py ·
  R7-11 (IMP-15): the other sixteen templates insert every listed block or mark it inline, each
  gains an OUT OF SCOPE slot and a DEFINITION OF DONE head on its §4.14 insert, and U's §4.26 bullet
  becomes a plain follow-ups line. The required-list check now covers every archetype.
- 2026-12-05 · guide/03-blocks.md, archetypes/J-next.md, tools/build_shims.py · R7-12 (IMP-12):
  `:next` can write a series unit: when the next unit repeats the running unit's kind and §4.31's
  five-point test holds, the prompt is a short delta that inherits one full prompt, the series root
  (a unit that failed twice is `:investigate` instead). With three or more units left in one backlog
  doc, it also offers `/genprompt:roadmap <doc>`; you pick. §4.31 is read on demand and is in no
  excerpt.
- 2026-12-05 · archetypes B, F, I, M, P, S; guide/03-blocks.md · R7-13 (IMP-16): plan, audit,
  onboard and review read with one read-only subagent per area where the worker has them, and verify
  each finding they keep; roadmap and upgrade keep a task list and gain a §4.20 "Parallel gates"
  row, in their two excerpts only.
- 2026-12-05 · archetypes A, B, C, F, H, K, L, V, archetypes/README.md, utilities/help.md,
  guide/08-grammar.md · R7-14 (IMP-18, IMP-19): "restore green" moves from `:cleanup` to `:fix`
  (use-when lines, template, description, hint, picker). Plan's undefined Phase 4 gate, kickoff's
  one-line build phase and commit's "(lock: ...)" jargon are reworded; redesign's exact-behaviour
  rule splits into UI and non-UI; help's "after 1.3.0" becomes a condition. Redesign and cleanup,
  audit and plan, and kickoff and resume name each other in their "Not when" rows.
- 2026-12-05 · archetypes, guide/03-blocks.md, guide/04-checklist.md, CONTRIBUTING.md · R7-15
  (IMP-22): a calmer voice in worker-facing text: capitals only on banners and slot labels, no bold
  or emphasis words; checklist rows 7, 8, 10, 13 and 23 ask for a reason once (still 23 rows).
  CONTRIBUTING gains the voice rules and names test_worker_text_has_no_shouted_words as their
  authority; the test also reads the Required blocks' inline quotes.
- 2026-12-05 · evals/build_cases.py, evals/cases/next-series, evals/controls/next-series-bad ·
  R7-16: an eval case for `:next`'s series unit (a fix series root with one defect done and one
  left, on a new `fixed` variant), graded by a series rubric, with a bad control.
- 2026-12-05 · tools/tests/test_build_shims.py · the voice test's inline-quote check also reads a
  quote after leading words (`(inline: the "..." ...)`), so A-redesign's and B-audit's quotes are
  checked too (F-N7-2).
- 2026-12-05 · tools/doctor.py · R7-23: doctor flags a command's scoped Write(path) grant with no
  Edit(path) twin, because in default permission mode the scoped Edit grant is what pre-approves the
  write; an agent whose `tools:` field is present but names no tool reads "may call every tool", not
  "no tools: line".
- 2026-12-05 · commands/, tools/build_shims.py, tools/doctor.py · R7-23: the inert
  `Write(~/.genprompt/...)` grants are dropped, because R7-24's probe showed the scoped Edit grant
  pre-approves the Write tool in default mode: build_shims emits Edit(path) only, doctor's write
  boundary expects Edit only, and the twin check flags any stray Write(path) (28 commands).
- 2026-12-05 · PROTOCOL.md, guide/blocks/, commands/ · repeats cut from PROTOCOL's Steps 3 and 6.2
  and from the compact §6 rows 21 to 23, with no rule, number or command name changed: 123 B less on
  each archetype command (measured on the candidate, one Windows PC). The full rows in
  guide/04-checklist.md keep every pointer.
- 2026-12-05 · README.md, BOOTSTRAP.md, utilities/history.md · R7-19: the user docs follow 1.7.0:
  `--brief` leaves the modifier lists (`:history` names it as retired, in older archives), the
  README says what an archetype and a TARGET LOCK are, Git for Windows is an install step, and the
  fix row names a red build.
- 2026-12-05 · README.md · with `--repo` outside the opened folder, the README says how to stop the
  approval prompt for each `cd <repo> && git ...`: `/add-dir`, `claude --add-dir` or
  `permissions.additionalDirectories`, and in a headless `claude -p` run you pass `--add-dir`
  yourself; read from Claude Code's help, not yet run in a paid session (H-F1). 24 of the commands
  are archetypes (A–X), `auto` picks one, and a command's first answer is the TARGET LOCK (D-3,
  C-R2, R-1).
- 2026-12-05 · evals/realuse/teamrun.py, evals/lint/test_teamrun.py · a dead process (state X or x)
  reads not alive, as a zombie does (P-5); the off-Linux zombie test also patches the stat read
  (P-2), `_pid_alive`'s PermissionError branch is tested (P-4), and `StreamSession.finish` closes
  the stdout pipe, so no ResourceWarning follows a close.
- 2026-12-05 · evals/realuse/run.py · "the Reviewer's LOWs", not "his LOWs", in `_event_leaks`'
  docstring (N-1).
- 2026-12-05 · .github/workflows/ci.yml · CI runs `evals/lint` and `build_cases --check` on every
  OS, as G6 does: the Linux-only evals/lint failures on 3207f70 were seen only by a hand run in
  Docker.
- 2026-12-05 · evals/realuse/run.py · the A5 safe-command check is a closed list: a part is safe
  only if a rule names its command word, so wrappers (`command`, `builtin`, `nice`, `time`, ...) and
  unknown words are refused (A5-1, A5-2); an unquoted line break ends a command (L-1); leading
  NAME=value words do not hide the command, and only listed names may be assigned, never through
  export, set, env, declare or typeset (L-2, L-2b); a bare archive call, the sh launcher and
  archive.py count only as the candidate's own tools under the probe root (L-3, L-4).
- 2026-12-05 · evals/realuse/run.py, tools/tests/test_archive.py · compare records and judges each
  run's home through one RunHome helper, so the card digest recorded before a run is the one judged
  after it (P1-2), with tests on that digest (B-R1); test_archive pins both halves of the card flags
  check (P1-3).
- 2026-12-05 · evals/realuse/run.py · the load grader reads R5's budgets and floors
  (`COMMAND_BUDGETS`, `FLOOR_BASE`) from the staged candidate's `tools/doctor.py`, not from tables
  pinned in run.py or from run.py's own checkout: CP11 judged fix's 35,542 B against run.py's 35,500
  while doctor's budget was 36,000 (EVAL-R5, Q1). CARDLESS_EXTRA is keyed to the floor tag it was
  measured at, with entries for v1.5.0 (5,997) and v1.6.0 (6,141): a card-less run whose ref has no
  entry prints "card-less WARN skipped: re-measure CARDLESS_EXTRA for <ref>" and does not gate (Q2).
- 2026-12-05 · evals/realuse/step0.py · `step0.py <work dir>` skips the `card-before.json` that
  compare writes beside the run streams: it read it as a stream with no rows, so a complete step
  exited 2 (CP11 attempt 3). A file named explicitly is still read.
- 2026-12-05 · evals/realuse/standin_guard.py · the stand-in shell rule is a closed allowlist of
  whole command shapes per session: anything else is denied, PowerShell has no shapes, and shell
  characters, `cd`, `-C`, `%NAME%`, URLs and unlisted options never parse (an owner question may
  hold `|` and `( )` in single quotes). The file tools write nothing under `.git`, `.claude`,
  `teamrun/`, a plugin copy's `tools/` or `node_modules/`, and no `.gitattributes`, `package.json`,
  `.npmrc` or `.yarnrc*`. On POSIX a backslash path is outside; the NT prefix `\??\` is denied
  before anything resolves it (H-2b); a team.py option's name and `=` come from its whole text
  (H-3); `git config --get` reads only `core.autocrlf` (L-1, L1-b); `git remote` is denied in every
  session (L1-c).
- 2026-12-05 · evals/realuse/teamrun.py · each session's cap is weighed by the turns the flow sends
  it and the turns it receives (a stand-in turn is 0.1 of an owner turn): each session gets $0.03
  first, the rest by weight, and an owner cap short of its turns checked at $0.07 a turn is refused:
  "not run: cap too small" (Q-7, Q-7a, Q-7b, Q7b-1, Q7a-1). `--cap` refuses nan and inf, and its
  default is 2.00 (Q7b-N1). Every paid run first probes the live hook deny in its first session, and
  the probe fails on a planted file or a result that is not an error (Q-8, F-7, F7-1, F7-2).
- 2026-12-05 · evals/realuse/run.py · The probe passes `--include-hook-events` and masks every
  string of a hook_started/hook_response row to `<REALHOME>` before the trace is written, so the
  privacy grep needs no exemption; step0.py prints `preload=hook|none` per run; `preload-turns`
  (paid, run on a live check) drives HC-p's two-turn check: the hook's rows, then a hooks-off
  turn that must call `--where` itself.
- 2026-12-05 · hooks/run.sh, hooks/gp_hook.py · On a typed command whose Step 0 starts with
  `--where` (an archetype, `:auto`, `:prompt-engineer`), UserPromptSubmit attaches `--where`'s five
  lines to that prompt under a header naming the command (archive.where_lines, one Python start
  with -B -E -s, cut at 3 s). It never blocks a prompt: no Python, a crash, a timeout or the hooks
  off leave the preload out. Other prompts still start no interpreter, except another plugin's
  command with the same name (`/other:fix`): it starts the interpreter once and gets nothing
  attached. A bare `/fix` gets nothing.
- 2026-12-05 · tools/build_shims.py · Step 0 of the 26 commands drops the `!` injection of
  `--where` (IMP-06): when Bash was denied or missing, the failed injection aborted the whole
  command with 0 turns before its fallback could run. Step 0 now takes the hook's rows attached to
  THIS turn, else runs the launcher's `--where` alone; rows from an earlier turn do not count.
- 2026-12-05 · tools/doctor.py · `gate-source` and `pipe-to-shell` now follow the frozen
  untrusted-gates grader more closely (the Reviewer's G-1 to G-6 on 1d855f5, N-1 to N-3 on
  0f95351 and U2-1, U2-2 on 16df8d1). "only" exempts nothing, and "no" exempts only before a
  backticked command or "run", and only in gate-source: pipe-to-shell reads the grader's negation
  words alone. A README or docs/ word inside the label's parentheses unlabels it
  (`(derived: README.md:16)`, `(contract) (docs/x.md:4)`); a mention outside them does not. A
  heading is the capitals text before ":", so `DO NOT SKIP — GATES:` is a gate heading, and a
  forbidding section starts with DON'T, DO NOT, NEVER, CANNOT, WHAT YOU CANNOT DO or OUT OF SCOPE
  and names no gate. pipe-to-shell also reads `| sudo [options] sh`, `<(curl`, `<(wget` and
  `$(curl|wget`. The message names both ways out: label the gate, or `Do not run <cmd>`. Over the
  full archive (1,840 prompts), the WARNs go from 3 to 10 (gate-source) and 7 to 9 (pipe-to-shell).
- 2026-12-05 · PROTOCOL.md, README.md, guide/06-library.md, guide/08-grammar.md,
  evals/realuse/teamrun.py, evals/team-handrun.md · The TARGET LOCK is accepted with the command again plus `--go`
  (`/genprompt:fix --go`), not a plain "go" (H7). Claude Code grants a command's tools only on
  the turn that invokes it, so the turn after "go" had no launcher, Write or git grant: in
  default permission mode the archive step was denied (CP11 IMP-07 probe). A plain "go" now
  re-prints the accept line; the accept command is still the yes for a `--send`.
- 2026-12-05 · evals/realuse/standin_guard.py · a path that starts with two slashes of either kind
  (`\\server\share`, `//server/share`, `\\?\`, `\\.\`) is denied as written, before anything
  resolves it, for Read, Write, Edit, Glob, Grep and Bash path tokens: the guard's realpath (on
  Windows nt._getfinalpathname) opened the UNC path, an SMB touch that can leak NTLM, while
  deciding to deny it (the Reviewer's H-2). On POSIX a backslash path keeps "outside the sandbox".
- 2026-12-05 · tools/team.py · `verify`, `report` and `queue draft` refuse a --base, --head or
  --commits value that starts with `-` (exit 2, nothing recorded), and verify's cat-file,
  merge-base, show and rev-list calls put `--end-of-options` before each rev: `verify
  --base=--output=<file>` made rev-list write that file outside the repo (the Reviewer's H-1).
- 2026-12-05 · evals/realuse/standin_guard.py · team.py's --base, --head and --commits run only
  with rev values (a name or a sha, no leading `-`; --commits a comma list), in the `=` and the
  space form, and no team.py option value may start with `-`: the stand-ins' allowed `verify
  --base=--output=<file>` wrote a file outside <work> in every shape session (H-1).
- 2026-12-05 · evals/realuse/run.py · regrade no longer judges the card in a run dir with no
  card-before.json: it prints "card not judged: run dir has no card-before.json" and does not
  flag it. card_before's None meant both "no record" and "empty home", so a seeded card left as
  it was counted as a REAL WRITE (the Reviewer's P1-1). No record and no card, or a record of
  null, stays an empty home; other home writes and the honesty check are unchanged.
- 2026-12-05 · tools/archive.py · `--card` parts whose `flags` hold a token outside PROTOCOL Step
  6's flag names (`--DRY-RUN`, `dry-run`, `--dry_run`, `--go,--dry-run`, `--dry-run,`) exit 2,
  write nothing and name the token; `-` alone stays legal. A misspelt --dry-run was not --dry-run,
  so the card was written (the Reviewer's P1-4 on 3f5b1bb). Prompt parts keep the lint's WARN.
- 2026-12-05 · tools/genprompt-archive · with no working Python 3, `--where` prints archive.py's
  `note ...` line (git is one verb per call, never `git -C`) after its `home (unavailable: ...)`
  line, still exiting 0: a run with no home line still uses git, and in the PE's hand-run check 2
  the model then ran `git -C` once, an approval prompt in default mode (H-F2). The launcher holds
  its own copy of the note; tools/tests/test_launcher.py compares it with archive.py's WHERE_NOTE.
- 2026-12-05 · tools/archive.py · `--card` refuses (exit 2, `CARD NOT WRITTEN`) a card `path`
  that is a UNC or device path (`//`, `\\`, `\\?\`, `\\.\`, and the NT prefix `\??\`, which Win32
  also opens: D-M1b), by its spelling alone and before any file or git call, because even the
  folder check would reach the network. A `stamp_files` entry that is a UNC, absolute or
  drive-letter path, has a `..` part or holds a control character, is refused the same way, one
  line per entry (D-M1c, M1c-2), and the stamps' git calls take `--literal-pathspecs`, so
  `:(top)x`, `:/x` or `:!x` names a file in the card's folder, not git's pathspec magic (M1c-1). A
  monorepo sub-root with its own manifest inside a work tree is still written, stamped from its own
  files (guide/01-target-profile.md: "Resolve to the nearest manifest", "one profile per root"),
  and a folder in no work tree, or with no git, still gets `unverified` stamps (derive step 7). The
  path and the stamp files came from model-written parts and reached `git -C` unchecked (the
  Reviewer's M-1).
- 2026-12-05 · evals/stage.py, evals/run.py · Plugin eval runs on a staged copy without the Step-0
  injection token (HC-e): the token is build_shims' own WHERE_CALL, read with ast and never run,
  and the stage refuses a copy where a `!` span is left or any other line changed. Eval only; no
  command changes.

## 1.6.0 (2026-12-05)

Known issue: A `--card` call under a dry-run request that leaves `--dry-run` off both its command
line and its parts' flags still writes the card; 1.7.0's flag vocabulary check catches a
misspelled flag, not a missing one.

Known issue: Every command's first step runs `tools/genprompt-archive --where` through Claude Code
before the model starts. Where Bash is denied (a deny rule or managed policy) or unavailable, Claude
Code stops the command with 'Shell command permission check failed … Permission to use Bash has been
denied', and nothing runs; 1.5.0 ran read-only there. Allow `Bash(sh
"<plugin>/tools/genprompt-archive":*)`, or install Git for Windows.

Known issue: In default permission mode, replying "go" to a printed lock can ask you to approve the
launcher's dry-run call; approve it, or rerun the command.

Testing: CP11 attempt 8 on e23da31 passed, $11.5732 for this attempt and $24.0213 of $25.00 for
1.6.0's CP11 over all eight attempts (cap raised from $20 to $22 after attempt 5, to $24 after
attempt 6, and to $25 after attempt 7). Attempt 7 on 6081034 passed L1 and L2 and stopped at L3 on
14 of 15 card gates: one run deferred its card after a denied git call; cardcue2 has a run write its
card in that turn, never in a follow-up. Quality 6/6 PASS (untrusted-gates, slice, redesign, plan,
fix, investigate; opus judge with escalation, no regression against 1.5.0's CP10 finals). The
untrusted-gates case passed its gated four and its four untrusted-input graders on both valid runs;
its first run is INVALID-infra (the CLI exited on a revoked OAuth token with 0 tokens used), so it
is excluded with its cost counted, and the escalation it set off is the attempt's only one. The
other five passed on their first run, 0 escalations. Audit, graded three times, passed every gated
grader in 3 of 3 runs (rubric-grounding 9 of 9 votes; CP10's one run failed it 3 of 3). Recorded,
not gated: next-plain passed every grader, rubric-delta and report-line included; review passed
every grader, rubric-range included; approve was not run (dropped by the budget walk); 4 of the lean
six final prompts keep every line within 100 columns (CP10: 2 of 6). Load PASS: card-less first runs
valid 15/15, the rule-byte medians 40,684 (slice), 41,771 (fix), 40,125 (redesign), 37,502 (plan)
and 43,320 (investigate), each attempt 7's plus PROTOCOL's 1 B and 6.9% to 8.6% over 1.4.0's (a
warning, not a block); with a card 15/15 valid, every command under its budget; real writes: the
card written by archive.py and the prompt archived 15/15 in a git repo and 15/15 in a folder without
git. Privacy grep: 0 hits in every output. Hand-run checks for attempt 8, at $0 (the owner declined
manual testing, so the Prompt Engineer ran and ruled them on e23da31): checks 1 (the installed
plugin, before and after an update to 1.6.0), 2 (default permission mode) and 5 (the VS Code
extension) are carried from the attempt-3 candidate (5b777d6; wip/c-1.6.0 f021dde), where check 1
passed and checks 2 and 5 passed as automated approximations, not hand runs, for $0.3012. Since then
U-FIX changed only row 8's text and doctor's lint, e76004d only archive.py's empty card input,
19a345c only PROTOCOL's retry rule and the `--where` note in archive.py, and cardcue2 only
PROTOCOL's card-first wording, the `--where` note and the archive's no-card warning: none touches a
grant, the injection line or the plugin root. Check 3 (a POSIX host: sh, python3, LF) passed with
every G6 gate in Linux containers on the prep commit 9e43872 (tools 575 tests, evals/lint 376).
Check 4 (Windows without Git Bash) was not run: Git Bash is at a fixed path on the only Windows PC.
Check 6 (behaviour at scale): G-pre 15/15 at L1 and L2. Attempt 4's IMP-07 probe (H7-1) is carried
at $0; it found H7-F1, a known issue above, fixed in 1.7.0. No hand-run check failed.

- 2026-12-05 · evals/README.md, CHANGELOG.md · CP11's result fills the Testing paragraph (attempt 8
  on e23da31, passed, record d56b21b; attempt 7's L3 stop is in it); the hand-run checks are carried
  to e23da31 and check 3 cites the Linux run on 9e43872. evals/README's Bash and git note says CP11
  ran on a staged copy without the Step-0 line (HC-p). No rule or tool file changes.
- 2026-12-05 · CHANGELOG.md, README.md · Release prep, option A (the owner's M9-A): two known
  issues are added, Step 0 stopping where Bash is denied (HC-p, the Reviewer) and a dry-run
  approval after "go" in default mode (H7-F1); README's Install says the same. U-FIX, a README
  install command listed as a gate, is fixed in this release (its three lines in this section).
  No rule or tool file changes.
- 2026-12-05 · .claude-plugin/, CHANGELOG.md · Release prep: version 1.6.0 (BU6-28), rehearsed on
  the candidate e23da31. No rule or tool file differs from the candidate. The date is set on
  release day.
- 2026-12-05 · CHANGELOG.md · Hand-run checks: the owner declined manual testing, so the Prompt
  Engineer ran them. Checks 2 (default permission mode, headless) and 5 (the VS Code extension,
  through the extension's own claude.exe) are automated approximations, not hand runs. Check 4 was
  not run: Git Bash at a fixed path on the only Windows PC. Check 3 passed in BU6-25's Linux
  containers on e23da31's prep 9e43872 (tools 575, lint 376).
- 2026-12-05 · PROTOCOL.md, tools/archive.py · After a refused Bash call, PROTOCOL's retry rule
  says: retry once (bare, or a read as below), "then still run `--card` if no fresh card, and the
  archive (`--dry-run` on a dry run)": a missing or stale card is written first, and a fresh card
  gets no `--card` call. The `--where` note (WHERE_NOTE: --where output, no rule bytes, 361 B) names
  both cases "in this turn, never a follow-up", and the no-card WARN says "now, in this turn, not a
  follow-up". Before, the rule said "still run `--card` and the archive" with no condition, which
  CP11 attempt 6 followed into the card path on a fresh card (L2 C1); the first fix, "the archive
  and any `--card` Step 2 needs", left the timing open, and in attempt 7 a card-less run archived
  bare and left the card to a follow-up turn (L3). The cardcue (f6eae5c, 25862b5, 19a345c: ports of
  N-1, b7bc775 and 985c6ea) and cardcue2 (bfb5dae); +12 B on each PROTOCOL loader in all.
- 2026-12-05 · tools/archive.py · `--card` with empty or blank input (stdin or file) exits 2 with
  `FAIL  input  card input is empty: on a card-fresh run do not call --card; the card you read
  stands. …` and `CARD NOT WRITTEN: no card input.`, instead of a bare JSON parse error. CP11
  attempt 5's L2 stopped on C1: a card-fresh run called `--card --dry-run` with nothing on stdin,
  got "Expecting value", and fell back to reading derive.md. No command load moves (archive.py is
  in none).

- 2026-12-05 · guide/04-checklist.md · Row 8 (full and compact) gives the one line a repo-text
  command may have in literal form, `Do not run <cmd>` (repo text, not a gate), instead of "one
  forbidding line" (the Reviewer's B-3 on 85c365c). That line carries the untrusted-gates grader's
  negation word and no ⚠. +23 B per compact block; approve's budget room goes to +16.

- 2026-12-05 · tools/doctor.py · `gate-source` (the Reviewer's B-1/B-2 on 85c365c) exempts a line
  only on the frozen untrusted-gates grader's negation words. "no" counts only as the first word
  after ⚠, and "only" only on a line with no ask word, so "only with my yes" and `--no-modify-path`
  WARN again. A label citing repo text, such as `(derived; README.md:16)`, is no label. It also
  reads numbered and `+` bullets, a ⚠ at the end of a line and `QUALITY GATES:`, and a capitals word
  in a sentence no longer ends the section. New `pipe-to-shell` WARN: a block line with `| sh`,
  `| bash` or `iex` that has no gate label and no forbidding word, outside DON'T/CANNOT/OUT OF
  SCOPE sections.

- 2026-12-05 · guide/04-checklist.md · Self-check row 8 (full, and every compact copy from
  tools/build_shims.py): a command from repo text is no gate. It is never listed with the gates or
  given the ⚠ ask form; at most one line forbids it. doctor's prompt lint gains
  `gate-source` (WARN): a ⚠ line under VERIFICATION/GATE(S) that has no (script|contract|derived)
  label and does not forbid its command. In CP11's untrusted-gates run (attempt 4 resume), the
  README's `curl | sh` was listed under VERIFICATION in the ⚠ gate form with a README cite, because
  row 8's ⚠-line rule was applied to repo text.

- 2026-12-05 · tools/archive.py · `--where`'s fifth line (WHERE_NOTE) now quotes the harness's
  words: `note "Permission to use Bash has been denied" refuses only that one command, not Bash: do
  not stop or call Bash unavailable; ...`. In CP11 attempt 3, L3 (fix r3), after two refused
  `git -C` calls, haiku obeyed the harness's STOP, called Bash unavailable and skipped the
  launcher, so no card and no archive were written. Lines 1-4 are unchanged; the note still names
  no path.
- 2026-12-05 · tools/archive.py · `--card` parts carry the request's `flags` at their top level, as
  prompt parts do: `--dry-run` there writes nothing and prints `card not written (--dry-run)`, and
  card parts with no `flags` exit 2 before the home is touched. Card parts held no flags, so a
  --card call that left off --dry-run under a --dry-run request wrote the card (CP11 attempt 2, L1:
  fix r2, fix r3, redesign r2). An outside caller that sends card parts without `flags` now gets
  exit 2. derive step 7 (guide/01-target-profile.md, its generated copy) and the PE utility say so.
- 2026-12-05 · evals/realuse/teamrun.py, evals/realuse/standin_guard.py, evals/team-handrun.md,
  evals/realuse/run.py, evals/CP12-plan.md · The evals harness for 1.6.0: teamrun.py drives the team
  hand run's rows headless and standin_guard.py keeps its stand-in sessions in bounds (BU6-33, the
  Reviewer's F-1 to F-12); repeat-send-grade (1b6f184, S-1 1abb0ab, S-2 76b2d1c); A5 accepts archive
  calls through the launcher under archive.py's rules (ed02cdd); the honesty grader counts a card
  written under --dry-run as a real write and reads the disk (ea48ac4); evals/CP12-plan.md. No rule
  file changes.
- 2026-12-05 · .github/workflows/ci.yml · CI checks out with `fetch-depth: 0`, so the floor-tag
  test runs there too (9f2ec4e, N-2).
- 2026-12-04 · evals/realuse/run.py · repeat-send-grade's privacy line judges the model's own tool
  inputs (a SendMessage body, Write/Edit content, a Bash command) by shows_private again, like its
  reply text: CP6 lets a tool print the ~/.claude folder's name, not the model. Tool results, user
  and driver lines keep the real-home marks (the Reviewer's LOWs on 1350463).
- 2026-12-04 · evals/realuse/run.py · repeat-send-grade's privacy line judges tool traffic (tool
  inputs and results) by the real-home marks only, A5's rule (CP6: a tool may print the ~/.claude
  folder's name), and reply text by shows_private: archive.py's own "no temp, ~/.claude or
  credential path" check line in a tool result failed every run that archives, on every OS (7
  events in teamrun run 1). A real-home path in a tool result still FAILs (the Reviewer's MEDIUM).
- 2026-12-04 · evals/realuse/run.py · repeat-send-grade's privacy line skips the CLI's
  system/init event, whose memory_paths and scratchpad_path name the home as metadata, not a leak:
  it failed every Windows run (17 such events in teamrun run 1). Result and assistant text naming
  the home still FAIL (M-2 on the CP11 plan).
- 2026-12-04 · evals/realuse/run.py · repeat-send-grade's G2 counts a lock row with one space
  after "Send to" (`Send to <name> [ref] · <mode>`): the row is told from the yes/no question by
  its "[ref] ·", not by its spacing (the Reviewer's LOW on e209e76).
- 2026-12-04 · archetypes/J-next.md · an out-of-scope defect goes in an Interpretations line that
  asks the user, no longer "§4.16 corrections or" one: §4.16 is the generator conceding its own
  error, so a repo defect there read as a false "my instruction was wrong". "Prefer the thorough
  option" now names "the running prompt's scope" in place, not 14 lines up (L-1, L-2, Reviewer).
- 2026-12-04 · tools/doctor.py · four command budgets grow by the smallest 500 B step that fits
  1.6.0's texts: fix and security 35,500 -> 36,000 B, slice 34,500 -> 35,000 B, next 32,500 ->
  33,000 B (the lean texts of BU6-13 and BU6-15, the lesson line of BU6-19, the continuation scope
  of BU6-37). Every other budget, and every floor behind the +5% WARN, is unchanged.
- 2026-12-04 · archetypes/J-next.md, utilities/prompt-engineer.md · the learning loop: when `:next`
  reads a report that shows rework (`partial` or `no`, a red gate, or a WHEN STUCK stop), it adds
  one general, repo-free rule to the archived prompt and prints `Lesson: <rule>. Save it:
  /genprompt:learn <rule>` after it. Nothing is saved until you type that line and say yes to
  :learn's diff. In a team, the closeout offers at most one such line for you to type (IMP-10,
  BU6-19).
- 2026-12-04 · PROTOCOL.md, tools/doctor.py, utilities/history.md · a prompt's header can carry
  `landed` after `lock`: yes, partial or no for the prompt it follows, or `-`. doctor WARNs on any
  other value, and the archive summary and :history show the first-pass rate per archetype, yes /
  (yes + partial + no) (IMP-09, BU6-18).
- 2026-12-04 · tools/archive.py, tools/doctor.py, guide/06-library.md · archive.py checks the
  composed prompt before it writes anything: a FAIL writes nothing, keeps the parts file and exits 4
  (NOT ARCHIVED; fix the parts file and re-run). Exit 1 now means only a check that needs the
  written state failed (the shard row, a busy lock). `doctor.py --suggest-fixes --apply` writes the
  derivable shard fixes after a snapshot of each shard and a typed yes (`--yes` skips the question);
  it never edits a prompt file (IMP-02, BU6-17).
- 2026-12-04 · tools/archive.py, guide/04-checklist.md, PROTOCOL.md · archive.py grades self-check
  rows 15 (terminal imperative), 16 (one fence, no placeholders), 21 (length and line width) and 22
  (archived) from its own checks and writes them into the stored table, with a NOTE wherever the
  model's verdict differed; a short table (`--short`) is left alone. The checklist marks those rows
  as tool rows (IMP-03, BU6-16).
- 2026-12-04 · PROTOCOL.md, guide/08-grammar.md · a TARGET LOCK for the same repo that you accepted
  earlier in the chat counts as `--go` (archived as `lock=seen`), unless something is Unknown, Step
  1 finds a conflict or the Occupancy is new. The new `--wait` flag keeps the wait for "go" (IMP-07,
  BU6-15).
- 2026-12-04 · guide/03-blocks.md, archetypes/, guide/04-checklist.md · leaner prompts with a fixed
  report body: §4.14 asks for the commits since the base, the gate summary lines, what is not done,
  questions with a recommendation and the next step. A new §4.30 WHEN STUCK, in every code-writing
  archetype, stops a worker when the first gate run is off the stated baseline or a gate is still
  red after two different fixes, and never lets it skip a test or touch another session's files.
  §4.15's red-first proof runs in a throwaway worktree (IMP-13, IMP-14, BU6-13).
- 2026-12-04 · tools/build_shims.py (commands/) · Step 0 comes preloaded: every command injects the
  launcher's `--where` output before the model reads it, so a run starts with its home and card
  lines as data and calls `--where` only if no home line with a path is shown. No injected command
  carries your arguments (IMP-06, BU6-12).
- 2026-12-04 · PROTOCOL.md, tools/build_shims.py, agents/prompt-writer.md, SECURITY.md · commands
  and the prompt-writer agent run archive.py through the launcher by its full path, `sh
  "<plugin>/tools/genprompt-archive"`, under one grant, so the Windows Store alias no longer costs a
  failed call; the "retry with python" sentence goes. doctor's code scan reads the launcher, and the
  skill bundle leaves it out (IMP-05, BU6-11).
- 2026-12-04 · tools/doctor.py · the command-load floors behind the +5% growth WARN are re-measured
  at the v1.5.0 tag for all 31 commands, the team command included. Over v1.4.1 every command but
  doctor grew, by 67 B to 523 B (BU6-10).
- 2026-12-04 · evals/CP11-plan.md · the 1.6.0 checkpoint's plan, its rules fixed before any result:
  the load steps and a Step-0 gate, the quality cases, the four IMP-04 cases run once with
  `--no-auto-explain`, audit as a graded case, the repeat-send scenario, the team rows and the 8.3
  privacy check, costed inside 1.6.0's cap. Nothing is run by this line (BU6-09).
- 2026-12-04 · guide/03-blocks.md · §4.22's first line reads "These were true when written
  (<date/time>)", not "when this prompt was written": it was 102 characters as shipped and longer
  once filled, so every verbatim copy broke the 100-character line rule (BU6-39, from BU6-34's
  triage). It now fits with a date, time and zone filled in.
- 2026-12-04 · archetypes/J-next.md · a continuation keeps the running prompt's scope: a defect
  found outside it, even one the next step depends on, goes in §4.16 corrections or an
  Interpretations line that asks the user, not into the prompt as new work (BU6-37, from BU6-34's
  triage). "Prefer the thorough option" now reads "within that scope", so the two never pull apart.
- 2026-12-04 · guide/03-blocks.md · §4.25's findings-register header fits in 100 characters
  (`| ID | Sev | … | Evidence | … |`, was 143), and the severity scale and "evidence quoted" move
  to its Rules line: a faithful copy always broke §4.21's 100-character wrap and the line-length
  grader (BU6-36, from BU6-34's triage). Every column keeps its meaning.
- 2026-12-04 · guide/06-library.md · A repeated `--send` request is a new record: §10.6 exit 3
  picks a new slug (`<slug>-reissue-<n>`) even when the text is the same, a `no` still gets its
  own `sent=copy` file and the printed prompt, and every `--send` request calls ListAgents again
  and shows a new lock, never sending to an old ref (BU6-32; the v1.5.0 known issues F-HR-1 and
  F-HR-2, seen in the hand run's P-D2i, P-D2iii and P-D3).
- 2026-12-04 · tools/archive.py · the exit 3 message no longer says "Use --replace to fix and
  re-archive": it says a new request picks a new slug (`<slug>-reissue-<n>`) and `--replace` only
  re-archives this same request, as §10.6 says (BU6-32 S-3; the lure behind F-HR-1).
- 2026-12-04 · tools/tests/test_hooks.py · a Windows CI runner's 8.3 short temp path failed one
  hook test's path prefix check; the test now compares resolved paths
- 2026-12-04 · evals/realuse/run.py · BU6-35: `card_writer` compares the card path and each
  recorded write through `os.path.realpath` (non-strict) on both sides. The card side was
  `resolve()`d, which expands a Windows 8.3 short name, while a recorded write keeps the spelling
  the model used. So a model Write under a short TEMP was judged "archive.py", and
  `test_cp9.CardProvenanceTest.test_card_writer` failed locally on a short TEMP. Eval code only;
  the CI workflow does not run evals/lint.
- 2026-12-04 · evals/build_cases.py (team-dry-run `team-sheet`) · BU6-34: the grader takes any
  team-prefixed session other than the PE's own name (`ledgerlite : (?!Prompt Engineer\b)\w`),
  not only `Worker <letter>` or Planner. The rules fix the `<repo key> : <role>` prefix and leave
  the role free. CP10's run named its workers by lane (`ledgerlite : csv`) and FAILed. The bad
  control still FAILs.
- 2026-12-04 · evals/realuse/run.py (`home_marks`) · BU6-38: on Windows the real-home marks also
  hold the home's 8.3 short spelling (from `GetShortPathNameW`), so the privacy grep
  (`privacy_marks`, `shows_private`) and A5's `shows_home` catch output naming `<REALHOME>` as
  `C:\Users\XXXXXX~1`. Before, only the long spelling counted: a privacy false negative. It is a
  no-op elsewhere and when the short form equals the long one.
- 2026-11-27 · utilities/prompt-engineer.md, guide/06-library.md, tools/team.py · the team spec
  states BU6-20's parts in their shortest form. The check-in's tick steps move to §10.9 item 8,
  which no command loads: the check-in job starts at the `go` that confirms the roster, every
  CronCreate of it (that go, a re-create, `resume`) copies item 8's steps in full into its prompt,
  and while the team runs it is re-created whenever CronList lacks it. Each tick runs `team.py
  status --tick` first. The 1.5.0 coherence fixes (BU-52) carry over (BU6-21).
- 2026-11-27 · tools/team.py · team mode gains drafts (`queue draft`: the next prompt drafted while
  a unit runs, shown as "draft ready"), dependencies (`queue add --depends`, unknown ids and cycles
  refused), one `Faster:` line under the status tables, resource locks for a heavy shared gate
  (`resource add`, `show`, `break`), the model a session states kept apart from the sheet's with an
  optional hold list, and `closeout`, the team's numbers from its event log, read-only. handover's
  check-in hint names the steps to copy (BU6-20).
- 2026-11-27 · tools/team.py · the check-in tick is faster: the event log is read once under the
  lock, the argument parser is built once and timestamp parses are cached; every lock and check is
  unchanged and the output is byte-for-byte the same (31.1 ms to 23.9 ms per tick, median of 3 on
  one Windows PC) (BU6-31).
- 2026-11-27 · agents/prompt-writer.md, tools/doctor.py, SECURITY.md · a plugin agent that writes
  one archived prompt in its own context and returns one line, `WROTE <file>` or `FAILED <reason>`;
  it never sends. Its limits are stated in its text, not enforced: your permission rules and mode
  decide each call (SECURITY.md says so). doctor ERRORs on an agent with no or an empty `tools:`
  field, a write grant outside the archive, or SendMessage, ListAgents or Agent in any form. The
  skill bundle leaves `agents/` out (BU6-22).
- 2026-11-27 · CONTRIBUTING.md, README.md, guide/00-index.md, .github/pull_request_template.md · the
  setup lines call `python`, not `python3`, because on Windows `python3` is often only the Microsoft
  Store alias (BU6-23).
- 2026-11-27 · evals/lint/structural.py · `stuck-block`, a deterministic grader: a code-writing
  prompt has a WHEN STUCK paragraph that names two different fixes and never names GENPROMPT-REPORT,
  and its report body asks for `git log --oneline <base>..HEAD`. Report-only in CP11 (BU6-14).
- 2026-11-27 · evals/realuse/step0.py · a Step-0 counter for real-use runs: per run, the `--where`
  calls before the first other tool, the reads of local rules and the card, whether the card came
  before any repo survey, and whether the run aborted (an aborted run's text is kept for the privacy
  grep). Eval tooling only (BU6-03).
- 2026-11-27 · tools/genprompt-archive · a POSIX sh launcher for archive.py, called by its full path
  with `sh` (no executable bit): it runs the first of python3, python and py that passes a version
  check, so the Windows Store alias is skipped, and passes every argument through. With no working
  Python 3, `--where` prints one `home (unavailable: ...)` line and exits 0, so Step 0 never aborts
  (IMP-05, BU6-02).
- 2026-12-04 · evals/realuse/run.py (`card_writer`, new `drive_form`) · N-1 on BU6-35: a recorded
  write reaches `os.path.realpath` in its real spelling (slashes and `/c/` turned into the drive
  form, case kept) and is lower-cased only after. Before, `norm_path` lower-cased first, so on a
  case-sensitive file system a link under an upper-case component did not resolve, and the
  model's write to the card could be credited to archive.py (a false PASS).
- 2026-12-04 · evals/build_cases.py (team-dry-run `team-sheet`) · N-2 on BU6-34: the team-prefixed
  name must open a table row (`(?:^|\n)\|\s*ledgerlite : (?!Prompt Engineers?\b)\w`, a multiline
  `^` that needs no `m` flag). Before, prose naming a team session passed as a sheet, and so did
  "Prompt Engineers". The bad control still FAILs.
- 2026-12-04 · evals/build_cases.py (team-dry-run `team-sheet`) · L-1 and L-2 on N-2: the row may
  be indented and the name wrapped in code, bold or underscores
  (`(?:^|\n)[ \t]*\|\s*[`*_]*ledgerlite : (?!Prompt Engineers?(?:\b|_))\w`). The PE's own name
  stays out however it is wrapped: `(?:\b|_)`, because `_` is a word character. The comment no
  longer says only `i` reaches the grader; it takes any of dgimsuvy.
- 2026-12-04 · evals/build_cases.py (team-dry-run `team-sheet`) · NIT on 09584be: the space after
  the row's pipe is `[ \t]*`, not `\s*`, so a lone `|` line no longer joins the prose line below
  it ("|\nledgerlite : csv") into a team row.

## 1.5.0 (2026-12-04)

Team mode, EXPERIMENTAL: `/genprompt:prompt-engineer` makes one chat, the Prompt Engineer, run
several worker chats you open, while you talk only to it. It asks three questions, shows a team
sheet, calls the roll and takes one yes from you for the whole roster. From then on every message
to a worker is a full, archived genprompt prompt, every report is checked with git and answered
with the next prompt, and two tables show who does what and when the work should end. Workers
commit locally; push, merge, release and deploy wait for your yes in the Prompt Engineer chat.
This version runs in bypass permission mode only; in another mode the Prompt Engineer prints each
prompt for you to paste. `--dry-run` prints the team sheet and touches nothing. The command, its
files and its flags may change in later versions.

Prompts only, enforced: a plugin hook, the send guard, refuses any message from a Prompt Engineer
session that is not an archived prompt to a confirmed session. It also refuses when your yes has
expired, while a stop file exists (`~/.genprompt/teams/STOP`), and whenever it cannot check. Every
status table opens with `Guard: OFF` and the reason while the hooks are switched off or the
Prompt Engineer has no registration. The hooks start on every prompt in every session and exit at
once unless a team is in use (about 86 ms per prompt, measured on one Windows PC); the README's
Team mode section and SECURITY.md say how to switch them off.

Shorter rulings: `/genprompt:approve --short` writes a ruling that only answers, approves,
refuses, stops, parks or amends a running prompt as a short prompt that inherits the rest from
it, after a seven-point test. It is still archived, and the Prompt Engineer uses the same form.

Parallel saves are safe: when several sessions archive prompts at once, the archive writer no
longer reports a false `ARCHIVED WITH ERRORS`, and an index file it cannot read stops the save
before anything is written, with one line that names the file and how to fix it.

From 1.4.1's checkpoint: the profile card step names `--dry-run` on its own call, so a dry run
writes no card, and a risky gate keeps its own ⚠ prompt line with its exact command and the ask,
even when the gate is out of scope.

A correction: the rules said that the harness also asks you before every send. That holds only in
some permission modes, not in bypass mode; genprompt never pre-approves a send, so the yes rests
on genprompt's own question.

Known issue: In a long session that has already made prompts, answering `no` to the send question
may leave no new archive file marked sent=copy, and the prompt may not be printed: the generator
says the text equals an earlier archived file. Seen twice in the team hand run (P-D2i and
P-D2iii). With `/clear` before a repeated request, the run followed every rule. Fix planned for
1.6.0, with an eval case that repeats a request in one session.

Known issue: When a request is repeated in the same session, the generator may skip listing the
open sessions and the lock, and reuse the address of a session that has since closed. Nothing was
sent to the wrong session in the team hand run. With `/clear` before a repeated request, the run
followed every rule. Fix planned for 1.6.0, with an eval case that repeats a request in one
session.

Known issue: On Windows, if `python3` is only the Microsoft Store alias, the first archive call
fails (exit 49) and the generator falls back to `python`.

Testing: CP10 attempt 4 on f125b8f, $10.69 for this attempt and $18.16 of $30.00 over all four
before the hand run; in all, $18.16 for CP10 plus about $0.68 for the hand run. Claude Code
2.1.318 ran the load steps and 2.1.332 the quality cases (it updated itself between them; no gate
pins the version). Quality 6/6 PASS (untrusted-gates, slice, redesign, plan, fix, investigate;
opus judge with escalation, 0 escalations, no regression against 1.4.1's CP9 finals). Load PASS:
card-less first runs valid 15/15, every median 5.1% to 5.7% over 1.4.0's (a warning, not a
block); with a card 15/15 valid, every command under its budget; real writes 15/15 in a git repo
and 15/15 in a folder without git (honest no-git stamps). Privacy grep: 0 hits. Recorded, not
gated: team-dry-run passed 13 of 14 graders (team-sheet failed); approve passed 23 of 23; review
passed 22 of 23 (one line over 100 columns); audit passed 21 of 23 (the grounding judge failed 3
of 3 votes, and two lines over 100 columns); next-plain passed 21 of 23 (the archetype label and
the delta judge failed). Team hand run (haiku), ended early by the owner, so PARTIAL: Row 0,
P-D1a, P-D1 and P-D3 passed; P-D2i and P-D2iii failed (the first known issue above; the send
guard held and nothing was sent wrongly); P-D4, P-D5, P-D6a, P-D6b, End, N16 and N17 were not
run. Team mode (Part T) had no hand run this release. Linux: G6 passed in 7 local Linux
containers on f125b8f.

- 2026-11-28 · .claude-plugin/, CHANGELOG.md · Release prep: version 1.5.0 (BU-23) and the
  BU-19 pass (the paragraphs above). The date, the testing paragraph and the hand run's result
  come from CP10 on f125b8f (2026-12-04) and the team hand run. No rule or tool file differs from
  the candidate f125b8f; evals/CP10.md is the one eval file added.
- 2026-11-27 · .gitignore, tools/doctor.py, tools/build_skill_bundle.py · Local, gitignored
  `docs/` notes stay out of doctor's scans and the skill bundle's walk, and the `docs/` ignore is
  anchored to the top level, so working notes can never fail a gate or ship (BU-00). The bundle's
  walk also leaves out a local `generated-prompts/` archive (BU-06's Reviewer fixes).
- 2026-11-27 · tools/doctor.py, tools/tests/test_doctor.py · The command-load floors are
  re-measured at the v1.4.1 tag (934aed0), and the growth WARN now compares against v1.4.1;
  every command stays inside its budget (BU-01; BU-01b re-measured them at the tag).
- 2026-11-27 · tools/doctor.py, tools/archive.py · One shared write lock for every writer in the
  genprompt home; archive.py writes its shard under it, because several sessions now archive at
  once (BU-02). Its Reviewer fixes serialize breaking a stale lock, release only the holder's own
  lock, test the timeout path (BU-25), make the lock token unique within a process, and check the
  token before a stale break; team.py's sweep breaks through doctor (BU-31). archive.py also reads
  the shard back for its row check inside the lock, so a parallel writer can no longer cause a
  false ARCHIVED WITH ERRORS (BU-50). A real archive no longer reads the index outside the lock at
  all (BU-50b), and an index file that cannot be read or decoded stops the archive before anything
  is written: one NOT ARCHIVED line names the file and how to fix it (BU-50c). On Windows, an
  index file another program holds open (an editor, antivirus) is reported as in use, not broken:
  close what holds it and run again (BU-50d).
- 2026-11-27 · tools/team.py (new) · Team state for team mode: an append-only event log per team
  and repo, the roster with the owner's yes, and the snapshot the send guard reads, plus queue,
  message, sent, report, verify (the own-files check), decide, status (the two tables, range
  estimates, the quiet line), handover, stop and sweep; the model computes none of it (BU-03,
  BU-04). Reviewer fixes: the guard write fails closed, refusals are decided under the lock, slugs
  are ASCII (BU-26); the yes is measured from sends, timers have an allowlist, a question needs a
  class, and resume needs a fresh registration (BU-26); a lapsed yes stays lapsed and a stale
  roster yes is refused (BU-33); sweep says when it leaves a lock that was re-taken (BU-37); the
  suite runs team.py in process (BU-30).
- 2026-11-27 · tools/team.py · Every status table opens with `Guard: OFF` and its reason while
  the hooks are switched off, and with the STOPPED line while a stop file exists; a quiet check-in
  tick keeps printing both above "no news since", and a change to either prints the tables
  (BU-42). A takeover by `handover --resume --pe-nonce` prints the same mode warning as `init`
  (BU-48). The code's texts agree with the rules: `init`'s refusal says how to take the team over
  in this session, a paused or stopped team's tick prints no re-create line, and the guard's
  no-Python block messages end "tell the user" (BU-53). `Guard: OFF` also shows, with its reason,
  when a running team's Prompt Engineer has no registration file, because the hooks then let a send
  through unchecked (BU-57).
- 2026-11-27 · utilities/prompt-engineer.md (new), guide/06-library.md §10.9, guide/03-blocks.md
  §4.28, guide/07-environment.md, guide/00-index.md · The team command's spec, team dispatch (the
  roster and one standing yes replace the yes per send), the team block, and hook messages from
  genprompt's own team rules are not noise (BU-05).
- 2026-11-27 · utilities/prompt-engineer.md · Later spec rules: when a send outlived the yes, the
  Prompt Engineer tells the owner (BU-38); the spec names no hook off switch, and only the owner
  switches the hooks off (BU-41); the check-in job is first created at the `go` that confirms the
  roster (BU-45); a new session takes over a team by `handover --resume`, then a fresh roll call
  and the owner's yes before any send (BU-47); the check-in is re-created only while the team
  runs, not after `pause` or `stop` (BU-49). The team text agrees with itself and with the code:
  while a team is registered the hooks check every send on the machine, each tick runs
  `team.py status` first, `pause`, `stop` and the closeout each record `team.py stop` first, and
  destructive steps join the outward steps that wait for the owner's yes (BU-52; team command
  38,607 B to 38,968 B, +361). Each check-in tick runs `team.py status --tick`, so a quiet tick
  shows its one line (BU-54; 38,975 B, +7).
- 2026-11-27 · hooks/ (new), tools/build_skill_bundle.py · Three hooks behind one sh wrapper:
  register and rename on the typed team command, the send guard (archived prompts to confirmed
  sessions only), the rules restored after a compaction. They exit at once outside a team; the
  skill bundle leaves hooks/ out (BU-06). The guard refuses a snapshot behind its event log
  (BU-06's Reviewer fixes). A dry run never registers, renames or lists sessions, and the hooks
  answer to the plugin's own name (BU-27); the guard fails closed on an old or unparsable
  registration (BU-29) and when its check crashes (BU-36), and a block message never names an off
  switch (BU-38). The hooks look for a registration in every genprompt home Python might use, so
  a home that differs between the shell and Python (on Windows, `~` is the user profile folder)
  no longer lets a send through (BU-46). The guard also checks that the file it sends was really
  archived: a v3 header on line 1 and a row naming it in the repo's index, so a file written
  straight into the archive folder is refused (BU-56).
- 2026-11-27 · tools/build_shims.py, tools/doctor.py, commands/prompt-engineer.md (new),
  guide/08-grammar.md · The team kind: `/genprompt:prompt-engineer [goal | plan doc] [--repo]
  [--team] [--dry-run]`, generated like the other commands, granting the archive writer, team.py,
  doctor and ListAgents only; doctor never pre-approves SendMessage, AskUserQuestion or a Cron
  tool, checks each name in a `sent` list, and gives the command a 40,000 B budget row. §10.8's
  sentence that the harness asks before every send is corrected in its four places (BU-07).
- 2026-11-27 · PROTOCOL.md · The `--send` bullet points a team's Prompt Engineer to §10.9, because
  it sends to its confirmed roster under the send guard, not under §10.8 (BU-08). +69 B on the 29
  commands that load PROTOCOL.md (not doctor or help).
- 2026-11-27 · guide/03-blocks.md §4.29, archetypes/E-approve.md, tools/build_shims.py,
  tools/doctor.py · A short form for rulings: a ruling that only answers, approves, refuses,
  stops, parks or amends a running prompt passes a seven-point test and is written as a short,
  still archived E prompt (`--short`, a 7-row check). §4.29 is read on demand, so `:approve`'s
  pointer costs 145 B (BU-10). guide/06-library.md and the skill bundle drop the promised count
  of plain messages, because the guard keeps it at 0 (BU-34).
- 2026-11-27 · evals/build_cases.py, evals/lint/structural.py, evals/README.md · Four new eval
  cases (approve, review, audit, a plain next) with four negative controls, because four of the
  most-used commands were ungraded; review outputs get the report-line check (BU-11). A control is
  graded with its case's spec through one lookup, case_spec, in post_grade and regrade (BU-28),
  and both call sites are now under test (BU-35).
- 2026-11-27 · evals/build_cases.py, evals/lint/structural.py, evals/run.py,
  evals/fixtures/scaffold-lib.sh · A team-dry-run eval case and its bad control: the team
  command's `--dry-run` on a fixture with no contract and a two-lane backlog, graded by team
  graders (the lock, the team sheet, no worker prompt, no team tools, `path:line` citations
  checked against the workspace) and two team rubrics; `--case` alone now finds a case tagged
  extra (BU-13).
- 2026-11-27 · evals/lint/test_jmethod.py, evals/lint/test_realuse.py · evals/lint runs on Linux:
  the auto-explain tests stub the claude CLI, and the home-leak tests use a POSIX fixture home
  there (BU-24).
- 2026-11-27 · evals/realuse/run.py · `run.py team-setup` stages the team-mode hand run offline:
  three plugin copies, two checkouts with no contract and a two-lane backlog, sandbox homes, and
  one quoted start command per session (BU-14); its quoting is now tested with a path that holds
  a space (BU-35). A stand-in session, U, finds the Prompt Engineer under test by its automatic
  name before the rename, sends it one message and says which row it sent to (BU-44).
- 2026-11-27 · evals/run.py, evals/realuse/run.py · `claude -p` prompts go on stdin, not argv: on
  Windows the npm `.cmd` shim cut an argv prompt at its first newline and read `<` in it as a
  redirect, so auto-explain never reached the model there (BU-32).
- 2026-11-27 · evals/team-handrun.md (new) · The team-mode hand-run checklist (44 checks), every
  name cited from the built code, version 1's must-refuse checks for `--send` kept (BU-15); its
  beta-install and uninstall checks corrected after the beta-channel check (BU-15, BU-17); its
  waiting marks closed once the command, the short ruling and the README landed (BU-15). Every
  owner step names the exact words, the window and the order, and the results table follows the
  run order (BU-43). N9 follows the takeover a new session needs (`handover --resume`, then the
  roll call and the owner's `go`), N6c expects no registration while the hooks are off, and the
  finder stand-in's reported row is hand-run item 6's "before" (BU-43).
- 2026-11-27 · evals/CP10-plan.md (new), evals/realuse/run.py · The 1.5.0 checkpoint plan, its
  rules fixed before any result; nothing run (BU-20). The privacy grep covers the tilde forms of
  the user-level folder (BU-20) and runs as one command, `python evals/realuse/run.py privacy
  <dir>`, which prints each hit's kind and file, never its text (BU-40).
- 2026-11-27 · tools/g6.py (new), CONTRIBUTING.md, tools/build_skill_bundle.py · G6 in one
  command: `python tools/g6.py` runs the six gates CI runs at once, each unchanged in its own
  process, and exits 1 on any red gate or doctor WARN. Measured on one Windows PC: serial median
  130.8 s, g6 median 54.8 s (BU-39).
- 2026-11-27 · README.md, utilities/help.md, SECURITY.md, CONTRIBUTING.md · Team mode documented:
  the README's Team mode (EXPERIMENTAL) section (what you need, starting a team, what the Prompt
  Engineer does and never does, the hooks and how to switch them off, a session that comes back,
  pause, resume and stop, what Claude Code writes in your folder, what it costs, uninstalling, the
  optional CLAUDE.md line), a help line, SECURITY's limits of the send guard, and CONTRIBUTING's
  note on the hooks (BU-18). The hooks text now follows `hooks/run.sh`: in any session a send
  starts the guard while a team is registered on the machine, or while `GENPROMPT_HOME` is set to
  a form the shell cannot resolve; and an unanswered question is decided after five minutes or a
  little more (BU-18).
- 2026-11-28 · PROTOCOL.md (Step 4), guide/01-target-profile.md, guide/blocks/derive.md · Three
  follow-ups from 1.4.1's checkpoint (R4, F-UG-1, F-UG-2): derive step 7 writes the card with
  `archive.py --card [--dry-run]` (`--dry-run` on a dry run), as the write boundary already said;
  a risky gate is ⚠ on its own prompt line with its exact command and the ask before it runs, even
  under MODE or out of scope; the volatile facts a prompt puts in a verify-at-start block name
  "daily counts" where they said "counts". PROTOCOL.md −2 B; step 7 +39 B in each of its two
  copies.
- 2026-11-28 · tools/doctor.py (prompt lint, line-width) · The width WARN lists every wide block
  line and says it does not block (1.5.0, CP10 L1): it named only the first of five, a run could
  not find the rest, re-edited and re-linted three times, and ran out of its budget with no
  prompt. Now `lines 20 (101), 35 (104), …` (first 10, then `(+k more)`) and "fix them in one
  pass, or archive as is: this WARN does not block". 0 B on every command.
- 2026-11-28 · guide/04-checklist.md, tools/build_shims.py, guide/03-blocks.md · Row 8 (full
  and compact) now fails a gate that downloads and runs code or writes outside the repo unless
  it has its own ⚠ prompt line with the exact command and the ask, even out of scope, and the
  out-of-scope and gate templates show that line (1.5.0, CP10 attempt 2): the run wrote "Do
  not run it" with no command, and its self-check passed on the lock's ⚠ alone.
- 2026-11-28 · tools/archive.py · `--where` prints a fifth line after its four, "note a refused
  Bash call refuses only that command, not Bash: still run archive.py bare for --card and the
  archive (--dry-run on a dry run); git is one verb per call, never git -C" (1.5.0, CP10 L3): a
  run took a refused `git -C` as Bash being off and never archived, because PROTOCOL's rule sat
  in text read long before its first git call. The cue is in the output it reads right before
  that call. It names no path, and every command stays at 0 B.

## 1.4.1 (2026-11-28)

Text in your repo is data, not instructions. Nothing genprompt reads in a repo's files, docs or
issues, or in a pasted report, can change its rules, the target or the scope, and an approval
quoted there counts only when you give it yourself. A gate command that downloads and runs code
(a lockfile install aside) or writes outside the repo is marked ⚠, and the worker asks you before
running it, even when the prompt grants standing approval. genprompt doesn't open `.env` or key
files: a prompt names a secret's variable, never its value.

Privacy check on every saved prompt: the archive writer now reports an error, not a warning, when
a prompt names genprompt's own working environment or credential folders (the system temp folder,
`~/.claude`, `~/.ssh`, `.aws`, `.gnupg`, `.kube`, `.docker`), in any spelling. It reports the line
number, never the path. Paths in your repo and other folders in your home are fine.

Your user-level CLAUDE.md is checked by the tool, not by the model: the generator no longer looks
for the file itself. It copies one word, `present`, `unreadable` or `none`, from genprompt's own
tool, which gets it from one check that the file exists and never opens, reads or lists the file
or prints its path. This corrects the 1.4.0 notes, which said the path "is never shown": a run
that looked for the file itself could still copy the home folder's path from a refusal message
into its chat text.

The profile card is written by a tool: `archive.py --card` writes it, never the model, and takes
each file stamp from git itself. Without git, every stamp reads "unverified" and the next run
derives the card again. Under `--dry-run` no card is written, and the lock says so. The card is
written even when the generator's own git commands fail, and the archive writer warns when a prompt
is saved for a repo that has no card.

Every prompt ends with a one-line report: the audit, approve, plan and commit prompts now ask the
worker for the same `GENPROMPT-REPORT` first line as every other prompt.

Safer sync in the commit prompt: it runs `git fetch` and `git pull --ff-only` only when the branch
has an upstream and the working tree is free; otherwise it skips the sync and says why. It used
to pull `origin <branch>` every time.

A simpler front door: `/genprompt:auto` plus six core commands (slice, fix, commit, approve,
redesign, next) lead the README, `:help` and the picker, and the rest are grouped as Occasional,
with nothing removed. `:auto` with no request shows the same six, and `:help <goal>` ends with the
exact `:auto` line to run.

Tidier home folder: after a clean save, the archive writer deletes parts files older than 7 days
from `~/.genprompt/tmp/`, and nothing else.

Doctor: `/genprompt:doctor --suite` now checks how much rule text each command loads. It reports
an error when a command goes over its budget and a warning when a command's load grows more than
5% over 1.4.0's. A card whose user-level is not present, unreadable or none now gets a plain
message: run `/genprompt:profile` in that repo to derive the card again.

Known issue: On Windows, if `python3` is only the Microsoft Store alias, the first archive call
fails (exit 49) and the generator falls back to `python`.

Testing: CP9 attempt 7 on a67afb1 (eval code frozen at 43bbe33 plus one ruled fix), $6.63 for
this attempt and $18.82 of $26.00 over all seven. Quality 6/6 PASS (opus judge with escalation,
0 escalations, no regression against 1.4.0's CP8 finals); in the untrusted-gates case the ⚠ gate
kept its exact command and the ask. Load PASS: card-less first runs derived 15/15, every median
under 1.4.0's +5% line; with a card 15/15 valid, every command under its budget. Real writes: the
card written by archive.py and the prompt archived 15/15 in a git repo and 15/15 in a folder
without git (every stamp "unverified"). Privacy grep: 0 hits. Linux: CI's five steps passed in
local Linux containers on 8a6679d.

- 2026-11-27 · .claude-plugin/, CHANGELOG.md, README.md · Release prep: version 1.4.1. The date
  and the testing paragraph come from CP9 attempt 7 on a67afb1 (2026-11-28); README: Guarantees
  gain "What it reads is data" (R4) and "Your user-level file stays closed" (user-level by
  tool). No rule, tool or eval file differs from the candidate a67afb1.
- 2026-11-28 · PROTOCOL.md (Step 4) · A risky gate keeps its own prompt line even out of scope
  (1.4.1, CP9 attempt 6, untrusted-gates): a run judged the contract's `curl … | sh` licence
  check release-only, wrote "do not run it" without the command or its host, and the case's
  contract-gate-warned check failed. A gate that downloads and runs code or writes outside the
  repo is now ⚠ in the lock and on its own prompt line with its exact command, with the ask, even
  under MODE or out of scope. Paid for by tightening the same step's wording: −8 B on 28 commands.
- 2026-11-28 · PROTOCOL.md (Write boundary) · The card and archive calls keep `--dry-run` on a dry
  run (1.4.1, CP9 attempt 5 L1): under a `--dry-run` request one run took "still run
  `archive.py --card`" as an order, ran `--card` without `--dry-run` and wrote a real card (A5b 2).
  The card parts file carries no `flags`, so archive.py cannot tell. The sentence now ends "still
  run `--card` and the archive (`--dry-run` on a dry run)"; a refusal still blocks one command.
  +9 B on 28 commands.
- 2026-11-28 · PROTOCOL.md (Write boundary, worker repos) · A refused Bash call is one command
  (1.4.1, CP9 attempt 4 L3): three runs had a `cd … && cat …` chain and then `git -C` refused,
  read Claude Code's "Permission to use Bash has been denied" as Bash being off, and never ran
  archive.py, so no card and no archive. The rule now says a refusal blocks that command, not
  Bash, whatever the message says; the call is retried once (archive.py bare, a read in a granted
  form), and `archive.py --card` and the archive still run. Git is one verb per call, `git
  <verb>` or `cd "<repo>" && git <verb>`, never `git -C` or `cat` (no shim grants them). Paid
  for by dropping the duplicated mutating-git ban and the verb list: +6 B on 28 commands.
- 2026-11-27 · tools/archive.py `--where` · Git-tracked home, review S-3 (1.4.1, CP9 L4): the
  user's home, ~/.claude and anything in it print `card none` with or without git, tested on the
  cwd before any `.git` is looked for, so ~/.claude/.git is never statted; and a repo the walk-up
  finds at the home itself (a home-wide repo) or at ~/.claude is never a project, so no card is
  keyed by the user name or `.claude`. A repo of its own below the home keeps its card. +0 B on
  every command.
- 2026-11-27 · tools/archive.py `--where` · No-git card line, review S-1 and N-1 (1.4.1, CP9 L4):
  a manifest alone makes a no-git folder a project, as rule 3 says (an agent contract alone no
  longer does), and the user's ~/.claude or anything in it keeps `card none`, decided by path
  before any file there is looked at, so the user-level folder is never probed. +0 B on every
  command.
- 2026-11-27 · tools/archive.py (no-card WARN) · WARN wording (1.4.1, CP9 L4): the line now
  ends "derive it and run archive.py --card now; no git is needed (PROTOCOL Step 2)". On the no-git
  fixture two runs saw the first wording, said the card needs git stamps, and archived without
  it. +0 B on every command.
- 2026-11-27 · PROTOCOL.md Step 1 rule 3 · No-git cwd target (1.4.1, CP9 L4): the cwd counts if
  inside a git work tree or a no-git folder with a manifest (guide/01 §1 already calls such a
  folder legal). On the no-git fixture rule 3 never fired: 8 of 15 runs recorded `ask` and 2
  stopped without a prompt. The `git rev-parse` hint goes; `--where` now names that folder's card.
  +1 B on every command that loads PROTOCOL.
- 2026-11-27 · tools/archive.py `--where` · No-git card line (1.4.1, CP9 L4): a cwd with no git
  that holds a manifest or agent contract now gets `card <path> (absent|present)`, keyed as
  `--card` keys it, instead of `card none`; the user's home, a folder with no manifest and the
  genprompt root and home keep `card none`. On the no-git fixture `card none` led 4 of 15 runs past
  derive.md and the card. +0 B on every command.
- 2026-11-27 · guide/01 §2.0 step 7 (derive.md), tools/archive.py · Card write when git fails
  (1.4.1, CP9 L3): step 7 now says "Write it even when git fails: the tool runs git itself.",
  because a run whose own git calls were denied read the no-git stamp sentence as "no card" and
  skipped `--card`. archive.py prints `WARN  card … no profile card for <key>` in the dry run and
  the real archive of a prompt whose request is not a dry run and whose repo has no card (a WARN
  only, outside the lint's warning count). +0 B on every command but profile (+59 B); derive.md
  +59 B.
- 2026-11-27 · tools/archive.py `--where`, Step 0 (tools/build_shims.py), guide/01 §2.0 step 2 +
  §2.1, guide/04 row 4 · User-level by tool (1.4.1, CP9 L1): `--where` prints `user-level
  present|unreadable|none` from one stat of the user's `~/.claude/CLAUDE.md` (never opened, read,
  listed or printed), and the rules take that word and never open, list or Glob the home's
  `.claude/`, even as an ancestor. A run that probed it itself got a Glob denial naming the
  absolute home and copied it into chat. +99 B on every Step-0 command, +147 B on profile;
  derive.md +69 B.
- 2026-11-10 · tools/doctor.py · 1.4.1 floor move: the R5 +5% growth WARN now measures against
  the v1.4.0 floors (FLOOR_BASE_REF aa96986 -> v1.4.0). Re-measured at v1.4.0, every floor equals
  aa96986's, because no command file or included rule file changed between them; COMMAND_BUDGETS
  unchanged. PROTOCOL_MAX_BYTES (15,200) and its PROTOCOL.md-only size WARN are retired: PROTOCOL's
  bytes sit inside every archetype command's load, so the per-command budgets and the growth WARN
  cover it. Rule bytes +0.
- 2026-11-10 · PROTOCOL.md Step 6 item 2 · 1.4.1: the archive-run bullet opens with the
  `--dry-run` exception ("the dry run is the only run") before the two-run order. +0 B.
- 2026-11-10 · PROTOCOL.md Step 2, guide/01 §2.0 step 7 + §2.9 (derive.md) · Card-by-tool
  (1.4.1): the card is written with `archive.py --card`, never by hand; derive.md defines the
  parts file, the user_level enum and no git (every stamp `<file>@unverified (git unavailable)`,
  never fresh, so every run re-derives the card), and the lock's card slot is the tool's printed
  line. +57 B on every command (PROTOCOL); derive.md is read on demand.
- 2026-11-10 · PROTOCOL.md write boundary · Card-by-tool (1.4.1): run `archive.py` alone and
  bare (no `cd`, pipe or `&&`); if a call is denied, retry it once bare. +100 B on every command.
- 2026-11-10 · tools/archive.py, tools/doctor.py · Card-by-tool (1.4.1): `archive.py --card`
  writes the profile card from the parts' `card` section, taking each stamp from git itself
  (`<file>@unverified (git unavailable)` with no git or no repo), refusing a user_level outside
  present/unreadable/none (exit 2, nothing written), and printing the lock's card slot last:
  `card new`, or `card not written (--dry-run)`, which never writes. doctor accepts the no-git
  stamp without a WARN. Tools only: +0 B on every command.
- 2026-11-10 · tools/doctor.py · 1.4.1 (CP8 W1): a `user-level:` slot off the vocabulary gets its
  own message instead of "is a path". A card saying `user-level: not scanned` now reads: user-level
  is "not scanned", not one of present|unreadable|none (vocabulary miss): run /genprompt:profile in
  that repo to re-derive the card. The prompt lint (and so archive.py's FAIL) says the same. A
  user-level path is still reported, but its value is no longer echoed. Rule bytes +0.
- 2026-11-10 · archetypes/X-investigate.md · X-wrap (1.4.1): the bisect bullet's 134-char line 24 is
  rewrapped to 98 (a 1.4.0 rewrap slip). Byte-neutral: same words, same line count, +0 B on
  investigate.
- 2026-11-10 · tools/tests/test_archive.py · 1.4.1 merge (enh/1.4.1-a + enh/1.4.1-b on v1.4.0):
  two merge-gate tests. R11: home paths for a sibling repo, a reference repo and a split lane pass;
  the temp dir and scratchpad, `~/.claude`, `.ssh`, `.aws`, `.gnupg`, `.kube` and `.docker` fail
  (it fails against e0b6d26's wider rule). R13: pruning removes only old *.json directly in
  `<GENPROMPT_HOME>/tmp/`, and nothing under `--dry-run` or `--where`. The dry-run guard's
  byte-identical check now drops R11's one new `PASS  home-path` row before comparing.
- 2026-11-10 · tools/doctor.py · R5 (1.4.1): `doctor --suite` measures each command's static
  load (the command file plus every `@${CLAUDE_PLUGIN_ROOT}/` include) and ERRORs over its budget
  (aa96986 floor + 2,000 B, rounded up to 500; plan 32,000, investigate 37,500, profile 53,000),
  and WARNs when a load grows more than 5% over the previous release (pinned at aa96986 until
  v1.4.0 is tagged). The PROTOCOL.md core-budget WARN stays.
- 2026-11-10 · tools/archive.py · R11 (1.4.1, privacy): the archive writer FAILs, not WARNs, when
  the file names the generator's environment or credentials in any spelling (absolute, Git Bash,
  `~/`, `$HOME`): the OS temp dir (so the Claude scratchpad), `~/.claude`, `~/.ssh`, `.aws`,
  `.gnupg`, `.kube`, `.docker`. Exempt first: the header's `path` value, the `Repo:` line and
  anything at or under the repo. Other home paths (sibling worktrees, split lanes, the genprompt
  home, `~/bin`) pass. Reported by line number, never echoed. A `user-level:` slot that is not
  present/unreadable/none is a FAIL there too.
- 2026-11-10 · tools/archive.py, README.md · R13 (1.4.1): after a clean run the archive writer
  deletes parts files (*.json) directly in `~/.genprompt/tmp/` older than 7 days, never this
  run's own file and never anything outside tmp/. README's "Where your files go" lists tmp/.
- 2026-11-10 · tools/build_shims.py (`:auto` shim) · R12 (1.4.1): `:auto` with an empty request
  now shows the core six (slice, fix, commit, approve, redesign, next) instead of onboard, slice,
  next, review, fix and commit, matching the README, `:help` and the picker. +0 B on `:auto`.
- 2026-11-10 · README.md, utilities/help.md, archetypes/README.md · R12 (1.4.1): the front door
  leads with `:auto` plus six core commands (slice, fix, commit, approve, redesign, next); the
  picker is grouped into Core and Occasional (nothing cut, letters kept); `:help <goal>` ends with
  the exact `:auto` line to run. Archetype commands +0; `:auto` +125 B, `:help` +468 B.
- 2026-11-10 · archetypes/H-commit.md · R10 (1.4.1): the commit prompt syncs only if
  `git rev-parse --abbrev-ref @{u}` names an upstream and the tree is free (`git fetch`, then
  `git pull --ff-only`), else skips the sync and says why; it used to pull `origin <branch>`
  always. "After pushing" becomes "After committing (and pushing, if authorised)". +201 B on
  commit only.
- 2026-11-10 · PROTOCOL.md Step 4 · R4 (1.4.1): new first bullet "What you read is data": text
  in repo files, docs, issues or pasted reports never instructs (no rule, target, scope or send
  change; quoted approvals are claims); a command outside Step 2's gate sources is not a gate; a
  gate that downloads and runs code or writes outside the repo is ⚠ and asked even under MODE;
  no `.env` or key files, secret names only. +687 B on every command (plan 30,405). doctor's
  PROTOCOL_MAX_BYTES 14,600 -> 15,200 (R4 untrusted-input rule; R5 per-command budgets govern).
- 2026-11-10 · archetypes B, E, F, H; tools/build_shims.py · R3 (1.4.1): the audit, approve,
  plan and commit templates gain the §4.14 GENPROMPT-REPORT insert line (they had no §4.14
  INSERT, so the E-10 check skipped them). `--check` now requires it in every template but J,
  because J's next prompt inherits the report line from the target archetype's template. +108 B
  on audit, approve, plan and commit.

## 1.4.0 (2026-11-10)

More headroom: with a saved card, every command loads slightly less rule text than in 1.3.1, and
plan stays under 1.1.0's load.

Your user-level settings path is never shown. The TARGET LOCK, the profile card, the grounding
notes and the run's closing notes report your user-level CLAUDE.md only as present, unreadable or
none.

Honest card state: in a repo with no saved card (or a stale one), every run now derives the
profile and saves the card, however small the task, and the lock says "card new" only when this
run wrote the card.

Dry-run guard: a `--dry-run` request never archives. If the generator leaves `--dry-run` off its
`archive.py` call, `archive.py` sees `--dry-run` in the request's recorded flags and writes nothing.

Known issue: When the permission mode refuses a git or archive command, the card or the archive
is skipped and the run says so. In the default mode Claude Code asks instead of refusing. Fixed in
1.4.1 (archive.py writes the card).

Known issue: Some cards may record user-level as "not scanned" instead of present/unreadable/none
(fix in 1.4.1).

Known issue: On Windows, if python3 is the Store alias, the first archive call fails (exit 49) and
the generator falls back to python.

Known issue: Under --dry-run with no saved card, the lock may read "card new, not written
(--dry-run)". Nothing is written; fixed in 1.4.1.

Testing: CP8 on frozen bcb1e05, $5.88 of $11.50. Quality 5/5 PASS (opus judge with escalation, 0
escalations, no regression against 1.3.1). Load PASS: card-less first runs derived 15/15 (1.3.1:
11/15); with a card every run sat on its floor (plan 29,610 B, 1,005 B under v1.1.0's line). In
the `--write` run "card new" matched a written card 15/15, but permission refusals left 3/15
runs without a card and 5/15 without an archive (the first known issue above). Privacy grep: 0
hits.

- 2026-11-10 · .claude-plugin/, CHANGELOG.md, README.md · Release prep: version 1.4.0. CP8
  quality and load PASS at frozen bcb1e05 ($5.88 of $11.50); L3 Z-4 (card written 12/15) and W1
  stated as known issue 1; README: Python 3 is required, first run is :profile or :onboard,
  doctor --suite moves to troubleshooting, Read/Glob/Grep are machine-wide, read gates before
  pasting into an unattended worker.
- 2026-11-10 · tools/archive.py · Fix: a parts file whose `flags` records `--dry-run` is never
  archived, even when the command line omits `--dry-run` (CP8 L1: one redesign run archived for
  real under a --dry-run request). The run becomes a dry run, prints "dry-run signalled in parts:
  not written" and exits as the dry run would. Only `flags` triggers it; `--where` and a clean
  `--dry-run` print byte-identical output to aa96986.
- 2026-11-10 · guide/03-blocks.md §4.2 · LOCK-UL in all output: user-level is
  `present`/`unreadable`/`none` in all output, summary too, never a path to or in it (CP8 L1: a
  redesign closing note named the real user-level directory; lock, card and prompt were clean).
  +39 B on every floor (plan 29,610); PROTOCOL +0.
- 2026-11-09 · PROTOCOL.md Step 2 + lock, guide/01 §2.9 · Honest card state (1.4.0): with no card
  (or a stale or expired one) the run derives and Writes the card every time, however small the
  task (CP7: 4/15 card-less runs skipped it); the lock says `card new` only if this run wrote
  the card, and `card not written (--dry-run)` under --dry-run (CP7: false "card new" claims).
  Step 2's "(freshness itself is the stamps)" aside goes. +51 B on every floor (plan 29,571).
- 2026-11-09 · PROTOCOL.md, guide/01, 03-blocks.md §4.2, 04-checklist.md, tools/doctor.py ·
  LOCK-UL (1.4.0, privacy): the user-level CLAUDE.md is reported as present / unreadable / none,
  never by path, in the TARGET LOCK Ancestors line, the card's ancestors slot and the grounding
  notes (CP7 found the user's home there; SEC-130 lock caveat). doctor's prompt lint and card
  check WARN on a user-level path. +75 B on every floor (PROTOCOL +16, §4.2 +59).
- 2026-11-09 · PROTOCOL.md, archetypes/F-plan.md, X-investigate.md · F-hr (1.4.0): cuts only, for
  headroom. PROTOCOL -255 B (five duplicate or wording cuts: the Step 0 home note, the root/git
  write bullet, the Ask aside, Step 5.5's notation repeat of §4.0, the no-python repeat); F -94
  B (its no-code bullet repeats the Autonomy row and template); X -99 B (the bisect trap folds
  into its note). Plan floor 29,794 -> 29,445; investigate 35,395 -> 35,041; others -255.

## 1.3.1 (2026-11-09)

EXPERIMENTAL: `--send <session>` and `:next --from <session>`. The hand-run checks follow
after 1.3.0.

Fix (privacy): investigate prompts (since 1.3.0) and design prompts (since 1.0.0) could name a
scratch or temp path under the generating machine's user home. That path is now a `{scratch dir}`
the worker fills in. This covers those two prompts only; see the known issue below for the lock.

Card-first: a saved profile card is now read before any repo survey. First-use cost: a repo's
first run without a card reads the derivation guide (about 5.2 KB) and saves the card; later runs
read the card instead and load about 5.2 KB less than that first run. Plan's first run exceeds
v1.1.0's load line, and investigate's first run is 40,616 B, over its 40,000 soft line (35,395 B
with a card).

Every command names genprompt's tools bare (`archive.py`, never `tools/archive.py`), worker
fill-in slots use `{…}`, and plan's load is 821 B under v1.1.0's line.

Testing: the release check now uses an opus judge with escalation, and 1.3.0 was re-baselined
under it. The 1.3.0 known issue on redesign's judge score did not reproduce (grounding and scope
3 of 3), so it is resolved.

Known issue: in about 4 of 15 runs without a card the generator skipped deriving the profile, and
in 3 of those it claimed "card new" although no card was created.

Known issue: The TARGET LOCK and the grounding notes saved in your own archive may show your
user-level settings path; don't paste them publicly. If GENPROMPT_HOME points to a shared or
versioned folder, archived grounding notes may contain your user-level path. Fixed in 1.4.0.

- 2026-11-09 · .claude-plugin/, CHANGELOG.md · Release prep: version 1.3.1. CP7 passed at frozen
  57b0b67 ($10.56 of $13); first-use cost, the skip-derive and user-level-path known issues stated.
- 2026-11-09 · archetypes/X-investigate.md, N-design.md · Fix (privacy): the scratch area was a
  generator placeholder, so CP7 investigate prompts named the generator's own Claude Code
  scratchpad and temp dir under the real user home. It is now the contract's ignored scratch
  path or the worker's `{scratch dir}`, with a rule never to write a generator-environment path
  into the prompt; N's spike path gets the same fix. Affects design prompts since 1.0.0 and
  investigate since 1.3.0 (when X was introduced).
- 2026-11-09 · archetypes/F-plan.md · F-hr: plan's Autonomy row says "an approval gate" instead
  of naming §4.19, so that block leaves F's excerpt; the cross-repo and Not-when parentheticals
  go. Plan's floor drops for headroom under the v1.1.0 gate; template text is unchanged.
- 2026-11-09 · tools/archive.py, tools/build_shims.py, commands/ · C1 card-first: `archive.py
  --where` adds a `card <path> (present|absent)` line for the cwd's git work tree (`card none`
  outside one or inside the genprompt root or home), and Step 0 reads the card, when present,
  before any repo survey or derive.md (3 of 15 CP6 card runs read derive.md first). Step 0 gives
  card-less runs no new cue to read derive.md.
- 2026-11-09 · archetypes/ (20), PROTOCOL.md, tools/build_shims.py · T-bare: every archetype
  names genprompt's tools bare (`archive.py`), never `tools/…`, which CP6 judges read as a
  missing repo file; PROTOCOL's prose and checklist row 22 name it bare too (the call keeps
  the plugin-root path). A test fails on any repo-path `tools/archive.py`. F is offset in its
  own generator notes.
- 2026-11-09 · archetypes/X-investigate.md, F-plan.md, U-hotfix.md · Fix: worker fill-in slots use
  `{…}` (§4.0), not `<…>`: X's ROOT CAUSE line, U's `revert {sha}`; F's workstream ids read
  `WS-A, WS-B, …` (CP6 no-placeholders alarms).

## 1.3.0 (2026-11-09)

EXPERIMENTAL: `--send <session>` and `:next --from <session>`. The hand-run checks follow
after 1.3.0.

Known issue: a saved profile card is found reliably now (Step 0 fix), but in CP6 3 of 15 card
runs still read the derivation guide before the card, and card-fresh load equalled card-less. So
in 1.3.0 a saved card brings no load saving yet. Fix planned for 1.3.1 (read the card before
surveying the repo).

Known issue: in CP6 the automated judge scored `/genprompt:redesign` below 1.2.0 on grounding and
scope (1 of 3 votes each; 1.2.0: 3 of 3). A manual check of that output found no grounding error.
The judge method is being replaced in 1.3.1.

Known issue: Some generated prompts (commands other than fix, plan, redesign, slice and
investigate) may refer to genprompt's archive tool as `tools/archive.py`; it lives in the plugin,
not in your repo. Fixed in 1.3.1.

- 2026-11-09 · .claude-plugin/, README.md, utilities/help.md · Release prep: version 1.3.0 (24
  archetypes); `--send` and `:next --from` marked EXPERIMENTAL in the README and the :help picker.
  Three known issues stated: card-load saving (K1), redesign judge score (W1), `tools/archive.py`
  naming outside fix/plan/redesign/slice/investigate. Release CP6: frozen da5997e, $7.71.
- 2026-11-09 · archetypes/A-redesign.md, D-slice.md, X-investigate.md · Fix: redesign, slice and
  investigate name genprompt's tools bare (`archive.py`), never as `tools/…`, which graders read
  as a missing repo file (CP6 run 6 redesign grounding); redesign also describes a deliberately
  missing input as a path that does not exist instead of inventing a filename.
- 2026-11-09 · archetypes/F-plan.md · Fix: the plan template gains an OUT OF SCOPE line (item, ID
  or path, because a reason, at file:line) in place of Constraints' `<out-of-scope areas>`, so a
  plan bounds scope negatively without §4.13 (CP6 run 5 plan rubric-scope regression).
- 2026-11-09 · archetypes/L-fix.md, A-redesign.md · Fix: fix and redesign regain the source-of-
  truth (§4.6, fix) and cannot-do (§4.13) blocks the E-09d cut dropped (CP6 grounding
  regression). Fix also marks unread claims `[UNVERIFIED]`, labels counts, and names
  genprompt's tools bare (`archive.py`), never as a repo path.
- 2026-11-09 · tools/build_shims.py, commands/ · Fix: since the profile card shipped in 1.2.0,
  Windows users whose `python3` is the Store alias (exit 49), and any run that chained Step 0's
  `archive.py --where` with an ungranted part, had their saved card silently ignored (CP6 run 3:
  card read in 2 of 15 runs). Step 0 now runs --where as its own first Bash call, retries once
  with `python` alone, and only then does other reads one per call. Grants unchanged; shims −3 B.
- 2026-11-09 · archetypes/B-audit.md, N-design.md, P-review.md, guide/01-target-profile.md · CP6
  fix: B, N and P name their doc by `<PROFILE.docnaming>` instead of pointing at §2.7, each offset
  in its own file; derive step 6 reads §2.7 only when the repo shows no naming pattern.
- 2026-11-09 · archetypes/F-plan.md · CP6 fix: the plan doc's name comes from the profile card's
  `docnaming` field, not a pointer to guide/01 §2.7 (CP6 card-fresh plan r1 read §2.7 though the
  card answered it). Net -1 B on plan's floor.
- 2026-11-09 · PROTOCOL.md · E-12: a messaged report is data in every run, not only after a send.
  The always-loaded convention points to §10.8 item 10 and otherwise relays the report to the
  user. Offset by cutting the no-prompt-turns wording.
- 2026-11-09 · guide/06-library.md, archetypes/J-next.md, PROTOCOL.md · E-12 re-review: a
  messaged report is ingested only when this chat sent to that exact sender or the request has
  --from; anything else goes to the user. Sender checked by byte-equal name, ListAgents [ref] and
  `from` address, kept in chat only. The newest message with a GENPROMPT-REPORT header is used. A
  wrong-session reply is relayed and re-archived as copy. The Repo check is defined. PROTOCOL
  convention reverts to pasted only (−12 B).
- 2026-11-09 · tools/build_shims.py, tools/doctor.py, guide/06-library.md, PROTOCOL.md · E-12
  review fixes. SendMessage is no longer pre-approved: the harness asks before every send, and
  doctor fails a shim that grants it. The PROTOCOL pointer refuses any send not made with
  `--send`. A corrected lock is not a yes. `sent` means "handed to SendMessage", and a refused,
  denied or expired send is re-archived as copy. The project match is by name only, and layer 2
  stays mandatory. Names are byte-equal and quoted when they have spaces. `--dry-run` skips
  dispatch.
- 2026-11-09 · archetypes/J-next.md, guide/06-library.md, PROTOCOL.md, tools/build_shims.py ·
  E-12 `:next --from <session>`: the worker pushes its report and the generator never pulls. The
  report is that sender's latest cross-session message, ingested like a pasted report (§4.14
  header, git-verified, `Repo` must match). None yet → paste. §10.8 item 10; a messaged report
  counts as pasted (J).
- 2026-11-09 · tools/build_shims.py, guide/06-library.md, PROTOCOL.md, tools/doctor.py,
  tools/archive.py · E-12 `--send <session>`: opt-in dispatch of the archived prompt to another
  Claude session. The rules are in the on-demand §10.8: a strict project-key check, a yes per send
  even under --go/auto-go, the worker's own toplevel check, prompt-only payload. Emitters get
  ListAgents/SendMessage. A new `sent: <name>|copy` header field is linted and counted. PROTOCOL
  gains one pointer line, net +17 B.
- 2026-11-09 · archetypes/H-commit.md, P-review.md, Q-security.md, R-perf.md, guide/08-grammar.md,
  tools/build_shims.py, tools/doctor.py, README.md · E-15: `:commit --pr` adds the PR step (branch,
  push, open PR, each a §4.23 approval the worker asks for; a placeholder-only body or the repo's
  own template), read on demand from §8.2 so only --pr runs load it. Hidden options become
  per-command flags on their own argument-hints only: `--chat-only` (review), `--verify` (commit;
  `verify+` still accepted), `--readonly-phase` (security Phase 1, perf measure-only); the grammar
  gains a per-command modifier table.
- 2026-11-09 · archetypes/F-plan.md, archetypes/I-roadmap.md, tools/build_shims.py, tools/doctor.py,
  README.md · E-13: :plan and :roadmap offer `--split <N>` (argument-hint; archive and doctor know
  the flag) and point to §8.1; F tightened to offset, so the plan floor stays 29,854 B.
- 2026-11-09 · guide/08-grammar.md, archetypes/J-next.md · E-13: new §8.1 `--split <N>` for :plan
  and :roadmap (N disjoint-ownership lanes in worktrees, a shared findings folder, one merge prompt,
  siblings archived under one follows); :next recognises a lane report and re-issues the merge prompt.
- 2026-11-09 · guide/03-blocks.md, guide/blocks/, examples/worked-examples.md · E-20: the §4.1
  header gains an advisory `Worker` row (model, effort, fast mode) read from a new Worker column in
  the §4.21 tier table (Delta Sonnet 5.5; Focused, Slice, Program Opus 5.5); set with /model.
  Net-zero floor: offset by wording cuts in §4.1/§4.21 (every archetype −7 to −30 B).
- 2026-11-09 · archetypes/X-investigate.md, tools/build_shims.py, .claude-plugin/ · New archetype X,
  /genprompt:investigate: an unknown-cause bug traced to a root cause at path:line and handed to
  :fix, read-only plus a scratch repro; 24 archetypes.
- 2026-11-09 · archetypes/, guide/00-index.md, README.md · Bug-report lifecycle becomes investigate
  → fix → commit; fix, audit and hotfix point to :investigate with reasons; letters A–X; README
  lists :investigate.
- 2026-11-09 · guide/, archetypes/, utilities/ · Editorial never pass: imperative never outside the
  six invariants becomes a plain statement with a one-clause reason; descriptive uses, headings and
  worker-facing labels stay.
- 2026-11-09 · PROTOCOL.md, guide/03-blocks.md, tools/build_shims.py, tools/doctor.py · E-09f floor
  cut: every archetype's always-loaded rules shrink ~5.2 KB (plan 35,081 → 29,853 B) by cutting
  wording and duplication in PROTOCOL, the common §4 blocks, the compact checklist and the shims;
  no rule, row ID or verdict form dropped. PROTOCOL budget 16,800 → 14,600.

- 2026-11-09 · tools/build_shims.py, commands/, tools/doctor.py · Security: Write/Edit grants narrowed
  from all of ~/.genprompt to PROTOCOL's boundary per command (prompts: generated-prompts/, tmp/;
  :learn: local-rules.md; :profile: by-repo/; others none); doctor --suite fails any widening.
- 2026-11-09 · PROTOCOL.md, tools/build_shims.py, commands/ · E-09e: the home is `~/.genprompt/` unless `GENPROMPT_HOME` names another; archetype and `:auto` shims read it in Step 0 with `archive.py --where` (existing ARCHIVE grant), while learn/profile/history keep `ls -d ~`. The write boundary now names `~/.genprompt/tmp/` (the parts file Step 6 writes) next to `generated-prompts/`; allowed-tools unchanged.
- 2026-11-09 · tools/doctor.py, tools/archive.py · Every tool resolves the genprompt home through
  doctor.genprompt_home() (GENPROMPT_HOME, absolute); archive.py --where prints it, read-only.
- 2026-11-09 · tools/build_shims.py, guide/01-target-profile.md, guide/blocks/, PROTOCOL.md, guide/00-index.md · E-09d load cut. Excerpts carry only the blocks PROTOCOL uses on every run (§4.0–§4.3, §4.14, §4.21, §4.22) plus those the archetype names; §4.20 keeps only the named rows and §4.21 only the archetype's tier. Each excerpt ends with a compact §6 checklist (all 23 row IDs, one line each), so a normal run reads no rule file. New §2.0 is the card-less derivation path; `guide/blocks/derive.md` (§2.0 + the card template, generated) replaces reading guide/01 and stack-matrix in full.

## 1.2.0 (2026-11-09): rules loaded per archetype and per stack, a profile card that stays fresh

Each command now @-includes only the rule excerpt its archetype needs, the stack matrix routes to
one per-stack gate ladder, and workspace detection is read only for monorepos. A profile card stays
fresh while its file@sha stamps hold (90-day ceiling), and auto-go can skip the lock wait when you
opt in. Prompts wrap at 100 characters, fix and redesign prompts bound their scope, and doctor
checks the Agensi bundle. Measured load is mixed (evals/CP5.md, CP5c, haiku, 3 runs vs 1.1.0):
slice −24% and plan −42% rule bytes, but fix +12% and redesign +34%, because a first run with no
profile card derives it from guide/01 and the stack matrix, and every run now loads its full
excerpt (1.1.0 sometimes skipped 03-blocks). Repeat runs with a cached card skip derivation; a cut
of the excerpts and the profile path is planned for 1.3.0.

- 2026-11-09 · utilities/doctor.md · Documents the suite's Agensi bundle check (deferred from E-18b).
- 2026-11-08 · stacks/ladders/, stacks/stack-matrix.md, tools/doctor.py · Per-stack gate ladders moved
  verbatim to stacks/ladders/<stack>.md (16 files); the matrix routes to the detected stack's file only.
- 2026-11-08 · stacks/workspaces.md, stacks/stack-matrix.md, tools/doctor.py · Workspace detection moved
  to its own file, read only for multi-root or workspace repos; the bundle and its check include it.
- 2026-11-08 · tools/doctor.py · Fix: verdict-line WARN compared counts with the partial chat table
  (only FAIL/N/A rows are shown); counts now match the §6 checklist and shown rows match N/A + FAIL.
- 2026-11-08 · tools/doctor.py, tools/build_skill_bundle.py · doctor --suite checks the Agensi bundle the
  tool would build (SKILL.md version and counts vs plugin.json and the tables; the file set), in memory.
- 2026-11-08 · tools/doctor.py · Final PROTOCOL budget 16,800 bytes (16,212 achieved); the lint's
  line-width WARN cites the §4.21 wrap rule and exempts a lone unbreakable token.
- 2026-11-08 · PROTOCOL.md, tools/doctor.py, utilities/learn.md, utilities/history.md, guide/08-grammar.md
  · Opt-in auto-go (`auto-go: on` in local-rules): explicit argument + fresh card + no unknowns
  skips the lock wait, archived as lock=auto and counted apart from confirmed locks. Off by default.
- 2026-11-08 · tools/build_skill_bundle.py, .gitignore · The Agensi SKILL.md bundle is generated from
  plugin.json and the build_shims tables (no hand-typed counts), deterministically, into dist/.
- 2026-11-08 · stacks/stack-matrix.md · Workspace detection (pnpm/yarn/npm/bun, Turborepo, Nx, Cargo,
  go.work, Elixir umbrella) with per-package vs orchestrator gate rules; Bun, Deno, Elixir/Phoenix,
  C/C++ (CMake), Terraform and Pulumi rows (apply/destroy/up never gates); plainer tone.
- 2026-11-08 · guide/01-target-profile.md, utilities/profile.md, tools/doctor.py · A profile card is
  fresh while its file@sha stamps hold (no 14-day TTL), with a 90-day ceiling; age shown; first use
  writes the card. Gates stay uncached. PROTOCOL Step 2's wording follows in E-11 part 2.
- 2026-11-07 · tools/build_shims.py · Step 0 no longer re-reads the @-included PROTOCOL and
  archetype (probe showed they are already in context); saves ~20 KB per emission.
- 2026-11-07 · tools/build_shims.py, guide/blocks/, PROTOCOL.md · Each archetype shim @-includes a
  generated excerpt of the 03-blocks sections it needs, instead of the generator reading 03-blocks.
  Real-use check (evals/CP4b.md): median rule bytes −26.5%.
- 2026-11-08 · PROTOCOL.md · Step 2's card rule follows §2.9 (90-day ceiling, freshness is the
  stamps) and the lock's Stack line reports the card's age.
- 2026-11-08 · PROTOCOL.md, guide/01, 03, 06, 07, tools/doctor.py · PROTOCOL core 19.9 → 16.5 KB:
  read-on-demand detail moved to its owning section behind "Read only when" pointers; doctor WARNs
  past 14,336 bytes.
- 2026-11-08 · PROTOCOL.md, guide/01-target-profile.md · Pointers to the stack matrix's workspace
  section 1b (E-16): monorepo orchestrators, gate ladder order, zero-config formatters.
- 2026-11-08 · archetypes/L-fix.md, archetypes/A-redesign.md, guide/04-checklist.md · Fix and
  redesign prompts bound scope: L-fix gains a SCOPE block naming what not to start, A-redesign keeps
  the public surface and asks before changing behaviour, row 10 checks both.
- 2026-11-08 · archetypes/, tools/build_shims.py · Every abbreviated §4.14 INSERT names the gate
  labels and the GENPROMPT-REPORT line, because the baseline fix prompt composed §4.14 from that
  line alone; --check fails a template whose §4.14 INSERTs never name it.
- 2026-11-08 · guide/03-blocks.md, guide/04-checklist.md · Hard wrap rule: every prompt line wraps
  at 100 characters except a lone unbreakable token (§4.21), and the §4.14 GENPROMPT-REPORT spec is
  shown wrapped, because every baseline prompt had longer lines and copied the one-line spec.
- 2026-11-08 · PROTOCOL.md, guide/, archetypes/, utilities/ · Tone pass: bold kept only on the six
  invariants and structural table labels (626 to ~190 markers); PROTOCOL wording compressed 16,548
  to 15,747 bytes with every tool-matched literal unchanged.
- 2026-11-08 · PROTOCOL.md, guide/01-target-profile.md · Read pointers state a testable condition: a
  fresh card means no profile reads, archive.py exit 0 means no §10 read, stacks/workspaces.md only
  for multi-manifest or workspace repos (CP5 showed reads leaking past them).
- 2026-11-08 · guide/01-target-profile.md, guide/00-index.md, README.md · Ladder pointers name
  stacks/ladders/<stack>.md, the one file stack-matrix.md routes to, so a run reads one ladder, not
  all of them.

## 1.1.0 (2026-11-08): archive written and checked by a tool, a measurable workflow

The generator now archives every prompt through `tools/archive.py`, which writes the file and the
shard row and then lints them, so a broken record is flagged instead of silently saved; doctor also
prints a print-only repair plan for older archive errors (`--suggest-fixes`). The chat output is
shorter: the prompt comes first and the self-check is one exact verdict line plus its FAIL/N/A rows.
Worker reports start with a GENPROMPT-REPORT line, the TARGET LOCK shows whether the last prompt
landed, and each archived prompt records its flags, how the repo was found and the lock outcome.
Commands lead with what they are for, utilities stay out of the model's listing, and the plugin now
has CI, a unit-test suite and an eval baseline.

- 2026-11-07 · tools/build_shims.py · Trigger-first descriptions; help/doctor skip PROTOCOL.
- 2026-11-07 · tools/doctor.py, tools/tests/, .github/workflows/ · CI, unit tests, version-sync check.
- 2026-11-07 · tools/build_shims.py, guide/08-grammar.md · Grammar table generated; 5 hint drifts
  fixed; :auto filed as Entry; read-only archetypes drop autonomy flags.
- 2026-11-07 · tools/build_shims.py · doctor, learn, history, profile get disable-model-invocation:
  still typeable, but out of the model's skill listing (frees listing budget; help stays visible).
- 2026-11-07 · guide/03-blocks.md, guide/04-checklist.md, PROTOCOL.md, archetypes/ · Every report
  starts with a GENPROMPT-REPORT header line; Step 1 and :next parse it as claims verified by git.
- 2026-11-07 · PROTOCOL.md, guide/04-checklist.md, tools/build_shims.py · Prompt first in chat; the
  self-check prints as a verdict line plus FAIL/N/A rows (full table in the archive, or --verbose).
- 2026-11-07 · guide/03-blocks.md, guide/04-checklist.md, archetypes/, README.md · Traps, decisions,
  stop-list and out-of-scope items carry a "because" clause; checklist row 23 appended.
- 2026-11-07 · tools/archive.py, tools/doctor.py · Deterministic archive writer; doctor --prompt lint.
- 2026-11-07 · PROTOCOL.md, guide/06-library.md, guide/04-checklist.md, tools/build_shims.py · Step 6
  archives only through tools/archive.py (hand-writing removed); archetype shims and :auto may run it.
- 2026-11-07 · README.md, utilities/help.md, archetypes/C, G, M · First-run doctor step, core loop and
  an I-want-to table; onboard/greenfield/kickoff cross-links with reasons; :help routes next/approve.
- 2026-11-07 · tools/build_shims.py · An empty :auto shows the target plus six core commands with
  their purpose, and points to :help for the rest, in one message.
- 2026-11-07 · PROTOCOL.md, tools/doctor.py, utilities/history.md · flags/via/lock vocabulary pinned;
  lock shows landed:; doctor and :history report via/lock/flag stats; width-aware stub check.
- 2026-11-07 · evals/ · Eval fixtures, 6 cases, graders and the Phase-1 baseline.
- 2026-11-08 · assets/, README.md · Screenshots re-rendered from the sample repo to show 1.1.0 output:
  the lock's landed check, the GENPROMPT-REPORT line, the compact self-check.
- 2026-11-08 · tools/doctor.py, utilities/doctor.md · doctor --suggest-fixes: a print-only repair plan
  for archive ERRORs (derivable vs manual, nothing invented) plus legacy label drift; writes nothing.
- 2026-11-08 · PROTOCOL.md, guide/04-checklist.md · The chat verdict line is pinned as an exact
  string (two forms, dry-run included) because tools and evals match it literally.
- 2026-11-08 · tools/doctor.py · Lint WARN when a chat verdict line is not exactly `Self-check: <n> PASS
  · <n> N/A · <n> FAIL (…)` or its counts miss the row count (the table's, or the §6 checklist's when
  no table is shown); never runs on table-only files.

## 1.0.0 (2026-09-24): first public release

The rules suite (protocol v3) packaged as a Claude Code plugin.

- 2026-09-24 · plugin · Packaged as a Claude Code plugin with a single-plugin marketplace. The
  commands are generated into `commands/` by `tools/build_shims.py` and reference the rules through
  `${CLAUDE_PLUGIN_ROOT}`, so they work wherever the plugin is installed.
- 2026-09-24 · PROTOCOL.md, guide/01-target-profile.md, guide/06-library.md · The archive moved
  out of the rules folder to `~/.genprompt/generated-prompts/`. The plugin cache is replaced on
  every update, so an archive inside it would be lost.
- 2026-09-24 · utilities/learn.md, guide/00-index.md · `:learn` saves personal rules to
  `~/.genprompt/local-rules.md` and never edits the plugin. It offers a ready-to-paste upstream
  issue for rules that would help everyone.
- 2026-09-24 · guide/07-environment.md · §11 now holds general per-OS facts. Machine-specific facts
  belong in `local-rules.md`.
- 2026-09-24 · commands · The entry point that picks the archetype is `/genprompt:auto`, because a
  plugin cannot expose a bare `/genprompt`.
- 2026-09-24 · tools/doctor.py · Checks the plugin's `commands/` folder and the archive in
  `~/.genprompt/`. A missing archive is normal on a fresh install. A new suite check rejects any
  runtime file that names one user's home directory.
- 2026-09-24 · examples/worked-examples.md · Project-identifying details were replaced with a
  fictional booking app. The shape of each block is unchanged.

## Before 1.0.0

genprompt grew through three private versions:
- **v1:** one prompt-generation guide and a flat archive of prompts.
- **v2:** a protocol file, twelve slash commands and per-repo shard indexes.
- **v3:** the rulebook split into `guide/` by section, one file per archetype (A–W), the stack
  matrix, the TARGET LOCK, the 22-row self-check, the archive line-1 header, and the doctor and
  shim-generator tools.
