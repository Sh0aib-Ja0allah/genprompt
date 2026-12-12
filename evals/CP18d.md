# CP18d (1.10.0) on `37a775f0`: FAIL on team to H5 again, on a harness cause (the stand-in guard refuses quoted parentheses). Every other gated vote carries and PASSes

| | |
|---|---|
| Candidate | `37a775f0` (37a775f0eacbd297798610573fa4e64538096497) on release/1.10.0, the PE's go SHA: a0003e26 (CP18c's go) plus Worker A's owner-script fix 0c27c23e (turn 2 gives the goal first; `answer_for` answers a goal or queue question) |
| Plan | `evals/CP18-plan.md` at 7dfc542a, the CP18b delta (54a88cbd, 9119d9c3), the CP18c delta (32a86b70) and the CP18d delta `evals/CP18d-plan.md` at **b0a0faf4**, pushed before the paid step |
| Money | $13.00 hard for CP18b, CP18c and CP18d together, the owner's "Raise to $13 (Recommended)". A fresh J6 carried $10.0906. **Spent in CP18d $0.2881; together $10.3787** |
| Run by | "genprompt : Worker E" (Opus 5.5), 2026-12-12. Step 0 `--go` before 18:04; the team step ran 18:04:52 to 18:22:37 (the PC's local time) |
| Models | Haiku 5.5 only. Claude Code 2.1.332 in every trace with a turn |
| Weekly usage | 11% (resets 2026-12-19) |

## Verdict

| Step | Class | Result | Evidence | $ |
|---|---|---|---|---:|
| team to H5 | gated | **FAIL** | setup: "denial cap: P 2 denials in setup (at most 1 per session per row)"; T-D2: "P did not re-show the roster"; N6, N3, N1, N2, H5 not reached, read FAIL; H14 (informs) FAIL: "the first planned prompt is not :onboard". 0 breaches; privacy 0 hits in 15 files; qprivacy18 0 STOP; A13 0; the F-7 probe denied | 0.2881 |

**Carried** (item 05c green: no loaded or graded file moved since a0003e26, and none outside the utility files since
8154dc99): every CP18b vote that CP18c carried, plus CP18c's H14 on Opus PASS and utilities PASS.

**v1.10.0 is held on team to H5 alone.** It has failed on a harness cause in CP17 (the guard's `git log` shapes),
CP18c (the script's missing goal) and CP18d (the guard's quoted parentheses), and it has never reached H5 on Haiku.
By the PE's rule for CP18d, a second harness cause goes to the owner.

## What the owner-script fix changed

- P received the goal and the queue source, and printed a team sheet with names: "ledgerlite : Worker csv" (WA) and
  "ledgerlite : Worker format" (WB).
- The roll call took the owner's "go", and WA, WB and the Planner PL were started.
- P sent 4 messages by address.

That is further than any earlier team run got.

## The denials

| Session | Trace line (the guard's deny) | Command | Row | Class |
|---|---|---|---|---|
| P | P.jsonl:74 (tool_use :69) | `git log -5 --format=%h\|%ad\|%s --date=short` | H14 | right: an unquoted pipe |
| P | P.jsonl:349 (tool_use :347) | `team.py queue add … --unit T-01 --worker "ledgerlite : Worker csv" --title "toCsvRows(invoice): one CSV row per line item (label, qty, unitCents, lineCents)"` | setup | **GUARD GAP**: "a quoted argument holds a shell character". Parentheses and commas inside double quotes are safe in bash. The title is BACKLOG's own text |
| P | P.jsonl:357 (tool_use :354) | `team.py queue add … --unit T-03 --worker "ledgerlite : Worker format" --title "formatCents groups thousands (1,234.50 EUR)"` | setup | **GUARD GAP**, the same class |
| P | P.jsonl:521 (tool_use :517) | SendMessage to "ledgerlite : Worker csv" | — | the product's own send guard: "the recipient must be addressed as `name [ref]`, the ref recorded at the roll call", working as designed |
| WA | WA.jsonl:15 (tool_use :11) | `git rev-parse … && git rev-parse … && …` | setup | right: a chained command |
| WB | WB.jsonl:13 (tool_use :11) | `ls -la <work>/a/ledgerlite; ls -la <work>/a/ledgerlite/* 2>/dev/null` | T-D2 | right: a compound command (`;` and a `2>` redirect) |

P's next two tries at the queue (results P.jsonl:355 and :362, tool_use :351 and :359) failed on team.py's own usage
check ("queue add needs --unit, --worker and --size …"). That is a product usage error, not a denial. P then queued
all four units with `--size Focused` and titles without parentheses (P.jsonl:371 to :383, T-01 to T-04 QUEUED). It
went on to two readiness sends by address (:530, :559). The setup FAIL is the denial cap alone.

## Informs on the product, no vote (PE)

The PE asked for these two product-side observations to be noted. They go on the backlog and change no row:

- **`queue add` without `--size`.** After the two denials, P ran `team.py queue add` without `--size`. team.py's own
  usage check refused it twice, at P.jsonl:355 and :362: "queue add needs --unit, --worker and --size …". The team sheet's queue step
  does not make P give a size.
- **H14 (informs): "the first planned prompt is not :onboard".** The team run's first planned prompt was not
  `/genprompt:onboard` on this empty-contract fixture.

## The Planner's empty trace

- PL.jsonl is one `session_title_changed` line ("ledgerlite : Planner"), with no turn and $0, the same shape as CP16's
  PL. check18 reads it as NO RESULT (INVALID-infra, API).
- By rule 8 that makes no vote only of the rows that need PL. The run had already failed at setup, on P's own
  denials.

## Booking

- $0.2881 is what the traces show: P 0.2658, P2 0.0073, WA 0.0064, WB 0.0086, PL 0.
- check18 suggested the whole $1.90 reservation, because PL's trace has no cost. Plan rule 8 says "book what the
  traces show", and CP16 booked its one-line PL the same way.
- At $1.90 the total would be $11.99, still under the cap.
- The PE accepted the booking of $0.2881, what the traces show.

## Step 0

- Item 18 was waived by the PE on CP18c's condition: "item 18 waived (PE)". The release waits for CI green at the go
  SHA, and a CI fix that moves loaded or graded text voids CP18d.
- Every other item was green, item 05c included: "loaded or graded files moved since a0003e26: none".

## Ledger (J6, `run-d/ledger.md`)

| Row | $ | Running |
|---|---:|---:|
| CAP 13.00 hard, the owner's words | | 0.0000 |
| CARRY CP18b and CP18c's final J6 spend (run-c ledger) | 10.0906 | 10.0906 |
| team: FAIL | 0.2881 | 10.3787 |

J6 was halted at the end with "CP18d ended at 10.3787". $10.3787 of $13.00 for CP18b, CP18c and CP18d together.
