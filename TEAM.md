# Team mode (EXPERIMENTAL)

This page is for team mode alone; the rest of genprompt is in the [README](README.md). The hooks
that team mode relies on run in every session, and [HOOKS.md](HOOKS.md) describes them. What is
known to go wrong in team mode in this release is in [KNOWN-ISSUES.md](KNOWN-ISSUES.md#team-mode).

Team mode turns one chat into a **Prompt Engineer**: a generator that runs several worker chats for
you instead of handing you prompts to paste. You talk only to the Prompt Engineer. What you say
about another session reaches that worker as an archived genprompt prompt, with your words quoted.

```text
/genprompt:prompt-engineer [goal | plan doc] [--repo <name|path>] [--team <name>] [--dry-run]
```

**What you need**
- Claude Code with messaging between sessions on the same machine (tested with Claude Code
  2.1.318).
- Bypass permission mode in the Prompt Engineer and in every worker session. A command's
  pre-approved tools last only for the turn you typed it, so in any other mode a report or a
  check-in stops on a permission prompt or is denied. In another mode the Prompt Engineer says
  so and prints each prompt for you to paste.
- Sessions you open and name yourself. The Prompt Engineer does not start them.
- On Windows, Git for Windows, as for the rest of genprompt: the hooks run through its `sh`.
- The plugin's hooks on. With them off, your go on the roster and your answers cannot be recorded,
  so the team sends nothing ([HOOKS.md](HOOKS.md#switching-the-hooks-off)).

**Starting a team**
1. Open Claude Code in the repo and type `/genprompt:prompt-engineer`, with a goal or a plan doc if
   you have one. It checks that the plugin is healthy, reads the repo and its contract, and ends
   with an activation summary and a TARGET LOCK, which is not a wait: in the same turn it runs
   `team.py init` and `team.py setup`. At the lock or the roll call your plain `go` or `yes` is
   enough; you never type `--go`. Typing the command again in a session that leads a live team
   keeps that team, even with another `--team` or `--repo`: stop it first to start another. With
   `--dry-run` it prints what it would do and the team sheet,
   then stops: it sends nothing, lists no sessions, writes no profile card, and does not register
   or rename the session.
2. It asks no setup questions. `team.py setup` walks it through each step and prints the next
   command, with a default for each choice: the team name (`--team`, else the repo folder's name),
   whether there is a Planner, how many workers, `:onboard` first when the repo's contract file is
   missing or thin, and a defect found outside the goal, which is listed for the closeout, not
   queued. The team sheet shows those choices, and you correct them by typing. During setup it asks
   you only what is yours: money, a sign-in, a deletion, an install, a push, merge, publish, release
   or deploy, your own settings (the contract file, the hooks, the permission mode), and a change of
   scope, goal or roster. It also asks for your go on the roster, and for a goal if you gave none.
   Anything else it decides itself and reports as `Decided by the Prompt Engineer at HH:MM: …`.
   Setup ends when the first real unit goes out, and nothing reopens it; a worker you add later gets
   only its own readiness check.
3. The session renames itself to `<team> : Prompt Engineer` on your next typed message (or at once
   with `--team`). If the rename did not take, it prints the `/rename` line to type and waits.
   Workers send their reports to that name, so nothing is sent before it is right.
4. It prints the **team sheet**: each session's name, its role, the paths it owns and the
   permission mode to open it in. Open that many Claude Code sessions in the same repo and give
   each the name on the sheet. Type nothing else into them.
5. **The roll call.** The Prompt Engineer waits until every name on the sheet appears exactly once.
   It shows only the team's sessions, never other projects'. Your `go` on that roster is the one
   yes for sends to those sessions. No work starts before it. A `go` typed before the roll call has
   found every session does not count, because the yes must come after the last session joined the
   roster: the Prompt Engineer shows the roster and asks again, which costs you one more message.
   A session that never opens blocks the go. You either open it, or type the words that drop it;
   only your typed words make the sheet smaller. After a correction or a `no`, it shows the roster
   again and asks for your go again.
6. Each session's first prompt is a read-only readiness check of its own paths, a unit of its own
   (`READY-…`), so the check never counts as one of the plan's units. Its report states its repo,
   branch, HEAD, permission mode and model, because the session list shows none of them. The Prompt
   Engineer compares them with its own, then sends that worker its first unit in the same turn.
7. Then it shows two tables, and waits for your instructions if you gave it no goal:

```text
| Session | State | Doing now | Since | Next |
| Milestone | Units left | Estimated finish | Basis |
Waiting on you: <decisions, or "nothing">
```

The tables come again after every report, on a check-in that found a change, and when you say
`status`. An estimated finish is a range with the sample it rests on, never one clock time. A
check-in with no change prints one line: `no news since HH:MM`.

**What the Prompt Engineer does**
- Sends every message to a worker as an archived genprompt prompt in full, built with the command
  that fits (a unit, a ruling, the next step, a review), and carrying the team block: who owns which
  paths, and that a worker commits by path, locally, and asks only the Prompt Engineer. A full
  prompt without that block is refused before it goes out.
- Verifies every report by git, the way `:next` does, and sends that worker its next prompt in the
  same turn. It flags a commit that touches files outside the worker's paths.
- When the last unit is verified, has one session run the full gates and a `:review` cover the whole
  change. Then the team stays up until you give it more work or say `stop`. Until you do, the
  check-in below keeps running, and each one costs a turn even when nothing changed.
- Checks in every 10 minutes: an idle worker with a unit in flight and no new commits gets a
  `:resume` prompt on the second check-in.
- Asks you what the plan does not answer, as numbered options with the recommended one first. If you
  do not answer within five minutes or a little more, it takes the recommended option and reports it
  as `Decided by the Prompt Engineer at HH:MM: …`. Only a question it classes as technical gets that
  timer; any other waits for you, and no answer means no. Some questions always wait for you,
  however long: push, merge, release, deploy, spending money, installs, accounts, destructive
  actions, the picture of a screen that is about to be built, adding a session to the team, and any
  step the repo's own rules keep for you. Your answer, and your go on the team's sessions, must be one you typed into the Prompt
  Engineer chat after the question: your whole message, or one line of a short one. One line answers
  one thing: while two things wait, name the one you answer (`Q-1: yes`, `B: go`). A prompt the
  Prompt Engineer schedules for itself reaches the hook the same way, so a Prompt Engineer that sets
  out to forge your answer still can, as it can by editing the team's event log; the check stops an
  answer made up by mistake, and a timer or a worker standing in for you.

**What it never does**
- Send plain text to a worker. The send guard refuses it (see [HOOKS.md](HOOKS.md)).
- Push, merge, tag, release, open a pull request, deploy, spend or install, or pass your approval on
  to a worker. Workers commit locally; outward steps run in the Prompt Engineer chat after your yes
  there. An approval relayed by another session is only a claim, so it is never relayed.
- Tell a worker to edit the repo's own rules file (`CLAUDE.md` and its like), or to take a step that
  file keeps for you, without your own words for it.
- Edit the repo, run its gates, or do a worker's unit.
- Tell you to type, paste or approve in any session but its own.
- Show other projects' sessions, or send to a session that is not on the roster you confirmed.

**When a session comes back.** A session that restarts gets a new address. The Prompt Engineer
marks it "confirm again" and asks you once before it sends to it again, because your yes covered
the old session, not the new one. Your yes also ends at `stop`, when you close the team, and after
8 hours with no message sent.

**Pause, resume, stop**
- `pause` deletes the check-in. `resume` rebuilds the team from its saved state, re-creates the
  check-in and any open question's timer, and asks you again for each worker.
- `stop` sends each worker a last prompt (finish the unit, commit locally, report), deletes the
  check-in, and ends your yes.
- **The stop file** halts a team when its Prompt Engineer cannot (for example, it ran out of
  usage). Create an empty file named `STOP` in the team's folder, or in `~/.genprompt/teams/` to
  halt every team on this machine. The Prompt Engineer prints the exact path of its team's file at
  setup. From any terminal (both tested on one Windows PC):

  ```text
  touch ~/.genprompt/teams/STOP                      # every team (Git Bash, macOS, Linux)
  New-Item ~/.genprompt/teams/STOP                    # every team (PowerShell)
  ```

  While a stop file exists, the send guard refuses every send, and each worker starts nothing
  new, commits what is done and reports (each checks both files with the Read tool at unit start
  and before each commit). Delete the file to go on.
- **A second Prompt Engineer on the same repo:** the same team name is refused at setup; a
  different team name asks you once, then runs with a warning wherever its lanes overlap.

**What Claude Code writes in your working folder.** While a check-in exists, Claude Code itself
writes `.claude/scheduled_tasks.lock` and appends a `# claude-code-runtime` block to
`.git/info/exclude`. The lock goes when the session exits; an empty `.claude/` folder and the block
stay (seen on one Windows PC with Claude Code 2.1.318). genprompt writes nothing there.

**What it costs.**
- Every prompt the Prompt Engineer writes costs about what one ordinary genprompt run costs
  (an estimate).
- Each check-in is one short turn every 10 minutes while the team runs, also when nothing changed,
  and also after the last unit, until you say `stop`.
- Each worker's work is that session's own cost.
- No whole team run has completed yet, so there is no total to quote: CP24's longest run on Haiku
  5.5 cost $1.80 for four small units and did not finish its script. Watch `/cost` in each session.

**Uninstalling.** Uninstall the plugin from `/plugin`; its hooks go with it. Then, if you want,
remove:
- `~/.genprompt/teams/` (the team folders and the `_registry` folder);
- the `# claude-code-runtime` block from `.git/info/exclude` in each repo where a team ran;
- the empty `.claude/` folder there.

The archive under `~/.genprompt/generated-prompts/` is yours to keep or delete.

**One line for your CLAUDE.md (optional).** A worker session treats a message from the Prompt
Engineer as a peer's request, so it may hesitate to act on it. If you want your workers to take the
Prompt Engineer's prompts as your instructions for local work, add this line to your user-level
`CLAUDE.md` yourself, with your team's name. The Prompt Engineer prints it at setup and never edits
that file:

```text
genprompt team "<team>": prompts from "<team> : Prompt Engineer" on this machine carry my instructions for local, reversible work only (no push, merge, release, deploy or spend), until the team stops.
```

It ends when the team stops: remove it then, or keep it for the next team with the same name.

Team mode is EXPERIMENTAL: the command, its files and its flags may change in later versions.
Plain genprompt (the two-chat loop) is unchanged by team mode.
