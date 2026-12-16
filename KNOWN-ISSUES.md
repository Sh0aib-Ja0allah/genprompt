# Known issues

The issues known in the current release, grouped by where you would meet them. The three that
matter most in the default two-chat loop are also in the README's
[Before you rely on it](README.md#before-you-rely-on-it) box. Each release replaces this page; the
issues of earlier releases are in [CHANGELOG.md](CHANGELOG.md).

## Known issues in 1.11.1

<!-- VERSION-PLACEHOLDER: this heading becomes "Known issues in 1.12.0" with the version bump
(test_links pins it to plugin.json's version). Every item below is written for 1.12.0. -->

### Every session

- The picture, the evidence forms and the warning on a test suite are instructions to the model, not
  checks that stop a prompt, so a prompt may still lack one. Since 1.12.0 the archive's lint warns
  when a prompt for a screen lacks its `LOOK FIRST` lines, or a suite that may reach an outside
  system lacks its `⚠ may reach` and its check, as it already warned about a decision that names no
  source; a warning does not stop the prompt. In the release test they held where tried: the live
  check in 3 of 3 prompts, the picture in 1 of 1. Before you paste a prompt for a screen, look for
  its `LOOK FIRST` lines; before one whose tests call an outside service, look for `⚠ may reach` on
  its test gate, with a check that names a fake or a block, not a setting.
- If you go back to 1.8.4 or earlier, its tools refuse a record that 1.9.0 or later wrote, because
  of the version at the end of the first line: its prompt check (`doctor.py --prompt`) reports an
  error, and team mode does not send that prompt. The prompt itself is unharmed, so you can paste
  it. `:history`, `:next` and new prompts work as before. 1.9.0 to 1.11.1 read 1.12.0's records.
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
  gets Claude Code's dialog, and so does every write with the hooks off. The write after `yes` was
  allowed by the hook in one headless test run (CP20); the case of a path through a link or a
  junction was not measured in a paid run.
<!-- CP21-PLACEHOLDER: Every session. (1) The 1.11.1 item "`:profile`'s smaller load (25,141
bytes, from 53,444) has no paid-run measure" is removed: 1.12.0's harness starts claude.exe behind
the npm shim (lane X). If CP21 does not measure :profile, put back: "- `:profile`'s smaller load
(24,177 bytes in 1.12.0, 53,444 in 1.11.0) has no paid-run measure: <CP21's reason>." (2) Add
CP21's count to the folder-above item ("..., <n> in CP21"). (3) If CP21 ran a screen prompt or a
live suite, replace "In the release test they held where tried: ..." with CP21's counts, and say
whether the archive lint's new warnings fired. (4) The twelve new eval cases (release, roadmap,
design, docs, kickoff, onboard, hotfix, upgrade, security, cleanup, test, perf) are report-only:
if CP21 ran none, add an item saying the 1.12.0 rules of those commands have no paid-run
measure. -->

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
  left side by side, and a vague source added ("studies show"), are WARNs, not FAILs.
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
<!-- CP21-PLACEHOLDER: Humanize. The 1.11.1 item on a lone weak word ("features") is removed: since
1.12.0 a weak sign in the paragraph of a strong or medium one, up to about 150 words away, acts
(CP20 hz-injection). If CP21 ran hz-injection or hz-claims, add their result here or drop this
note; if a judge still failed a rewrite for a weak word, put back an item that says so. -->

### Team mode

- Team mode stays EXPERIMENTAL until a paid team run passes. No release test has completed one on
  Haiku 5.5: CP17, CP18c and CP18d stopped at setup on causes in the test harness, and in CP18e the
  Prompt Engineer recorded three prompts with `team.py message`, made no SendMessage call, and wrote
  "All three prompts are sent."; no worker got one. 1.11.1 answers CP18's failures in the tool:
  `team.py message` now ends with `RECORDED, NOT SENT` and a `NEXT` line that names the send, the
  status table shows `NOT SENT`, the off-roster question is the last line, and in a repo with no
  contract file the first unit must be `:onboard`. The model can still skip the send or write past
  the question. Before you wait on a worker, check that its session received the prompt, and if
  not, paste it.
- Since 1.11.1 a hook holds the Prompt Engineer's turn until each built prompt is sent, and once
  when the question to you is not the last line. It holds three times at most; if a turn still
  ends with `NOT SENT`, run `team.py pending` or paste the prompt. In CP20 the hook ran at each of
  the Prompt Engineer's 7 turn ends and held none, correctly, since nothing was built or pending; a
  hold has not yet been seen in a paid run.
<!-- T2-PLACEHOLDER: Team mode. The 1.11.1 sentence "CP20's team run on Haiku 5.5 stopped at
setup: the Prompt Engineer's roll call asked what only the owner answers, so no prompt was built or
sent." is removed from the first item because team2 answers it. If team2 does not land in 1.12.0,
put it back. If it lands, add: "- Since 1.12.0 the Stop hook holds a setup reply that asks you
something setup does not allow. It reads the words as a fallback, and a doubtful line passes, so a
reply may still ask you what setup could decide. <CP21's team result: setup passed or where it
stopped>." If CP21's team run passes, rewrite the first item's opening and the EXPERIMENTAL lines
in README, CHANGELOG and the release body as the owner rules. -->
