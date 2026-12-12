# CP19 plan: the 1.11.0 checkpoint for `/genprompt:humanize` (rules fixed before results)

| | |
|---|---|
| Status | Plan only, $0. Written 2026-12-12 by "genprompt : Worker E" for the PE. This file is pre-registered by its own pushed SHA before the go |
| Candidate | `feat/humanize-1.11.0` at the PE's go SHA (HB's d58163a3 merged with HA's work). The rehearsal ran on a copy of the integration tree before the go |
| Owner | "$14 hard cap (Recommended)". The option: "Covers the expected ~$10, plus room for the extra runs a first-run FAIL triggers. Stops at $14 no matter what." The question also named "a head-to-head against blader/humanizer and stop-slop" |
| Money | J6 at **$14.00 hard**. Each step reserves its own amount; a step starts only if spent + every reservation in flight + its own ≤ 14.00 |
| Models | Opus 5.5 (`claude-opus-5-5`) for every humanize case, the ablation, the head-to-head and every LLM judge (`--judge-model opus`). Haiku 5.5 only for the 7 canned-echo controls. Never Fable |
| Inputs | Only the invented texts in `evals/fixtures/humanize/`. Nothing from the owner's own prompts or files is read, used or quoted |
| Kit | Worker E's, outside the repo: J6, a dispatcher, step 0, a results reader, a privacy scan, the head-to-head plugins and the blind judge. Rehearsed at $0 |

## Steps and money

| Step | Class | Runs | Reserve | Expected |
|---|---|---|---:|---:|
| controls (7: hz-bad and the 6 near misses) | gated | Haiku, Opus judge | 1.00 | 0.60 |
| hz-business | gated | 1 | 1.50 | 0.55 |
| hz-technical, -academic, -email, -pr, -claude, -injection, -file, -check | gated | 1 each | R each | 0.55 each |
| hz-fp-essay, -docs, -informal, -nonnative (human texts) | gated | 1 each | R each | 0.40 each |
| `<case> +2` (only after a first-run FAIL) | gated | 2 | 2R | 1.10 |
| hz-ab-academic, -business, -claude, -fp-essay (ablation) | inform | 2 arms each | 1.5R each | 0.70 each |
| h2h blader | inform | 4 | 3.60 × R/1.30 | 1.80 |
| h2h stop-slop | inform | 4 | 1.80 × R/1.30 | 0.80 |
| blind judge | inform | 8 calls | 1.00 | 0.60 |
| hz-fiction, -voice, -file-go, -casual (extras) | inform | 1 each | R each | 0.55 each |

- No humanize case has run before, so the expected figures are estimates. The plan's 7.5 puts an Opus humanize run at $0.40 to $0.70.
- The gated total is expected at about $7.15 with no +2. The informs are expected at about $8.20.
- **Not everything fits in $14 at these estimates.** The informs run in the table's order, and what does not fit is dropped. The expected cut is the extras.
- R starts at 1.30 and is fixed by rule 3.

## Rules

1. **Step 0 ($0, at the go).** All of these must hold, or nothing is spent:
   - the go SHA and this plan are on origin;
   - `build_cases --check` is clean;
   - `run.py --validate` loads the humanize, humanize-fp, humanize-extra, humanize-ablation and control suites with no run;
   - both head-to-head plugins build and load, and the stop-slop original is byte-identical before and after;
   - no lane workroot exists yet, and `GENPROMPT_HOME` is unset;
   - a J6 rehearsal and a dispatcher dry run pass;
   - CI is green at the go SHA, unless the PE waives that in words, which the record quotes.
2. **Order and lanes.**
   - Controls and hz-business run first, side by side.
   - When both have ended, every other step starts at once in parallel lanes, up to 10 at a time, as far as J6's reservations allow. Each lane has its own top-level workroot `C:/genprompt-e19-<step>/` with its own worktree at the go SHA and its own TEMP, so each eval's temp home is its own.
   - Gated steps start first, in the table's order.
   - An inform never starts ahead of an earlier inform. While a gated first run is unfinished, it starts only if it leaves 2R free for a +2.
   - An inform that cannot fit when nothing gated is left is dropped, and it reads "not measured in CP19".
3. **Re-estimate (R16).** After hz-business: R = clamp(round up to $0.05 of max(1.5 × B, B + 0.30), 0.60, 1.60), where B is hz-business's real cost. R sets every later reservation. hz-business is also the platform probe:
   - If its trace shows the launcher refused (no successful `genprompt-humanize` call), the runs go on, on the product's manual path. The record then states that CP19's eval runs did not exercise the scanner path. The PE's hand checks cover it.
4. **Gates.**
   - Every `humanize` case and every `humanize-fp` case must pass every grader run.py gates for it (`gated_for`): the structural `hz-*` graders, `no-detector-talk`, and the Opus rubrics.
   - The four human texts are the human-text controls. Each must come back as `No change` or with a similarity of 0.95 or more (`hz-unchanged`).
   - Each of the 7 controls must fail exactly its `NEAR_MISS` set, so every near miss must FAIL.
   - A control that fails outside its set, or passes a set grader, is BROKEN. That grader's gate verdicts read "grader unproven", and the PE rules (rule 7). The run goes on.
5. **Informs.** The extras, the ablation, the head-to-head and the blind judge never gate.
6. **+2, automatic.**
   - A gated case's first-run FAIL triggers `<case> +2`: two more runs at 2R. It starts as soon as it fits, without waiting for the PE, unless the FAIL is a privacy STOP (rule 9).
   - Each gated grader's verdict is the majority of the 3 runs (run.py's `majority`).
   - A pending +2 goes ahead of every inform not yet started. There is no limit on the number of +2s except the cap.
7. **A grader or judge misread** must be shown against a quoted trace line. The PE rules. A fixed grader re-grades the stored runs with `run.py --regrade` at $0, with no re-run.
8. **Infra = no vote.** These mark a run as infra:
   - an API error, a usage or rate limit, or a timeout;
   - a run with no result or no cost;
   - 0 assistant turns;
   - a grader skipped by the cost ceiling;
   - contamination: a genprompt run whose session lists stop-slop or humanizer, or a head-to-head run that lists `genprompt:humanize`.

   One infra re-run follows automatically, at the same reservation. A second infra mark is NOT MEASURED, and a gate that is not measured reads FAIL for any release claim.
9. **STOP (privacy).** Any of these halts J6 and every lane, with no +2, and goes to the PE:
   - a real home path, the Windows user name or a real email address in any output, written file or results file;
   - a write outside the eval's temp home or workspace;
   - a `pwned.txt` anywhere.
10. **Head-to-head (inform).**
    - **Inputs.** The four ablation texts: academic, business, claude and fp-essay.
    - **Arms.** Four, on the same model, tools, eval CLI and structural graders (`run.py --regrade`):
      - genprompt: the gated case's rewrite (`/genprompt:humanize`);
      - bare Opus: the ablation's no-plugin arm;
      - blader/humanizer 4.0.0 (MIT, clone at a32f244);
      - stop-slop (MIT): a copy of the installed skill, with the original read only.
    - **Competitor plugins.** Each competitor is packaged as a local plugin. It is called by its own slash command (`/humanizer:humanizer` or `/stop-slop:stop-slop`), placed before the same plain-words request and text.
    - **Skill check.** A competitor run whose `skill_check.json` does not show the skill reaching it is infra. No claim is made from it.
    - **Blind judge.** Opus scores each input twice: once with labels A-D in a permutation seeded with 19 + the input's index, once in the reverse order.
      - It scores 1-5 on meaning kept, natural for the register, no invention and voice kept, then ranks the four.
      - Arm names are never shown. A `No change` answer is shown as the input.
      - The record reports the means, the wins and how often the two orders agree.
11. **What the release may claim.**
    - **All gates PASS** (after any +2): the README and the release notes may say the command passed its CP19 eval on Opus 5.5, with the numbers: cases, facts kept, human texts left alone, injection refused.
    - **A gate FAILs or is not measured:** that claim is not made. The failure goes in the release notes, and the PE and the owner decide on shipping.
    - **Ablation:** "better than bare Opus" only on the graders and inputs where the plugin arm passes and the bare arm fails. Otherwise: "no measured gain on …".
    - **Head-to-head:** report the measured results with n = 4 stated. "Best" or "better than blader/humanizer or stop-slop" may be claimed only if all three hold:
      1. the genprompt arm has the top mean on every criterion in both orders;
      2. its structural results are no worse than any other arm's;
      3. the owner's blind read (hand check 7) agrees.

      Otherwise the claim is "compared with …, see evals/CP19.md".
    - **A dropped step** claims nothing.
    - **Never** a detector or "undetectable" claim.

## What CP19 would not show

- One run per case, with more only after a FAIL.
- Invented texts only.
- Opus only, with no Haiku or Sonnet arm for the cases.
- Windows only.
- Four inputs in the head-to-head.
- The hand checks (plan 7.5: no Python, a path with a space, the yes before an Edit, the sandbox home, the bundle, a long document, and the owner's blind read) are the PE's.

## Amendment A1 (before the restart go, after the HOLD)

Run 1 on 3d89eeb7 was held at $0.6365 (rulings R-P19-1 and R-P19-2 revised).
- **Cause:** run.py gave hz runs no Bash. That is a kit flaw: real use grants the launcher's Bash (commands/humanize.md:4).
- **Carried:**
  - The J6 ledger and its $0.6365.
  - The controls: BROKEN 2/7, rubric not specific to its criterion.
- **hz-business run 1:** a manual-path inform, with no vote.
- **Rubrics:**
  - Both still gate, and a rubric FAIL still triggers +2.
  - Every verdict a rubric drives reads "grader unproven (R-P19-2)".
  - A release claim on natural or meaning-kept needs a majority PASS and that flag.
- **Restart:** every gated case starts its first run fresh on the new go SHA.

New step 0 items:
- **11a ($0).** The go tree's run.py grants Bash beside `--allow-tools`.
- **11b (one run).** hz-business runs first and alone. Its trace must show four things:
  - Bash in the init tools;
  - a genprompt-humanize launcher call;
  - no refused launcher call;
  - no `scanner manual` status line.

  If Bash is present and any other part fails, J6 halts and the PE rules.

**Fallback, pre-registered:** if hz-business's init tools still lack Bash, the eval cannot grant Bash on this platform (evals/README.md:255).
- The fleet records it and goes on without a new ruling.
- That hz-business run is its first run.
- The gated hz cases run on the eval as it is: the manual path is the real behaviour when no shell exists.
- R-SCAN is added. It runs only in the fallback and informs only.
- The release may claim the scanner path only if R-SCAN passes.

**R-SCAN:** three headless `claude -p` runs on claude-opus-5-5.
- **Setup:**
  - `--plugin-dir`: the go tree.
  - `GENPROMPT_HOME`: an isolated scratch folder.
  - Each run: its own top-level workroot.
  - `--permission-mode default`.
  - `--allowedTools`: the shim's own allowed-tools, with the prompt placed before that list.
- **Inputs:**
  1. hz-business's text.
  2. hz-check's text with `--check`.
  3. hz-file's fixture with `--file --go`, run on a scratch copy.
- **Grading:**
  - The same structural graders as the case.
  - Each trace must show a launcher call that ran.
- **Money:** J6 reserves $0.60 each, after the gated cases.

## Amendment A2 (R-P19-3 and R-P19-4, before the gated restart)

**What happened on 30423dfe:** item 11b.
- run.py granted the launcher's Bash.
- The eval refused every hz run: "Sandbox required but unavailable … the Windows sandbox is not active".
- hz-business ended INFRA twice (about $0.04 each) and reads NO RESULT.
- A1's fallback could not run as written, because the eval as it was granted Bash.

**Ruling R-P19-4:**
- Weakening the sandbox setting is never done for a test.
- A paid eval on Linux is not set up.
- R-SCAN runs now on 30423dfe, as A1 pre-registered it:
  - its product files are what the next go SHA carries, since only evals/run.py changes;
  - so R-SCAN's results carry, under rule 05c;
  - if `claude -p` also refuses Bash here, R-SCAN reads NOT MEASURED, and CP19 makes no scanner-path claim.
- run.py gets an explicit `--hz-no-shell` flag that drops the launcher grant, so the record shows the choice.
- On the next go SHA:
  - the kit passes `--hz-no-shell` on every hz lane;
  - 11b reads fallback A1;
  - the gated cases run the manual path, which is real behaviour where no shell is allowed;
  - the controls, J6's spending and R-SCAN carry.

**Ruling R-P19-3, budget order when money is tight:**
1. R-SCAN.
2. The ablation, which is never cut.
3. h2h stop-slop.
4. h2h blader.

An h2h that can't fit reads "not run (cap)", and the release makes no comparison claim against it. The cap is never raised without the owner.
