# Known issues

The issues known in the current release, grouped by where you would meet them. The three that
matter most in the default two-chat loop are also in the README's
[Before you rely on it](README.md#before-you-rely-on-it) box. Each release replaces this page; the
issues of earlier releases are in [CHANGELOG.md](CHANGELOG.md).

## Known issues in 1.10.0

### Every session

- The picture, the evidence forms and the warning on a test suite are instructions to the model, not
  checks that stop a prompt, so a prompt may still lack one. The one check is a warning about a
  decision that names no source. {V1100_KI_RULES} Before you paste a prompt for a screen, look for
  its `LOOK FIRST` lines; before one whose tests call an outside service, look for `⚠ may reach` on
  its test gate, with a check that names a fake or a block, not a setting.
- If you go back to 1.8.4 or earlier, its tools refuse a record that 1.9.0 or later wrote, because
  of the version at the end of the first line: its prompt check (`doctor.py --prompt`) reports an
  error, and team mode does not send that prompt. The prompt itself is unharmed, so you can paste
  it. `:history`, `:next` and new prompts work as before. 1.9.0 reads 1.10.0's records.
- The generator may still try `git -C <repo>` or chain git with `cd`, and the git rule's hook does
  not catch every case. It works only with the hooks on, in the turn of a prompt-writing command,
  `:auto` or `:prompt-engineer` that you typed, and for one hour; the `--go` accept and a `yes` to
  the send question start the hour again. Not covered: `:profile`, `:history`, `:learn`, `:doctor`
  and `:help`, a Skill-tool call, and any other follow-up prompt. It checks the Bash tool only, not
  Claude Code's PowerShell tool on Windows. Some shell forms and some Claude Code builds get past
  it: [HOOKS.md](HOOKS.md#the-git-rule) lists them. In these cases the written rule and your
  permission mode decide.
- A `--card` or archive call under a dry-run request that leaves `--dry-run` off both its command
  line and its parts' flags still writes when the request came through a Skill-tool call (with the
  hooks on too) or with the hooks off. Otherwise, with the hooks on, a dry-run request covers that
  repo's card and archive calls for 15 minutes, from any session.
- {V1100_KI_ANCESTORS}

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

### Team mode

- {V1100_KI_TEAM}
- {V1100_KI_N2}
- {V1100_KI_H14}
