#!/bin/sh
# genprompt team-mode hooks: one wrapper for every event (argv: the event name).
# The plugin's hooks run in every session that loads it, so this exits first thing, before any
# interpreter starts, unless this session is a registered Prompt Engineer, the line typed is the
# team command, or the event is a send while any registration exists. Such a send fails closed:
# no working Python, or a crash in the handler, blocks it (exit 2) instead of letting it through.
#   GENPROMPT_HOOKS=off, or a file named hooks-off in the genprompt home, switches them off.
#   GENPROMPT_HOOK_PYTHON names the interpreters to try, in order (default by OS).
EV="$1"
H="${GENPROMPT_HOME:-$HOME/.genprompt}"
[ "${GENPROMPT_HOOKS:-}" = off ] && exit 0
[ -e "$H/hooks-off" ] && exit 0
IN=$(cat)

ME=""
ANY=""
for f in "$H/teams/_registry"/*; do
  [ -e "$f" ] && ANY=1 && break
done
for f in "$H/teams/_registry"/*.json; do
  [ -e "$f" ] || break
  sid=${f##*/}; sid=${sid%.json}
  case "$IN" in *"\"session_id\":\"$sid\""*|*"\"session_id\": \"$sid\""*) ME=$sid; break;; esac
done
if [ -z "$ME" ]; then
  # Any `/<plugin>:prompt-engineer` line goes on: the handler reads the plugin's own name from
  # its manifest and decides, so a copy installed under another name still answers to its command.
  # While any registration exists, a send always goes on too: the match above reads raw text, so
  # a session id spelled with other spacing would skip the guard. Python parses it and decides.
  case "$EV:$IN" in
    UserPromptSubmit:*'"prompt":"/'*':prompt-engineer'*) ;;
    UserPromptSubmit:*'"prompt": "/'*':prompt-engineer'*) ;;
    PreToolUse:*) [ -n "$ANY" ] || exit 0;;
    *) exit 0;;
  esac
fi

case "${OS:-}" in Windows_NT) CANDS="python py python3";; *) CANDS="python3 python";; esac
PY=""
for p in ${GENPROMPT_HOOK_PYTHON:-$CANDS}; do
  if "$p" -c "" >/dev/null 2>&1; then PY=$p; break; fi
done
if [ -z "$PY" ]; then
  if [ -n "$ME" ] && [ "$EV" = PreToolUse ]; then
    echo "genprompt send guard: no working Python, so this send from a registered Prompt Engineer session is blocked." >&2
    exit 2
  fi
  # Without Python a registered session whose id is spelled differently cannot be told from an
  # unregistered one, so while any registration exists every send is blocked.
  if [ -n "$ANY" ] && [ "$EV" = PreToolUse ]; then
    echo "genprompt send guard: no working Python, and a Prompt Engineer registration exists that this session may hold, so this send is blocked." >&2
    exit 2
  fi
  exit 0
fi

printf '%s' "$IN" | "$PY" "$CLAUDE_PLUGIN_ROOT/hooks/gp_hook.py" "$EV"
rc=$?
# A crashed check blocks on any registration, as the no-Python branch does: ME is a raw-text
# match and can miss a registered session whose id is spelled differently.
if [ "$rc" -ne 0 ] && [ "$rc" -ne 2 ] && { [ -n "$ME" ] || [ -n "$ANY" ]; } && [ "$EV" = PreToolUse ]; then
  echo "genprompt's send guard could not run (exit $rc); a genprompt team is registered on this machine, so this send is blocked: tell the user." >&2
  exit 2
fi
exit "$rc"
