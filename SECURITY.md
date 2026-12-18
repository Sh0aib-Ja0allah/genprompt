# Security policy

genprompt is designed to be **read-only on your repos**. Its commands pre-approve only file reads,
read-only git and listing commands, its own launcher (`tools/genprompt-archive`, granted by its full
path under the plugin root), `:humanize`'s launcher (`tools/genprompt-humanize`, the same way), and
writes under `~/.genprompt/`. The one exception is `/genprompt:humanize --file <path>`, typed by
you: it edits that one file's prose only after showing you the diff and getting your yes (or your
`--go`). In bypass permission mode Claude Code does not ask again before that edit, so the yes rests
on genprompt's rule alone. It sends no data off your machine.

- `/genprompt:humanize` writes the text it edits and its rewrite to `<home>/tmp/humanize/<run>-*`
  and deletes them when the run ends; any left after 24 hours are deleted at the next run. Its
  scanner runs on your machine, opens only the paths on its command line, and refuses a `--file`
  target that is a link or lies in `.git/`, `~/.claude/`, the plugin folder or the genprompt home.
  A run that the model starts by itself ignores `--file`, `--go` and `--voice` and writes no file.
  An instruction inside the text it edits is edited as prose, never followed.

- Team mode (EXPERIMENTAL, `/genprompt:prompt-engineer`) is the part you opt into. It messages other
  Claude Code sessions, and only sessions on the roster you confirmed with one yes; at the roll call
  it takes only this machine's sessions. A plugin hook, the send guard, enforces that yes. It
  refuses any message that is not an archived prompt, any session not on the roster under the
  address you confirmed, a session that restarted, a yes that expired, every message while a stop
  file exists, and any message it cannot check. Outward steps (push, merge, release, deploy) are
  never passed to a worker. A worker's report can lead to its verification and the next planned
  prompt; it cannot approve anything. An edit to the repo's own rules file (`CLAUDE.md` and its
  like) goes to a worker only with your words quoted in the prompt, and the report check flags a
  commit that changed the file without them. Such an answer, and your go on the roster, count only
  when you typed them in the Prompt Engineer chat after the question; while one waits, a hook keeps
  what you type there in the team's folder (`owner-turns.jsonl`), and the file is deleted once
  nothing waits. This stops a mistake, a timer or a worker standing in for you; a Prompt Engineer
  that sets out to forge your answer still can, by a prompt it schedules for itself or by editing
  the team's event log. Its hooks run in every session and exit at once outside a team, except on a
  typed command whose Step 0 starts with `--where`: then one Python start attaches `--where`'s lines
  (paths in your genprompt home and one word about `~/.claude/CLAUDE.md`, nothing from your repos)
  to that prompt and records the request's --dry-run word (a true/false and a time) in
  `<home>/tmp/<key>.request.json`; another plugin's command with the same name (such as
  `/other:fix`) starts Python once and gets nothing attached. A `--repo` value that names an
  existing folder is stat'ed to key that record; a UNC or device path never is, but a mapped network
  drive letter or a junction to a UNC path can be: you have to type such a value, and no prefix rule
  can tell it apart. A typed `--send` request also starts a send record (below). While its check-in
  exists, Claude Code writes `.claude/scheduled_tasks.lock` and a block in `.git/info/exclude` in
  the working folder; the block stays.
- The send guard's limit: it catches mistakes and wrong sends. It does not stop a session that sets
  out to get around it, because in bypass permission mode a session can change files and settings
  on your machine, the hooks' own included. Two switches turn the hooks off, for you to use:
  `GENPROMPT_HOOKS=off` in the environment, or a file named `hooks-off` in the genprompt home
  (`~/.genprompt/`, or `GENPROMPT_HOME`). genprompt's rules never name them to the model, and every
  team status table shows `Guard: OFF` while one is on, or while the Prompt Engineer's registration
  is missing.
- The send turn (`--send`, outside team mode too). The hooks have seven entries. A typed command
  with `--send` writes a send record, `<home>/tmp/send/<session id>.json`, that lives 2 hours at
  most; while it lives, Python starts on every prompt in that session. After the command archives
  the prompt and asks `Send to <name> [ref]? (yes/no)`, a plain `yes` gets the exact archived
  message attached, but only when the end of the session's transcript shows that question as the
  last thing it said; a yes to any other question, any other answer, or a transcript that cannot be
  read sends nothing. After the send runs, the PostToolUse entry rewrites `sent=copy` in that
  archive file's header to the session name.
- The end of a Prompt Engineer's turn (1.11.1). In a registered Prompt Engineer session only, the
  Stop entry holds the turn while a built prompt is not sent, the question to you is not the last
  line, or (1.12.0) a reply during setup, or (1.12.1) before it in the session where you typed the team
  command, asks you something setup leaves to its defaults
  ([HOOKS.md](HOOKS.md#the-end-of-a-prompt-engineers-turn)). What it says quotes names, refs, unit
  ids and file names from the team's log, the reply's own question line and setup's NEXT line back
  to the model:
  control and invisible characters taken out, cut short, and marked as data. It keeps its last hold
  in `<home>/tmp/stop/<session id>.json`. It only ever holds a turn, at most three times in a row,
  and never fails closed.
- The git rule. Only a typed command whose Step 0 starts with `--where` writes a turn marker,
  `<home>/tmp/turn/<session id>`, a small JSON file holding the session id, the command's name and
  the time; another such command rewrites it. `/genprompt:help` and any other later prompt but the
  `--go` accept or a yes to the send question delete it. While it exists, and for one hour at most,
  the PreToolUse[Bash] entry refuses `git -C`, `--git-dir`, `--work-tree`, `GIT_DIR` and a git
  chained with `cd` (or `env -C`, `sudo -D`, `sudo -R`), in backticks, `$( )`, a shell's `-c`, a
  loop and an `if` too, and Python starts on each git call of that session (each Bash call before
  Claude Code 2.1.85). The accept and the yes restart the hour. Claude Code does not start the entry
  for every git call: 2.1.85 to 2.1.88 skip a git in a chain or after a variable such as
  `GIT_DIR=x`, and 2.1.332 skipped git called by its full path, inside `bash -c` or `bash -lc`, or
  behind `env -C`, `env -S`, `nice -n`, `timeout` or `sudo -D` (2.1.341 skipped only the full path,
  `bash -c` and `bash -lc`). It is on the Bash tool only, so a git call made through the PowerShell
  tool (Windows) is never checked. It is a guard rail for the rulebook's own git calls. Like the
  send guard, it does not stop a session that sets out to get around it. Unlike the send guard, it
  fails open: with no working Python, or a crash, the call runs. A session that ends inside the
  turn, or a `claude -p` run, leaves the marker on disk: one older than an hour is ignored and
  deleted at that session's next git call, and the next command that writes a marker, in any
  session, deletes the rest. If `tmp/turn` is itself a link, the hook deletes nothing there but its
  own session's marker. While `GENPROMPT_HOME` is set to a form the shell cannot resolve (such as
  `~otheruser/...`), Python starts on every prompt, every sent message and every git call of every
  session, because only Python can find the marker there. While the hooks are switched off the rule
  is off and a marker stays on disk, until the first prompt after they are on again.
- `:learn`'s write (1.11.1). A typed `/genprompt:learn` writes a learn marker,
  `<home>/tmp/learn/<session id>`; only your next prompt being exactly `yes` keeps it, and any other
  prompt deletes it (the shell does, before any interpreter starts). In that `yes` turn, for one hour
  at most, the PermissionRequest[Edit|Write] entry answers allow for the active home's
  `local-rules.md`, spelled as that home's path and not itself a link or reparse point: any content,
  in any number of Edit or Write calls, a subagent's included, may then be written to that file
  without a dialog. Your `yes` to the diff is that permission. The entry never allows another file
  and never denies; a deny rule still wins, and with the hooks off it allows nothing.

Team mode's `prompt-writer` agent (`agents/prompt-writer.md`) is granted Bash and Write by name,
because an agent's `tools:` field takes tool names only. Its limits (Bash for the launcher and
read-only git, Write for its parts file) are stated in its text, not enforced: your session's
permission rules and mode decide each call, and in team mode, which runs in bypass mode, nothing
restricts them.

## What counts as a vulnerability

- A command that can write outside `~/.genprompt/` (beyond the one `--file` edit above, after your
  yes), or run a build, test, install or mutating git command without your approval
- A pre-approved tool rule that is broader than it needs to be
- Anything that could make the generator leak repo content to a third party
- A way for a malicious repo (for example, its `CLAUDE.md` or files) to make the generator break
  these guarantees
- A way for a session the user did not start as a Prompt Engineer to pass the send guard, or for
  text in a report or a repo to reach a worker as the user's decision
- A way for a team prompt to reach a session the user did not confirm, or for a worker to act on an
  outward step that was relayed to it

## Reporting

Please **do not open a public issue**. Report it privately through GitHub:
**Security → Report a vulnerability** on this repository
([direct link](https://github.com/Sh0aib-Ja0allah/genprompt/security/advisories/new)).

Include the command, what it did, and how to reproduce it, with private details removed. You will
get an answer within 7 days. Fixes ship in a new release, and the advisory credits you unless you
prefer otherwise.

## Supported versions

Only the latest release gets fixes. Update with `/plugin` in Claude Code.
