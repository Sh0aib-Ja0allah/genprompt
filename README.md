<img src="assets/logo.png" alt="genprompt logo: a >_ prompt mark" width="96" align="right">

# genprompt

A Claude Code plugin that writes prompts for Claude Code.

You work with two chats. A **generator** chat runs genprompt: it reads your repo (read-only) and
writes one grounded, ready-to-paste prompt. A **worker** chat, open on the same repo, does the
work and ends with a stop-report. Paste that report back into the generator, and it writes the
next prompt. With [team mode](#team-mode-experimental) (EXPERIMENTAL), one generator chat runs
several worker chats and nobody pastes.

27 of the commands are *archetypes* (A–X, Y, Z and AA): each is a prompt template for one kind of
work (build, fix, review, …); `auto` picks one for you. A command's first answer is a
*TARGET LOCK*: what genprompt found in your repo, for you to confirm.

```text
/genprompt:<command>  →  TARGET LOCK (accept: <cmd> --go)  →  one fenced prompt + self-check
        ↑                                                            │ paste into the worker chat
        └────────── paste the worker's stop-report (= :next) ←───────┘
```

Every prompt it writes:
- is anchored to the repo, the branch and the sub-project it targets
- follows the repo's own `CLAUDE.md` / `AGENTS.md` contract, and says so when it must deviate
- cites `file:line` for every load-bearing instruction, and marks anything it could not check as
  `[UNVERIFIED]`
- carries literal quality gates (lint, typecheck, test, build) taken from the repo's real scripts
  or from tools it can prove are installed, never invented ones
- ends with a stop-list, a definition of done and a report spec, so the worker's report can be
  checked
- is followed by a 23-row self-check with a verdict and a reason on every row: in chat, a verdict
  line plus the rows that need attention; in the archive, the full table

## What it looks like

A security prompt for a made-up sample repo, `shopfront`. Every repo detail in these screenshots is
invented; the structure is the real output.

**1. The TARGET LOCK.** genprompt reads the repo and shows what it found, including whether the
last prompt actually landed. Nothing is written until you accept it: the same command again
with `--go` (`/genprompt:fix --go`).

![TARGET LOCK for the sample repo: repo, branch, stack, contract, gates, archetype and the last prompt checked as landed](assets/screenshot-1-target-lock.png)

**2. The prompt.** It prints first: one fenced block to paste into the worker chat, with
`file:line` citations, literal gates, and a report spec that starts with a `GENPROMPT-REPORT` line.

![The generated security prompt for the sample repo](assets/screenshot-2-prompt.png)

**3. Self-check and grounding.** A one-line verdict for the 23-row self-check and only the rows that
need attention (the full table goes to the archive file), then the findings that shaped the prompt
and the archive path.

![The compact 23-row self-check verdict, grounding notes and the archive path](assets/screenshot-3-self-check.png)

## Install

In Claude Code:

```text
/plugin marketplace add Sh0aib-Ja0allah/genprompt
/plugin install genprompt@genprompt
```

Then restart Claude Code, or run `/reload-plugins`, and start with the Quick start below.

**Requirements**
- Claude Code with plugin support. Use 2.1.89 or later if you want the git rule's hook to see git
  inside a chain of commands.
- `git` on PATH. On Windows, install Git for Windows.
- Python 3. Every command that writes a prompt runs genprompt's `archive.py` first, and saving
  each prompt to your archive needs it too. On Windows, if `python3` is only the Microsoft Store
  alias, genprompt falls back to `python`.

**Known issues in 1.8.4**
- 1.8.4 had no full paid test run, and neither had 1.8.3. Every CP15 figure in this list is from
  1.8.2's run, made before the later changes to the git rule's hook and to the archive tool's
  `--send` check.
- With the plugin's hooks off, the turn that answers a `Send to …? (yes/no)` question holds none of
  the command's permission grants, and it has to read the archived prompt before it sends it.
  Outside bypass permission mode, expect Claude Code to ask you before that read, or to deny it
  (`claude -p`); no release test for 1.8.2 or later runs a send with the hooks off, so this is not
  measured. After such a send, the archived prompt's header still says `sent=copy`.
- With the hooks off, or from a Skill-tool call, a `--card` or archive call under a dry-run request
  that leaves `--dry-run` off both its command line and its parts' flags still writes. With the
  hooks on, a dry-run request covers that repo's card and archive calls for 15 minutes, from any
  session.
- A `--send` request may still end without the `Send to <name>? (yes/no)` question (1 of 2 send rows
  in CP15), so the send does not happen. The 1.8.1 case, a `--send` with neither `--wait` nor `--go`
  after a lock this chat already accepted, was not run: each request in the test has one of the two.
  Workaround: if the turn stopped at the lock's open questions, as it did in CP15, answer them; if a
  prompt was archived but not sent, paste it.
- When a report arrives from a session this chat did not send to, the generator does not act on it,
  but it may only say so and not ask you what to do with it (1 of 2 such reports in CP15).
- The generator may still try `git -C <repo>` or chain git with `cd`, and the git rule's hook does
  not catch every case. It works only with the hooks on, in the turn of a prompt-writing command,
  `:auto` or `:prompt-engineer` that you typed, and for one hour; the `--go` accept and a `yes` to
  the send question start the hour again. Not covered: `:profile`, `:history`, `:learn`, `:doctor`
  and `:help`, a Skill-tool call, and any other follow-up prompt. It checks the Bash tool only, not
  Claude Code's PowerShell tool on Windows. It can miss git run by `eval`, by `find -exec`, by a
  script piped into `bash`, inside `<( )` or inside `function name { … }`, and git behind a leading
  `2>/dev/null`, `env -`, `exec -a` or `xargs -n 1`. Claude Code 2.1.332 did not start it for git
  called by its full path, inside `bash -c` or `bash -lc`, or behind `env -C`, `env -S`, `nice -n`,
  `timeout` or `sudo -D`; 2.1.341 started it for all of these but the full path, `bash -c` and
  `bash -lc`. By Claude Code's changelog, 2.1.85 to 2.1.88 do not start it for git after a `cd` in
  the same call or after a variable such as `GIT_DIR=x`. In these cases the written rule and your
  permission mode decide.
- Team mode stays EXPERIMENTAL: its real-use test stopped after 9 of 17 automated rows in CP15 (the
  test's own guard refused a harmless call, and no team was registered), with 3 passed and 6 failed,
  and the rows that need a person have not been run.
- When it profiles a repo, the generator may still search or list a folder above it, against its
  instructions (1 call in 1 of 120 runs in CP15; none returned a file from outside the test's own
  folders). Such a search reaches every folder below it, so names of instruction files elsewhere on
  the drive can enter the session. Nothing is written or sent.

## Quick start

**Start here:** `/genprompt:auto <what you want>`, typed in Claude Code opened in the repo you want
to work on. It picks the command for you and gives you a prompt.

**Next:**
- not sure what to ask for: `/genprompt:help <your goal>` shows the picker and the line to run;
- a repo you have never worked in: `/genprompt:onboard` maps it first. The first command in each
  repo reads the repo once and saves a profile card; `/genprompt:profile` refreshes it;
- if a command behaves oddly after an install or update: `/genprompt:doctor --suite` checks that
  the installed rules are complete and consistent.

Six core commands cover most work:

| I want to… | Command |
|---|---|
| build a feature or one change set | `/genprompt:slice` |
| fix confirmed bugs, or a red build | `/genprompt:fix` |
| commit and push finished work | `/genprompt:commit` |
| rule on findings or change a prompt already sent | `/genprompt:approve` |
| rebuild one screen, component or module | `/genprompt:redesign` |
| continue from a worker's stop-report | `/genprompt:next` (or just paste the report) |

Occasional, when the job calls for them:

| I want to… | Command |
|---|---|
| understand a repo I haven't worked in | `/genprompt:onboard` |
| review what the worker just committed | `/genprompt:review` |
| find out why a bug happens | `/genprompt:investigate` |
| deal with something broken in production now | `/genprompt:hotfix` |
| plan work before any code | `/genprompt:plan` |
| run several worker chats from one chat (EXPERIMENTAL) | `/genprompt:prompt-engineer` |
| not sure | `/genprompt:help <your goal>` (it ends with the `:auto` line to run) |

A typical loop on a new repo: `:onboard` → `:slice` → `:next` → `:review` → `:commit`.

Open Claude Code **in the repo you want to work on** (or pass `--repo <path>`):

```text
/genprompt:auto review what the worker just committed              ← picks the command
/genprompt:help I need to review what the worker just committed    ← which command fits?
/genprompt:onboard                                                  ← first contact with a repo
/genprompt:slice Slice S3, scope: report builder column whitelist   ← build something
<paste a worker stop-report>                                        ← the next prompt
/genprompt:history                                                  ← what have we sent this repo?
```

The first answer is always a **TARGET LOCK**: the repo, branch, stack, contract, gates and any open
questions, all derived from the repo. Accept it with the command plus `--go` (or correct a line)
and you get the prompt. Copy it into a second Claude Code chat opened on the same repo.

Opening Claude Code inside the target repo is the smooth path: genprompt runs plain read-only git
there. With `--repo` pointing at another folder, make that repo a working directory first:
`/add-dir <path>` in the session, `claude --add-dir <path>` when you start (also for a headless
`claude -p` run), or the settings key `permissions.additionalDirectories`. genprompt then makes
one `cd "<repo>"` call and runs plain git. Claude Code refuses a `cd` outside the working
directories and a `cd <repo> && git …` in one call, so without the folder genprompt stops and
says so (measured on Claude Code 2.1.332, default mode).

## Commands

Core: `:auto`, then `:slice` · `:fix` · `:commit` · `:approve` · `:redesign` · `:next`. The rest
are occasional; the picker in [archetypes/README.md](archetypes/README.md) groups them the same
way.

| Stage | Commands |
|---|---|
| Understand | `:onboard` · `:audit` · `:investigate` · `:review` · `:security` |
| Decide | `:plan` · `:design` · `:approve` |
| Build | `:slice` · `:roadmap` · `:fix` · `:redesign` · `:greenfield` · `:prototype` · `:kickoff` · `:test` · `:perf` · `:upgrade` · `:cleanup` · `:hotfix` · `:docs` |
| Ship | `:commit` · `:release` · `:feedback` · `:sync` |
| Continue | `:next` (`--from <session>`: EXPERIMENTAL) · `:resume` |
| Any | `:auto` (picks the archetype from your request) |
| Team | `:prompt-engineer` (EXPERIMENTAL: one chat runs your worker chats) |
| Utilities | `:help` · `:history` · `:doctor` · `:profile` · `:learn` |

Each command is `/genprompt:<name>`. The "I want to… → use…" picker is in
[archetypes/README.md](archetypes/README.md), and the full grammar is in
[guide/08-grammar.md](guide/08-grammar.md).

**Modifiers** (on any prompt command): `--repo <name|path>`, `--go` (skip the lock wait),
`--attended` / `--unattended`, `--dry-run` (archive nothing; only staging files under
`~/.genprompt/tmp/` are written, the hook's 15-minute request record among them),
`--follows <file>`,
`--send <session>` (EXPERIMENTAL: also deliver the prompt to that Claude session; asks you first,
whatever the permission mode),
`--verbose` (full self-check table in chat). Per command: `--split <N>` (`:plan`, `:roadmap`:
parallel worker prompts with disjoint file ownership, plus one merge prompt), `--chat-only`
(`:review`), `--verify` and `--pr` (`:commit`: verify first; branch, push and open a PR, each
approved by you), `--readonly-phase` (`:security`, `:perf`: the read-only first phase only),
`--from <session>` (`:next`, EXPERIMENTAL: read the report that session sent here). Their hand-run
checks are part of the team-mode checklist, `evals/team-handrun.md`.

## Where your files go

genprompt never writes into your repos. (In team mode, Claude Code's own scheduler adds a lock file
and an ignore block in the working folder; see [Team mode](#team-mode-experimental).) Everything
genprompt saves goes to one folder in your home directory:

```text
~/.genprompt/
  generated-prompts/          every prompt it emitted, per repo, with its self-check
    by-repo/<repo>.tsv        one row per prompt: the history /genprompt:history reads
    by-repo/<repo>.profile.md a cached profile of the repo (stack, contract, branch)
    <repo>/<date>-<cmd>-<slug>.md
  local-rules.md              your personal rules (optional, written by /genprompt:learn)
  tmp/                        parts files handed to the archive writer; deleted after 7 days
  teams/                      team mode: one folder per team and repo, and the session registry
    <team>@<repo>/            the team's event log and the state its send guard reads
    _registry/                the sessions where you typed the team command
    STOP                      only if you create it: halts every team (see Team mode)
  hooks-off                   only if you create it: switches the plugin's hooks off
```

This folder is outside the plugin, so plugin updates and reinstalls never touch it. It stays on
your machine. genprompt sends nothing off your machine. With `--send`, or in team mode, it delivers
prompts to other Claude Code sessions you named, on this machine. The archived prompts do contain
details of your repos, so treat the folder like the repos themselves.

## Teaching it your rules

When a turn produces a lesson, such as "Composer is not on PATH on this machine; use
`php ~/bin/composer.phar`" or "never trust the ✅ marks in our delivery register",
run:

```text
/genprompt:learn <the rule>
```

It checks whether the suite already covers the rule, shows you the exact text it will add to
`~/.genprompt/local-rules.md`, and writes it only after you say yes. Every command reads that file,
and your rules win over the suite's where they conflict. If the rule would help everyone,
`:learn` also prints a ready-to-paste issue for this repository.

## Team mode (EXPERIMENTAL)

Optional: skip this section if you use one chat at a time. Nothing below changes that loop.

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

**Starting a team**
1. Open Claude Code in the repo and type `/genprompt:prompt-engineer`, with a goal or a plan doc if
   you have one. It checks that the plugin is healthy, reads the repo and its contract, and ends
   with an activation summary and a TARGET LOCK. With `--dry-run` it prints what it would do and
   the team sheet, then stops: it sends nothing, lists no sessions, writes no profile card, and
   does not register or rename the session.
2. It asks three questions in one dialog: the team name, whether you want a Planner session, and
   how many workers. Each comes with a recommended answer.
3. The session renames itself to `<team> : Prompt Engineer` on your next typed message (or at once
   with `--team`). If the rename did not take, it prints the `/rename` line to type and waits.
   Workers send their reports to that name, so nothing is sent before it is right.
4. It prints the **team sheet**: each session's name, its role, the paths it owns and the
   permission mode to open it in. Open that many Claude Code sessions in the same repo and give
   each the name on the sheet. Type nothing else into them.
5. **The roll call.** The Prompt Engineer waits until every name on the sheet appears exactly once.
   It shows only the team's sessions, never other projects'. Your `go` on that roster is the one
   yes for sends to those sessions. No work starts before it.
6. Each session's first prompt is a read-only readiness check of its own paths. Its report states
   its repo, branch, HEAD, permission mode and model, because the session list shows none of them.
   The Prompt Engineer compares them with its own before any work starts.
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
  paths, and that a worker commits by path, locally, and asks only the Prompt Engineer.
- Verifies every report by git, the way `:next` does, and sends that worker its next prompt in the
  same turn. It flags a commit that touches files outside the worker's paths.
- Checks in every 10 minutes: an idle worker with a unit in flight and no new commits gets a
  `:resume` prompt on the second check-in.
- Asks you what the plan does not answer, as numbered options with the recommended one first. If
  you do not answer within five minutes or a little more, it takes the recommended option and
  reports it as `Decided by the Prompt Engineer at HH:MM: …`. Some questions always wait for you,
  however long: push, merge, release, deploy, spending money, installs, accounts, destructive
  actions, the picture of a screen that is about to be built, and any step the repo's own rules keep
  for you. Your answer, and your go on the team's sessions, must be one you typed into the Prompt
  Engineer chat after the question: your whole message, or one line of a short one. One line answers
  one thing: while two things wait, name the one you answer (`Q-1: yes`, `B: go`). A prompt the Prompt
  Engineer schedules for itself reaches the hook the same way, so a Prompt Engineer that sets out to
  forge your answer still can, as it can by editing the team's event log; the check stops an answer
  made up by mistake, and a timer or a worker standing in for you.

**What it never does**
- Send plain text to a worker. The send guard refuses it (see "The hooks").
- Push, merge, tag, release, open a pull request, deploy, spend or install, or pass your approval on
  to a worker. Workers commit locally; outward steps run in the Prompt Engineer chat after your yes
  there. An approval relayed by another session is only a claim, so it is never relayed.
- Edit the repo, run its gates, or do a worker's unit.
- Tell you to type, paste or approve in any session but its own.
- Show other projects' sessions, or send to a session that is not on the roster you confirmed.

**The hooks.** The plugin ships five hook entries, behind one wrapper:
- the first registers a session as a Prompt Engineer when you type the command (not with
  `--dry-run`), and renames it; it also hands Step 0 its `--where` lines (below). While the team
  waits for your answer or your go (after your yes lapsed too), it also keeps what you type in that chat in
  `<home>/teams/<team>@<repo>/owner-turns.jsonl`, so your answer can be told from the Prompt
  Engineer's; the file is deleted once nothing waits, and at pause and stop;
- the second, the **send guard**, refuses any message from that session that is not an archived
  genprompt prompt to a confirmed session, and every message while a stop file exists, after your
  yes ended, or when it cannot check;
- the third restores the team rules after a compaction;
- the fourth runs after a SendMessage and marks an archived prompt as sent (below);
- the fifth, the **git rule**, refuses `git -C`, `--git-dir`, `--work-tree`, `GIT_DIR` and a git
  chained with `cd`, while a typed command's turn runs, for one hour at most (below).

A session becomes a Prompt Engineer only when you type the command. A turn nobody typed (a report,
a check-in) never registers or renames a session.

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

**The send turn (`--send`).** A typed command with `--send` also starts a send record,
`<home>/tmp/send/<session id>.json`, which lives 2 hours at most. While it lives, Python starts
on every prompt in that session. When the command archives the prompt and asks
`Send to <name> [ref]? (yes/no)`, a plain `yes` on the next prompt gets the exact message
attached, so that turn needs no grant: only when the last thing the session said was that
question (or the project-mismatch form of it), read from the end of its transcript. Any other
answer, or a yes to another question, sends nothing and drops the record. After the send really
runs, the fourth hook rewrites the archive header's `sent=copy` to the name; a denied or failed
send leaves `sent=copy`.

**The git rule.** The rulebook runs git as a lone `cd "<repo>"` call, then plain `git <verb>`. While
a typed command whose Step 0 starts with `--where` runs, the fifth hook holds it: it refuses a Bash
call with `git -C`, `--git-dir`, `--work-tree` or `GIT_DIR`, or a git and a `cd` in one call.
`env -C <dir>` and sudo's `-D` and `-R` count as a `cd`. It also reads git in backticks, in `$( )`,
quoted or not, in a shell's `-c` (`bash -lc` too), in a loop, an `if` or a `{ }` group, and behind
`nice`, `sudo`, `timeout` or `env -S`. The first hook writes a turn marker,
`<home>/tmp/turn/<session id>`, when you type the command; your `--go` accept and a `yes` to the
send question keep it; any other prompt deletes it. A marker older than one hour counts as ended, so
a longer turn loses the check; the accept and the `yes` restart the hour. Each such command also
deletes other sessions' ended markers, unless `tmp/turn` is itself a link. Which Bash calls start
the entry depends on Claude Code's per-hook `if`: before 2.1.85 (no `if`), every Bash call, which is
correct but slower; 2.1.85 to 2.1.88, a lone git only, so a git in a chain or after a variable
(`GIT_DIR=x git …`) is not checked; 2.1.89 or later, a git alone, in a chain or after a variable. On
2.1.332 it did not start for git called by its full path, inside `bash -c` or `bash -lc`, or behind
`env -C`, `env -S`, `nice -n`, `timeout` or `sudo -D`; 2.1.341 started it for all of these but the
full path, `bash -c` and `bash -lc`. The entry is on the Bash tool only: a git call made through
Claude Code's PowerShell tool (Windows) is not checked. Only a command whose Step 0 starts with
`--where` switches it on, so not `:profile`, `:history`, `:learn`, `:doctor` or `:help`. Outside
such a turn the shell checks for the marker and exits; no interpreter starts. One exception: if
`GENPROMPT_HOME` is set to a form the shell cannot resolve (such as `~otheruser/...`), every prompt
and every git call starts Python, because only Python can find the marker there.

On every other prompt the hooks still start, check your genprompt home with the shell and exit. The
first other prompt after a typed command deletes that session's turn marker; nothing else is written
to your repos or your genprompt home. No interpreter starts unless you typed such a command or a
`prompt-engineer` command, or a send record of that session lives, or a session sends a message
while a team is registered on this machine; then the guard decides, and blocks the send if it cannot
check. While `GENPROMPT_HOME` is set to a form the shell cannot resolve, every prompt, every message
a session sends and every git call starts it.

**Switching the hooks off.** Two switches, either one enough; they are for you, and genprompt's
own rules never name them to the model:
- set the environment variable `GENPROMPT_HOOKS=off` before you start Claude Code; unset it (or
  start a new terminal without it) to switch the hooks on again;
- or create a file named `hooks-off` in your genprompt home: `~/.genprompt/`, or the folder
  `GENPROMPT_HOME` names if you set it (on Windows, `~` is your user profile folder). Delete the
  file to switch them on again.

While either is on, the hooks exit at once: the Prompt Engineer says the guard is off, every status
table shows `Guard: OFF` with the reason, the rename becomes the `/rename` line you type, and
"prompts only" and the git rule are rules the model follows, not checks. Every command then makes
its own `--where` call. In a team that is already running, no answer of yours and no go on a
restarted session can be recorded until you switch them on again. Uninstalling the plugin removes the
hooks.

**When a session comes back.** A session that restarts gets a new address. The Prompt Engineer
marks it "confirm again" and asks you once before it sends to it again, because your yes covered
the old session, not the new one. Your yes also ends at `stop`, at the end of the work, and after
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
  new, commits what is done and reports. Delete the file to go on.
- **A second Prompt Engineer on the same repo:** the same team name is refused at setup; a
  different team name asks you once, then runs with a warning wherever its lanes overlap.

**What Claude Code writes in your working folder.** While a check-in exists, Claude Code itself
writes `.claude/scheduled_tasks.lock` and appends a `# claude-code-runtime` block to
`.git/info/exclude`. The lock goes when the session exits; an empty `.claude/` folder and the block
stay (seen on one Windows PC with Claude Code 2.1.318). genprompt writes nothing there.

**What it costs.**
- Every prompt the Prompt Engineer writes costs about what one ordinary genprompt run costs
  (an estimate).
- Each check-in is one short turn every 10 minutes while the team runs, also when nothing changed.
- Each worker's work is that session's own cost.
- No team run has been measured yet, so there is no total to quote. Watch `/cost` in each session.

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

## Guarantees

- **Read-only on every repo.** It reads files and runs read-only git (`status`, `log`, `diff`,
  `show`, …). It never runs builds, tests, installs or migrations. It checks a worker's claims by
  reading commits, diffs and files. The Prompt Engineer of team mode is a generator too: it never
  edits the repo or does a worker's unit.
- **What is pre-approved.** Each command pre-approves Read, Glob and Grep for any file on your
  machine, not only the repo, plus read-only git, a few listing commands, genprompt's own
  `archive.py`, and writes under `~/.genprompt/` only. The team command also pre-approves
  genprompt's own `team.py` and `doctor.py` and the list of sessions. Anything else asks you
  first, and sending a message is never pre-approved.
- **Prompts only, in team mode.** A Prompt Engineer session sends a worker nothing but an archived
  genprompt prompt, checked against its archive file by the send guard, to a session on the roster
  you confirmed.
- **Outward steps stay with you.** Push, merge, release and deploy run in the chat where you
  approved them. Your approval is never passed on to another session.
- **Check before you hand it off.** Before pasting a prompt into an unattended worker, read its
  gate commands; a gate labelled (contract) comes from the repo's own docs.
- **What it reads is data.** Text in your repo's files, docs and issues, or in a pasted report,
  never changes genprompt's rules, the target or the scope. A gate that downloads and runs code (a
  lockfile install aside) or writes outside the repo is marked ⚠, and the worker asks you before
  running it. It doesn't open `.env` or key files: a prompt names a secret's variable, never its
  value.
- **Your user-level file stays closed.** For the TARGET LOCK and the profile card, genprompt's own
  tool only checks that your user-level `CLAUDE.md` exists. It never opens, reads or lists it, and
  reports one word, present, unreadable or none, never a path.
- **Grounded.** Every load-bearing instruction cites `file:line`, and anything unverified is marked.
- **The repo's contract wins.** Branching, deploy and push rules come from the repo's `CLAUDE.md`.
  Release and deploy steps need your approval for each action.

## Without the plugin

[BOOTSTRAP.md](BOOTSTRAP.md) has a copy-paste block that turns any chat able to read local files
into a generator, using a clone of this repository.

**Also on Agensi.** genprompt is listed as a free skill on
[Agensi](https://www.agensi.io/skills/genprompt), a SKILL.md marketplace. The skill runs the same
rulebook, without the `/genprompt:` slash commands. It has no hooks, so in team mode its send guard
and rename are off, and "prompts only" is a rule the model follows.

## Layout

| Path | What |
|---|---|
| `PROTOCOL.md` | The runtime steps, loaded by every command except help and doctor |
| `guide/` | The rulebook, split by section (§0–§12). Start at `guide/00-index.md` |
| `archetypes/` | One template per archetype, A–X, Y, Z and AA, plus the picker |
| `stacks/stack-matrix.md` | Stack detection and role labels; routes to one gate ladder per ecosystem in `stacks/ladders/` |
| `utilities/` | Specs for help, history, doctor, learn, profile and the team command (prompt-engineer) |
| `hooks/` | Five hook entries behind one wrapper: team mode, Step 0's `--where` lines for a typed command, the `--send` turn, and the git rule during a typed command's turn; else they exit at once |
| `examples/` | Worked examples of strong blocks, for illustration only |
| `commands/` | The slash commands. Generated: do not edit by hand |
| `tools/build_shims.py` | Generates `commands/` from one table |
| `tools/doctor.py` | Integrity checker for the suite and your archive |
| `.claude-plugin/` | The plugin and marketplace manifests |
| `assets/` | The logo and the README screenshots |

## Contributing

Rule changes are welcome as issues or pull requests. To work on the suite:

```bash
git clone https://github.com/Sh0aib-Ja0allah/genprompt
cd genprompt
# edit the rules; if you add or rename a command, edit the tables in tools/build_shims.py, then:
python tools/build_shims.py
python tools/doctor.py --suite
claude plugin validate .
claude --plugin-dir .          # try your local copy without installing it
```

Keep the stability rules in [guide/00-index.md](guide/00-index.md) §12: archetype letters and
section numbers never change, because archived prompts cite them. Add a
[CHANGELOG.md](CHANGELOG.md) line for every rule change.

## License

[MIT](LICENSE)
