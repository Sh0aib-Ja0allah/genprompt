# Utility: `/genprompt:help`

Emits no worker prompt. Writes nothing. Needs no TARGET LOCK.

With no argument, print compactly:
1. the two-chat loop in 3 lines (generator → prompt → worker → stop-report → `:next`)
2. first, `/genprompt:auto <what you want>` (it picks the command), then the picker's Core table
   (`:slice`, `:fix`, `:commit`, `:approve`, `:redesign`, `:next`), each with its purpose
3. the picker's Occasional table from `archetypes/README.md` ("I want to…" → command)
4. the utilities and modifiers from `guide/08-grammar.md`
5. the common lifecycles line

Mark `--send <session>`, `:next --from <session>` and `/genprompt:prompt-engineer` EXPERIMENTAL,
and never recommend them as the default path. Show `:prompt-engineer` once, with the utilities: one
chat runs the worker chats you open and name, in bypass permission mode only.

With a goal (`/genprompt:help move from Drizzle to Supabase`):
1. match it against the picker; recommend one command (or an honest hybrid), with a one-line reason
2. show the exact invocation, with the flags that fit (`--repo`, `--unattended`, …)
3. if two archetypes are close, name the runner-up and the deciding question
4. end with the exact `:auto` line to run, goal and flags filled in:
   `/genprompt:auto <the goal> <flags>`

To edit given text so it reads like a person wrote it, recommend `/genprompt:humanize <text>`
(or `--check`, `--file <path>`): no prompt, no `:auto` line.

The most common follow-ups (route without asking):
- a stop-report arrived → `/genprompt:next` with it pasted (pasting it alone means the same)
- the report has findings or open questions for your decision → `/genprompt:approve` with the
  rulings, or `:next` saying so (`J+E`)
- a sent prompt needs a change → `/genprompt:approve amend <prior prompt>`
- the worker lost its context mid-slice → `/genprompt:resume`

Don't generate a prompt from `:help`: the user runs the recommended command.
