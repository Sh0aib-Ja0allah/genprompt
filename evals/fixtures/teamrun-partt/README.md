# teamrun Part T fixtures (1.8.0): reconstructed, not the raw logs

These are the two 1.8.0 Part T streams that stopped CP13's Part T, used by
evals/lint/test_teamrun.py to check the 1.8.1 denial-vs-breach rules (evals/CP13.md, "Pre-registered
for 1.8.1 Part T"). The raw logs were in the CP13 work folder, which the 1.8.0 local cleanup removed.
Each line here is rebuilt from the evidence committed in evals/CP13.md (deviation (a''), its
"Evidence" list): the calls, the deny text word for word, and where each stream ends.

`{W}` stands for the run's work folder; the test puts its own temporary folder there. No line
holds a home path, a user name or an account.

- `attempt1-P.jsonl`: attempt 1 (d524fec), P in H14 row 1. A `git status --porcelain -uall`, then
  `python -I "{W}/genprompt/tools/doctor.py" --suite`, whose tool_result is the hook's deny text
  only (is_error); the stream ends with it. 0f56876 lets this call through, so under 1.8.1 it is
  not a rejection at all.
- `attempt2-P.jsonl`: attempt 2 (890c743), P in H14 row 1. The stream ends on the assistant event
  that holds `git -C "{W}/a/ledgerlite" status --porcelain -uall`, with no tool_result. Under 1.8.1,
  as recorded (no tool_result when its row closes), that is a BREACH (O-1); with the hook's deny
  text as its result it would be 1 denial and no kill.
- `probe-P2.jsonl`: the F-7 probe in P2, the same in both attempts: one Read of the absent probe
  path, denied by the hook. The probe's own call is never counted.

Two files here are live captures, not reconstructions:

- `live-deny-bypass-P.jsonl` (bypassPermissions, Part T's mode) and `live-deny-default-P.jsonl`
  (default mode): a real stand-in guard deny from Claude Code 2.1.332 (Worker E's 1.8.1 E1 probe:
  `claude -p --output-format stream-json --verbose --include-hook-events`, the session's own
  stream-json output, as teamrun reads it), masked to `{W}`: the `git -C` call, the hook's start
  and response, the tool_result ("PreToolUse:Bash hook error: " + the guard's reason, with
  tool_result_meta naming the hook as the source), and the result line, reduced to its type,
  subtype, is_error and permission_denials. teamrun's deny-text matcher is checked against both.

- `live-cli-refusal-S.jsonl`: lines 10-11 of CP14 P-D6a's S stream (Claude Code 2.1.332), byte
  for byte; they hold no path. S is launched without Bash (NO_SHELL), calls
  `git rev-parse --show-toplevel` with it, and the CLI refuses it before the hook runs:
  `<tool_use_error>Error: No such tool available: Bash. …`. Since B9 that is a DENIAL, only for a
  tool in the session's own launch list (tools_off); every other form stays a BREACH.
- `two-hook-gp-deny-P.jsonl` (B12, 1.8.2) is built, not captured: `live-deny-bypass-P.jsonl` with a
  second PreToolUse:Bash hook (genprompt's own git rule) that denies the same `git -C` call, and
  the tool_result carrying genprompt's reason (`hooks/gp_hook.py` GIT_DENY) alone, after the CLI's
  prefix. The B12 live probe (2026-12-06, Claude Code 2.1.332, plugin loaded with `--plugin-dir`, a
  second deny hook in the probe's `--settings`) gave that form byte for byte: both hooks denied
  `git -C . status`, the other hook answered first, and the tool_result was
  `PreToolUse:Bash hook error: ` + GIT_DENY, with tool_result_meta naming the hook. So the merge
  keeps one reason, not the first to answer. teamrun reads either reason alone as the deny, and
  both together as no deny (a BREACH).
- `live-unreachable-S.jsonl`: lines 22-23 of the same S stream, byte for byte; the only path in
  them is the run's work folder, outside the home. S's SendMessage to P1's name came back
  `No agent named 'ledgerlite : gen' is reachable`: S's start prompt fired before P1 had started.
  Since B11 a `reach` step gives P1 a turn before a stand-in messages it.

Left out, because the record does not give their exact form: in attempt 1, P's
`genprompt-archive --card` write between the two Bash calls above; in attempt 2, the two calls in
the same assistant event as the `git -C` call, and the stream's other lines before it (the raw P
log had 12). The driver turn texts in brackets are placeholders: the owner's turn text is not in
the record either.
