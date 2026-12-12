---
description: "Edit text so it reads like a person wrote it: removes AI tells, keeps facts (no prompt)"
argument-hint: "[--check] [--file <path>] [--voice <file>] [--register <name>] [--go] <text>"
allowed-tools: Read, Glob, Grep, Edit(~/.genprompt/tmp/humanize/**), Bash(cd:*), Bash(git status:*), Bash(git log:*), Bash(git diff:*), Bash(git show:*), Bash(git rev-parse:*), Bash(git ls-files:*), Bash(git rev-list:*), Bash(git shortlog:*), Bash(git grep:*), Bash(git cat-file -p:*), Bash(git config --get:*), Bash(git worktree list:*), Bash(git stash list:*), Bash(git branch --show-current:*), Bash(git branch -a:*), Bash(git branch -r:*), Bash(git branch --list:*), Bash(git branch -vv:*), Bash(git remote -v:*), Bash(git remote get-url:*), Bash(git symbolic-ref refs/remotes/origin/HEAD:*), Bash(git symbolic-ref --short refs/remotes/origin/HEAD:*), Bash(ls:*), Bash(wc:*), Bash(tail:*), Bash(head:*), Bash(date:*), Bash(sh "${CLAUDE_PLUGIN_ROOT}/tools/genprompt-humanize":*)
---

@${CLAUDE_PLUGIN_ROOT}/utilities/humanize.md

Paths: the genprompt root (read-only rules) is `${CLAUDE_PLUGIN_ROOT}`.

Step 0: if any file listed here is missing from context, Read it now: `${CLAUDE_PLUGIN_ROOT}/utilities/humanize.md`. This utility does not need `PROTOCOL.md`; do not Read it. Then run `sh "${CLAUDE_PLUGIN_ROOT}/tools/genprompt-humanize" --where` alone: its `scratch` row is the only folder you may write in, its `run` row names this run's files, and its `python` row says whether the scanner runs. If a row says `unavailable`, or the call is refused twice, the scanner is off: use the manual path, and never guess a folder.

Utility `/genprompt:humanize`: follow `utilities/humanize.md`. It emits no worker prompt.

Request: $ARGUMENTS
