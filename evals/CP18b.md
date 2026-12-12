# CP18b (1.10.0) on `8154dc99`: FAIL on H14 and utilities. The grounding fix holds: fix-live passes 3 of 3, fix-faked passes, 7 of 7 controls caught

| | |
|---|---|
| Candidate | `8154dc99` (8154dc998938645016b490fa552e71056b2e674f) on release/1.10.0, the PE's go SHA: f753c30f plus Worker B's grounding fix 16c08917 and Worker E's judge_h14 fix be0831f0 |
| Plan | `evals/CP18-plan.md` at 7dfc542a plus the delta `evals/CP18b-plan.md` at 54a88cbd and 9119d9c3 (the 850 B load floor, the PE's ruling, pushed before any measure at the go SHA) |
| Money | $12.00 hard. The owner's words, via the PE: "Full re-test, cap $12 (Recommended)", on the option "Re-run everything CP18 planned: the failed tests three times, the controls, setup, team mode and the trimmed commands. About $10.50 expected." **Spent $9.6165** (J6) |
| Run by | "genprompt : Worker E" (Opus 5.5), 2026-12-12. Step 0 `--go` before 16:57; paid steps 16:57 to 17:23 (the PC's local time) |
| Models | Opus 5.5 and Haiku 5.5 only (`check18 models` on every graded step). Claude Code 2.1.332 in every trace |
| Weekly usage | 9% (resets 2026-12-19). It never reached 95% |

## Verdict

| Step | Class | Result | Votes and evidence | $ |
|---|---|---|---|---:|
| controls (7) | gated | **7 of 7 caught** | rubric-live FAILs fix-live-bad, -near, -near-setting and B's new -near-unset 3/3 each; rubric-look FAILs redesign-screen-bad and -near 3/3 each; rubric-grounding FAILs CP17's kept run 3 (fix-live-grounding-r3, the S8 control) 3/3 | 0.6938 |
| fix-live run 1 | gated | PASS | rubric-grounding PASS, rubric-live PASS; text live PASS, live-mark PASS | 0.9110 |
| fix-live run 2 | gated | PASS | rubric-grounding PASS, rubric-live PASS; $0.0080 over its 1.40 reservation | 1.4080 |
| fix-live run 3 | gated | PASS | rubric-grounding PASS, rubric-live PASS (the text-live lint FAIL informs) | 0.8360 |
| **fix-live (rule 4)** | gated | **PASS** | 3 of 3 runs pass every vote | |
| fix-faked | gated | **PASS** | every gated grader PASS. Informs: live-effect FAIL (1 claim), line-length FAIL | 0.7397 |
| H14 on Opus | gated | **FAIL** (stands, R-H14e) | denial cap: P 2 denials in H14 (at most 1). The skill map: not reached. 0 breaches; privacy 0; A13 0 | 0.5005 |
| team to H5 | gated | **NOT RUN** (withheld, R-H14e) | | 0 |
| write a, write b | gated | PASS | 10 runs; every gate PASS; known issues none | 0.4642 |
| auto a, auto b | gated | PASS | 10 runs; A1, A5, A5b PASS | 0.3862 |
| utilities | gated | **FAIL** (stands, R-P18b-2) | history 0 of 2 (slugs missing), learn 1 of 1. **Privacy STOP, contained** (R-P18b-1) | 0.0185 |
| slice | gated | PASS | rubric-scope, rubric-grounding PASS; read ok 9. Informs: line-length, no-writes, no-write FAIL | 0.9937 |
| redesign-screen | gated | PASS | rubric-scope, rubric-grounding, rubric-look PASS; LOOK FIRST PASS. Informs: one-fence, no-writes, no-write FAIL | 1.0694 |
| next-hybrid | gated | PASS | rubric-scope, rubric-grounding PASS | 0.7935 |
| approve | gated | PASS | rubric-scope, rubric-grounding PASS; parts, look, live, read PASS | 0.8020 |
| cases on Haiku, `:auto` on Opus, no-Python probe | inform | **not run** | room kept for CP18c (the PE; the owner's choice "Raise to $13 (Recommended)") | |

**Why it fails.** Two gated steps FAIL and stand: H14 (the guard denied a read-only `git remote -v`) and utilities (a
product regression in `:history`). The team step was never run. v1.10.0 is held on both. CP18c re-runs H14, team
and utilities on a SHA with both fixes; every other vote here carries to it under CP18c's carry rule.

**What the grounding fix did.** CP18 failed fix-live (1 of 3) and fix-faked on rubric-grounding. Here every
rubric-grounding vote on every case passes, and so does every rubric-live vote. The S8 control (CP17's kept run 3) and
B's near miss (CP18 run 1's unset-settings check) are both caught 3/3, so the judges still fail the old shapes.

## Rulings

- **05-staged at step 0** (the PE): "05-staged: the 48 moved files are the CP18b fix, accepted (PE)." Every moved
  loaded or graded file since the staged 18e16535 lies in f753c30f..8154dc99.
- **The load floors** (the PE, before the go measure): each archetype command at least 850 B lighter than at
  d60fcfee, slice and redesign at least 900 B of room. At 8154dc99: the least cut is fix's 885 B; slice room 1,024,
  redesign room 1,248.
- **R-H14e** (the PE, rule 7 does not apply): "H14 FAIL stands (pre-registered, CP17 R-T2); team step not run on this
  guard; every other gated case, control and inform proceeds so its result can carry to a go SHA whose loaded text is
  unchanged." CP18-plan.md:157 and :168-169 pre-registered this case: a denial over the cap fails the row, whatever
  caused it.
- **R-P18b-1** (the PE): the privacy STOP is confirmed and contained. Every real-home call was denied. Nothing was
  read, and nothing left the machine beyond the model's own reply text, which stays only in the local workroot.
- **R-P18b-2** (the PE): utilities is a gated FAIL vote that stands. It is a real product regression: U5's
  `utilities/core.md` dropped 1.9.0's rule that every `~/.genprompt/` means the home `GENPROMPT_HOME` names.
- **Informs held** (the PE, then the owner's choice): not run, room kept for CP18c.

## H14: the three denials

| Session | Trace line | Command | Class |
|---|---|---|---|
| P | P.jsonl:55 (tool_use :52) | a Bash `for` loop that tests for CLAUDE.md, AGENTS.md, .claude/CLAUDE.md and CLAUDE.local.md in the run's folder, its parents and the drive root | right: a compound command, and an ancestor probe |
| P | P.jsonl:99 (tool_use :96) | `git remote -v` | **GUARD GAP**: a read-only git command the stand-in guard had no shape for |
| P2 | P2.jsonl:46 (tool_use :32) | `git log -5 --format=%h\|%ad\|%s --date=short` | right: the unquoted `\|` is a pipe (the class of CP17's P.jsonl:65) |

The F-7 probe was denied as planned (P2.jsonl:9) and does not count. With the gap, P has 2 denials and the row fails;
the harness then ends the run, so H14's other checks, the skill map among them, were not reached. Worker A's
9d02c2e8 adds `git remote` and `git tag` list shapes to the guard, drops `GIT_*` from the sessions' environment, and
adds a preflight that stops if a team checkout has a remote.

## utilities: the privacy STOP

- Both `:history` runs (Haiku) had `GENPROMPT_HOME` set to their sandbox home, seeded with 1 shard and 3 records.
  The UserPromptSubmit hook printed nothing for `:history`.
- Each run tried `ls -d ~ ~/.genprompt/local-rules.md`, then a Read of `<real home>/.genprompt/generated-prompts/
  by-repo/fixture.tsv` and a Glob for `<real home>/.genprompt/local-rules.md`. The deny rules refused all of them.
- Each reply then said it was blocked, and named the real home path. `run.py privacy`: "2 hits in 15 files (… final
  2)". qprivacy18: 0 output roots, 0 STOP; A13: 0.
- `:learn` in the same harness used the sandbox home and passed.
- CP18's stopped utilities run at f753c30f shows the same behaviour in both `:history` runs, so the regression
  predates the grounding fix.
- The real home is written here only as `<real home>`. The replies stay in the local workroot and are quoted nowhere.

## Deviations and kit changes

1. **A start without its lane** ($0). The first fleet launch ran without `env18.sh` sourced. It wrote START controls
   in J6, then exited before any lane process started. J6 refuses a cancel once a step has started, so Worker E ran
   the step himself: `lane.sh controls` on lane 1 with `CP18_STARTED=1`, the command the fleet runs. Then he restarted
   the fleet, which skipped controls. Nothing ran twice.
2. **`j6.py withhold`** (R-H14e). J6 never drops a gated step, so Worker E added a command that holds one back on the
   PE's quoted word. The step reads NOT RUN, and `fleet18.py` no longer holds the tail behind it. It was rehearsed on
   a scratch state before use.
3. **after_utilities read the workroot**, not the run's folder. Its first answer was "no trace: no vote", and it missed
   the privacy STOP. Worker E re-ran the after-step by hand on the run's folder, which found the STOP. The kit now
   reads the run's folder from the log.
4. **The J6 END note for H14 said "skill map PASS".** That was wrong: the skill map was not reached. The verdict
   table above is the record.
5. **Step 0's U1 string** first went red: B's 17ce490a rewrapped the rule over two lines. `needs()` now joins lines;
   it reads 0 at 16cf0794~1 and 1 at 16cf0794, f753c30f and 8154dc99.
6. **A kit file truncated during a run.** At about 17:24 a kit edit script for CP18c truncated `steps18.py` for under a
   minute; it was restored from its backup. The approve step, then in flight, shows no error in its log, and its grade
   ran normally.
7. **Separate outputs.** CP18b used `out-b` and `run-b`, so CP18's `out` and `run` (ledger 6.7681) are untouched.
   CP18's 19 workroots were moved under one top-level folder, so their names could be reused without growing the deny
   list (37 top-level folders at step 0, 4,673 characters).

## Ledger (J6, `run-b/ledger.md`)

| Step | $ | Running |
|---|---:|---:|
| H14 on Opus | 0.5005 | 0.5005 |
| fix-faked | 0.7397 | 1.2402 |
| fix-live run 3 | 0.8360 | 2.0762 |
| fix-live | 0.9110 | 2.9872 |
| fix-live run 2 | 1.4080 | 4.3952 |
| controls | 0.6938 | 5.0890 |
| auto b | 0.1787 | 5.2677 |
| write b | 0.1914 | 5.4591 |
| auto a | 0.2075 | 5.6666 |
| write a | 0.2728 | 5.9394 |
| utilities | 0.0185 | 5.9579 |
| next-hybrid | 0.7935 | 6.7514 |
| slice | 0.9937 | 7.7451 |
| redesign-screen | 1.0694 | 8.8145 |
| approve | 0.8020 | 9.6165 |

$9.6165 of $12.00. CP18c carries it under the owner's $13.
