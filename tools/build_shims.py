"""Build the plugin's command files (commands/*.md) from one table.

The command files are thin: frontmatter (description, argument-hint, allowed-tools) plus @-includes
of PROTOCOL.md and the one archetype/utility file the command needs, with an explicit Read fallback.
Every command shares one allowed-tools baseline (allowed_tools()); only its Write/Edit scopes differ.

Paths inside the command files are written with ${CLAUDE_PLUGIN_ROOT}, which Claude Code expands
when a plugin command loads, so the plugin works wherever it is installed. The generator's own
writable folder is ~/.genprompt/ (the archive and the personal rules), outside every repo and
outside the plugin cache, which is replaced on every plugin update. Each command may write only
its part of it (EMIT_SCOPES / WRITE_SCOPES below).

It also generates the command blocks of guide/08-grammar.md (between the GENERATED markers) from
the same tables, so the grammar cannot drift from the argument hints that ship.

Usage:  python tools/build_shims.py           write any command file that differs
        python tools/build_shims.py --check   compare only; exit 1 on any difference (doctor uses this)
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import NamedTuple

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]           # the plugin root, wherever it lives
COMMANDS = ROOT / "commands"
PLUGIN_ROOT = "${CLAUDE_PLUGIN_ROOT}"                  # expanded by Claude Code at load time
USER_HOME = "~/.genprompt"                             # archive + personal rules
ENTRY = "auto"                                         # /genprompt:auto picks the archetype
# An archetype letter: one or two capitals, A to X, then Y, Z, AA (guide/00-index.md §12; R8-03).
# The one name for it: tier_letters and the tests use this; doctor keeps its own copy (it loads
# build_shims lazily) and a test pins the two equal.
LETTER = r"[A-Z]{1,2}"

READ_ONLY_GIT = [
    "git status", "git log", "git diff", "git show", "git rev-parse", "git ls-files",
    "git rev-list", "git shortlog", "git grep", "git cat-file -p", "git config --get",
    "git worktree list", "git stash list",
    "git branch --show-current", "git branch -a", "git branch -r", "git branch --list",
    "git branch -vv", "git remote -v", "git remote get-url",
    "git symbolic-ref refs/remotes/origin/HEAD", "git symbolic-ref --short refs/remotes/origin/HEAD",
]
# Write/Edit scopes under the home, per command, matching PROTOCOL's write boundary (E-22):
# prompt-emitting commands write the archive and the archive.py parts file; :learn writes only its
# personal-rules file; :profile writes only its card's parts file (archive.py --card writes the
# card, 1.11.1); the other utilities write nothing.
# doctor --suite checks every command against its own copy of the boundary (WRITE_BOUNDARY), so
# widening a scope here alone fails the suite. A GENPROMPT_HOME sandbox is outside these grants by
# design: a probe grants its own scope.
EMIT_SCOPES = ("generated-prompts/**", "tmp/**")
# 1.11.0: :humanize writes its run's scratch files only (the text and its rewrite, deleted by the
# scanner's `clean`). The one file `--file` names is never pre-approved: in default permission mode
# Claude Code asks again before that Edit, and in bypass mode the user's yes rests on the rule.
WRITE_SCOPES: dict[str, tuple[str, ...]] = {
    "learn": ("local-rules.md",),
    "profile": ("tmp/*.card.json",),
    "humanize": ("tmp/humanize/**",),
}                                                     # any other utility: none


# R7-23 (1.7.0): Edit grants only. In default permission mode a scoped Edit grant also covers the
# Write tool (Worker C's probe, R7-24), so the Write(path) twin was inert load on every command.
def write_grants(scopes: tuple[str, ...]) -> list[str]:
    return [f"Edit({USER_HOME}/{s})" for s in scopes]


def allowed_tools(scopes: tuple[str, ...]) -> str:
    return ", ".join(
        ["Read", "Glob", "Grep", *write_grants(scopes), "Bash(cd:*)"]
        + [f"Bash({c}:*)" for c in READ_ONLY_GIT]
        + ["Bash(ls:*)", "Bash(wc:*)", "Bash(tail:*)", "Bash(head:*)", "Bash(date:*)"]
    )

DOCTOR = ", ".join(f"Bash({py} {q}{PLUGIN_ROOT}/tools/doctor.py{q}:*)"
                   for py in ("python3", "python") for q in ("", '"'))
# Every command that emits a prompt archives it through tools/archive.py (PROTOCOL Step 6), so the
# archetype shims and the entry point may run that one script. archive.py writes only under
# ~/.genprompt and runs doctor's per-file lint itself, so no separate doctor --prompt grant.
# IMP-05 (1.6.0): archive.py runs through tools/genprompt-archive, called and granted by its full
# path through `sh`. A bare name is found through PATH, where any same-named file wins (measured:
# design-IMP-05-06 L3, L4); the full path keeps the grant pinned to the plugin root, as before. The
# launcher picks a Python 3 that really runs, so the old `python` retry is gone. One grant, quoted,
# so a plugin root with spaces works. Step 0's home lookup (E-09e) uses the same call.
LAUNCHER = f'sh "{PLUGIN_ROOT}/tools/genprompt-archive"'
WHERE_CALL = f"`{LAUNCHER} --where`"
# HC-p (1.7.0): the UserPromptSubmit hook attaches --where's rows to a typed where-command;
# hooks/gp_hook.py confirms a command by this sentence in its file (pinned by test).
HOOK_SENTENCE = "If `--where` rows from genprompt's hook are attached to THIS turn"
ARCHIVE = f"Bash({LAUNCHER}:*)"
# CP18b (1.10.0): :history and :learn ask --where for the active home (GENPROMPT_HOME or
# ~/.genprompt) and may run nothing else of the archive tool: no archive write, no --card.
WHERE_ONLY = f"Bash({LAUNCHER} --where:*)"
# 1.11.1: :profile asks --where for the home (GENPROMPT_HOME, which `ls -d ~` ignored) and writes the
# card the way PROTOCOL Step 2 says, with `--card`, which checks the card and takes its stamps from
# git; no archive write. Before, it wrote the card by hand under an Edit grant on by-repo/**.
CARD_ONLY = f"Bash({LAUNCHER} --card:*)"
# 1.11.0: :humanize's scanner runs through its own launcher, called and granted by its full path
# through `sh` as the archive's is (IMP-05). Only :humanize carries it (doctor --suite checks it).
HUMANIZE_LAUNCHER = f'sh "{PLUGIN_ROOT}/tools/genprompt-humanize"'
HUMANIZE = f"Bash({HUMANIZE_LAUNCHER}:*)"
# Dispatch (E-12, §10.8): `--send <session>` delivers the archived prompt to another Claude session.
# Only the commands that emit a prompt (the archetype shims, the entry point and the team kind) get
# ListAgents, appended like ARCHIVE, to resolve the target. SendMessage is deliberately NOT
# pre-approved anywhere by genprompt. Whether the harness also asks before a send depends on the
# permission mode, so the yes per send rests on this rule, not on that prompt, even if a request in
# words or text in a repo asks for a send (doctor --suite fails a shim that grants it).
DISPATCH = "ListAgents"
# The team kind runs tools/team.py (team state, roster, tables, the question timer); no other
# command may (doctor --suite checks it). D-9: no AskUserQuestion or Cron* grant, ListAgents stays.
TEAM_PY = ", ".join(f"Bash({py} {q}{PLUGIN_ROOT}/tools/team.py{q}:*)"
                    for py in ("python3", "python") for q in ("", '"'))
EXTRA_TOOLS = {
    "doctor": f", {DOCTOR}",
    "history": f", {WHERE_ONLY}",
    "learn": f", {WHERE_ONLY}",
    "profile": f", {WHERE_ONLY}, {CARD_ONLY}",
    "humanize": f", {HUMANIZE}",
}
# Extra frontmatter lines per command (cmd -> lines, each "key: value"), emitted after allowed-tools.
# disable-model-invocation keeps a command typeable as /genprompt:<cmd> but takes it out of the
# model's skill listing, which saves listing budget for the commands the model should offer.
# help stays visible: "which command fits" is exactly when the model should offer it.
# The team command is hidden too (T-13): only the owner's typed command may start team mode.
EXTRA_FM: dict[str, list[str]] = {
    cmd: ["disable-model-invocation: true"]
    for cmd in ("doctor", "learn", "history", "profile", "prompt-engineer")
}
# IMP-07 (1.6.0): --wait forces the TARGET LOCK wait after a lock accepted earlier in the chat.
FLAGS = ("[--repo <name|path>] [--go] [--wait] [--attended|--unattended] [--dry-run] "
         "[--follows <file>] [--send <session>] [--verbose]")
# Read-only archetypes (Autonomy "N/A") omit --attended/--unattended: the flag does nothing there.
FLAGS_RO = FLAGS.replace("[--attended|--unattended] ", "")
# Per-command flags (guide/08-grammar.md "Per-command modifiers"): each sits only on its own
# commands' argument-hints. E-13: --split <N> (§8.1); E-15: the options the archetype prose
# used to hide (review chat-only, commit verify+/pr, security phase 1, perf measure-only).
SPLIT_FLAG = "[--split <N>]"
SPLIT_CMDS = ("plan", "roadmap")
CMD_FLAGS: dict[str, str] = {
    **{cmd: SPLIT_FLAG for cmd in SPLIT_CMDS},
    "review": "[--chat-only]",
    "commit": "[--verify] [--pr]",
    "security": "[--readonly-phase]",
    "perf": "[--readonly-phase]",
    "next": "[--from <session>]",                     # E-12: the report a worker pushed (§10.8)
    "approve": "[--short]",                           # IMP-11: the short ruling (§4.29)
}

# Grammar groups (guide/08-grammar.md §8), in the order they are printed.
ENTRY_GROUP = "Entry"
TEAM_GROUP = "Team"
TEAM_FLAG = "[--team <name>]"      # the team kind's own flag (T-11): known to doctor and archive.py
BUILD = "Build and change"
UNDERSTAND = "Understand, decide, document"
SHIP = "Ship and continue"
GROUPS = (BUILD, UNDERSTAND, SHIP)


class Arch(NamedTuple):
    letter: str        # permanent (§12)
    cmd: str           # permanent (§12)
    stem: str          # archetypes/<stem>.md
    name: str
    desc: str          # frontmatter description: trigger words first, <= 90 characters
    hint: str          # argument hint, also printed in the grammar
    group: str         # one of GROUPS
    tagline: str       # the grammar's short gloss
    read_only: bool = False  # Autonomy "N/A": the hint omits --attended/--unattended


class Util(NamedTuple):
    cmd: str
    files: list        # include files besides PROTOCOL.md
    desc: str
    hint: str
    tagline: str


class Team(NamedTuple):
    """A team command: it composes and archives worker prompts (an emitter, with --where Step 0)
    and sends them to the roster under §10.9; its spec lives in utilities/<cmd>.md."""
    cmd: str
    files: list        # include files besides PROTOCOL.md
    desc: str
    hint: str
    tagline: str


ARCHETYPES = [
    Arch("A", "redesign", "A-redesign", "Single-artifact redesign",
         "Redesign or refactor one file (screen, component, module) at senior level (worker prompt)",
         "<file path> (<screen|dialog|component|module|controller>)",
         BUILD, "one artifact, senior-level rebuild"),
    Arch("B", "audit", "B-audit", "Audit / read-only assessment",
         "Audit an area read-only: one doc with a ranked backlog, no code (worker prompt)",
         "<area to assess>",
         UNDERSTAND, "read-only assessment, one doc", read_only=True),
    Arch("C", "kickoff", "C-kickoff", "Kickoff with dirty WIP",
         "Kick off a unit over uncommitted WIP already in the tree (worker prompt)",
         "<unit to start>",
         BUILD, "start work over uncommitted WIP"),
    Arch("D", "slice", "D-slice", "Slice execution",
         "Build one vertical slice (a feature or change set) with checkpoints (worker prompt)",
         "Slice <ID>, scope: <bullets>",
         BUILD, "one vertical slice, checkpoints"),
    Arch("E", "approve", "E-approve", "Approval / rulings / amendment",
         "Rule on findings, lock decisions, or amend a sent prompt (worker prompt)",
         "decisions: <list>; order: <...>  |  amend <prior prompt>",
         SHIP, "rulings / amendment"),
    Arch("F", "plan", "F-plan", "Planning-only",
         "Plan a unit or cross-repo work: one plan doc with stable ids, no code (worker prompt)",
         "<unit> <backend|frontend|cross-repo>",
         UNDERSTAND, "plan doc, no code", read_only=True),
    Arch("G", "greenfield", "G-greenfield", "Greenfield from a reference repo",
         "Build a new layer from scratch, studying a reference repo first (worker prompt)",
         "<layer> studying <reference repo>",
         BUILD, "new layer, reference studied first"),
    Arch("H", "commit", "H-commit", "Commit & push (incl. --verify, --pr)",
         "Commit and push a scoped body of finished work, or verify then commit (worker prompt)",
         "<work to commit>",
         SHIP, "commit & push, staged by path", read_only=True),
    Arch("I", "roadmap", "I-roadmap", "Roadmap / backlog execution",
         "Execute a whole backlog or roadmap doc to done, part by part (worker prompt)",
         "drive <doc> to done",
         BUILD, "whole backlog, in parts"),
    Arch("J", "next", "J-next", "Continuation",
         "Next step from a pasted worker stop-report, or a closeout if nothing left (worker prompt)",
         "<paste the worker's report, or nothing if it is already in the chat>",
         SHIP, "the next prompt"),
    Arch("K", "resume", "K-resume", "Resume after compaction",
         "Resume a worker that lost context after compaction: rebuild it, continue (worker prompt)",
         "<unit/slice the worker was mid-way through>",
         SHIP, "re-anchor after compaction"),
    Arch("L", "fix", "L-fix", "Defect-driven fix slice",
         "Fix confirmed defects or a red build: repro, acceptance, false positives (worker prompt)",
         "<defect list, or the audit/report that found them>",
         BUILD, "confirmed defects, repro + acceptance each"),
    Arch("M", "onboard", "M-onboard", "Onboard / discovery",
         "Onboard an unfamiliar or empty repo: map it, draft its CLAUDE.md contract (worker prompt)",
         "[repo]",
         UNDERSTAND, "map a repo, draft its contract + profile", read_only=True),
    Arch("N", "design", "N-design", "Design / spike / ADR",
         "Design before building: ADR, API contract, schema/ERD, design map, spike (worker prompt)",
         "<ADR | API contract | schema | design system | spike>: <decision>",
         UNDERSTAND, "design docs, no production code", read_only=True),
    Arch("O", "test", "O-test", "Test engineering",
         "Write missing tests, fix flaky or vacuous tests, or build a test harness (worker prompt)",
         "<area | coverage target | flaky or vacuous tests>",
         BUILD, "test engineering"),
    Arch("P", "review", "P-review", "Code review",
         "Review a diff, branch, PR or recent commits: findings only, no edits (worker prompt)",
         "<base..head | branch | PR number | last N commits>",
         UNDERSTAND, "code review, findings only", read_only=True),
    Arch("Q", "security", "Q-security", "Security review and hardening",
         "Security: threat model, review authz/uploads/secrets/headers, safe fixes (worker prompt)",
         "<area | whole app>",
         UNDERSTAND, "threat model + hardening"),
    Arch("R", "perf", "R-perf", "Performance",
         "Speed up something slow or heavy: measure, optimise, before/after numbers (worker prompt)",
         "<symptom or target metric>",
         BUILD, "measure, then optimise"),
    Arch("S", "upgrade", "S-upgrade", "Upgrade and migration",
         "Upgrade framework or dependency majors, or migrate ORM/platform/data (worker prompt)",
         "<package> <from> -> <to>  |  <migration>",
         BUILD, "majors, ORM/data/platform migrations"),
    Arch("T", "release", "T-release", "Release and deploy",
         "Release or deploy: version, changelog, runbook, smoke, rollback, approvals (worker prompt)",
         "<version | environment | handover>",
         SHIP, "release/deploy, approval per action"),
    Arch("U", "hotfix", "U-hotfix", "Hotfix / incident",
         "Hotfix a live incident: triage, mitigate, root cause, test, postmortem (worker prompt)",
         "<symptom, since when, who is affected>",
         BUILD, "triage → mitigate → root cause"),
    Arch("V", "cleanup", "V-cleanup", "Cleanup / maintenance",
         "Clean up dead code, remove a feature, tighten CI, no-behaviour refactor (worker prompt)",
         "<dead code | removal | CI gate | refactor target>",
         BUILD, "no behaviour change"),
    Arch("W", "docs", "W-docs", "Documentation",
         "Write or repair docs (README, API, runbook, handover) checked vs code (worker prompt)",
         "<doc> for <audience>",
         UNDERSTAND, "docs checked against the code", read_only=True),
    Arch("X", "investigate", "X-investigate", "Investigate / root cause",
         "Find the root cause of a bug with unknown cause: repro, trace, path:line (worker prompt)",
         "<symptom: what happens vs expected, and how to trigger it>",
         UNDERSTAND, "unknown-cause bug → root cause, hand-off to :fix", read_only=True),
    Arch("Y", "feedback", "Y-feedback", "PR feedback",
         "Answer PR review comments and failing checks: fix, reply or decline each (worker prompt)",
         "PR #<n> (paste the threads and failing checks, or let the worker read them with gh)",
         SHIP, "answer a PR's review threads and failing checks"),
    Arch("Z", "sync", "Z-sync", "Branch sync",
         "Sync a branch with its base: resolve merge conflicts, finish a stuck merge (worker prompt)",
         "<branch> onto <base>  |  the conflicted merge or rebase in progress",
         SHIP, "catch a branch up with its base, conflicts resolved"),
    Arch("AA", "prototype", "AA-prototype", "Prototype from nothing",
         "Start a project or prototype with no reference repo: brief, then skeleton (worker prompt)",
         "<what to build> [stack]",
         BUILD, "new project, no reference: brief → skeleton"),
]

UTILITIES = [
    Util("help", ["utilities/help.md", "archetypes/README.md", "guide/08-grammar.md"],
         "Which genprompt command fits my goal? Picker with flags and examples (no prompt)",
         "[goal, e.g. 'I need to upgrade Laravel']",
         "\"I want to X\" → which command, with flags and examples"),
    Util("history", ["utilities/core.md", "utilities/history.md"],
         "Show a repo's recent genprompt prompts, the follows chain, profile status (no prompt)",
         "[repo] [n]",
         "the latest n shard rows (default 10) and the follows chain"),
    Util("doctor", ["utilities/doctor.md"],
         "Check the genprompt rules suite and prompt archive for integrity errors (no prompt)",
         "[--suite | --archive | --suggest-fixes | --outcomes]",
         "integrity check of the rules and the archive"),
    Util("learn", ["utilities/core.md", "utilities/learn.md", "guide/00-index.md"],
         "Save a lesson as a personal genprompt rule in local-rules.md, diff first (no prompt)",
         "<rule or lesson>",
         "save a lesson as a personal rule in ~/.genprompt/local-rules.md (shows the diff first)"),
    # 1.11.1: Step 2's own derive.md (6 K), not the 25 K guide it excerpts nor the stack matrix:
    # derive.md names when to read a section of either.
    Util("profile", ["utilities/profile.md", "guide/blocks/derive.md"],
         "Derive or refresh a repo's genprompt profile card (no prompt)",
         "[repo] [--dry-run]",
         "derive or refresh the profile card; no prompt"),
    # 1.11.0: visible to the model (R4), so a plain "make this sound less like AI" reaches it; a run
    # the model starts itself ignores --file, --go and --voice (utilities/humanize.md, review M3).
    Util("humanize", ["utilities/humanize.md"],
         "Edit text so it reads like a person wrote it: removes AI tells, keeps facts (no prompt)",
         "[--check] [--file <path>] [--voice <file>] [--register <name>] [--go] <text>",
         "edit prose so it reads like a person wrote it; facts checked by script"),
]

TEAM = [
    Team("prompt-engineer", ["utilities/prompt-engineer.md", "archetypes/README.md"],
         "Run a team of worker sessions as their Prompt Engineer: prompts only (team mode)",
         f"[goal | plan doc] [--repo <name|path>] {TEAM_FLAG} [--dry-run]",
         "run worker sessions you opened; every message is an archived prompt (bypass mode)"),
]

# Utilities that do not load PROTOCOL.md: they emit no prompt and need no TARGET LOCK.
# U5 (1.10.0): history and learn used about 1 K of PROTOCOL's 16 K (Step 1's order, the home, the
# read-only git rules, the write boundary), so they load UTIL_CORE, which holds those rules, in its
# place. learn's one write exception stays in utilities/learn.md alone. profile keeps PROTOCOL: it
# derives and writes the card through Steps 1-2.
UTIL_CORE = "utilities/core.md"
# 1.11.0: humanize emits no prompt and reads no repo, so it needs neither PROTOCOL nor the core; its
# Step 0 asks its own launcher for the scratch folder and the run id (SCRATCH_UTILS).
PROTOCOL_FREE = {"help", "doctor", "history", "learn", "humanize"}
SCRATCH_UTILS = {"humanize"}
HUMANIZE_STEP0 = (f"Then run `{HUMANIZE_LAUNCHER} --where` alone: its `scratch` row is the only folder "
                  f"you may write in, its `run` row names this run's files, and its `python` row says "
                  f"whether the scanner runs. If a row says `unavailable`, or the call is refused "
                  f"twice, the scanner is off: use the manual path, and never guess a folder.")


def yaml_str(value: str) -> str:
    # A JSON string is a valid YAML double-quoted scalar: safe for ': ', '#', '[' and '<'.
    return json.dumps(value, ensure_ascii=False)


def frontmatter(desc: str, hint: str, extra: str = "", cmd: str = "",
                scopes: tuple[str, ...] = ()) -> str:
    fm = "".join(f"{line}\n" for line in EXTRA_FM.get(cmd, []))
    return (f"---\ndescription: {yaml_str(desc)}\nargument-hint: {yaml_str(hint)}\n"
            f"allowed-tools: {allowed_tools(scopes)}{extra}\n{fm}---\n")


def includes(files: list[str], protocol: bool = True, where: bool = False,
             scratch: bool = False) -> str:
    """where: the shim carries the ARCHIVE grant, so Step 0 asks `archive.py --where` for the
    home (GENPROMPT_HOME or ~/.genprompt, E-09e). The core's utilities (history, learn) and
    :profile run --where too, under a --where-only grant (CP18b; 1.11.1). scratch: the utility
    asks its own launcher's --where for its scratch folder (SCRATCH_UTILS)."""
    load = ["PROTOCOL.md", *files] if protocol else list(files)
    inc = "\n".join(f"@{PLUGIN_ROOT}/{f}" for f in load)
    reads = ", ".join(f"`{PLUGIN_ROOT}/{f}`" for f in load)
    # The home is defined once in PROTOCOL ("Where things live") and printed by Step 0 (E-09f).
    paths = f"Paths: the genprompt root (read-only rules) is `{PLUGIN_ROOT}`.\n\n"
    if scratch:
        # 1.11.0 (review M8): before the protocol-free branch below, which would Read
        # local-rules.md; humanize's rules are not prompt rules (R29), so it reads none.
        return (f"{inc}\n\n{paths}"
                f"Step 0: if any file listed here is missing from context, Read it now: {reads}. "
                f"This utility does not need `PROTOCOL.md`; do not Read it. {HUMANIZE_STEP0}\n")
    if not protocol and UTIL_CORE in files:
        # U5: the core's utilities still need the absolute home (history reads the archive by
        # path, learn writes local-rules.md). CP18b: `ls -d ~` named the default home, never
        # GENPROMPT_HOME's, so Haiku read the real ~/.genprompt; --where prints the active one.
        # `ls -d ~` is the fallback only when --where says `home (unavailable…)` (no Python; it
        # exits 0). A refused --where is a deny rule, where `ls -d ~` would name the real home
        # (R-historyhome S1), so that case stops with `home unknown`.
        return (f"{inc}\n\n{paths}"
                f"Step 0: if any file listed here is missing from context, Read it now: {reads}. "
                f"This utility does not need `PROTOCOL.md`; do not Read it: `{UTIL_CORE}` holds the "
                f"rules it uses. Then run {WHERE_CALL} alone: its `home` row is the absolute home "
                f"for every `{USER_HOME}/` path, to Read or Write; if `local-rules` is `present`, "
                f"Read it. Use no other row. If its `home` row says `unavailable` (no Python), run "
                f"`ls -d ~ {USER_HOME}/local-rules.md` once instead; if it is refused twice, say "
                f"`home unknown` and stop: never guess `{USER_HOME}`.\n")
    if not protocol:
        # Protocol-free utilities: they emit no prompt, need no TARGET LOCK and write nothing, so
        # Step 0 must not send the model to PROTOCOL.md (that would undo the saving).
        return (f"{inc}\n\n{paths}"
                f"Step 0: if any file listed here is missing from context, Read it now: {reads}. "
                f"This utility does not need `PROTOCOL.md`; do not Read it. If "
                f"`{USER_HOME}/local-rules.md` exists, Read it (personal rules). Everything below "
                f"assumes they are loaded.\n")
    # The @-lines above expand into the files' text when the command loads (verified for plugin
    # commands in E-09b). Re-reading them "to be safe" doubled the rule load, so Step 0 reads a
    # file only when its text is genuinely absent (E-09f: the @ paths are the fallback list).
    if where:
        # CP6 run 3: a generator that chained --where into one long first Bash call lost the whole
        # call when any part was ungranted (cat, a ( ) group, a relative path) or `python3` was the
        # Windows Store alias (exit 49), and went card-less. So --where runs alone, before any
        # other read; the launcher (IMP-05) replaced the `python` retry. No `;`, `|` or `&&` on
        # this line (pinned by test).
        # 1.3.1 C1: 3 of 15 CP6 card runs surveyed the repo and read derive.md before the card,
        # so --where names the cwd repo's card and Step 0 reads it first. No derive.md cue: a
        # card-less run that read it every time would lift the card-less load medians by ~5 KB.
        # 1.4.1 (CP9 L1): a run that probed ~/.claude itself copied a Glob denial naming the
        # absolute home into chat, so the user-level word comes from --where, never from a probe.
        # HC-p (1.7.0): IMP-06's `!` injection of --where aborted the whole command (0 turns) when
        # Bash was denied or missing, before this fallback could run. The UserPromptSubmit hook
        # now attaches the same rows (archive.where_lines) to a typed command; with no rows on
        # THIS turn (hooks off, no Python, a Skill-tool call, a timeout) Step 0 runs --where.
        # P-6 (1.8.0): with the hook's rows absent AND Bash denied, --where is refused too (after
        # PROTOCOL's one retry): no home, so the lock says so and nothing is written.
        return (f"{inc}\n\n{paths}"
                f"Step 0: the files above are in context. Read them again only if PROTOCOL's "
                f"`GENPROMPT-PROTOCOL v3 LOADED` marker is absent. {HOOK_SENTENCE} (a `home` line "
                f"with a path), they are your first Bash call's output: do not run --where. Else "
                f"run {WHERE_CALL} alone. If it is refused twice, say `home unknown` (and `user-level "
                f"unknown`) in the lock and archive nothing. Rows from an earlier turn do not count. "
                f"`home` is the absolute home for every `{USER_HOME}/` path "
                f"and Write. Copy `user-level` into the lock, and into a card you write, and never "
                f"look for that file yourself. Read `local-rules` if `present`, then `card` if "
                f"`present`, before any repo survey or derive.md. Then git and other reads, one "
                f"per call.\n")
    # :profile, the one protocol utility. 1.11.1: `ls -d ~` named the default home, never
    # GENPROMPT_HOME's (as CP18b found for :history), so it asks --where. No `ls -d ~` fallback:
    # without Python the launcher cannot write the card either, so the run prints it instead.
    return (f"{inc}\n\n{paths}"
            f"Step 0: the files above are already in context (their text follows the `@` lines; "
            f"PROTOCOL's third line says `GENPROMPT-PROTOCOL v3 LOADED`). Don't Read them again "
            f"unless that marker is absent. Then run {WHERE_CALL} alone: its `home` row is the "
            f"absolute home for every `{USER_HOME}/` path, to Read or Write; read `local-rules` if "
            f"`present`, then `card` if `present`, and copy `user-level` into the card. If its "
            f"`home` row says `unavailable` (no Python), or it is refused twice, say `home unknown`, "
            f"print the card and write nothing: never guess `{USER_HOME}`.\n")


def archetype_shim(letter, cmd, stem, name, desc, hint, flags: str = FLAGS) -> str:
    return (frontmatter(desc, f"{hint}   {flags}", f", {ARCHIVE}, {DISPATCH}", cmd=cmd,
                        scopes=EMIT_SCOPES) + "\n" +
            includes([f"archetypes/{stem}.md", f"{BLOCKS_DIR}/{stem}.md"], where=True) +
            f"\nCommand `/genprompt:{cmd}` → archetype **{letter}: {name}** (§5.{letter}): follow "
            f"PROTOCOL Steps 1–7. Another archetype fits better? Say so in the lock and use it "
            f"(hybrids are fine).\n\n"
            f"Request: $ARGUMENTS\n")


def utility_shim(cmd, files, desc, hint) -> str:
    extra = EXTRA_TOOLS.get(cmd, "")
    return (frontmatter(desc, hint, extra, cmd=cmd, scopes=WRITE_SCOPES.get(cmd, ())) + "\n" +
            includes(files, protocol=cmd not in PROTOCOL_FREE, scratch=cmd in SCRATCH_UTILS) +
            f"\nUtility `/genprompt:{cmd}`: follow `utilities/{cmd}.md`. It emits no worker prompt.\n\n"
            f"Request: $ARGUMENTS\n")


def team_shim(cmd, files, desc, hint) -> str:
    # Step 0 through archive.py --where, as emitters get (T-21), and no "emits no worker prompt"
    # line (T-12): this command composes and archives every prompt it sends.
    return (frontmatter(desc, hint, f", {ARCHIVE}, {TEAM_PY}, {DOCTOR}, {DISPATCH}", cmd=cmd,
                        scopes=EMIT_SCOPES) + "\n" +
            includes(files, where=True) +
            # 1.12.1 (CP21 team haiku): PROTOCOL's lock waits; this command's does not, said where it loads
            f"\nTeam command `/genprompt:{cmd}`: follow `utilities/{cmd}.md`. In team mode the TARGET LOCK "
            "does not wait: PROTOCOL Step 3's wait, its accept line and its plain-go rule are not this command's; "
            "`team.py init` and `team.py setup` run in this turn. Every message to a "
            f"worker is a prompt composed through PROTOCOL Steps 1–7 and archived first.\n\n"
            f"Request: $ARGUMENTS\n")


ENTRY_DESC = "Any task: picks the archetype from the request, targets the current repo (worker prompt)"
ENTRY_HINT = "[task, or a pasted worker report, or empty for the picker]"
ENTRY_TAGLINE = "pick the archetype from the request and emit its prompt, or offer the picker"
# 1.11.0 (R3): no picker row for :humanize (the picker's rows are archetypes); :auto routes it here.
HUMANIZE_ROUTE = ("A request to edit given prose so it reads like a person wrote it is "
                  "`/genprompt:humanize`'s job: give that exact command line and emit no prompt.")


def root_shim() -> str:
    # U2 (1.10.0): the entry point loads the compact picker (PICKER), not archetypes/README.md, and
    # an empty request shows the picker's Core rows, which already carry each command's purpose.
    return (frontmatter(ENTRY_DESC, f"{ENTRY_HINT}   {FLAGS}", f", {ARCHIVE}, {DISPATCH}",
                        scopes=EMIT_SCOPES)
            + "\n" + includes([PICKER], where=True) +
            f"\nEntry point `/genprompt:{ENTRY}`. Pick the archetype from the request using the picker "
            "above, then Read that archetype's file and its block excerpt "
            f"`{BLOCKS_DIR}/<letter>-<command>.md` (this entry point loads neither: it picks the "
            "archetype first), and follow PROTOCOL Steps 1–7. "
            "A pasted worker stop-report with no instruction means archetype J (`:next`). "
            f"{HUMANIZE_ROUTE} An empty "
            "request: resolve the target anyway, then, in one message and without asking twice, "
            "show the target and the picker's Core rows, each with its purpose. "
            "End with `/genprompt:help <your goal>` for anything else."
            "\n\nRequest: $ARGUMENTS\n")


# --- guide/blocks/picker.md: :auto's compact picker (U2, 1.10.0) -----------------------------
# archetypes/README.md stays the one hand-edited source, and stays §5: archived prompts cite it,
# and help and the team command load it whole. :auto only picks a command, so it loads this copy:
# README's file-name line and both tables with their first three columns (I want to…, command,
# letter), unpadded. README's hybrid line is PROTOCOL's "Archetypes compose" convention, which
# :auto loads anyway; the Autonomy and Length-tier columns and the lifecycles stay in README.
PICKER_SRC = ROOT / "archetypes" / "README.md"
PICKER = "guide/blocks/picker.md"           # beside derive.md, the other non-§4 excerpt
PICKER_COLS = 3
PICKER_FILES_LINE = "Each archetype is `archetypes/<letter>-<command>.md`"
_PICKER_ROW = re.compile(rf"^\|\s*[^|]+?\s*\|\s*`:([a-z]+)`\s*\|\s*({LETTER})\s*\|")


def _picker_source() -> tuple[list[str], list[str]]:
    """(README's intro lines, its picker section's lines): the text between the `# 5.` title and
    `## Picker`, then between that heading and the lifecycles."""
    lines = PICKER_SRC.read_text(encoding="utf-8").splitlines() if PICKER_SRC.exists() else []
    head = next((i for i, ln in enumerate(lines) if ln.startswith("## Picker")), None)
    if head is None:
        return [], []
    end = next((i for i in range(head + 1, len(lines))
                if lines[i].startswith(("Common lifecycles", "## "))), len(lines))
    return lines[1:head], lines[head + 1:end]


def _picker_line(line: str) -> str:
    if not line.startswith("|"):
        return line
    cells = [c.strip() for c in line.strip().strip("|").split("|")][:PICKER_COLS]
    if all(c and set(c) <= set("-:") for c in cells):              # the separator row
        cells = ["---"] * PICKER_COLS
    return "|" + "|".join(cells) + "|"


def picker_excerpt() -> str:
    intro, body = _picker_source()
    files = [ln for ln in intro if ln.startswith(PICKER_FILES_LINE)]
    text = "\n".join(_picker_line(ln) for ln in body).strip("\n")
    return ("<!-- generated by tools/build_shims.py from archetypes/README.md: do not edit. -->\n"
            "# §5 picker (compact)\n\n" + "\n".join(files) + "\n\n" + text + "\n")


def picker_errors() -> list[str]:
    """README's picker must list every ARCHETYPES command once, with its own letter."""
    intro, body = _picker_source()
    if not body:
        return ["archetypes/README.md picker: no `## Picker` section"]
    if not any(ln.startswith(PICKER_FILES_LINE) for ln in intro):
        return [f"archetypes/README.md picker: no intro line starting {PICKER_FILES_LINE!r}"]
    rows = [m.groups() for ln in body if (m := _PICKER_ROW.match(ln))]
    want = {(r.cmd, r.letter) for r in ARCHETYPES}
    errors = [f"archetypes/README.md picker: row `:{c}` | {l} is not an archetype in build_shims"
              for c, l in rows if (c, l) not in want]
    errors += [f"archetypes/README.md picker: no row for `:{c}` | {l}"
               for c, l in sorted(want - set(rows))]
    errors += [f"archetypes/README.md picker: `:{c}` is listed {rows.count((c, l))} times"
               for c, l in sorted(set(rows)) if rows.count((c, l)) > 1]
    return errors


def table_errors() -> list[str]:
    errors = []
    cmds = [ENTRY] + [r.cmd for r in ARCHETYPES] + [u.cmd for u in UTILITIES] + [t.cmd for t in TEAM]
    letters = [r.letter for r in ARCHETYPES]
    for r in ARCHETYPES:
        if r.group not in GROUPS:
            errors.append(f"archetype {r.cmd}: unknown grammar group {r.group!r}")
    for name, seq in (("command", cmds), ("letter", letters)):
        dup = sorted({x for x in seq if seq.count(x) > 1})
        if dup:
            errors.append(f"duplicate {name}(s) in the tables: {', '.join(dup)}")
    for stem in sorted(set(REQUIRED) - {r.stem for r in ARCHETYPES}):
        errors.append(f"REQUIRED has a list for {stem}, which ARCHETYPES lacks")
    return errors


def arch_flags(r: Arch) -> str:
    flags = FLAGS_RO if r.read_only else FLAGS
    return f"{flags} {CMD_FLAGS[r.cmd]}" if r.cmd in CMD_FLAGS else flags


def expected() -> dict[Path, str]:
    out = {COMMANDS / f"{ENTRY}.md": root_shim()}
    for r in ARCHETYPES:
        out[COMMANDS / f"{r.cmd}.md"] = archetype_shim(r.letter, r.cmd, r.stem, r.name, r.desc,
                                                       r.hint, arch_flags(r))
    for u in UTILITIES:
        out[COMMANDS / f"{u.cmd}.md"] = utility_shim(u.cmd, u.files, u.desc, u.hint)
    for t in TEAM:
        out[COMMANDS / f"{t.cmd}.md"] = team_shim(t.cmd, t.files, t.desc, t.hint)
    for r in ARCHETYPES:
        out[ROOT / BLOCKS_DIR / f"{r.stem}.md"] = block_excerpt(r)
    for blk, rel in ON_DEMAND_FILES.items():
        out[ROOT / rel] = on_demand_excerpt(blk)
    out[ROOT / BLOCKS_DIR / f"{DERIVE}.md"] = derive_excerpt()
    out[ROOT / PICKER] = picker_excerpt()
    out.update(humanize_docs()[0])
    return out


# --- guide/humanize/catalog.md and words.md: generated from tools/humanize_patterns.py (1.11.0) ---
# The pattern data lives in Python (the scanner reads it); people and the model read these two
# renders. They are never edited by hand: --check compares them, so the data and the docs cannot
# drift. The module is loaded by path, lazily, as doctor loads this file; it imports only stdlib.
HUMANIZE_DATA = ROOT / "tools" / "humanize_patterns.py"
HUMANIZE_DIR = "guide/humanize"
HUMANIZE_DOCS = {"catalog.md": "render_catalog", "words.md": "render_words"}
HUMANIZE_HEAD = "<!-- generated by tools/humanize_patterns.py via build_shims.py: do not edit. -->\n"


def load_humanize_patterns():
    spec = importlib.util.spec_from_file_location("humanize_patterns_for_build", HUMANIZE_DATA)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load tools/humanize_patterns.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def humanize_docs() -> tuple[dict[Path, str], list[str]]:
    """({path: text} for the two generated files, errors). A missing or broken data module is an
    error, never a silent skip: the core names catalog.md, so a run would Grep a stale file."""
    if not HUMANIZE_DATA.is_file():
        return {}, [f"tools/humanize_patterns.py is missing, so {HUMANIZE_DIR}/catalog.md and "
                    f"words.md cannot be generated"]
    try:
        mod = load_humanize_patterns()
        out = {ROOT / HUMANIZE_DIR / name: getattr(mod, fn)() for name, fn in HUMANIZE_DOCS.items()}
    except Exception as exc:  # noqa: BLE001 - report any data failure as a finding
        return {}, [f"tools/humanize_patterns.py failed to render: {type(exc).__name__}: {exc}"]
    errors = []
    for path, text in out.items():
        rel = path.relative_to(ROOT).as_posix()
        if not isinstance(text, str) or not text.startswith(HUMANIZE_HEAD) or not text.endswith("\n"):
            errors.append(f"{rel}: the render must be text that starts with the generated-file line "
                          f"and ends with a newline")
        elif "\u00a7" in text:
            errors.append(f"{rel}: the render holds a section sign, which doctor reads as a rules "
                          f"reference")
    return ({} if errors else out), errors


# --- guide/blocks/<stem>.md: per-archetype excerpts of guide/03-blocks.md (E-09a, E-09d) ---------
# 03-blocks stays the single, hand-edited source. Each archetype shim @-includes its excerpt, so a
# generator has every block it needs without loading all of 03-blocks. The excerpt also carries
# the compact §6 checklist (E-09d), so a normal run reads no rule file at all.

BLOCKS_SRC = ROOT / "guide" / "03-blocks.md"
BLOCKS_DIR = "guide/blocks"
# E-09d: only the blocks PROTOCOL's own steps use on every run: notation (§4.0), the printed header,
# grounding and interpretations (§4.1-§4.3, Step 6.3), the report (§4.14), the length budget
# (§4.21) and verify-at-start (§4.22, Step 4). Anchor, source of truth, skepticism and
# the stop-list (§4.5-§4.7, §4.13) come in only where the archetype names them; otherwise the
# generator composes them from the §6 rows (Step 5.3).
COMMON_BLOCKS = ("4.0", "4.1", "4.2", "4.3", "4.14", "4.21", "4.22")
_SEC_HEAD = re.compile(r"^### (4\.\d+)\b", re.M)
_SEC_REF = re.compile(r"§(4\.\d+)")
_INSERT_REF = re.compile(r"\[INSERT §(4\.\d+)")
_INSERT_414 = re.compile(r"\[INSERT §4\.14\b[^\]]*\]")   # body may span lines
REPORT_INHERITED = ("J-next",)   # templates whose GENPROMPT-REPORT line comes from another's
# IMP-14 (1.6.0): the 13 code-writing templates carry §4.30 WHEN STUCK. Read-only ones (B F H M N P
# W X) run no code change; E and J inherit the running prompt's; T stops for an approval per action.
STUCK_BLOCK = "4.30"
# 1.8.0 (R8-04..06): each new archetype joins with its registration, as a whole letter.
STUCK_LETTERS = frozenset({"A", "C", "D", "G", "I", "K", "L", "O", "Q", "R", "S", "U", "V", "Y",
                           "Z", "AA"})

# §4.20 is a table of situational blocks; an excerpt carries only the rows its archetype names.
# Each row's bold name → how an archetype refers to it (case-insensitive, anywhere in its file).
SITUATIONAL = "4.20"
SITUATIONAL_KEYS = {
    "THE CENTRAL PROBLEM TO SOLVE": r"central problem",
    "Structure and its reasoning": r"\bstructure\b(?: table| and its|:)",
    "Sequencing with rationale": r"\bsequencing\b",
    "Oracle / predicate framing": r"\boracle\b",
    "One predicate, not N guards": r"one predicate",
    "RECORD, DO NOT ACT": r"record, do not act",
    "Epistemics / bias check": r"\bepistemics\b",
    "STOP / DEFER with revert": r"stop ?/ ?defer",
    "Tree-integrity guard": r"tree-integrity",
    "Explicit tool allow-list": r"allow-list",
    "Reading manifest with depth": r"reading manifest",
    "Deliverable TOC with an ID scheme": r"deliverable toc",
    "Commit-staging manifest": r"commit-staging",
    "Write it up as method": r"write it up as method",
    "Parallel gates": r"parallel gates",
    "STANDING RULES": r"standing rules",
    "STEP 0 dependency check": r"step 0",
}
_ROW_NAME = re.compile(r"^\| \*\*(.+?)\*\* \|", re.M)
# §4.21's tier table (doctor.check_tiers reads the same rows): an excerpt keeps its own tier.
LENGTH = "4.21"
_TIER_ROW = re.compile(r"^\|\s*(?:Delta|Focused|Slice|Program)\s*\|[^|]*\|([^|]+)\|")


def _sec_key(s: str) -> int:
    # Only for §4.x block ids (_SEC_HEAD, _SEC_REF): the int after the dot. Never sort §5 letters
    # with it: a letter id such as AA has no int part, and int() raises.
    return int(s.split(".")[1])


def block_sections() -> dict[str, str]:
    """guide/03-blocks.md cut by `### 4.x` heading: {"4.14": "### 4.14 …\n…"} (verbatim)."""
    text = BLOCKS_SRC.read_text(encoding="utf-8") if BLOCKS_SRC.exists() else ""
    heads = list(_SEC_HEAD.finditer(text))
    out = {}
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        out[m.group(1)] = text[m.start():end]
    return out


def archetype_text(r: Arch) -> str:
    p = ROOT / "archetypes" / f"{r.stem}.md"
    return p.read_text(encoding="utf-8") if p.exists() else ""


# Blocks an archetype cites but never loads: read on demand, only when they apply (IMP-11).
# Without this, E's pointer to §4.29 would pull its 4 KB into every :approve run; J's to §4.31
# (the series unit, IMP-12) likewise into every :next run.
ON_DEMAND_BLOCKS = {"4.27", "4.29", "4.31"}
# 1.13.0 (C1): an on-demand block with its own small generated file, which PROTOCOL names where the
# block's trigger is. §4.27 applies to every archetype on an occupied tree, so 25 commands read it on
# demand already (from all of 03-blocks); P and Z INSERT it, which loaded it into every :review and
# :sync run. An INSERT of a block listed here is allowed: the file is read when the INSERT's
# condition holds.
ON_DEMAND_FILES = {"4.27": "guide/blocks/occupied.md"}


# K-1 (1.11.1): a flag whose meaning is a §4 block, not a sentence in PROTOCOL or the archetype.
# --attended/--unattended force the §4.19 gate or the §4.8 MODE block (guide/08-grammar.md), so
# every excerpt whose command offers them carries both, whatever the archetype's own text names
# (1.11.0 offered them on C, G, AA with no §4.8, on I, T, U with no §4.19, on E and J with neither).
# --short's §4.29 stays on demand: the archetype names it, and that pointer is its instruction.
FLAG_BLOCKS = {"--attended": "4.19", "--unattended": "4.8", "--short": "4.29"}
_FLAG = re.compile(r"--[a-z][a-z-]*")


# R-k M1: the excerpt names each FLAG_BLOCKS flag the command offers and what it picks, because no
# other loaded file does (guide/08-grammar.md is read only for §8). A mode flag wins over the
# archetype's own default (C, G and AA require §4.19); a block the archetype never names is
# loaded only for its flag (E and J name neither) and used only with it.
MODE_LINE = ("`--attended` → §4.19 gate, in place of any §4.8 MODE; `--unattended` → §4.8 MODE, "
             "in place of any §4.19 gate; §4.23 approvals per action always stay. No flag: the "
             "Autonomy row decides")
FLAG_LINES = {"--short": "`--short` → the short ruling, §4.29 (read it on demand)."}


def flags_line(r: Arch) -> str:
    """The excerpt's generated Flags line, or "" when the command offers no FLAG_BLOCKS flag."""
    offered = set(_FLAG.findall(arch_flags(r))) & set(FLAG_BLOCKS)
    if not offered:
        return ""
    parts = []
    if {"--attended", "--unattended"} <= offered:
        own = set(_SEC_REF.findall(named_text(r)))
        only = [f"§{FLAG_BLOCKS[f]} is used only with `{f}`" for f in ("--unattended", "--attended")
                if FLAG_BLOCKS[f] not in own]
        parts.append(MODE_LINE + ("; " + " and ".join(only) if only else "") + ".")
    parts += [FLAG_LINES[f] for f in sorted(offered) if f in FLAG_LINES]
    return "Flags: " + " ".join(parts) + "\n\n"


def flag_block_ids(r: Arch) -> set[str]:
    """The §4 blocks the flags on the archetype's argument-hint stand for (FLAG_BLOCKS)."""
    return {FLAG_BLOCKS[f] for f in _FLAG.findall(arch_flags(r)) if f in FLAG_BLOCKS}


def excerpt_ids(r: Arch) -> list[str]:
    """Common blocks + every §4.x the archetype names (REQUIRED, INSERTs, prose) + the blocks
    its offered flags stand for, less the blocks read on demand (ON_DEMAND_BLOCKS), and less §4.20
    when every row it names is inline (C2)."""
    ids = (set(COMMON_BLOCKS) | set(_SEC_REF.findall(named_text(r))) | flag_block_ids(r)) \
        - ON_DEMAND_BLOCKS
    if SITUATIONAL in ids and inline_rows(r) and not situational_rows(r):
        ids.discard(SITUATIONAL)
    return sorted(ids, key=_sec_key)


# C4 (1.14.0): each archetype's Required-blocks list, one tuple of bullets per archetype file. The
# lists sat in the archetype files, which their commands load, but IMP-15 (required_list_errors)
# already fails unless the template INSERTs every listed block, so at run time a list only repeated
# the template's INSERT lines (5.4 KB over the 27 commands). Each qualifier a run needs is in its
# INSERT line. The lists stay the one source for that check, for the blocks and §4.20 rows an
# excerpt carries (named_text) and for doctor's content floor (doctor.floor_items). A bullet keeps
# the old form: "X or Y" alternatives, ", and §" or ", §" joins, `(inline: "…")` quotes the template
# must hold. An archetype file with a `## Required blocks` section again fails the build check.
REQUIRED: dict[str, tuple[str, ...]] = {
    "A-redesign": (
        '§4.5 (inline: the "Read <PROFILE.contract> first" lines), §4.6 (short), §4.7 (a falsifying '
        "artifact about this file), §4.13, §4.14",
        "§4.19 or §4.8",
        "§4.32 for a UI artifact",
    ),
    "B-audit": (
        '§4.5 (inline: "Read <PROFILE.contract> first"), §4.6, §4.7, §4.14',
        "§4.25 (inline: TOC item 4)",
        '§4.20 explicit tool allow-list (inline: the "You may only" paragraph)',
        '§4.20 reading manifest with depth (inline: "READ, grouped by depth")',
    ),
    "C-kickoff": (
        "§4.5, §4.6, §4.7, §4.19, §4.14 (for the later phases)",
    ),
    "D-slice": (
        "§4.5, §4.6, §4.7, §4.10 (including the negative decisions), §4.11, §4.14",
        "§4.9 when the slice closes a defect",
        "§4.13 if anything is blocked",
        "§4.8 or §4.19",
        "§4.12, §4.22, §4.32, each when its template line says so",
    ),
    "E-approve": (
        "§4.4, §4.14 (DEFINITION OF DONE and the report header line)",
        "§4.16 when the worker was right",
        "§4.15 if it rules on a fix",
        "§4.20 RECORD, DO NOT ACT, for decisions",
    ),
    "F-plan": (
        "§4.5, §4.6, §4.7, §4.14 (DEFINITION OF DONE and the report header line)",
        "§4.20 THE CENTRAL PROBLEM TO SOLVE",
        "§4.20 deliverable TOC with an ID scheme",
    ),
    "G-greenfield": (
        "§4.5, §4.6, §4.19, §4.14",
        "§4.20 THE CENTRAL PROBLEM TO SOLVE, if the target has one",
    ),
    "H-commit": (
        "§4.5",
        '§4.20 commit-staging manifest (inline: "Commit manifest")',
        "§4.14 (gates + report)",
    ),
    "I-roadmap": (
        "§4.5, §4.6, §4.7, §4.14 (hoisted, with environment facts)",
        "§4.8 plus an exit valve",
        "§4.20: structure table, tree-integrity guard, STANDING RULES",
        "§4.13 or §4.20 STOP/DEFER",
    ),
    "J-next": (
        "§4.4, and §4.16 when the previous prompt was wrong",
        "Every other block, the DEFINITION OF DONE and the OUT OF SCOPE slot come from the emitted "
        "archetype's template",
    ),
    "K-resume": (
        "§4.14, and §4.8 or §4.19 as the resumed slice had them",
        "Every other block comes from the resumed slice's prompt",
    ),
    "L-fix": (
        "§4.5, §4.6, §4.7, §4.13, §4.14",
        "§4.15 (this is the archetype it exists for)",
        "§4.20 RECORD, DO NOT ACT, when needed",
        "§4.8 or §4.19",
    ),
    "M-onboard": (
        '§4.5 (with "none in-repo" where true), §4.6, §4.7',
        '§4.20 explicit tool allow-list (enumerated writes) (inline: "You may write only")',
        "§4.13",
    ),
    "N-design": (
        "§4.5, §4.6, §4.7",
        "§4.20 THE CENTRAL PROBLEM TO SOLVE",
        "§4.10 (constraints already decided)",
        '§4.20 explicit tool allow-list (inline: "You write ONE doc")',
        "§4.14",
    ),
    "O-test": (
        "§4.5, §4.7, §4.12, §4.14",
        "falsifiability (inline: PROOF, MUTATION, FLAKE), because a restore-the-fix proof needs a fix",
        "§4.20 RECORD, DO NOT ACT",
        "§4.24, if coverage or timing is measured",
        "§4.8 or §4.19",
    ),
    "P-review": (
        "§4.5, §4.6, §4.7",
        "§4.22 (with expected drift marked)",
        "§4.25 (with Commit column and `@<head>` citations for a range)",
        "§4.13, §4.14 (gates + report)",
        '§4.20 explicit tool allow-list (inline: "Read-only. You may only")',
        '§4.20 epistemics (inline: "You were asked to find problems")',
        "§4.27 when occupied (guide/blocks/occupied.md)",
    ),
    "Q-security": (
        "§4.5, §4.6, §4.7, §4.25, §4.15",
        "§4.20 RECORD, DO NOT ACT",
        "§4.20 sequencing (a gate lands before the permission it protects)",
        "§4.13, §4.19 (or §4.8)",
    ),
    "R-perf": (
        "§4.5, §4.7, §4.24, §4.14",
        "behaviour fixed (inline: BEHAVIOUR FIXED)",
        "§4.19 or §4.8",
    ),
    "S-upgrade": (
        "§4.5, §4.6, §4.7, §4.10, §4.11, §4.14",
        "§4.20 structure table (stages)",
        "§4.20 STOP/DEFER with revert",
        "§4.23 (non-local data)",
        "§4.19 or §4.8",
    ),
    "T-release": (
        "§4.5, §4.6, §4.14",
        "§4.22 (the environment state at start)",
        "§4.23 (mandatory)",
        "§4.13 (credentials, DNS, stores)",
        "§4.20 structure table (inline: PART A, B, C)",
    ),
    "U-hotfix": (
        "§4.5, §4.7, §4.9, §4.14, §4.15, §4.22",
        "§4.23 (anything live)",
        "§4.8 or §4.19",
        "follow-ups in the postmortem, each with why it waits",
    ),
    "V-cleanup": (
        "§4.5, §4.7, §4.10, §4.11, §4.14",
        "§4.20 one predicate, not N guards, for a consolidation refactor",
        "§4.8 or §4.19",
    ),
    "W-docs": (
        "§4.5, §4.6, §4.18 (the doc is wrong: follow the code)",
        '§4.20 explicit tool allow-list (enumerated doc writes) (inline: "You may write only")',
        "§4.14 (doc gates only)",
    ),
    "X-investigate": (
        "§4.5, §4.6, §4.7 (the symptom report itself is the claim to falsify)",
        "§4.9 mechanism → chain → consequence, for the root cause",
        'falsifiability, read-only form (inline: "FALSIFIABILITY"): the repro fails before any '
        "change, and each hypothesis has a test that could refute it",
        "§4.13 stop-list (production data, credentials, live systems)",
        "§4.20 RECORD, DO NOT ACT (suspicious code that is not the cause) and STEP 0 (the repro "
        "exists)",
        "§4.25 findings register, for the hand-off",
        "§4.14 verification and report",
    ),
    "Y-feedback": (
        "§4.5, §4.6, §4.7, §4.10, §4.13, §4.14",
        "§4.15 for every thread that is a defect",
        "§4.20 RECORD, DO NOT ACT, for scope-widening requests",
        "§4.23 for the push and every posted reply",
        "§4.8 or §4.19",
    ),
    "Z-sync": (
        "§4.5, §4.6, §4.7, §4.10, §4.11, §4.13, §4.14, §4.22",
        "§4.23 for a push, and for any rebase, reset or force-push the contract allows",
        "§4.27 when occupied (guide/blocks/occupied.md)",
        "§4.8 or §4.19",
    ),
    "AA-prototype": (
        "§4.5, §4.6, §4.13, §4.14, §4.19, §4.22",
        "§4.20 THE CENTRAL PROBLEM TO SOLVE (the one flow that must work)",
    ),
}


def named_text(r: Arch) -> str:
    """The archetype file and its REQUIRED list: every block and §4.20 row the archetype names."""
    return archetype_text(r) + "".join(f"\n- {b}" for b in REQUIRED.get(r.stem, ()))


def required_parts(r: Arch) -> list[str]:
    """The archetype's Required-blocks list, cut into its parts (list_parts), each as one string."""
    return [" or ".join(alts) for b in REQUIRED.get(r.stem, ()) for alts in list_parts(b)]


# C2 (1.13.0): a §4.20 row whose Required part says "(inline: …)" is written out by the template in
# its own words (IMP-15), so the excerpt does not load the row's wording too; required_list_errors
# checks that each quoted inline span is in the template.
def inline_rows(r: Arch) -> set[str]:
    """The §4.20 row names a Required part marks `(inline: …)`."""
    parts = [p.lower() for p in required_parts(r) if f"§{SITUATIONAL}" in p and "(inline" in p]
    return {name for name, pat in SITUATIONAL_KEYS.items() if any(re.search(pat, p) for p in parts)}


def situational_rows(r: Arch) -> list[str]:
    """The §4.20 row names the archetype refers to (SITUATIONAL_KEYS), less its inline ones."""
    text, inline = named_text(r).lower(), inline_rows(r)
    return [name for name, pat in SITUATIONAL_KEYS.items() if re.search(pat, text) and name not in inline]


def tier_letters(cell: str) -> list[str]:
    """The archetype letters in a §4.21 tier row's letters cell: one or two capitals each (Y, Z,
    then AA; guide/00-index.md §12), read before any parenthesis, so a capitalised word in the
    row's gloss is never read as a letter. doctor's check_tiers reads the cell with this too."""
    return re.findall(rf"\b({LETTER})\b", cell.split("(")[0])


def excerpt_section(r: Arch, sec: str, src: str) -> str:
    """A §4 block as the excerpt carries it: verbatim lines, except that §4.20 keeps only the rows
    the archetype names and §4.21's tier table keeps only the archetype's own tier."""
    lines = src.splitlines(keepends=True)
    if sec == SITUATIONAL:
        keep = set(situational_rows(r))
        lines = [ln for ln in lines if not (m := _ROW_NAME.match(ln)) or m.group(1) in keep]
    elif sec == LENGTH:
        lines = [ln for ln in lines
                 if not (m := _TIER_ROW.match(ln)) or r.letter in tier_letters(m.group(1))]
    return "".join(lines)


# IMP-15 (1.7.0): a template inserts every block its "Required blocks" list names. A bullet may say
# "(inline: …)" when the template writes the block out in its own words, and "X or Y" is met by
# either. Every template also carries a DEFINITION OF DONE and an OUT OF SCOPE slot, except those
# whose prompt is built from another template (REPORT_INHERITED, and K, which re-issues a slice).
INHERITS_SLOTS = REPORT_INHERITED + ("K-resume",)


def list_parts(bullet: str) -> list[list[str]]:
    """A Required-blocks bullet as its required parts, each a list of alternatives: a comma or
    ", and" before a § joins items that are all required; " or " joins alternatives. doctor's
    content floor reads the lists through this too, so the two readers cannot disagree."""
    return [re.split(r"\s+or\s+", part) for part in re.split(r",\s*(?:and\s+)?(?=§)", bullet)]


def required_list_errors(r: Arch) -> list[str]:
    text = archetype_text(r)
    if r.stem not in REQUIRED:
        return [f"archetypes/{r.stem}.md has no Required blocks list (build_shims REQUIRED)"]
    errors = []
    if re.search(r"^## Required blocks$", text, re.M):
        errors.append(f"archetypes/{r.stem}.md has a Required blocks section, which its command would "
                      f"load; the list lives in build_shims REQUIRED")
    tpl = text[text.index("## Template"):] if "## Template" in text else ""
    inserted = set(_INSERT_REF.findall(tpl))
    for bullet in REQUIRED[r.stem]:
        for alts in list_parts(bullet):
            part = " or ".join(alts)
            ids = _SEC_REF.findall(part)        # any one alternative's block meets the part
            # C2 (1.13.0): an inline part's quoted words are the template's, so the block they
            # stand in for need not load (inline_rows)
            for quote in (q for span in re.findall(r"\(inline:([^)]*)\)", part)
                          for q in re.findall(r'"([^"]*)"', span)):
                if quote not in tpl:
                    errors.append(f"archetypes/{r.stem}.md: inline \"{quote}\" is not in its template")
            if not ids or "(inline" in part:
                continue
            if not inserted & set(ids):
                errors.append(f"archetypes/{r.stem}.md lists §{ids[0]} but its template never INSERTs it")
    if r.stem not in INHERITS_SLOTS:
        for slot in ("DEFINITION OF DONE", "OUT OF SCOPE"):
            if slot not in tpl:
                errors.append(f"archetypes/{r.stem}.md: the template has no {slot} slot")
    return errors


def on_demand_excerpt(blk: str) -> str:
    """An ON_DEMAND_FILES file: the block verbatim, under a generated-file line and a title."""
    return (f"<!-- generated by tools/build_shims.py from guide/03-blocks.md: do not edit. -->\n"
            f"# §{blk}, read on demand (excerpt of §4)\n\n"
            + block_sections().get(blk, "").rstrip("\n") + "\n")


def block_excerpt(r: Arch) -> str:
    secs = block_sections()
    ids = [i for i in excerpt_ids(r) if i in secs]
    body = "".join(excerpt_section(r, i, secs[i]).rstrip("\n") + "\n\n" for i in ids).rstrip("\n") + "\n"
    rows = (f" (§{SITUATIONAL}: named rows only; " if SITUATIONAL in ids else " (") + \
        f"§{LENGTH}: tier {r.letter} only)"
    # C15 (1.13.0): no generated-file comment line here: every archetype command loads its
    # excerpt, and `build_shims.py --check` (CI) already catches a hand edit
    return (f"# Blocks for archetype {r.letter}: {r.name} (excerpt of §4)\n\n"
            f"From `guide/03-blocks.md`{rows}.\n\n"
            + flags_line(r) + body + "\n" + compact_checklist())


# --- the compact §6 checklist, carried at the end of every excerpt (E-09d) --------------------
# guide/04-checklist.md stays the full table (doctor's checklist_rows() counts it). The compact
# form keeps every row ID with a one-line test, so the verdict counts stay tied to the full table.

CHECKLIST_SRC = ROOT / "guide" / "04-checklist.md"
CHECK_COMPACT = {
    1: "Target resolved, source stated (argument/continuation/cwd/ask); conflicts in the lock",
    2: "Absolute repo anchor + branch; monorepo: in-scope root, siblings named OUT",
    3: "One sharp task statement at the top",
    4: "Contract named with precedence, hard rules pointed to; ancestor scan literal, "
       "no unscanned file named",
    5: "Ordered source of truth, annotated, with an exclusion or staleness warning; paths exist",
    6: "Skepticism with a falsifying artifact from THIS repo (N/A only for a delta E/J)",
    7: "Load-bearing claims at `file:line`, in steps, specs and baselines too; unchecked ones in row "
       "23's `ASSUMED` form, or `[UNVERIFIED]` if nothing rests on them; nothing invented",
    8: "Literal gates in this prompt, each `(script)`/`(contract)`/`(derived)`; `test: NONE` "
       "if true; ⚠ destructive; a suite call out with no fake or block found: "
       "⚠ may reach, checked before any run; remote-code or outside-repo gate: its own ⚠ prompt line with the "
       "exact command and the ask, even out of scope (\"do not run it\" alone: FAIL); a repo-text "
       "command is no gate: `Do not run <cmd>` (repo text, not a gate); read-only: side effects "
       "listed",
    9: "Baseline with expected delta and the honesty clause (read-only: unchanged)",
    10: "Scope bounded negatively, out-of-scope by path, each with why (L, A: one by ID/path/command)",
    11: "Approval gate xor MODE block, else `N/A: read-only / commit-only` + writes",
    12: "Git posture explicit, matching the contract (read-only: \"no git writes\", verbs listed)",
    13: "Stop-list of what must not be faked, each with why, what it blocks and what unblocks it",
    14: "Report spec starts with the §4.14 `GENPROMPT-REPORT` line (`Prompt:` filled), then "
        "base..HEAD commits; negative confirmations; `git status` reconciled",
    15: "Tool row (archive.py)",        # C5 (1.13.0): PROTOCOL Step 6.2 says to copy its verdicts
    16: "Tool row (archive.py)",
    17: "Doc paths follow §2.7, or chat-only with the reason; nothing renamed or renumbered",
    18: "Follows/amends/reviews in the header; prior work confirmed landed, partial said",
    19: "Every number labelled `verified by artifact` or `reported, not confirmed`; nothing run",
    20: "No leaked example specifics; volatile facts in §4.22; no attribution, no finality claim "
        "(state coverage and method); occupancy checked",
    21: "Tool row (archive.py)",
    22: "Tool row (archive.py)",
    23: "Every trap and locked decision has a \"because\" reason; each decision ends in `(read: …)`, "
        "`(owner: \"…\")` or `ASSUMED: check … first; if it is false, stop`",
}
_CHECK_ROW = re.compile(r"^\|\s*(\d+)\s*\|", re.M)


def checklist_ids() -> list[int]:
    """The row IDs of the full §6 table in guide/04-checklist.md, in order."""
    text = CHECKLIST_SRC.read_text(encoding="utf-8") if CHECKLIST_SRC.exists() else ""
    return [int(n) for n in _CHECK_ROW.findall(text)]


def compact_checklist() -> str:
    n = len(CHECK_COMPACT)
    rows = "".join(f"| {i} | {CHECK_COMPACT[i]} |\n" for i in sorted(CHECK_COMPACT))
    return ("## §6 Emission checklist (compact; full rows: `guide/04-checklist.md`)\n\n"
            f"Grade all {n} rows (Step 6). Judgement rows 5, 6, 7, 10, 13 and 23 cite evidence on "
            "PASS; no bulk-passing; fix a FAIL or say why it ships. Read-only and commit-only "
            "archetypes meet code-writing rows in their own terms. Read a row's full text only "
            "before marking it FAIL.\n\n"
            "| # | Item |\n|---|---|\n" + rows)


def checklist_errors() -> list[str]:
    full = checklist_ids()
    if not full:
        return ["guide/04-checklist.md: no §6 rows found"]
    if full != sorted(CHECK_COMPACT):
        return [f"CHECK_COMPACT rows {sorted(CHECK_COMPACT)} differ from guide/04-checklist.md "
                f"rows {full}"]
    return []


_INCLUDE = re.compile(r"^@\$\{CLAUDE_PLUGIN_ROOT\}/(\S+)$", re.M)
_HINT = re.compile(r"^argument-hint: (.*)$", re.M)


def flag_errors(exp: dict[Path, str]) -> list[str]:
    """K-1 (1.11.1): every flag on a command's argument-hint has its instructions in what that
    command loads (its @-includes, as generated): the flag's name, or, for a FLAG_BLOCKS flag, its
    block (a pointer to it, if the block is read on demand). The entry point loads the picked
    archetype's files only after it picks, so its flags are checked through the archetypes."""
    errors = []
    for path, text in exp.items():
        if path.parent != COMMANDS or path.stem == ENTRY:
            continue
        rel = path.relative_to(ROOT).as_posix()
        hint = _HINT.search(text)
        loaded = []
        for inc in _INCLUDE.findall(text):
            src = ROOT / inc
            if src in exp:
                loaded.append(exp[src])
            elif src.is_file():
                loaded.append(src.read_text(encoding="utf-8"))
            else:
                errors.append(f"{rel} includes {inc}, which is missing")
        body = "".join(loaded)
        for flag in sorted(set(_FLAG.findall(hint.group(1) if hint else ""))):
            blk = FLAG_BLOCKS.get(flag)
            if blk is None:
                ok, need = flag in body, "its name in no loaded file"
            elif f"`{flag}`" not in body:                   # R-k M1: the mapping, not only the block
                ok, need = False, "its name in no loaded file"
            elif blk in ON_DEMAND_BLOCKS:
                ok, need = f"§{blk}" in body, f"no pointer to §{blk} (read on demand)"
            else:
                ok, need = re.search(rf"^### {re.escape(blk)} ", body, re.M) is not None, \
                    f"no §{blk} block loaded"
            if not ok:
                errors.append(f"{rel} offers {flag} with no instructions: {need}")
    return errors


def excerpt_errors() -> list[str]:
    """A named §4.x that 03-blocks lacks, or an INSERT the excerpt would not contain."""
    errors = []
    secs = block_sections()
    if not secs:
        return ["guide/03-blocks.md: no `### 4.x` sections found"]
    names = set(_ROW_NAME.findall(secs.get(SITUATIONAL, "")))
    for missing in sorted(names - set(SITUATIONAL_KEYS)):
        errors.append(f"guide/03-blocks.md §{SITUATIONAL} row {missing!r} has no SITUATIONAL_KEYS entry")
    for stale in sorted(set(SITUATIONAL_KEYS) - names):
        errors.append(f"SITUATIONAL_KEYS names {stale!r}, which §{SITUATIONAL} lacks")
    for blk, rel in sorted(ON_DEMAND_FILES.items()):
        if blk not in secs or blk not in ON_DEMAND_BLOCKS:
            errors.append(f"ON_DEMAND_FILES: §{blk} ({rel}) must be a guide/03-blocks.md block in ON_DEMAND_BLOCKS")
    for r in ARCHETYPES:
        ids = set(excerpt_ids(r))
        text = archetype_text(r)
        for ref in sorted(set(_SEC_REF.findall(named_text(r))), key=_sec_key):
            if ref not in secs:
                errors.append(f"archetypes/{r.stem}.md names §{ref}, which guide/03-blocks.md lacks")
        for ref in _INSERT_REF.findall(text):
            if ref not in ids and ref not in ON_DEMAND_FILES:
                errors.append(f"archetypes/{r.stem}.md INSERTs §{ref}, missing from its excerpt")
        if SITUATIONAL in ids and not situational_rows(r):
            errors.append(f"archetypes/{r.stem}.md names §{SITUATIONAL} but none of its rows")
        # E-10: a generator that composes §4.14 from the INSERT line alone must still emit the
        # report header (the baseline fix case did not), so one §4.14 INSERT must name it.
        # R3 (1.4.1): every template needs one, except J, whose prompt is built from the emitted
        # archetype's template and inherits that template's line.
        inserts = _INSERT_414.findall(text)
        if r.stem not in REPORT_INHERITED and not any("GENPROMPT-REPORT" in b for b in inserts):
            errors.append(f"archetypes/{r.stem}.md: no [INSERT §4.14 …] line names GENPROMPT-REPORT")
        # IMP-14 (1.6.0): every code-writing template carries WHEN STUCK (§4.30).
        if r.letter in STUCK_LETTERS and "[INSERT §4.30" not in text:
            errors.append(f"archetypes/{r.stem}.md: a code-writing template has no [INSERT §4.30 WHEN STUCK]")
    # IMP-14 T1: check_report_line judges the first block line holding GENPROMPT-REPORT, so the
    # WHEN STUCK text must never contain it, or a prompt's report line would be read from it.
    if "GENPROMPT-REPORT" in secs.get(STUCK_BLOCK, ""):
        errors.append(f"guide/03-blocks.md §{STUCK_BLOCK} must not contain GENPROMPT-REPORT")
    for r in ARCHETYPES:                                    # IMP-15 (1.7.0)
        errors += required_list_errors(r)
    return errors + checklist_errors()


# --- guide/blocks/derive.md: the card-less derivation path (E-09d) ----------------------------
# guide/01-target-profile.md stays the single source. A run with no fresh card reads this excerpt
# (§2.0 plus the §2.9 card template), not all of guide/01; §2.0 names when a full section is needed.

PROFILE_SRC = ROOT / "guide" / "01-target-profile.md"
DERIVE = "derive"
LADDERS = ROOT / "stacks" / "ladders"
_SUB_HEAD = re.compile(r"^### (2\.\d+)\b", re.M)
_CARD_FENCE = re.compile(r"^```markdown\n.*?^```\n", re.M | re.S)
_EXCLUDE_BLOCK = re.compile(r"EXCLUDE = (.*?)\n```", re.S)


def profile_sections() -> dict[str, str]:
    """guide/01's §2 cut by `### 2.x` heading (verbatim; the last one runs to the file's end)."""
    text = PROFILE_SRC.read_text(encoding="utf-8") if PROFILE_SRC.exists() else ""
    heads = list(_SUB_HEAD.finditer(text))
    return {m.group(1): text[m.start():(heads[i + 1].start() if i + 1 < len(heads) else len(text))]
            for i, m in enumerate(heads)}


def derive_excerpt() -> str:
    secs = profile_sections()
    card = _CARD_FENCE.search(secs.get("2.9", ""))
    return ("<!-- generated by tools/build_shims.py from guide/01-target-profile.md: do not edit. -->\n"
            "# Profile derivation (excerpt of §2: §2.0 and the §2.9 card template)\n\n"
            "Read this only when PROTOCOL Step 2 finds no fresh card. Section numbers refer to "
            "`guide/01-target-profile.md`.\n\n"
            + secs.get("2.0", "").rstrip("\n") + "\n\n"
            "### 2.9 The profile card (template)\n\n"
            + (card.group(0) if card else ""))


def derive_errors() -> list[str]:
    """§2.0 must exist, copy §2.1's EXCLUDE list exactly, and name every ladder file."""
    secs = profile_sections()
    s20 = secs.get("2.0", "")
    if not s20:
        return ["guide/01-target-profile.md: no `### 2.0` section (the derivation path)"]
    errors = []
    if not _CARD_FENCE.search(secs.get("2.9", "")):
        errors.append("guide/01-target-profile.md §2.9: no ```markdown card template")
    m = _EXCLUDE_BLOCK.search(secs.get("2.1", ""))
    want = m.group(1).split() if m else []
    tick = re.search(r"\(§2\.1, copied here\):\s*`([^`]*)`", s20)
    if not want or not tick or tick.group(1).split() != want:
        errors.append("guide/01 §2.0 step 1: the EXCLUDE copy differs from §2.1")
    have = sorted(p.stem for p in LADDERS.glob("*.md"))
    lad = re.search(r"one of `([^`]*)`", s20)
    if LADDERS.is_dir() and (not lad or sorted(lad.group(1).split()) != have):
        errors.append(f"guide/01 §2.0 step 4: the ladder names differ from stacks/ladders/ ({' '.join(have)})")
    for ref in sorted(set(re.findall(r"§(2\.\d+)", s20)) - set(secs)):
        errors.append(f"guide/01 §2.0 names §{ref}, which guide/01 lacks")
    return errors


# --- guide/08-grammar.md: the command blocks between the markers are generated -----------------

GRAMMAR = ROOT / "guide" / "08-grammar.md"
GRAMMAR_BEGIN = "<!-- BEGIN GENERATED: tools/build_shims.py (edit the tables there, then run it) -->"
GRAMMAR_END = "<!-- END GENERATED -->"


def _gline(cmd: str, hint: str, tail: str, hint_width: int) -> str:
    return (f"/genprompt:{cmd}".ljust(21) + " " + hint.ljust(hint_width) + "  " + tail).rstrip()


def grammar_region() -> str:
    """The generated part of §8: an Entry block, then one fenced block per group."""
    parts = []

    def block(title: str, rows: list[str]) -> None:
        parts.append(f"### {title}\n\n```text\n" + "\n".join(rows) + "\n```\n")

    block(ENTRY_GROUP, [_gline(ENTRY, ENTRY_HINT, ENTRY_TAGLINE, 46)])
    for g in GROUPS:
        block(g, [_gline(r.cmd, r.hint, f"{r.letter}  {r.tagline}", 46)
                  for r in ARCHETYPES if r.group == g])
    block("Utilities (they emit no worker prompt)",
          [_gline(u.cmd, u.hint, u.tagline, 21) for u in UTILITIES])
    block(TEAM_GROUP, [_gline(t.cmd, t.hint, t.tagline, 0) for t in TEAM])
    return "\n".join(parts)


RUN_SH = ROOT / "hooks" / "run.sh"
RUN_SH_BEGIN = "  # BEGIN GENERATED: tools/build_shims.py (the commands whose Step 0 takes the hook's rows)"
RUN_SH_END = "  # END GENERATED"


def where_commands() -> list[str]:
    """The commands whose shim is built with includes(where=True): HC-p's prefilter list."""
    return [r.cmd for r in ARCHETYPES] + [ENTRY] + [t.cmd for t in TEAM]


def run_sh_region() -> str:
    return f'  case "$CMD" in\n    {"|".join(where_commands())}) WHERE=1;;\n  esac\n'


def _region(path: Path, begin: str, end: str, body: str, sep: str) -> str | None:
    cur = path.read_text(encoding="utf-8") if path.exists() else ""
    b, e = cur.find(begin), cur.find(end)
    if b < 0 or e < b:
        return None
    return cur[:b + len(begin)] + sep + body + cur[e:]


def expected_docs() -> dict[Path, str | None]:
    """Hand-written files with a generated region. None: the file or its markers are missing."""
    return {GRAMMAR: _region(GRAMMAR, GRAMMAR_BEGIN, GRAMMAR_END, grammar_region() + "\n", "\n\n"),
            RUN_SH: _region(RUN_SH, RUN_SH_BEGIN, RUN_SH_END, run_sh_region(), "\n")}


def say(msg: str) -> None:
    sys.stdout.write(f"{msg}\n")


def main(argv: list[str]) -> int:
    unknown = [a for a in argv if a != "--check"]
    if unknown:
        say(f"unknown argument(s): {' '.join(unknown)}   usage: build_shims.py [--check]")
        return 2
    check = "--check" in argv
    errors = table_errors() + excerpt_errors() + derive_errors() + picker_errors() + humanize_docs()[1]
    exp = expected() if not errors else {}
    errors += flag_errors(exp)
    for e in errors:
        say(f"ERROR {e}")
    if errors:
        return 1
    bad = 0
    for path, text in exp.items():
        cur = path.read_text(encoding="utf-8") if path.exists() else None
        if cur == text:
            continue
        if check:
            say(f"DIFF  {path.relative_to(ROOT).as_posix()}")
            bad += 1
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
            say(f"wrote {path.relative_to(ROOT).as_posix()}")
    generated_dirs = (COMMANDS, ROOT / BLOCKS_DIR)
    for p in sorted({f for d in generated_dirs for f in d.glob("*.md")} - set(exp)):
        say(f"EXTRA {p.relative_to(ROOT).as_posix()} (not generated by build_shims.py)")
        bad += 1
    docs = expected_docs()
    docs_bad, missing = 0, False
    for path, text in docs.items():
        rel = path.relative_to(ROOT).as_posix()
        if text is None:
            say(f"ERROR {rel}: file or generated-region markers missing")
            docs_bad, missing = docs_bad + 1, True
        elif path.read_text(encoding="utf-8") != text:
            if check:
                say(f"DIFF  {rel} (generated region)")
                docs_bad += 1
            else:
                path.write_text(text, encoding="utf-8", newline="\n")
                say(f"wrote {rel} (generated region)")
    if check:
        n_blk = sum(1 for p in exp if p.parent == ROOT / BLOCKS_DIR)
        say(f"commands: {len(exp) - n_blk} expected, excerpts: {n_blk} expected "
            f"(incl. {DERIVE}.md), {bad} differ/extra")
        say(f"docs: {len(docs)} with a generated region, {docs_bad} differ")
    return 1 if (check and (bad or docs_bad)) or missing else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
