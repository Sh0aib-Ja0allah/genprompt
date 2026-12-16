# Utility: `/genprompt:doctor [--suite|--archive|--suggest-fixes|--outcomes]`

Emits no worker prompt. Writes nothing.

1. Run exactly `python3 <genprompt root>/tools/doctor.py [--suite|--archive|--suggest-fixes]`, the
   root written as the command states it (forward slashes; quote it only if it has a space). Only
   this form is pre-approved: no `cd` first, no chaining. If `python3` is missing or only a store
   alias, run the same command with `python`. If neither runs, or it stops with a SyntaxError,
   say "install Python 3.9+ (python.org, or your package manager), then restart Claude Code; on
   Windows, if python opens the Microsoft Store, go to Start > Manage app execution aliases and
   turn off only App Installer's python.exe and python3.exe" and stop.
2. Summarise the output: the Setup line with each `fix:` line under it; the ERROR count with every
   ERROR line; the WARN count with the top 10; the INFO counts by kind (legacy drift); the library
   statistics it prints.
3. For each ERROR, say the fix:
   - a suite error: the plugin is damaged or out of date; suggest updating or reinstalling it
     (`/plugin`), or filing an issue on the genprompt repository. Never edit the genprompt root.
   - an archive error: a shard fix; show the exact row change. Never edit a prompt file.
4. The exit code is non-zero only on ERROR. Report it.
5. `--suggest-fixes` prints a repair plan for the archive ERRORs instead of the check: per row or
   file, the ERROR, the exact before -> after (or an instruction), and a tag, `derivable` (the value
   follows from the archive) or `manual` (nothing is invented, e.g. "cannot be repaired
   automatically"). It counts legacy label drift (`--verbose` lists it), writes nothing and exits
   0. Relay its summary and the backup line; the user applies the plan, never you.
   `--suggest-fixes --apply` writes the derivable fixes after a snapshot: the user's own terminal
   step; never run it.
6. `--outcomes [--since <date>] [--repo <name>]`: run step 1 as `doctor.py --archive --outcomes`
   with those flags; relay its lines as printed.

What doctor checks (the script is the source of truth):
- Suite: archetypes and command files match one to one; command files (frontmatter too) exactly as
  `tools/build_shims.py` generates them; Write/Edit grants exactly PROTOCOL's write boundary under
  `~/.genprompt/` (prompt commands `generated-prompts/**` and `tmp/**`, `:learn` only
  `local-rules.md`, `:profile` only `tmp/*.card.json`, `:humanize` only `tmp/humanize/**`, the
  rest none); the dispatch tools (ListAgents, SendMessage, for `--send`,
  §10.8) on prompt commands only; § references resolve; each graded §6 row and offered mode flag
  has its block in the excerpt (known gaps: INFO); the help table lists every command; unique
  letters; no banned stale string, and no rule file names a user's absolute home path; every
  command file loads the protocol, except the protocol-free utilities (`help`, `doctor`,
  `history`, `learn`, `humanize`) in `PROTOCOL_FREE` in `tools/build_shims.py`; the Agensi bundle
  `tools/build_skill_bundle.py` would build is current.
- Archive: shard rows point to existing files; v3 files carry the line-1 header and a full fenced
  prompt; v3 rows follow the 5-field / ≤200-character / no-em-dash rule; keys are lowercase;
  profile staleness; `follows` links resolve.
- Prompt lint (`--prompt`, run by archive.py): look-first, live-mark, per-command rules and a
  likely secret, all WARN; archive.py refuses a secret (exit 4, nothing written).
