# The hooks

genprompt's hooks run in every session, not only in team mode. The [README](README.md#hooks) has
the short version, [SECURITY.md](SECURITY.md) their limits, and
[KNOWN-ISSUES.md](KNOWN-ISSUES.md) what is known to go wrong in this release.

The plugin ships seven hook entries, behind one wrapper:
- the first registers a session as a Prompt Engineer when you type the command (not with
  `--dry-run`), and renames it; it also hands Step 0 its `--where` lines (below). Since 1.12.1 its
  registration line also names setup's first step, the exact `team.py init` line with the team name
  (`--team`, else the folder's name), the folder and the nonce, and says the TARGET LOCK does not
  wait; before that step runs, your plain `go` or `yes` gets the same line, as your accept. While the team
  waits for your answer or your go (after your yes lapsed too), it also keeps what you type in that
  chat in `<home>/teams/<team>@<repo>/owner-turns.jsonl`, so your answer can be told from the Prompt
  Engineer's; the file is deleted once nothing waits, and at pause and stop;
- the second, the **send guard**, refuses any message from that session that is not an archived
  genprompt prompt to a confirmed session, and every message while a stop file exists, after your
  yes ended, or when it cannot check; it also refuses an archived prompt with neither the team
  block's heading nor a short ruling's words (`team.py message` checks the rest of the block);
- the third restores the team rules after a compaction;
- the fourth runs after a SendMessage and marks an archived prompt as sent (below);
- the fifth, the **git rule**, refuses `git -C`, `--git-dir`, `--work-tree`, `GIT_DIR` and a git
  chained with `cd`, while a typed command's turn runs, for one hour at most (below);
- the sixth answers one permission dialog: `:learn`'s write of `local-rules.md` after your `yes`
  (below);
- the seventh runs when a Prompt Engineer's turn ends: it holds the turn while a prompt
  `team.py message` built is not sent, or while the reply's question to you is not its last line
  (below).

A session becomes a Prompt Engineer only when you type the command. A turn nobody typed (a report,
a check-in) never registers or renames a session.

## Step 0's `--where` lines and the dry-run record

When you type a command whose Step 0 starts with `--where` (an archetype, `:auto` or
`:prompt-engineer`), the first hook starts Python once and attaches `--where`'s five lines to that
prompt: your genprompt home, its local rules, the user-level word, the card path and one note,
nothing from your repo. The command then skips that call. The hook also records the request's
--dry-run word (a true/false and a time) in `<home>/tmp/<key>.request.json`, so a card or archive
call that drops `--dry-run` stays a dry run: a dry record under 15 minutes old applies to any
later card or archive call for that repo (the `--repo` target, else the folder), from any session.
A `--repo` path keys by its git top folder, as the card does; a `--repo` name that differs from its
folder name records under a key no card uses, so that target stays unguarded. A Skill-tool call
writes no record (neither this one nor the send record below). If the hook fails, is off, or
takes more than 3 seconds, it adds nothing and Step 0 runs `--where` itself; it never blocks a
prompt.
Another plugin's command with the same name (such as `/other:fix`) starts Python once too, and
gets nothing attached.

## The send turn

A typed command with `--send` also starts a send record, `<home>/tmp/send/<session id>.json`, which
lives 2 hours at most. While it lives, Python starts on every prompt in that session. When the
command archives the prompt and asks `Send to <name> [ref]? (yes/no)`, a plain `yes` on the next
prompt gets the exact message attached, so that turn needs no grant: only when the last thing the
session said was that question (or the project-mismatch form of it), read from the end of its
transcript. Any other answer, or a yes to another question, sends nothing and drops the record.
After the send really runs, the fourth hook rewrites the archive header's `sent=copy` to the name; a
denied or failed send leaves `sent=copy`.

## The git rule

The rulebook runs git as a lone `cd "<repo>"` call, then plain `git <verb>`. While a typed command
whose Step 0 starts with `--where` runs, the fifth hook holds it: it refuses a Bash call with
`git -C`, `--git-dir`, `--work-tree` or `GIT_DIR`, or a git and a `cd` in one call. `env -C <dir>`
and sudo's `-D` and `-R` count as a `cd`. It also reads git in backticks, in `$( )`, quoted or not,
in a shell's `-c` (`bash -lc` too), in a loop, an `if` or a `{ }` group, and behind `nice`, `sudo`,
`timeout` or `env -S`. The first hook writes a turn marker, `<home>/tmp/turn/<session id>`, when you
type the command; your `--go` accept and a `yes` to the send question keep it; any other prompt
deletes it. A marker older than one hour counts as ended, so a longer turn loses the check; the
accept and the `yes` restart the hour. Each such command also deletes other sessions' ended markers,
unless `tmp/turn` is itself a link. Which Bash calls start the entry depends on Claude Code's
per-hook `if`: before 2.1.85 (no `if`), every Bash call, which is correct but slower; 2.1.85 to
2.1.88, a lone git only, so a git in a chain or after a variable (`GIT_DIR=x git …`) is not checked;
2.1.89 or later, a git alone, in a chain or after a variable. On 2.1.332 it did not start for git
called by its full path, inside `bash -c` or `bash -lc`, or behind `env -C`, `env -S`, `nice -n`,
`timeout` or `sudo -D`; 2.1.341 started it for all of these but the full path, `bash -c` and
`bash -lc`. Whatever the build, it can miss git run by `eval`, by `find -exec`, by a script piped
into `bash`, inside `<( )` or inside `function name { … }`, and git behind a leading `2>/dev/null`,
`env -`, `exec -a` or `xargs -n 1`. In all these cases the written rule and your permission mode
decide. The entry is on the Bash tool only: a git call made through Claude Code's PowerShell
tool (Windows) is not checked. Only a command whose Step 0 starts with `--where` switches it on, so
not `:profile`, `:history`, `:learn`, `:doctor`, `:humanize` or `:help`. Outside such a turn the shell checks for
the marker and exits; no interpreter starts. One exception: if `GENPROMPT_HOME` is set to a form the
shell cannot resolve (such as `~otheruser/...`), every prompt and every git call starts Python,
because only Python can find the marker there.

## `:learn`'s write

`/genprompt:learn` shows its diff, waits for your `yes`, and then writes `local-rules.md`. The turn
your `yes` starts holds none of the command's permission grants (no plain turn does), so Claude
Code would ask again before that write, and with `GENPROMPT_HOME` set the grant named the wrong
home anyway. Since 1.11.1 the hooks carry your yes instead. Typing the command writes a learn
marker, `<home>/tmp/learn/<session id>`; your next prompt keeps it only if it is exactly `yes`
(lower case, nothing around it), and any other prompt deletes it, in the shell before Python
starts. While it holds your yes, and for one hour at most, the permission dialog for an Edit or
Write of exactly `local-rules.md` in the active home (the one `GENPROMPT_HOME` names, else
`~/.genprompt`), spelled as that home's path, is answered allow. Your yes stands in for that
dialog: in that turn any content, in any number of Edit or Write calls (a subagent's included), may
be written to that one file without a dialog, so read the diff before you answer. Any other file,
tool, session or turn gets the dialog as before, and so do a path that reaches the file through a
link or junction and a `local-rules.md` that is itself a link or reparse point. The hook only ever
allows; when it cannot check, or crashes, the dialog shows, and with the hooks off it allows
nothing. Claude Code runs it only when a dialog
would show, so a deny rule still wins; in a mode that shows none (`dontAsk`, `claude -p`) it may not
run at all, and the write is then refused as before. With no learn marker the shell exits at once
and no interpreter starts.

## The end of a Prompt Engineer's turn

`team.py message` builds a prompt's message and records it as built, NOT SENT; only the SendMessage
that follows sends it. Since 1.11.1 the seventh entry checks the end of each turn of a registered
Prompt Engineer session. While a built prompt has no recorded send, and that send can still be made
(the team is neither stopped nor paused, no STOP file exists, your yes is in force and the worker is
confirmed at that address), it holds the turn and says, for each prompt, what to do next. The team's
event log comes first: any `team.py sent` of that unit, whatever its result, ends the hold for it.
Then the session's transcript decides the wording:
- a SendMessage of that prompt whose result shows it delivered (`success: true`, or a result that
  starts `Message sent`): record it with `team.py sent`, never send it again;
- a SendMessage whose result does not show that (an error, `success: false`, `Not sent`, or anything
  unclear): read that result, then record it as refused, or send it again; it never says to record
  such a send as delivered;
- no SendMessage of it in a transcript it can read whole: make the SendMessage, then `team.py sent`;
- a transcript longer than the 512 KiB it reads, or none it can read: it cannot rule out an earlier
  send, so it says to check the transcript or `team.py status` and to send only if none ran.

Names, refs, unit ids and file names from the team log are quoted in what it says, with control and
invisible characters taken out and cut at 60 characters, and marked as data.

It also holds the turn when the reply asks you a question (the off-roster one, a question
`decide ask` recorded, or team.py's one-line `…? 1. … (recommended) …` form) and anything but its
options or team.py's status tables follows it. Options on their own lines may follow a question:
`- `, `* `, `• ` or `+ ` bullets, `1.`, `1)`, `a)`, `(a)`, and `**1.**` or `**a)**`. After the one-line form,
which holds its own options, only status-table lines may follow. A status table's waiting row
(`- q1 (asked 10:00): …`) quotes a question and does not count as asking it.

During setup (a team that recorded its defaults with `team.py setup`, until the first real unit
goes out; `team.py` records that once, and a restart, a resume, the end of the yes or a worker added
later never reopens it), it also holds a reply that asks you something that is not yours to decide.
Yours are: money, a sign-in, a deletion, an install, a push, merge, publish, release or deploy, your
own settings (the contract file, the hooks, the permission mode), a change of scope, goal or roster,
your go on the roster, and a goal when none was given. A question recorded with `decide ask` in one
of those classes always passes; the words are only a fallback, and a doubtful line passes. It holds
only while setup's next step is one the Prompt Engineer can take itself (not while it waits for the
roll call, your go or the reports). Its reason quotes the reply's line and setup's NEXT line as data,
with control and invisible characters taken out and cut at 300 and 700 characters. The words can
misread a line, so the reason never decides it: if the question is yours, the Prompt Engineer
records it with `team.py decide ask` and its class and keeps it as the reply's last line, and it
passes; if it is technical, the Prompt Engineer answers it from setup's defaults, reports it as its
own decision and does that step. A wrong hold costs one turn, never a decision. When it holds, it
does not also ask to keep the question as the last line: one order per reply.

Since 1.12.1 it also holds such a reply before setup's defaults are recorded, in the session where
you typed `/genprompt:prompt-engineer`: before `team.py init` has run, or after it while the team
has no defaults, roster or unit yet. It uses the same words, plus a TARGET LOCK's own asks (its
`Unknown` list, or an accept that wants `--go`); a question about the goal, a team already on the
repo, taking one over, stopping a team (since 1.14.0 "stop" counts only with the team or a session
as what is stopped, or as "stop it", so "Should I stop and run `:onboard` first?" and "Should I
stop and pick the team size?" are held) or a doctor ERROR passes. Before init
no team exists to record a question in, so if the question is yours the Prompt Engineer keeps it
as the reply's last line and it passes; if it is
technical, it takes setup's default and runs the `team.py init` line from the registration, then
`team.py setup`. The reason also says that your plain `go` or `yes` is your accept. These turns end
at another command you type in that session or a dry run of this one, once setup's defaults are
recorded, when a team's log holds this session's init or registration (a team it handed away), and
two hours after the command; a registration written before 1.12.1 never gets this hold. To find that
init it reads only the team logs written since the command (1.13.0), and none once it has found it.
Typing the team command again while this session leads a live team (`--go`, `status`, `resume`,
`stop`) keeps its link: the same nonce and no first-step line, and a bare `--go` is your accept.
Since 1.13.0 a bare `--go` typed while the team waits for you is kept as a plain `go` is, so
`team.py roster yes` takes it; a `--team` or `--repo` that names another team makes the Prompt
Engineer say that this session still leads its own, and start nothing. The first-step line uses
the folder that holds `.git` above where the session was opened, and a team name or path with
`"`, `$`, a backtick or a backslash stays a placeholder.

It never loops. After a hold, Claude Code marks the next stop as a continuation: both question
checks then let it end, and the send check holds again only while the prompts still waiting are a
strict subset of those it last held for (some were sent and none was added), three holds in a row
at most. Past that the turn ends, and you see a line naming each prompt still NOT SENT;
`team.py pending` lists them. The entry keeps its last hold in `<home>/tmp/stop/<session id>.json`
and deletes it at the first stop it lets through. It reads `last_assistant_message` from the hook
input, or else the end of the transcript (its last 512 KiB, skipping lines it cannot read); an older
Claude Code that sends no `last_assistant_message` may not have written the last reply there yet, so
the question check can read the reply before it, and hold once for nothing. In any other session the
shell checks the registry and exits; no interpreter starts. While `GENPROMPT_HOME` is set to a form
the shell cannot resolve, the shell cannot see the registration either, so the entry is off. With
the hooks off, no working Python, a crash, or a team folder or registration it cannot read, the turn
ends as before and nothing is shown.

## Outside a typed command

On every other prompt the hooks still start, check your genprompt home with the shell and exit. The
first other prompt after a typed command deletes that session's turn marker; nothing else is written
to your repos or your genprompt home. No interpreter starts unless you typed such a command, a
`prompt-engineer` or a `learn` command (or answer one), or a send record of that session lives, or a
session sends a message while a team is registered on this machine; then the guard decides, and
blocks the send if it cannot check. While `GENPROMPT_HOME` is set to a form the shell cannot
resolve, every prompt, every message a session sends and every git call starts it.

## Switching the hooks off

Two switches, either one enough; they are for you, and genprompt's own rules never name them to the
model:
- set the environment variable `GENPROMPT_HOOKS=off` before you start Claude Code; unset it (or
  start a new terminal without it) to switch the hooks on again;
- or create a file named `hooks-off` in your genprompt home: `~/.genprompt/`, or the folder
  `GENPROMPT_HOME` names if you set it (on Windows, `~` is your user profile folder). Delete the
  file to switch them on again.

While either is on, the hooks exit at once: the Prompt Engineer says the guard is off, every status
table shows `Guard: OFF` with the reason, the rename becomes the `/rename` line you type, and
"prompts only" and the git rule are rules the model follows, not checks. Every command then makes
its own `--where` call. In team mode, no go of yours on the roster and no answer of yours can be
recorded until you switch them on again, so the team sends nothing. Uninstalling the plugin removes
the hooks.
