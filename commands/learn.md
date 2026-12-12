---
description: "Save a lesson as a personal genprompt rule in local-rules.md, diff first (no prompt)"
argument-hint: "<rule or lesson>"
allowed-tools: Read, Glob, Grep, Edit(~/.genprompt/local-rules.md), Bash(cd:*), Bash(git status:*), Bash(git log:*), Bash(git diff:*), Bash(git show:*), Bash(git rev-parse:*), Bash(git ls-files:*), Bash(git rev-list:*), Bash(git shortlog:*), Bash(git grep:*), Bash(git cat-file -p:*), Bash(git config --get:*), Bash(git worktree list:*), Bash(git stash list:*), Bash(git branch --show-current:*), Bash(git branch -a:*), Bash(git branch -r:*), Bash(git branch --list:*), Bash(git branch -vv:*), Bash(git remote -v:*), Bash(git remote get-url:*), Bash(git symbolic-ref refs/remotes/origin/HEAD:*), Bash(git symbolic-ref --short refs/remotes/origin/HEAD:*), Bash(ls:*), Bash(wc:*), Bash(tail:*), Bash(head:*), Bash(date:*), Bash(sh "${CLAUDE_PLUGIN_ROOT}/tools/genprompt-archive" --where:*)
disable-model-invocation: true
---

@${CLAUDE_PLUGIN_ROOT}/utilities/core.md
@${CLAUDE_PLUGIN_ROOT}/utilities/learn.md
@${CLAUDE_PLUGIN_ROOT}/guide/00-index.md

Paths: the genprompt root (read-only rules) is `${CLAUDE_PLUGIN_ROOT}`.

Step 0: if any file listed here is missing from context, Read it now: `${CLAUDE_PLUGIN_ROOT}/utilities/core.md`, `${CLAUDE_PLUGIN_ROOT}/utilities/learn.md`, `${CLAUDE_PLUGIN_ROOT}/guide/00-index.md`. This utility does not need `PROTOCOL.md`; do not Read it: `utilities/core.md` holds the rules it uses. Then run `sh "${CLAUDE_PLUGIN_ROOT}/tools/genprompt-archive" --where` alone: its `home` row is the absolute home for every `~/.genprompt/` path, to Read or Write; if `local-rules` is `present`, Read it. Use no other row. If its `home` row says `unavailable` (no Python), run `ls -d ~ ~/.genprompt/local-rules.md` once instead; if it is refused twice, say `home unknown` and stop: never guess `~/.genprompt`.

Utility `/genprompt:learn`: follow `utilities/learn.md`. It emits no worker prompt.

Request: $ARGUMENTS
