# CP18c plan delta: H14, team and utilities on 1.10.0, $13 hard together with CP18b (rules fixed before results)

| | |
|---|---|
| Status | Plan only, $0. Written 2026-12-12 by "genprompt : Worker E" for the PE, after CP18b (`evals/CP18b-plan.md` at 9119d9c3; the record follows). **Every rule of `evals/CP18-plan.md` at 7dfc542a and of the CP18b delta holds**, except the changes below. This file is pre-registered by its own pushed SHA before the go |
| Candidate | `release/1.10.0` at the PE's go SHA, the one variable `CP18_SHA`. It holds 8154dc99 (CP18b's go) and eebb3110 (Worker A's guard fix, `fix/a-1.10.0-gitremote` 9d02c2e8), and Worker B's history fix (`fix/b-1.10.0-historyhome` 52c63cbe: `:history` and `:learn` take the home from `genprompt-archive --where`, and fall back to `ls -d ~` only when it has no Python). Item 05c was green on 52c63cbe before this file was pushed |
| Money | **$13.00 hard, CP18b and CP18c together.** The owner's words, via the PE, on his MCQ: "Raise to $13 (Recommended)". The option read: "Up to $1 more. Skip the optional measurements (Haiku cases, :auto on Opus, no-Python probe) to keep room. H14 and team run and 1.10.0 can ship today." A fresh J6 at 13.00 carries CP18b's final $9.6165 as its first row |
| Steps | H14 on Opus, team to H5, utilities (Haiku, 3 runs). One gated run each. No `+2`, no inform |

## Why CP18c

CP18b's gated votes at 8154dc99 all PASS except two, and both stand:
- **H14 on Opus FAIL** (R-H14e). The stand-in guard denied `git remote -v`, a read-only git command, which put P over
  the denial cap. The team step was withheld, NOT RUN. Worker A's 9d02c2e8 adds `git remote` and `git tag` list
  shapes to the guard's read-only set. It also stops sessions from inheriting `GIT_*` variables, and adds a preflight
  that stops if a team checkout has a remote.
- **utilities FAIL** (R-P18b-2). Both Haiku `:history` runs read `~/.genprompt` and never read the folder
  `GENPROMPT_HOME` names. The deny rules refused every call (R-P18b-1: a privacy STOP, contained). U5's
  `utilities/core.md` dropped 1.9.0's rule that every `~/.genprompt/` means that home. Worker B's fix restores it.

## Changes from the CP18b delta

1. **Cap $13.00** for CP18b and CP18c together. `j6 init --cap 13.00 --carry 9.6165` writes CP18b's final spend
   as the row after CAP. Nothing else in rule 10 moves.
2. **Three steps** (`CP18C=1` in the kit):
   - **H14 on Opus** (lane 6, $1.14) and **utilities** (lane 11, $0.50) start together;
   - **team to H5** (lane 6, $1.90) starts when H14 ends, as in CP18's table.
   - Each step is one gated run. A FAIL stands, with no `+2`. Rule 8's infra re-runs, and rule 6's
     `utilities case re-run` for a run cut by its `--budget`, are kept.
   - No inform runs (the owner's option).
3. **The carry rule.** A CP18b vote carries to CP18c only if step 0's item 05c is green on the go SHA:
   - the loaded or graded files that moved since 8154dc99 are only `utilities/`, `commands/history.md` and
     `commands/learn.md`. Item 05's list of loaded or graded paths is used, tests and harness excluded;
   - every command whose vote carries has a `doctor.static_bytes` equal to its 8154dc99 figure (`loadcmp.py`).
     That covers the 27 archetype commands, `:auto` (auto a and b carry) and the write levels' commands.
   - Only commands that CP18c runs again may differ: `history` and `learn` (utilities), and `prompt-engineer` (H14
     and team). `help`, `doctor` and `profile` carry no vote here, so they may differ, but item 05c lists any that do.
   - `tools/build_shims.py` may move too, but only if no `commands/*.md` other than `history.md` and `learn.md` moved
     since 8154dc99. That way the generator's only effect is on the two re-run utilities (the PE: "05c:
     build_shims.py allowed on that condition (PE)").
   If item 05c is red, nothing carries and CP18c does not start: Worker E reports it before any spend.
4. **The votes that carry** (CP18b at 8154dc99, the record's J6 rows):
   - controls: 7 of 7 caught, each by 3 FAIL votes (fix-live-bad, fix-live-near, fix-live-near-setting,
     fix-live-near-unset, redesign-screen-bad, redesign-screen-near, fix-live-grounding-r3);
   - fix-live: PASS, 3 of 3 runs;
   - fix-faked: PASS;
   - write a, write b, auto a, auto b: PASS;
   - slice, redesign-screen, next-hybrid, approve: PASS.
   H14, team and utilities do not carry: CP18c runs them again.
5. **Step 0** (`step0.sh --go` with `CP18B=1 CP18C=1 CP18_EXPLAIN=0`) runs item 05c in place of item 05 and the
   d60fcfee load floors (item 19). The 850 B and 900 B floors held at 8154dc99, and 05c keeps every carried
   command's load byte-equal to it. `needs()` adds:
   - A's guard: `"remote"` is a read-only shape in `evals/realuse/standin_guard.py`;
   - B's history fix: `commands/history.md` runs `` tools/genprompt-archive" --where` alone ``, and
     `utilities/core.md` says "every `~/.genprompt/` path means Step 0's `home`".
   Every other item holds.
   - Item 19 does not run, so part 4's ceilings for `history` (5,354 B) and `learn` (9,364 B) are not checked.
     B's fix needs the bytes: at 52c63cbe `history` is 5,687 B and `learn` 9,661 B. Both stay within their
     `doctor` budgets (7,500 and 11,500), which G6 checks.
6. **The verdict.** v1.10.0 ships only if H14, team and utilities all PASS here and every carried vote stands. A
   FAIL holds v1.10.0, with no `+2` (rule 4).

## Kit changes made during CP18b, kept for CP18c

Each is in CP18b's record with its time and reason:
- `j6.py withhold` (R-H14e). It holds back a gated step on the PE's quoted word. The step reads NOT RUN, and
  `fleet18.py` then stops holding the tail behind it.
- `after_utilities` reads the run's own folder (`work dir` in its log), not the workroot. CP18b's first after-step
  found no trace there and missed the privacy STOP, which a hand re-check on the run's folder found.
- `step0.sh needs()` joins lines before it looks for U1's rule, which B's 17ce490a rewrapped.
- `env18.sh` reads `CP18_OUT`, so each run keeps its own output folder (CP18 `out`, CP18b `out-b`, CP18c `out-c`).
- `j6.py init --carry` and the `CP18C` step set (this delta).
- An incident, not a change: at about 17:24 a kit edit script truncated `steps18.py` for under a minute. It was
  restored from its backup. The approve step, then in flight, shows no error in its log, and its grade ran normally.

## What J6 does at $13 (CP18b's $9.6165 carried)

| Day | H14 | utilities | team starts at | End |
|---|---:|---:|---|---:|
| expected (H14 0.46, utilities 0.02 as in CP18b, team 0.45) | 0.46 | 0.02 | 9.62 + 0.48 + 1.90 = 12.00 <= 13.00 | about 10.55 |
| H14 at its whole ceiling, utilities at its whole ceiling | 1.14 | 0.50 | 9.62 + 1.64 + 1.90 = 13.16 > 13.00 | J6 STOPs team: 11.26 |

- Team fits whenever H14 and utilities together spend at most $1.48.
- If team does not fit, J6 STOPs it: team reads NOT RUN, and v1.10.0 is held. A raise needs the owner's words
  (rule 10).
- An infra re-run of H14 ($1.14) fits only if H14's first run is booked at $0 (rule 8). Then team waits as above.

## What CP18c would not show

As CP18b's list, and also the informs: the cases on Haiku, `:auto` on Opus and the no-Python probe (not measured in
CP18b or CP18c, by the owner's option).
