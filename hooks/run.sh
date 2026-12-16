#!/bin/sh
# genprompt hooks: one wrapper for every event (argv: the event name).
# The plugin's hooks run in every session that loads it, so this exits first thing, before any
# interpreter starts, unless this session is a registered Prompt Engineer, the line typed is the
# team command or a command whose Step 0 takes --where's rows (HC-p), or the event is a send
# while any registration exists. Such a send fails closed:
# no working Python, or a crash in the handler, blocks it (exit 2) instead of letting it through.
# A Bash call (B12: the git rule) goes on only while its session's turn marker exists, and never
# fails closed: it is not the send guard. Nor is a permission dialog's hook (1.11.1), which goes on
# only while its session's learn marker exists and can only allow :learn's one write. Nor is a stop
# (1.11.1), which goes on only in a registered Prompt Engineer session. In a home sh cannot tell
# (UNSURE below), every prompt, send and Bash call goes on to Python, which knows its own home
# (B-183 for the prompts); a stop there exits, as in any session sh cannot place.
#   GENPROMPT_HOOKS=off, or a file named hooks-off in the genprompt home, switches them off.
#   GENPROMPT_HOOK_PYTHON names the interpreters to try, in order (default by OS).
EV="$1"
[ "${GENPROMPT_HOOKS:-}" = off ] && exit 0
# The genprompt home is Python's (tools/doctor.py genprompt_home): GENPROMPT_HOME with blanks
# trimmed and a leading ~ expanded, else ~/.genprompt. sh cannot always tell which home that is
# (on Windows Python's home and ~ come from USERPROFILE, not HOME), so it looks under every
# candidate: a registration under any of them hands over to Python, which fails closed (BU-46).
G=${GENPROMPT_HOME:-}
while :; do case "$G" in [[:space:]]*) G=${G#?};; *) break;; esac; done
while :; do case "$G" in *[[:space:]]) G=${G%?};; *) break;; esac; done
# USERPROFILE is used as Windows writes it: Git Bash's sh and dash read C:\... paths as they are,
# and a cygpath call would cost every session a process start.
UP=${USERPROFILE:-}
UNSURE=""
case "$G" in
  "") H1="$HOME/.genprompt"; H2=${UP:+"$UP/.genprompt"};;
  "~"|"~/"*) H1="$HOME${G#\~}"; H2=${UP:+"$UP${G#\~}"};;
  # Python expands ~\ only on Windows (where USERPROFILE is set); elsewhere it is not sh's to guess.
  "~\\"*) if [ -n "$UP" ]; then H1="$HOME/${G#\~\\}"; H2="$UP/${G#\~\\}"; else H1=$G; H2=""; UNSURE=1; fi;;
  # Any other leading ~ (~user/...) is a home sh cannot tell: Python decides, and fails closed.
  "~"*) H1=$G; H2=""; UNSURE=1;;
  *) H1=$G; H2="";;
esac
# The same folder twice (HOME=/c/Users/<name>, USERPROFILE=C:\Users\<name>) is one candidate. A shell whose
# test lacks -ef just keeps both, which is only slower.
if [ -n "$H2" ] && { [ "$H2" = "$H1" ] || [ "$H1" -ef "$H2" ]; } 2>/dev/null; then H2=""; fi
# One sure candidate is the home Python uses; with two, or an unsure one, Python decides.
[ -z "$H2" ] && [ -z "$UNSURE" ] && [ -e "$H1/hooks-off" ] && exit 0
IN=$(cat)

# B12 (1.8.2): this session's turn marker, <home>/tmp/turn/<session id>, which gp_hook.py writes on a
# typed where-command and deletes on any other prompt. Matched as the registry is, by raw text.
TURN=""
for H in "$H1" ${H2:+"$H2"}; do
  for f in "$H/tmp/turn"/*; do
    [ -e "$f" ] || break
    sid=${f##*/}
    case "$IN" in *"\"session_id\":\"$sid\""*|*"\"session_id\": \"$sid\""*) TURN=$f; break;; esac
  done
  [ -n "$TURN" ] && break
done
# 1.11.1: this session's learn marker, <home>/tmp/learn/<session id>: gp_hook.py writes it on a typed
# /<plugin>:learn and keeps it only through the owner's exact `yes` right after.
LEARN=""
for H in "$H1" ${H2:+"$H2"}; do
  for f in "$H/tmp/learn"/*; do
    [ -e "$f" ] || break
    sid=${f##*/}
    case "$IN" in *"\"session_id\":\"$sid\""*|*"\"session_id\": \"$sid\""*) LEARN=$f; break;; esac
  done
  [ -n "$LEARN" ] && break
done
# PermissionRequest[Edit|Write] goes on only with that marker, or a home sh cannot tell.
PERMREQ=""
if [ "$EV" = PermissionRequest ]; then
  [ -n "$LEARN" ] || [ -n "$UNSURE" ] || exit 0
  PERMREQ=1
fi
# PreToolUse[Bash] (hooks.json's `if`: Bash(git *), which 2.1.89+ matches inside a chain too; every Bash call on a CLI without `if`)
# goes on only with a marker, or a home sh cannot tell. It reads no registry and never blocks for a
# missing or broken Python. A send never comes here: its input always holds its own tool_name.
BASHCALL=""
# Cleared here, not in the block below, which a Bash call skips: an exported ME or ANY would
# otherwise reach the no-Python branch and block a git call (R-BL1 S-5).
ME=""
ANY=""
if [ "$EV" = PreToolUse ]; then
  case "$IN" in
    *'"tool_name":"SendMessage"'*|*'"tool_name": "SendMessage"'*) ;;
    *'"tool_name":"Bash"'*|*'"tool_name": "Bash"'*) [ -n "$TURN" ] || [ -n "$UNSURE" ] || exit 0; BASHCALL=1;;
  esac
fi

if [ -z "$BASHCALL$PERMREQ" ]; then
# HC-p (1.7.0): a typed `/<plugin>:<cmd>` for a command whose Step 0 takes --where's rows goes on to
# Python, which checks the plugin's name and the command, then attaches the rows. A bare `/fix`
# names no plugin and may be another plugin's, so it gets none (Step 0 falls back to --where).
WHERE=""
if [ "$EV" = UserPromptSubmit ]; then
  case "$IN" in
    *'"prompt":"/'*) CMD=${IN#*\"prompt\":\"/};;
    *'"prompt": "/'*) CMD=${IN#*\"prompt\": \"/};;
    *) CMD="";;
  esac
  CMD=${CMD%%[!A-Za-z0-9._:-]*}
  case "$CMD" in *:*) CMD=${CMD#*:};; *) CMD="";; esac
  # BEGIN GENERATED: tools/build_shims.py (the commands whose Step 0 takes the hook's rows)
  case "$CMD" in
    redesign|audit|kickoff|slice|approve|plan|greenfield|commit|roadmap|next|resume|fix|onboard|design|test|review|security|perf|upgrade|release|hotfix|cleanup|docs|investigate|feedback|sync|prototype|auto|prompt-engineer) WHERE=1;;
  esac
  # END GENERATED
  # R-g L-1: the learn marker outlives only the owner's exact `yes` and a new learn command; sh
  # deletes it on any other prompt itself, so a missing, slow or crashing Python cannot keep it.
  if [ -n "$LEARN" ] && [ "$CMD" != learn ]; then
    case "$IN" in *'"prompt":"yes"'*|*'"prompt": "yes"'*) ;; *) rm -f "$LEARN"; LEARN="";; esac
  fi
fi

for H in "$H1" ${H2:+"$H2"}; do
  for f in "$H/teams/_registry"/*; do
    [ -e "$f" ] && ANY=1 && break
  done
  for f in "$H/teams/_registry"/*.json; do
    [ -e "$f" ] || break
    sid=${f##*/}; sid=${sid%.json}
    case "$IN" in *"\"session_id\":\"$sid\""*|*"\"session_id\": \"$sid\""*) ME=$sid; break;; esac
  done
  [ -n "$ME" ] && break
done
# JC-1 (1.8.0): a session with a send record (tmp/send/<session id>.json, written by gp_hook.py on a
# typed `--send` request) goes on to Python on any prompt and after a SendMessage, so a plain `yes`
# gets its message and a real send marks the archive. Matched as the registry is, by raw text.
SEND=""
for H in "$H1" ${H2:+"$H2"}; do
  for f in "$H/tmp/send"/*.json; do
    [ -e "$f" ] || break
    sid=${f##*/}; sid=${sid%.json}
    case "$IN" in *"\"session_id\":\"$sid\""*|*"\"session_id\": \"$sid\""*) SEND=1; break;; esac
  done
  [ -n "$SEND" ] && break
done
# An unsure home may hold a registration sh cannot see: count it as one, so a send goes to Python
# and every fail-closed branch below holds (the Reviewer's B-1 on BU-46).
[ -n "$UNSURE" ] && ANY=1
if [ -z "$ME" ]; then
  # Any `/<plugin>:prompt-engineer` line goes on: the handler reads the plugin's own name from
  # its manifest and decides, so a copy installed under another name still answers to its command.
  # While any registration exists, a send always goes on too: the match above reads raw text, so
  # a session id spelled with other spacing would skip the guard. Python parses it and decides.
  case "$EV:$IN" in
    UserPromptSubmit:*'"prompt":"/'*':prompt-engineer'*) ;;
    UserPromptSubmit:*'"prompt": "/'*':prompt-engineer'*) ;;
    # A typed `/<plugin>:learn`, and any prompt while a learn marker lives, go on: Python checks the
    # plugin's name, and whether the prompt is the yes (1.11.1).
    # Any other prompt ends the turn: sh deletes its marker itself, so no interpreter starts (B12).
    # In a home sh cannot tell, the marker is where Python wrote it: Python deletes it (B-183).
    UserPromptSubmit:*) [ -n "$WHERE" ] || [ -n "$SEND" ] || [ -n "$UNSURE" ] || [ -n "$LEARN" ] || [ "$CMD" = learn ] || { [ -z "$TURN" ] || rm -f "$TURN"; exit 0; };;
    PreToolUse:*) [ -n "$ANY" ] || exit 0;;
    PostToolUse:*) [ -n "$SEND" ] || exit 0;;
    *) exit 0;;
  esac
fi
fi

case "${OS:-}" in Windows_NT) CANDS="python py python3";; *) CANDS="python3 python";; esac
# One interpreter start (HC-p): each candidate runs the handler itself, and only "not found" (127,
# or 9009 from cmd) or the Windows Store alias (49) moves on, so no probe start comes first. Only
# that candidate's stdout is passed on. -B: no __pycache__ in the plugin; -E -s: no PYTHON*
# variables and no user site reach the handler.
PY=""
OUT=""
rc=0
for p in ${GENPROMPT_HOOK_PYTHON:-$CANDS}; do
  command -v "$p" >/dev/null 2>&1 || continue
  OUT=$(printf '%s' "$IN" | "$p" -B -E -s "$CLAUDE_PLUGIN_ROOT/hooks/gp_hook.py" "$EV")
  rc=$?
  case "$rc" in 127|9009|49) continue;; esac
  PY=$p
  break
done
if [ -z "$PY" ]; then
  if [ -n "$ME" ] && [ "$EV" = PreToolUse ]; then
    echo "genprompt send guard: no working Python, so this send from a registered Prompt Engineer session is blocked: tell the user." >&2
    exit 2
  fi
  # Without Python a registered session whose id is spelled differently cannot be told from an
  # unregistered one, so while any registration exists every send is blocked.
  if [ -n "$ANY" ] && [ "$EV" = PreToolUse ]; then
    echo "genprompt send guard: no working Python, and a Prompt Engineer registration exists that this session may hold, so this send is blocked: tell the user." >&2
    exit 2
  fi
  exit 0
fi

printf '%s' "$OUT"
# The Stop entry (1.11.1) only ever holds a registered Prompt Engineer's turn, by its JSON: a crash
# lets the turn end and shows nothing. Another session's stop never gets here (the case above).
[ "$EV" = Stop ] && exit 0
# The git rule (B12) only ever denies by its JSON: a crash lets the call run, and shows no error.
# The learn write (1.11.1) only ever allows by its JSON: a crash leaves the dialog, and no error.
[ -n "$BASHCALL$PERMREQ" ] && exit 0
# A crashed check blocks on any registration, as the no-Python branch does: ME is a raw-text
# match and can miss a registered session whose id is spelled differently.
if [ "$rc" -ne 0 ] && [ "$rc" -ne 2 ] && { [ -n "$ME" ] || [ -n "$ANY" ]; } && [ "$EV" = PreToolUse ]; then
  echo "genprompt's send guard could not run (exit $rc); a genprompt team is registered on this machine, so this send is blocked: tell the user." >&2
  exit 2
fi
# A prompt is never blocked or flagged by this hook: a crash or a timeout only loses the preload,
# and Step 0 then runs --where itself (HC-p D3).
[ "$EV" = UserPromptSubmit ] && exit 0
# The PostToolUse mark (JC-1) only records a send that already happened: never an error to show.
[ "$EV" = PostToolUse ] && exit 0
exit "$rc"
