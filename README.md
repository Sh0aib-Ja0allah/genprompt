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
- cites `file:line` for every load-bearing instruction, and marks what it could not check:
  `ASSUMED`, with the check to make first, when the work rests on it, else `[UNVERIFIED]`
- carries literal quality gates (lint, typecheck, test, build) from the repo's real scripts or from
  tools it can prove are installed, never invented ones, with a ⚠ on a gate to check before it runs
- for a new or reshaped screen (`:redesign`, `:slice`), has the worker show you a picture and wait
  for your yes before it touches the real one
- ends with a stop-list, a definition of done and a report spec, so its report can be checked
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
- Claude Code with plugin support; 2.1.89 or later for the git rule's hook to see git in a chain.
- `git` on PATH. On Windows, install Git for Windows.
- Python 3.9+. Every command that writes a prompt runs genprompt's `archive.py` first, and saving
  each prompt to your archive needs it too. On Windows, if `python3` is only the Microsoft Store
  alias, genprompt falls back to `python`.

This release has [known issues](KNOWN-ISSUES.md): read them before you rely on `--send`, team mode
or the git rule, run with the hooks off, or go back to 1.8.4.

## Quick start

**Start here:** `/genprompt:auto <what you want>`, typed in Claude Code opened in the repo you want
to work on. It picks the command for you and gives you a prompt.

**Next:**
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

### Your first prompt

1. Open Claude Code in the repo you want to work on.
2. Type a command and what you want. It answers with a **TARGET LOCK**: what it read from the repo.
3. Correct a line in plain words, or accept: the same command with `--go`.
4. Paste the prompt you get into a second Claude Code chat open on the same repo.
5. Paste that chat's stop-report back here for the next prompt.

```text
/genprompt:fix login accepts an empty password   ← turn 1: the TARGET LOCK
/genprompt:fix --go                              ← turn 2: the prompt
```

Common snags:
- **No Python** (`home (unavailable: …)` in the reply): you still get the lock and the prompt, but
  nothing is archived, so `--send`, team mode and `:history` cannot use it. To fix it, install
  Python 3.9+ (python.org, or your package manager), then restart Claude Code; on Windows, if python
  opens the Microsoft Store, go to Start > Manage app execution aliases and turn off only App
  Installer's python.exe and python3.exe.
- **`--repo` names a folder outside the session:** run `/add-dir <path>`, then the command again.
- **A plain `go`** writes nothing: type the line the lock ends with.

## Commands

| Stage | Commands |
|---|---|
| Understand | `:onboard` · `:audit` · `:investigate` · `:review` · `:security` |
| Decide | `:plan` · `:design` · `:approve` |
| Build | `:slice` · `:roadmap` · `:fix` · `:redesign` · `:greenfield` · `:prototype` · `:kickoff` · `:test` · `:perf` · `:upgrade` · `:cleanup` · `:hotfix` · `:docs` |
| Ship | `:commit` · `:release` · `:feedback` · `:sync` |
| Continue | `:next` (`--from <session>`: EXPERIMENTAL) · `:resume` |
| Any | `:auto` (picks the archetype from your request) |
| Team | `:prompt-engineer` (EXPERIMENTAL: one chat runs your worker chats) |
| Utilities | `:help` · `:history` · `:doctor` · `:profile` · `:learn` · `:humanize` |

Each command is `/genprompt:<name>`. The "I want to… → use…" picker is in
[archetypes/README.md](archetypes/README.md), core and occasional as in the Quick start, and the
full grammar is in [guide/08-grammar.md](guide/08-grammar.md).

**Modifiers** (on any prompt command): `--repo <name|path>`, `--go` (skip the lock wait),
`--attended` / `--unattended` (a screen's picture waits for your yes in both), `--dry-run` (archive
nothing; only staging files under `~/.genprompt/tmp/` are written, the hook's 15-minute request
record among them), `--follows <file>`, `--send <session>` (EXPERIMENTAL: also deliver the prompt to
that Claude session; asks you first, whatever the permission mode), `--verbose` (full self-check
table in chat). The flags of one command (`--split`, `--chat-only`, `--verify`, `--pr`,
`--readonly-phase`, `--from` (EXPERIMENTAL)) are in the grammar. For a `--repo` outside the session,
add its folder first: `/add-dir <path>`, `claude --add-dir <path>` or the settings key
`permissions.additionalDirectories`. genprompt then makes one `cd "<repo>"` call and runs plain git.

## Humanize

`/genprompt:humanize <text>` edits prose so it reads like a person wrote it, and emits no prompt.
It removes chat leftovers, staged contrasts, inflated significance, unnamed authorities and
decorative formatting, and keeps the writer's voice; a text with no clear tell comes back unchanged.
A local script checks the facts: every number, date, name, quotation, link and code span must
survive, nothing new may appear, and no claim may change its strength, cause, source or polarity;
pasted text is checked against the model's own copy, so a fact dropped while copying it can't be
seen. `--check` reports only; `--file <path>` edits one
`.md` or `.txt` file after showing the diff; `--register <name>` and `--voice <file>` set the
style. It reports no detector score. Credits: [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

## Where your files go

genprompt never writes into your repos. The one exception is `/genprompt:humanize --file <path>`,
typed by you: it edits that one file's prose only after showing you the diff and getting your yes
(or your `--go`). (In team mode, Claude Code's own scheduler adds a lock file and an ignore block in
the working folder; see [TEAM.md](TEAM.md).) Everything genprompt saves goes to one folder in your
home directory:

```text
~/.genprompt/
  generated-prompts/          every prompt it emitted, per repo, with its self-check
    by-repo/<repo>.tsv        one row per prompt: the history /genprompt:history reads
    by-repo/<repo>.profile.md a cached profile of the repo (stack, contract, branch)
    <repo>/<date>-<cmd>-<slug>.md
  local-rules.md              your personal rules (optional, written by /genprompt:learn)
  tmp/                        parts files handed to the archive writer; deleted after 7 days
    humanize/                 :humanize's copy of a text and its rewrite; deleted when the run ends
  teams/                      team mode: one folder per team and repo, and the session registry
    <team>@<repo>/            the event log, the guard's state, what you type while it waits
    _registry/                the sessions where you typed the team command
    STOP                      only if you create it: halts every team (see TEAM.md)
  hooks-off                   only if you create it: switches the plugin's hooks off
```

This folder is outside the plugin, so plugin updates and reinstalls never touch it. genprompt sends
nothing off your machine: with `--send`, or in team mode, it delivers prompts to Claude Code
sessions you named, on this machine. The first line of each archived prompt names the plugin
version that wrote it. The archived prompts hold details of your repos: treat the folder like them.

## Hooks

<!-- T2-PLACEHOLDER: hook count -->
The plugin adds seven hook entries to your sessions. They hand a command you type genprompt's own
paths and note a dry run, refuse `git -C` and git chained with `cd` during that command's turn,
deliver the archived prompt after your `yes` to a `--send` question, let `:learn` write
`local-rules.md` after your `yes`, and run team mode's send guard and its end-of-turn check.
Outside genprompt's own turns they check your genprompt home with the shell and exit. To switch
them all off, set `GENPROMPT_HOOKS=off` before you start Claude Code, or create a file
named `hooks-off` in `~/.genprompt/` ([how](HOOKS.md#switching-the-hooks-off)). What each one
reads, writes and misses is in [HOOKS.md](HOOKS.md); the limits are also in
[SECURITY.md](SECURITY.md).

## Teaching it your rules

When a turn produces a lesson, such as "Composer is not on PATH on this machine; use
`php ~/bin/composer.phar`" or "never trust the ✅ marks in our delivery register", run
`/genprompt:learn <the rule>`. It checks whether the suite already covers the rule, shows you the
exact text it will add to `~/.genprompt/local-rules.md`, and writes it only after you say yes. Every
command reads that file, and your rules win over the suite's where they conflict. If the rule would
help everyone, `:learn` also prints a ready-to-paste issue for this repository.

## Team mode (EXPERIMENTAL)

Optional: skip this section if you use one chat at a time. Team mode turns one chat into a
**Prompt Engineer**: it runs several worker chats that you open and name, sends each one archived
genprompt prompts, checks their reports by git, and asks you what the plan does not answer. Workers
commit locally; push, merge, release, deploy and spending stay with you. It needs bypass permission
mode in every session (in another mode it prints each prompt for you to paste), and no team run has
been measured for cost yet. [TEAM.md](TEAM.md) has what you need, how to start, pause and stop a
team, what it never does, what it costs and how to remove its files.

## Guarantees

- **Read-only on every repo.** It reads files and runs read-only git (`status`, `log`, `diff`,
  `show`, …). It never runs builds, tests, installs or migrations. It checks a worker's claims by
  reading commits, diffs and files. The Prompt Engineer of team mode is a generator too: it never
  edits the repo or does a worker's unit. The one exception is `/genprompt:humanize --file <path>`,
  typed by you: it edits that one file's prose only after showing you the diff and getting your
  yes (or your `--go`). In bypass permission mode Claude Code does not ask again before that edit,
  so the yes rests on genprompt's rule alone.
- **What is pre-approved.** Each command pre-approves Read, Glob and Grep for any file on your
  machine, not only the repo, plus read-only git, a few listing commands, genprompt's own
  `archive.py` (and, for `:humanize`, its own scanner), and writes under `~/.genprompt/` only.
  The team command also pre-approves genprompt's own `team.py` and `doctor.py` and the list of
  sessions. Anything else asks you first, and sending a message is never pre-approved.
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
  running it. A test suite in which genprompt finds a call to a live outside system and no fake is
  marked too, and the prompt tells the worker to check for a fake or a block before any run of it,
  and to stop and ask you if there is none; a URL setting or a copied database is not a fake. This
  is an instruction to the model, not a check (see [Before you rely on it](#before-you-rely-on-it)).
  It doesn't open `.env` or key files: a prompt names a secret's variable, never its value.
- **Your user-level file stays closed.** For the TARGET LOCK and the profile card, genprompt's own
  tool only checks that your user-level `CLAUDE.md` exists. It never opens, reads or lists it, and
  reports one word, present, unreadable or none, never a path.
- **The repo's contract wins.** Branching, deploy and push rules come from the repo's `CLAUDE.md`.
  Release and deploy steps need your approval for each action.

## Before you rely on it

- The picture before a screen changes and the ⚠ on a test suite that calls an outside service are
  instructions to the model, not checks: look for `LOOK FIRST` and `⚠ may reach` before you paste.
- Going back to 1.8.4 or earlier: its `doctor.py --prompt` refuses records that 1.9.0 or later
  wrote. The prompts themselves are fine to paste.
- The git rule (no `git -C`, no git chained with `cd`) is a rule the model follows plus a hook that
  catches most cases, not all ([HOOKS.md](HOOKS.md#the-git-rule)).

All of this release's known issues, by area: [KNOWN-ISSUES.md](KNOWN-ISSUES.md).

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
| `TEAM.md`, `HOOKS.md` | Team mode in full; what each hook reads, writes and misses, and how to switch them off |
| `KNOWN-ISSUES.md` | This release's known issues, by area |
| `PROTOCOL.md` | The runtime steps, loaded by every command except help, history, doctor, learn and humanize |
| `guide/` | The rulebook, split by section (§0–§12). Start at `guide/00-index.md`; `guide/humanize/` is `:humanize`'s catalog |
| `archetypes/` | One template per archetype, A–X, Y, Z and AA, plus the picker |
| `stacks/stack-matrix.md` | Stack detection and role labels; routes to one gate ladder per ecosystem in `stacks/ladders/` |
| `utilities/` | Specs for help, history, doctor, learn, profile, humanize and the team command (prompt-engineer) |
| `hooks/` | Seven hook entries behind one wrapper: team mode (send guard, end-of-turn check), Step 0's `--where` lines for a typed command, the `--send` turn, the git rule during a typed command's turn, and `:learn`'s write after your yes; else they exit at once |
| `examples/` | Worked examples of strong blocks, for illustration only |
| `commands/` | The slash commands. Generated: do not edit by hand |
| `tools/` | `build_shims.py` generates `commands/` from one table; `doctor.py` checks the suite and your archive; `humanize_scan.py` is `:humanize`'s scanner |
| `.claude-plugin/` | The plugin and marketplace manifests |
| `assets/` | The logo and the README screenshots |

## Contributing

Rule changes are welcome as issues or pull requests. [CONTRIBUTING.md](CONTRIBUTING.md) has the
steps, the commands and the rules. The one to know first is in
[guide/00-index.md](guide/00-index.md) §12: archetype letters and section numbers never change,
because archived prompts cite them. Add a [CHANGELOG.md](CHANGELOG.md) line for every rule change.

## License

[MIT](LICENSE); third-party notices: [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
