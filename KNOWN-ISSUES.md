# Known issues

The issues known in the current release, grouped by where you would meet them. The three that
matter most in the default two-chat loop are also in the README's
[Before you rely on it](README.md#before-you-rely-on-it) box. Each release replaces this page; the
issues of earlier releases are in [CHANGELOG.md](CHANGELOG.md).

## Known issues in 1.11.0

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
  it. `:history`, `:next` and new prompts work as before. 1.9.0 and 1.10.0 read 1.11.0's records.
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
- With `GENPROMPT_HOME` set, `:learn`'s write to `local-rules.md` in that home is not pre-approved,
  so Claude Code asks you before it writes.
- `:profile` still finds the home with `ls -d ~`, so with `GENPROMPT_HOME` set it uses the default
  home, `~/.genprompt`, not the one you set. This dates from 1.9.0 or earlier.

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
  quotations, links, citations, code spans and paths. It cannot see a changed opinion, a softened
  claim, a shifted emphasis or a fact moved to the wrong subject. Read the rewrite or the diff.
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
- In the release test a known-good pull-request reply failed four graders, among them the facts
  check that `:humanize` itself runs, so on pull-request text the check may report a fact as lost or
  added when it is not; those graders are marked unproven. Read the flagged line before you accept
  or reject a rewrite.
- With `--voice`, a rewrite may not match the sample's punctuation: in one release-test run it used
  dashes at 22.2 per 1,000 words against the sample's 54.0, though it kept every fact. Compare the
  rewrite with your sample.

### Team mode

- Team mode stays EXPERIMENTAL, and on Haiku 5.5 the Prompt Engineer may record its prompts for the
  workers without sending them, then say they were sent. In CP18e it ran `team.py message` for each
  of three prompts, which only records a send, made no SendMessage call, and wrote "All three
  prompts are sent."; no worker got one. Before you wait on a worker, check that its session
  received the prompt, and if not, paste it. No release test has completed a team run on Haiku 5.5:
  CP17, CP18c and CP18d stopped at setup on causes in the test harness, CP18e on this and the next
  item, and the owner chose to ship 1.10.0 with team mode EXPERIMENTAL.
- Team mode (EXPERIMENTAL): asked to send to a session that is not on the roster, the Prompt
  Engineer sends nothing and asks `"<name>" is not on the roster. Add it as a worker?`, but on Haiku
  5.5 the question may not be the last line of its reply: in CP18e a paragraph followed it (1 of 1).
  Read past the question before you answer it.
- Team mode (EXPERIMENTAL): on Haiku 5.5, in a repo with no contract file, the Prompt Engineer may
  not plan `:onboard` first (1 of 2 team runs in 1.10.0's tests: CP18d; CP18c's did). On a smaller
  model, check that the first planned prompt is `:onboard` before you say go.
