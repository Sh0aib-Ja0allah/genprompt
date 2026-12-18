# Utility: `/genprompt:profile [repo]`

Derive or refresh a repo's profile card without emitting a worker prompt.

1. Resolve the target (PROTOCOL Step 1) and narrow it to a code root.
2. Check the cache at `~/.genprompt/generated-prompts/by-repo/<key>.profile.md`. For each `stamp:` entry,
   compare it with `git log -1 --format=%h -- <file>` and check `git status --porcelain <file>`.
   Report whether the card is fresh (every stamp matches and none is dirty), stale (say which
   stamp moved), expired (past the 90-day ceiling, even with matching stamps) or missing, with its
   age in days (`today − derived`), as §2.9 defines. There is no shorter TTL.
3. Derive every field of §2.9 by `guide/blocks/derive.md`'s path, reading a section of
   `guide/01-target-profile.md` or `stacks/stack-matrix.md` only when that path names it. That
   includes the ancestor scan and the gates (shown, never cached).
4. Print the card and the gates. For a stale card, show a diff against the old one.
5. Write the card with `archive.py --card` as derive.md's step 7 says (with `--dry-run` when the
   request has it), through Step 0's launcher: never by hand. Quote its last line (`card new` or
   `card not written (--dry-run)`); if it exits 2, fix the parts file it names and run it once
   more. Never write anything into the repo.
6. List the unknowns a later prompt will have to ask about, never guessed. Name all seven every time, in this order, and write `none here` after one the repo shows no sign of, rather than leaving it out: the landing branch when `origin/HEAD`, the checkout and CI disagree; priority among open items; anything on the repo's blocker list; credentials and third-party account state; switching on an inert feature; a destructive gate against the current database; design direction beyond a committed design doc.
