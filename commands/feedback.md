---
description: "Answer PR review comments and failing checks: fix, reply or decline each (worker prompt)"
argument-hint: "PR #<n> (paste the threads and failing checks, or let the worker read them with gh)   [--repo <name|path>] [--go] [--wait] [--attended|--unattended] [--dry-run] [--follows <file>] [--send <session>] [--verbose]"
allowed-tools: Read, Glob, Grep, Edit(~/.genprompt/generated-prompts/**), Edit(~/.genprompt/tmp/**), Bash(cd:*), Bash(git status:*), Bash(git log:*), Bash(git diff:*), Bash(git show:*), Bash(git rev-parse:*), Bash(git ls-files:*), Bash(git rev-list:*), Bash(git shortlog:*), Bash(git grep:*), Bash(git cat-file -p:*), Bash(git config --get:*), Bash(git worktree list:*), Bash(git stash list:*), Bash(git branch --show-current:*), Bash(git branch -a:*), Bash(git branch -r:*), Bash(git branch --list:*), Bash(git branch -vv:*), Bash(git remote -v:*), Bash(git remote get-url:*), Bash(git symbolic-ref refs/remotes/origin/HEAD:*), Bash(git symbolic-ref --short refs/remotes/origin/HEAD:*), Bash(ls:*), Bash(wc:*), Bash(tail:*), Bash(head:*), Bash(date:*), Bash(sh "${CLAUDE_PLUGIN_ROOT}/tools/genprompt-archive":*), ListAgents
---

@${CLAUDE_PLUGIN_ROOT}/PROTOCOL.md
@${CLAUDE_PLUGIN_ROOT}/archetypes/Y-feedback.md
@${CLAUDE_PLUGIN_ROOT}/guide/blocks/Y-feedback.md

Paths: the genprompt root (read-only rules) is `${CLAUDE_PLUGIN_ROOT}`.

Step 0: the files above are in context. Read them again only if PROTOCOL's `GENPROMPT-PROTOCOL v3 LOADED` marker is absent. If `--where` rows from genprompt's hook are attached to THIS turn (a `home` line with a path), they are your first Bash call's output: do not run --where. Else run `sh "${CLAUDE_PLUGIN_ROOT}/tools/genprompt-archive" --where` alone. If it is refused twice, say `home unknown` (and `user-level unknown`) in the lock and archive nothing. Rows from an earlier turn do not count. `home` is the absolute home for every `~/.genprompt/` path and Write. Copy `user-level` into the lock, and into a card you write, and never look for that file yourself. Read `local-rules` if `present`, then `card` if `present`, before any repo survey or derive.md. Then git and other reads, one per call.

Command `/genprompt:feedback` → archetype **Y: PR feedback** (§5.Y): follow PROTOCOL Steps 1–7. Another archetype fits better? Say so in the lock and use it (hybrids are fine).

Request: $ARGUMENTS
