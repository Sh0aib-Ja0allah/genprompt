---
description: "Run a team of worker sessions as their Prompt Engineer: prompts only (team mode)"
argument-hint: "[goal | plan doc] [--repo <name|path>] [--team <name>] [--dry-run]"
allowed-tools: Read, Glob, Grep, Edit(~/.genprompt/generated-prompts/**), Edit(~/.genprompt/tmp/**), Bash(cd:*), Bash(git status:*), Bash(git log:*), Bash(git diff:*), Bash(git show:*), Bash(git rev-parse:*), Bash(git ls-files:*), Bash(git rev-list:*), Bash(git shortlog:*), Bash(git grep:*), Bash(git cat-file -p:*), Bash(git config --get:*), Bash(git worktree list:*), Bash(git stash list:*), Bash(git branch --show-current:*), Bash(git branch -a:*), Bash(git branch -r:*), Bash(git branch --list:*), Bash(git branch -vv:*), Bash(git remote -v:*), Bash(git remote get-url:*), Bash(git symbolic-ref refs/remotes/origin/HEAD:*), Bash(git symbolic-ref --short refs/remotes/origin/HEAD:*), Bash(ls:*), Bash(wc:*), Bash(tail:*), Bash(head:*), Bash(date:*), Bash(sh "${CLAUDE_PLUGIN_ROOT}/tools/genprompt-archive":*), Bash(python3 ${CLAUDE_PLUGIN_ROOT}/tools/team.py:*), Bash(python3 "${CLAUDE_PLUGIN_ROOT}/tools/team.py":*), Bash(python ${CLAUDE_PLUGIN_ROOT}/tools/team.py:*), Bash(python "${CLAUDE_PLUGIN_ROOT}/tools/team.py":*), Bash(python3 ${CLAUDE_PLUGIN_ROOT}/tools/doctor.py:*), Bash(python3 "${CLAUDE_PLUGIN_ROOT}/tools/doctor.py":*), Bash(python ${CLAUDE_PLUGIN_ROOT}/tools/doctor.py:*), Bash(python "${CLAUDE_PLUGIN_ROOT}/tools/doctor.py":*), ListAgents
disable-model-invocation: true
---

@${CLAUDE_PLUGIN_ROOT}/PROTOCOL.md
@${CLAUDE_PLUGIN_ROOT}/utilities/prompt-engineer.md
@${CLAUDE_PLUGIN_ROOT}/archetypes/README.md

Paths: the genprompt root (read-only rules) is `${CLAUDE_PLUGIN_ROOT}`.

Step 0: the files above are in context. Read them again only if PROTOCOL's `GENPROMPT-PROTOCOL v3 LOADED` marker is absent. If `--where` rows from genprompt's hook are attached to THIS turn (a `home` line with a path), they are your first Bash call's output: do not run --where. Else run `sh "${CLAUDE_PLUGIN_ROOT}/tools/genprompt-archive" --where` alone. If it is refused twice, say `home unknown` (and `user-level unknown`) in the lock and archive nothing. Rows from an earlier turn do not count. `home` is the absolute home for every `~/.genprompt/` path and Write. Copy `user-level` into the lock, and into a card you write, and never look for that file yourself. Read `local-rules` if `present`, then `card` if `present`, before any repo survey or derive.md. Then git and other reads, one per call.

Team command `/genprompt:prompt-engineer`: follow `utilities/prompt-engineer.md`. In team mode the TARGET LOCK does not wait: PROTOCOL Step 3's wait, its accept line and its plain-go rule are not this command's; `team.py init` and `team.py setup` run in this turn. Every message to a worker is a prompt composed through PROTOCOL Steps 1–7 and archived first.

Request: $ARGUMENTS
