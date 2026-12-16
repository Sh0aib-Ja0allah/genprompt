# Known issues

The issues known in the current release, grouped by where you would meet them. The three that
matter most in the default two-chat loop are also in the README's
[Before you rely on it](README.md#before-you-rely-on-it) box. Each release replaces this page; the
issues of earlier releases are in [CHANGELOG.md](CHANGELOG.md).

## Known issues in 1.11.1

### Every session

- The picture, the evidence forms and the warning on a test suite are instructions to the model, not
  checks that stop a prompt, so a prompt may still lack one. The one check is a warning about a
  decision that names no source. In the release test they held where tried: the live check in 3 of 3
  prompts, the picture in 1 of 1. Before you paste a prompt for a screen, look for its `LOOK FIRST`
  lines; before one whose tests call an outside service, look for `⚠ may reach` on its test gate,
  with a check that names a fake or a block, not a setting.
- If you go back to 1.8.4 or earlier, its tools refuse a record that 1.9.0 or later wrote, because
  of the version at the end of the first line: its prompt check (`doctor.py --prompt`) reports an
  error, and team mode does not send that prompt. The prompt itself is unharmed, so you can paste
  it. `:history`, `:next` and new prompts work as before. 1.9.0 to 1.11.0 read 1.11.1's records.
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
- `:profile`'s smaller load (25,141 bytes, from 53,444) has no paid-run measure: on Windows the test
  harness could not start the session, because its command line is longer than cmd.exe accepts
  (planned for 1.12.x, a harness fix).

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
  quotations, links, citations, code spans and paths. Since 1.11.1 it also fails a changed claim
  strength ("unanimously" made "narrowly", "every" made "some"). It cannot see a changed opinion, a
  shifted emphasis, a fact moved to the wrong subject, or a claim turned round, such as "could not
  rule out" made "ruled out" (planned for 1.12.0). Read the rewrite or the diff.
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
- The rules keep a lone weak word, such as "features" in "the programme features", unless a strong
  or medium sign sits in its sentence or the next. Some readers still hear it as a sign: in CP20 a
  judge failed such a rewrite in 3 of 3 runs. Read the `Left as is` line and cut the word if it
  bothers you (planned for 1.12.0).

### Team mode

- Team mode stays EXPERIMENTAL until a paid team run passes. No release test has completed one on
  Haiku 5.5: CP17, CP18c and CP18d stopped at setup on causes in the test harness, and in CP18e the
  Prompt Engineer recorded three prompts with `team.py message`, made no SendMessage call, and wrote
  "All three prompts are sent."; no worker got one. 1.11.1 answers CP18's failures in the tool:
  `team.py message` now ends with `RECORDED, NOT SENT` and a `NEXT` line that names the send, the
  status table shows `NOT SENT`, the off-roster question is the last line, and in a repo with no
  contract file the first unit must be `:onboard`. The model can still skip the send or write past
  the question. Before you wait on a worker, check that its session received the prompt, and if
  not, paste it. CP20's team run on Haiku 5.5 stopped at setup: the Prompt Engineer's roll call
  asked what only the owner answers, so no prompt was built or sent.
- Since 1.11.1 a hook holds the Prompt Engineer's turn until each built prompt is sent, and once
  when the question to you is not the last line. It holds three times at most; if a turn still
  ends with `NOT SENT`, run `team.py pending` or paste the prompt. In CP20 the hook ran at each of
  the Prompt Engineer's 7 turn ends and held none, correctly, since nothing was built or pending; a
  hold has not yet been seen in a paid run.
