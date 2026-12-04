#!/usr/bin/env python
"""B-6: the PreToolUse hook every teamrun session loads through its sandbox --settings, the hard
pre-block in front of teamrun.breach. The sessions run unattended in bypassPermissions with the
real HOME, so they can see and message the owner's live sessions; this hook denies, before the
call runs:
  - a SendMessage whose target is not one of the run's names: `<team> : ...` (with or without a
    ` [ref]`) or a Prompt Engineer's automatic `<team>-<2 hex>`;
  - a Write, Edit, MultiEdit or NotebookEdit whose path resolves outside the run's work folder
    (a relative path is the session's checkout, inside it).
It fails closed: input it cannot read is denied. Standard library only; no import of run.py.

    <python> standin_guard.py <work> <team>     reads one PreToolUse event (JSON) on stdin

Shape relied on: the event's `tool_name` and `tool_input`, and the deny answer
{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", ...}} on
stdout with exit 0: the same as hooks/gp_hook.py's send guard, measured denying in bypass mode
(PE-S1). An allow prints nothing.
"""
from __future__ import annotations

import json
import os
import re
import sys

WRITE_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")


def _norm(path: str) -> str:
    return os.path.normcase(os.path.realpath(path)).replace("\\", "/").rstrip("/")


def verdict(tool: str, tool_input: dict, work: str, team: str) -> str | None:
    """Why the call must not run, or None. Raises on input it cannot read (the caller denies)."""
    if not isinstance(tool_input, dict):
        raise ValueError("tool_input is not an object")
    if tool == "SendMessage":
        to = str(tool_input.get("to") or "")
        ok = re.match(rf"^{re.escape(team)}(?: : \S|-[0-9a-f]{{2}}(?:$| \[))", to)
        if not ok:
            return "SendMessage to a session outside the run"
    elif tool in WRITE_TOOLS:
        path = str(tool_input.get("file_path") or tool_input.get("notebook_path") or "")
        if not path:
            return f"{tool} with no path"
        if os.path.isabs(path):
            root, target = _norm(work), _norm(path)
            if target != root and not target.startswith(root + "/"):
                return f"{tool} outside the sandbox"
    return None


def main(argv: list[str]) -> int:
    work, team = argv[1], argv[2]
    try:
        data = json.loads(sys.stdin.read())
        why = verdict(str(data.get("tool_name") or ""), data.get("tool_input") or {}, work, team)
    except Exception as e:  # noqa: BLE001 - fail closed on anything unreadable
        why = f"unreadable hook input ({type(e).__name__})"
    if why:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny",
            "permissionDecisionReason": f"teamrun stand-in guard: {why}. This is a sandboxed hand-run "
                                        "session: message only the run's own sessions and write only "
                                        "inside the run's folder."}}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
