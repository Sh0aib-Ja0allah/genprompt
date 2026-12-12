# Utility: `/genprompt:history [repo] [n]`

Emits no worker prompt. Read-only.

1. Resolve the repo with core's target order (argument ▸ continuation ▸ cwd ▸ ask) and compute its
   key (§10.1, `guide/06-library.md`). With no repo and none resolvable, list every shard in `by-repo/` instead, with each
   one's latest row date and row count.
2. Read `~/.genprompt/generated-prompts/by-repo/<key>.tsv`. Skip every `#` line, including a legacy shard's
   final `# --- v3 ---` marker. Parse the 5 `|`-separated fields (tolerate missing spaces around
   `|` and a trailing empty task). Legacy rows may be over-long: show them anyway, and mark them
   `legacy`.
3. Sort by date, then by file mtime (legacy backfilled rows are not strictly ordered). Show the
   last `n` rows (default 10) as a table: date · archetype · slug · file (or status) · task
   (truncated to 80 characters).
4. Show the chain for the latest prompt. Read its line-1 header (or its §4.1 table) for
   `follows`/`Amends`, and walk back up to 5 links. Say where a link does not resolve.
5. Show the profile card status: present / stale (the date, or which stamp changed) / missing.
6. Show this repo's measures, read from the line-1 headers of its prompt files (the same three
   counts `/genprompt:doctor` prints for the whole archive, in the archive's own words):
   - `via`: argument / continuation / cwd / ask
   - `lock`: go / auto / seen / accepted / corrected, with the correction rate (corrected ÷
     (accepted + corrected); go, auto and seen skipped the wait, so they are counted apart)
   - `landed` (each prompt's word for the one it follows): the first-pass rate per archetype, yes ÷
     (yes + partial + no), counting only prompts that have a follow-up
   - flag use: how many prompts carried `--go`, `--dry-run`, `--verbose`, `--unattended` (and the
     retired `--brief`, which older archives carry)
   - `sent` (only prompts requested with `--send`, §10.8): sent (a session name) vs declined
     (`copy`)
   - `plugin` (since 1.9.0): how many prompts each plugin version wrote, and how many lack the field

   Count only files whose header has `flags`, `via` or `lock`, and say how many older files predate
   the fields ("N older files predate the fields"). Don't flag those files: they are valid.
7. End with one line: the likely next command, derived from the latest row (for example: the
   latest is a slice with no commit row after it, so `/genprompt:commit` or `/genprompt:next` with
   the report).
