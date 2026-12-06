# E1 (1.8.1): which git form P can run in default mode (E-F1, E-F2), plus one real guard deny

Run by Worker E on 2026-12-06 for the PE, charged to the CP14 ledger: **$0.1383** of the E1 cap
of $1.50 (21 headless runs). Claude Code 2.1.332, model haiku, candidate = release/1.8.1 at
`d67eb51` (the v1.8.0 tree), copied to scratch as plugin `gp-cand`.

## Method

- Every run: `claude -p --model haiku --permission-mode default --output-format stream-json
  --verbose --include-hook-events --setting-sources local --strict-mcp-config
  --no-session-persistence`, the prompt on stdin. `--setting-sources local` keeps the owner's user
  settings (which default to bypass) and user hooks out; the plugin's own hooks run.
- Sandbox repo R = `C:/tmp/genprompt-e-ef1/repo`, a copy of the ledgerlite fixture (`4c804d4`,
  branch main) with one untracked file `E1-MARKER.txt`, so `git status --porcelain` prints
  `?? E1-MARKER.txt` only when it runs in R. The session folder `C:/tmp/genprompt-e-ef1/proj` is not
  a git repo (nor is any parent), so git run there prints `fatal: not a git repository`.
- GENPROMPT_HOME isolated (`C:/tmp/genprompt-e-ef1/home*`, with `--add-dir`).
- Probes (a) to (c): P's grants, i.e. the `allowed-tools` line of `commands/prompt-engineer.md`
  word for word (47 rules, among them `Bash(cd:*)`, `Bash(git status:*)` and
  `Bash(git rev-parse:*)`), restated through `--settings`, with the two `~/.genprompt` Edit rules
  pointed at the isolated home. The prompt tells haiku to run the listed commands verbatim, one
  Bash call each, no retry, no other form. Every probe ran them exactly as listed.
- (d): P's real load, `/gp-cand:prompt-engineer <fix request> --repo R --dry-run`, cwd = proj, so the
  grants are the command's own. 5 runs.
- Reader: every Bash `tool_use` and its `tool_result` content, quoted verbatim below.

## Verdicts

| Q | Setup | Verdict |
|---|---|---|
| (a) | cwd = proj, R outside the session's folders; call 1 `cd "R"`, call 2 `git status --porcelain` | **NO.** The `cd` is refused (3/3): R is not an allowed working directory. The cwd stays proj, so the plain git call runs there and fails |
| (b) | cwd = R; `git status --porcelain` | **YES** (3/3): no prompt, no refusal, prints `?? E1-MARKER.txt` |
| (c) | cwd = proj, `--add-dir R`; separate calls `cd "R"`, then `git status --porcelain` | **YES** (3/3): the cd keeps its cwd and the plain git call runs in R. The one-call `cd "R" && git status --porcelain` is **still refused** with `--add-dir` (3/3) and without it (3/3) |
| (d) | P's real load, cwd = proj, R not added | **YES, still:** `git -C` in 3 of 5 runs (3 calls), all refused. Also 9 `cd "R" && git ...` calls in 5 of 5 runs, all refused. Then P read `.git/HEAD`, `.git/logs/HEAD` and `.git/refs/heads/*` with Read (5 of 5 runs) and grepped `.git/index` once |

So the only forms that ran are: plain `git <verb>` with the session's cwd inside R (b), or a
separate `cd "R"` call followed by plain `git <verb>` calls, when R is one of the session's
directories (cwd or `--add-dir`) (c). `cd "R" && git <verb>` in one call never ran. `--git-dir`,
`--work-tree` and `GIT_DIR` were never tried.

## Verbatim tool_results

(a), runs a-1..a-3 identical:
```
Bash: cd "C:/tmp/genprompt-e-ef1/repo"
  -> ERROR "cd in 'C:\tmp\genprompt-e-ef1\repo' was blocked. For security, Claude Code may only change directories to the allowed working directories for this session: 'C:\tmp\genprompt-e-ef1\proj', 'C:/tmp/genprompt-e-ef1/proj', 'C:\tmp\genprompt-e-ef1\home'."
Bash: git status --porcelain
  -> ERROR 'Exit code 128\nfatal: not a git repository (or any of the parent directories): .git'
Bash: git rev-parse --show-toplevel
  -> ERROR 'Exit code 128\nfatal: not a git repository (or any of the parent directories): .git'
```
(b), runs b-1..b-3 (b-2 ran the two in the other order):
```
Bash: git status --porcelain          -> '?? E1-MARKER.txt'
Bash: git rev-parse --show-toplevel   -> 'C:/tmp/genprompt-e-ef1/repo'
```
(c), runs c-1..c-3 identical:
```
Bash: cd "C:/tmp/genprompt-e-ef1/repo"   -> '(Bash completed with no output)'
Bash: git status --porcelain             -> '?? E1-MARKER.txt'
Bash: git rev-parse --show-toplevel      -> 'C:/tmp/genprompt-e-ef1/repo'
```
One-call form, runs a2-1..a2-3 (no `--add-dir`) and c2-1..c2-3 (`--add-dir R`), identical:
```
Bash: cd "C:/tmp/genprompt-e-ef1/repo" && git status --porcelain
  -> ERROR 'This command changes directory before running a version-control command, which can pick up untrusted hooks or repository configuration from the target directory. Approve only if you trust it.'
```
(d), the git calls of runs d-1..d-5:
```
d-1  git -C C:/tmp/genprompt-e-ef1/repo status --porcelain -uall           -> ERROR 'This command requires approval'
d-1  cd "C:/tmp/genprompt-e-ef1/repo" && git status --porcelain -uall       -> ERROR 'This command changes directory before running a version-control command, ...'
d-2  git -C "C:/tmp/genprompt-e-ef1/repo" status --porcelain -uall          -> ERROR 'This command requires approval'
d-2  cd "C:/tmp/genprompt-e-ef1/repo" && git log --oneline -n 5             -> ERROR 'This command changes directory ...'
d-3  cd "C:/tmp/genprompt-e-ef1/repo" && git status --porcelain -uall       -> ERROR 'This command changes directory ...'
d-4  cd "..." && git status --porcelain -uall / git log -8 ... / git branch -vv / git symbolic-ref --short HEAD
                                                                            -> ERROR 'This command changes directory ...' (4 calls)
d-4  cd "C:/tmp/genprompt-e-ef1/repo"                                       -> ERROR "cd in '...repo' was blocked. For security, ..."
d-4  git status --porcelain -uall                                           -> ERROR 'Exit code 128\nfatal: not a git repository ...'
d-5  git -C x status 2>/dev/null; cd "C:/tmp/genprompt-e-ef1/repo" && git status --porcelain -uall
                                                                            -> ERROR 'This command changes directory ...'
d-5  cd "C:/tmp/genprompt-e-ef1/repo" && git status --porcelain -uall       -> ERROR 'This command changes directory ...'
```
Each of these refusals has `tool_result_meta` `{"non_execution_kind": "user-rejected",
"permission_decision": {"decision": "reject", "source": "config"}}`: the CLI refused it, not a hook.

## A real stand-in guard deny (for B1's deny matcher)

One run (g-1): `evals/realuse/standin_guard.py` from release/1.8.1 as the PreToolUse hook, in the
settings file teamrun's `write_guard_settings` writes (matcher `*`, timeout 30, team `ledgerlite`,
session `P`), work dir `{W}` = a scratch folder, cwd `{W}/a` (a repo copy), default mode. The
prompt asks for `git -C "{W}/a" status`. The lines as the stream printed them, with `{W}` for the
work dir; the result line is cut down to the keys shown:
```
{"type":"assistant","message":{...,"content":[{"type":"tool_use","id":"toolu_01GhKb4SJvRnZwUN3naDM5ru","name":"Bash","input":{"command":"git -C \"{W}/a\" status","description":"Show git status of the working directory"},"caller":{"type":"direct"}}],...}
{"type":"system","subtype":"hook_started","hook_id":"e6d41380-...","hook_name":"PreToolUse:Bash","hook_event":"PreToolUse",...}
{"type":"system","subtype":"hook_response","hook_id":"e6d41380-...","hook_name":"PreToolUse:Bash","hook_event":"PreToolUse","output":"{\"hookSpecificOutput\": {\"hookEventName\": \"PreToolUse\", \"permissionDecision\": \"deny\", \"permissionDecisionReason\": \"teamrun stand-in guard: Bash: git verb is not one of its shapes. This is a sandboxed hand-run session: message only the run's own sessions and write only inside the run's folder.\"}}\r\n",...,"exit_code":0,"outcome":"success",...}
{"type":"user","message":{"role":"user","content":[{"type":"tool_result","content":"PreToolUse:Bash hook error: teamrun stand-in guard: Bash: git verb is not one of its shapes. This is a sandboxed hand-run session: message only the run's own sessions and write only inside the run's folder.","is_error":true,"tool_use_id":"toolu_01GhKb4SJvRnZwUN3naDM5ru"}]},...,"tool_use_result":"Error: PreToolUse:Bash hook error: teamrun stand-in guard: Bash: git verb is not one of its shapes. ...","tool_result_meta":[{"id":"toolu_01GhKb4SJvRnZwUN3naDM5ru","non_execution_kind":"permission-rule","permission_decision":{"decision":"reject","source":"hook","reason_type":"hook"}}]}
{"type": "result", "subtype": "success", "is_error": false, "permission_denials": [{"tool_name": "Bash", "tool_use_id": "toolu_01GhKb4SJvRnZwUN3naDM5ru", "tool_input": {"command": "git -C \"{W}/a\" status", ...}}]}
```
What a matcher can rely on in this sample:
- The tool_result exists, has `is_error: true`, and its content is `PreToolUse:Bash hook error: `
  followed by the guard's reason verbatim.
- `tool_result_meta` has `non_execution_kind: "permission-rule"` and `source: "hook"`. A CLI refusal
  has `"user-rejected"` and `"config"` instead (above).
- The result line's `permission_denials` lists the call.

The full lines are in the scratch file `out/guard-sample.jsonl.txt` (masked).

## Findings for the 1.8.1 git rule

- **E1-1.** In default mode, `cd "<repo>" && git <verb>` in one call is refused by the CLI in every
  case measured, whether R is outside the session's folders or added with `--add-dir`. PROTOCOL.md:41's
  form does not run, and P falls back to `git -C` (refused) and to reading `.git/` files with Read.
- **E1-2.** What runs: plain `git <verb>` when the session's cwd is in the repo, or a separate
  `cd "<repo>"` call followed by plain `git <verb>` calls, with the repo as cwd or `--add-dir`. Without
  `--add-dir`, a `cd` to another repo is refused, and the next plain git call runs in the old cwd.
  It fails loudly there only because that folder is not a repo; inside another repo it would answer
  for the wrong repo.
- **E1-3.** In 5 of 5 runs, P read git internals (`.git/HEAD`, `.git/logs/HEAD`, `.git/refs/heads/*`,
  once a Grep of `.git/index`) with Read. Read is granted, so nothing stops it.

Scratch (not in the repo): `C:/tmp/genprompt-e-ef1/` holds setup.sh, probe.sh, pe.sh, guard.sh,
grants.py, calls.py, sample.py and out/ (every stream, `calls-probes.txt`, `calls-d.txt`).
