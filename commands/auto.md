---
description: "Any task: picks the archetype from the request, targets the current repo (worker prompt)"
argument-hint: "[task, or a pasted worker report, or empty for the picker]   [--repo <name|path>] [--go] [--attended|--unattended] [--dry-run] [--brief] [--follows <file>] [--send <session>] [--verbose]"
allowed-tools: Read, Glob, Grep, Write(~/.genprompt/generated-prompts/**), Edit(~/.genprompt/generated-prompts/**), Write(~/.genprompt/tmp/**), Edit(~/.genprompt/tmp/**), Bash(cd:*), Bash(git status:*), Bash(git log:*), Bash(git diff:*), Bash(git show:*), Bash(git rev-parse:*), Bash(git ls-files:*), Bash(git rev-list:*), Bash(git shortlog:*), Bash(git grep:*), Bash(git cat-file -p:*), Bash(git config --get:*), Bash(git worktree list:*), Bash(git stash list:*), Bash(git branch --show-current:*), Bash(git branch -a:*), Bash(git branch -r:*), Bash(git branch --list:*), Bash(git branch -vv:*), Bash(git remote -v:*), Bash(git remote get-url:*), Bash(git symbolic-ref refs/remotes/origin/HEAD:*), Bash(git symbolic-ref --short refs/remotes/origin/HEAD:*), Bash(ls:*), Bash(wc:*), Bash(tail:*), Bash(head:*), Bash(date:*), Bash(python3 ${CLAUDE_PLUGIN_ROOT}/tools/archive.py:*), Bash(python3 "${CLAUDE_PLUGIN_ROOT}/tools/archive.py":*), Bash(python ${CLAUDE_PLUGIN_ROOT}/tools/archive.py:*), Bash(python "${CLAUDE_PLUGIN_ROOT}/tools/archive.py":*), ListAgents
---

@${CLAUDE_PLUGIN_ROOT}/PROTOCOL.md
@${CLAUDE_PLUGIN_ROOT}/archetypes/README.md

Paths: the genprompt root (read-only rules) is `${CLAUDE_PLUGIN_ROOT}`.

Step 0: the files above are in context. Read them again only if PROTOCOL's `GENPROMPT-PROTOCOL v3 LOADED` marker is absent. First Bash call, alone and unchained: `python3 "${CLAUDE_PLUGIN_ROOT}/tools/archive.py" --where`. No output or an error (exit 49: Store alias): once more with `python`, alone. `home` is the absolute home for every `~/.genprompt/` path and Write. Copy `user-level` into the lock, and into a card you write, and never look for that file yourself. Read `local-rules` if `present`, then `card` if `present`, before any repo survey or derive.md. Then git and other reads, one per call.

Entry point `/genprompt:auto`. Pick the archetype from the request using the picker in `archetypes/README.md`, then Read that archetype's file and its block excerpt `guide/blocks/<letter>-<command>.md` (this entry point loads neither: it picks the archetype first), and follow PROTOCOL Steps 1–7. A pasted worker stop-report with no instruction means archetype J (`:next`). An empty request: resolve the target anyway, then, in one message and without asking twice, show the target and these six commands, each with its purpose: `:slice` (build one feature or change set), `:fix` (fix confirmed bugs), `:commit` (commit and push finished work), `:approve` (rule on findings or amend a prompt), `:redesign` (rebuild one screen or one component), `:next` (continue from a worker's stop-report). End with: for anything else, `/genprompt:help <your goal>`.

Request: $ARGUMENTS
