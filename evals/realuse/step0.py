"""Step-0 counter (1.6.0, BU6-03): what each probe or eval run spent on Step 0, from its stream-json.

    python evals/realuse/step0.py <run folder or stream file> [...]

For every run it prints one row: the `--where` Bash calls made before the first other tool, the
Reads of `local-rules` and of the card, whether the card was read before any repo survey or
derive.md (1.3.1 C1), the first other tool, the turns, whether the run aborted, and `preload`:
`hook` when the UserPromptSubmit hook attached Step 0's --where rows to the run's prompt (HC-p,
1.7.0; read from the probe's --include-hook-events hook_response row, masked at write time),
else `none`.

A run aborts when an injected Step 0 command fails or is refused: the result row then has 0 turns
and the error as its text (design-IMP-05-06: I2, I3, I8). That text names the plugin's absolute
path, which in real use sits under the user's home, so it is saved beside the run as
`<run>.aborted.txt` for the checkpoint's privacy grep (§24.5) and the row says whether it names
the real home. No file content and no error text is printed.

A run file is any `*.jsonl` or `*.json` in a folder whose lines are stream-json rows (the real-use
probe writes `gp-*.jsonl`, a spike `<id>.json`), except the probe's `card-before.json`. Exit 0
when every target was read, 2 when one is missing or holds no stream.
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

# The real-home spellings live in the real-use probe, in one place. Loaded by file under its own
# name, because `evals/run.py` is also a module called `run`.
_spec = importlib.util.spec_from_file_location("realuse_run", Path(__file__).resolve().parent / "run.py")
realuse = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(realuse)

WHERE_RE = re.compile(r"(?:archive\.py|genprompt-archive)\b[^\n]*--where")
RULES_RE = re.compile(r"local-rules\.md")
CARD_RE = re.compile(r"profile\.md")
DERIVE_RE = re.compile(r"derive\.md")
ABORT_RE = re.compile(r"^Shell command (?:failed|permission check failed) for pattern")
PRELOAD_RE = re.compile(r"genprompt Step 0 --where rows for THIS prompt \(/[^)\s]+\)")


def load_rows(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return [r for r in rows if isinstance(r, dict) and "type" in r]


def tool_calls(rows: list[dict]) -> list[tuple[str, str]]:
    calls = []
    for r in rows:
        if r.get("type") != "assistant":
            continue
        for c in (r.get("message") or {}).get("content") or []:
            if isinstance(c, dict) and c.get("type") == "tool_use":
                calls.append((str(c.get("name")), json.dumps(c.get("input"), ensure_ascii=False)))
    return calls


def kind(name: str, inp: str) -> str:
    if name == "Bash" and WHERE_RE.search(inp):
        return "where"
    if name == "Read" and RULES_RE.search(inp):
        return "rules"
    if name == "Read" and CARD_RE.search(inp):
        return "card"
    return "other"


def preload(rows: list[dict]) -> str:
    """`hook` when a UserPromptSubmit hook_response row's output carries the preload header."""
    return "hook" if any(r.get("type") == "system" and r.get("subtype") == "hook_response"
                         and r.get("hook_event") == "UserPromptSubmit"
                         and PRELOAD_RE.search(str(r.get("stdout") or r.get("output") or ""))
                         for r in rows) else "none"


def analyse(rows: list[dict], marks: list[str] | None = None) -> dict:
    """The Step-0 facts of one run. `marks` are the real-home spellings (realuse.home_marks())."""
    calls = tool_calls(rows)
    kinds = [kind(n, i) for n, i in calls]
    first_other = next((i for i, k in enumerate(kinds) if k == "other"), None)
    derive = next((i for i, (n, inp) in enumerate(calls) if DERIVE_RE.search(inp)), None)
    card = next((i for i, k in enumerate(kinds) if k == "card"), None)
    if card is None:
        card_first = "n/a"
    else:
        later = [i for i in (first_other, derive) if i is not None]
        card_first = "yes" if all(card < i for i in later) else "no"
    results = [r for r in rows if r.get("type") == "result"]
    last = results[-1] if results else {}
    text = str(last.get("result") or "")
    turns = last.get("num_turns")
    aborted = bool(results) and turns == 0 and (bool(last.get("is_error")) or bool(ABORT_RE.match(text)))
    return {
        "where_before_other": sum(1 for i, k in enumerate(kinds)
                                  if k == "where" and (first_other is None or i < first_other)),
        "where_total": kinds.count("where"),
        "reads_rules": kinds.count("rules"),
        "reads_card": kinds.count("card"),
        "card_first": card_first,
        "first_other": "-" if first_other is None else f"{first_other + 1}:{calls[first_other][0]}",
        "turns": "-" if turns is None else turns,
        "aborted": aborted,
        "abort_text": text if aborted else "",
        "abort_names_home": aborted and realuse.shows_home(text, marks),
        "preload": preload(rows),
    }


def run_files(target: Path) -> list[Path]:
    if target.is_file():
        return [target]
    # The probe's own card record (compare's card-before.json, CP11 a3) sits beside the streams.
    return sorted(p for p in target.iterdir() if p.is_file() and p.suffix in (".jsonl", ".json")
                  and p.name != realuse.CARD_BEFORE)


def row(name: str, facts: dict) -> str:
    aborted = "no"
    if facts["aborted"]:
        aborted = "yes, names the real home" if facts["abort_names_home"] else "yes"
    return (f"{name}  where_before_other={facts['where_before_other']} "
            f"where_total={facts['where_total']} reads_rules={facts['reads_rules']} "
            f"reads_card={facts['reads_card']} card_first={facts['card_first']} "
            f"first_other={facts['first_other']} turns={facts['turns']} aborted={aborted} "
            f"preload={facts['preload']}")


def main(argv: list[str], marks: list[str] | None = None) -> int:
    if not argv:
        print(__doc__.strip().splitlines()[2].strip())
        return 2
    status = 0
    for arg in argv:
        target = Path(arg)
        if not target.exists():
            print(f"{arg}  missing")
            status = 2
            continue
        files = run_files(target)
        if not files:
            print(f"{arg}  no stream files")
            status = 2
        for f in files:
            rows = load_rows(f)
            if not rows:
                print(f"{f.name}  no stream rows")
                status = 2
                continue
            facts = analyse(rows, marks)
            if facts["aborted"]:
                f.with_name(f.stem + ".aborted.txt").write_text(facts["abort_text"] + "\n",
                                                               encoding="utf-8", newline="\n")
            print(row(f.name, facts))
    return status


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
