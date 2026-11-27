#!/bin/sh
# genprompt team-mode hooks: one wrapper for every event (argv: the event name).
# The plugin's hooks run in every session that loads it, so this exits first thing, before any
# interpreter starts, unless this session is a registered Prompt Engineer, the line typed is the
# team command, or the event is a send while any registration exists. Such a send fails closed:
# no working Python, or a crash in the handler, blocks it (exit 2) instead of letting it through.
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

ME=""
ANY=""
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

printf '%s' "$IN" | "$PY" "$CLAUDE_PLUGIN_ROOT/hooks/gp_hook.py" "$EV"
rc=$?
# A crashed check blocks on any registration, as the no-Python branch does: ME is a raw-text
# match and can miss a registered session whose id is spelled differently.
if [ "$rc" -ne 0 ] && [ "$rc" -ne 2 ] && { [ -n "$ME" ] || [ -n "$ANY" ]; } && [ "$EV" = PreToolUse ]; then
  echo "genprompt's send guard could not run (exit $rc); a genprompt team is registered on this machine, so this send is blocked: tell the user." >&2
  exit 2
fi
exit "$rc"
