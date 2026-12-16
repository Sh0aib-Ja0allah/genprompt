# Utility: `/genprompt:doctor [--suite|--archive|--suggest-fixes|--outcomes]`

Emits no worker prompt. Writes nothing.

1. Run exactly this, with the genprompt root that the command states, written the same way
   (forward slashes; quote the path only if it contains a space). The command is pre-approved in
   exactly this form:
   `python3 <genprompt root>/tools/doctor.py [--suite|--archive|--suggest-fixes]`
   If `python3` is missing or is only a store alias (common on Windows), run the same command with
   `python`. Don't `cd` first or chain it with another command, because only this exact form is
   pre-approved. If neither runs, or it stops with a SyntaxError, say "install Python 3.9+
   (python.org, or your package manager), then restart Claude Code; on Windows, if python opens the
   Microsoft Store, go to Start > Manage app execution aliases and turn off only App Installer's
   python.exe and python3.exe" and stop.
2. Summarise the output:
   - the Setup line, with each `fix:` line under it
   - the ERROR count, with every ERROR line
   - the WARN count, with the top 10
   - the INFO counts grouped by kind (legacy drift)
   - the live library statistics the script prints (prompts per repo, per archetype, latest dates)
3. For each ERROR, say the fix:
   - a suite error means the installed plugin is damaged or out of date: suggest updating or
     reinstalling it (`/plugin`), or filing an issue on the genprompt repository.
     Never edit the genprompt root.
   - an archive error means a shard fix; show the exact row change. Never edit a prompt file.
4. The exit code is non-zero only on ERROR. Report it.
5. `--suggest-fixes` prints a repair plan for the archive ERRORs instead of the check: per row or
   file, the ERROR, the exact before -> after (or an instruction), and a tag: `derivable` (the right
   value follows from the archive itself) or `manual` (it does not; nothing is invented, e.g. a
   missing self-check "cannot be repaired automatically"). It also counts legacy label drift
   (`--verbose` lists it). It writes nothing and always exits 0. Relay its summary and the backup
   line; the user applies the plan, never you. `--suggest-fixes --apply` writes the derivable
   fixes after a snapshot; it is the user's own terminal step: never run it.
6. `--outcomes [--since <date>] [--repo <name>]`: run step 1 as `doctor.py --archive --outcomes`
   with those flags; relay its lines as printed.

What doctor checks (the script is the source of truth):
- Suite:
  - every archetype has a command file in `commands/`, and every command file has an archetype
  - the command files, frontmatter included, are exactly what `tools/build_shims.py` generates
  - each command's Write/Edit grants match PROTOCOL's write boundary exactly: prompt commands
    `~/.genprompt/generated-prompts/**` and `~/.genprompt/tmp/**`, `:learn` only
    `local-rules.md`, `:profile` only `tmp/*.card.json`, `:humanize` only
    `tmp/humanize/**`, the rest none
  - the dispatch tools (ListAgents, SendMessage, for `--send`, §10.8) sit on the prompt commands
    only, never on a utility
  - § references resolve
  - each §6 row graded and mode flag offered has its block in the excerpt (known gaps: INFO)
  - the help table lists every command
  - letters are unique
  - stale strings are banned, and no rule file names one user's absolute home path
  - every command file loads the protocol, except the protocol-free utilities (`help`, `doctor`,
    `history`, `learn`, `humanize`) listed in `PROTOCOL_FREE` in `tools/build_shims.py`
  - the Agensi bundle that `tools/build_skill_bundle.py` would build is current (in memory)
- Archive:
  - shard rows point to files that exist
  - v3 files carry the line-1 header and a full fenced prompt
  - v3 rows follow the 5-field / ≤200-character / no-em-dash rule
  - keys are lowercase
  - profile staleness
  - `follows` links resolve
- Prompt lint (`--prompt`, run by archive.py): look-first, live-mark, per-command rules and a
  likely secret, all WARN; archive.py refuses a secret (exit 4, nothing written).
