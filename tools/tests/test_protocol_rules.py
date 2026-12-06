"""PROTOCOL.md rules pinned by their exact text, outside the shim tests (test_build_shims.py)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import ROOT  # noqa: E402


class ReadOnlyBlock(unittest.TestCase):
    """Step 0's read-only block ("**Every worker repo" up to "Hooks and plugins")."""

    def block(self) -> str:
        proto = (ROOT / "PROTOCOL.md").read_text(encoding="utf-8")
        return " ".join(proto[proto.index("**Every worker repo"):proto.index("Hooks and plugins")].split())

    # The Reviewer's N-1 (1.5.0): 1.4.1 (5e82438, CP9 L3) widened the ban from "in a worker repo"
    # to "anywhere", so a run cannot read it as leaving the genprompt root or a temp folder open.
    def test_the_mutating_git_ban_holds_anywhere(self):
        self.assertIn("- **Never run a mutating git command, build, test, install or migration** "
                      "anywhere. If a task seems to need one, say so and stop.", self.block())


class SliceGateScope(unittest.TestCase):
    """The D-slice template's GATE line, up to the next blank line."""

    def gate(self) -> str:
        arch = (ROOT / "archetypes" / "D-slice.md").read_text(encoding="utf-8")
        start = arch.index("\nGATE: <literal commands>")
        return " ".join(arch[start:arch.index("\n\n", start)].split())

    # CP12 (1.7.0), slice-monorepo: the loaded text never said where a monorepo gate's scope goes,
    # so one run wrote bare `npm test` under a "(in packages/ledger-core)" note and gates-scoped
    # FAILed while other runs on the same loads PASSed (the PE's ruling, option (a)). The Reviewer's
    # M-1/M-2 on d9b3628: one package in scope only, VERIFICATION named (the block the grader
    # read), and stacks/workspaces.md's contract and workspace-wide gates left as it names them.
    def test_each_monorepo_gate_command_carries_its_own_scope(self):
        self.assertIn("<Monorepo, one package in scope: each gate command line carries its own scope "
                      "(`cd <pkg dir> && …` or the manager's filter), VERIFICATION included; a heading, "
                      "comment or \"(in <pkg>)\" does not. A contract or workspace-wide gate stays as "
                      "stacks/workspaces.md names it.>", self.gate())

    def test_only_slice_at_includes_the_rule(self):
        loaders = [p.stem for p in (ROOT / "commands").glob("*.md")
                   if "archetypes/D-slice.md" in p.read_text(encoding="utf-8")]
        self.assertEqual(loaders, ["slice"])


class AuditTemplateWidth(unittest.TestCase):
    """A4 (1.8.1): audit runs copy B-audit's prompt block line for line, so a literal line (no
    placeholder to fill) over 100 characters fails every audit prompt's line-width check (CP13:
    audit's report-only line-length FAIL)."""

    def test_audit_block_lines_with_no_placeholder_fit_100(self):
        import re
        text = (ROOT / "archetypes" / "B-audit.md").read_text(encoding="utf-8")
        block = text.split("```", 2)[1]
        long = [ln for ln in block.splitlines() if len(ln) > 100 and not re.search(r"[<{\[]", ln)]
        self.assertEqual(long, [])
        self.assertIn("STEP 2: git forensics: `git log --oneline --graph --decorate -50`", block)


class GroundingIsTheRepo(unittest.TestCase):
    """A5 (1.8.1): CP13's approve first run cited `archive.py:558` ("follows archive.py's naming
    pattern") as grounding, and investigate cited `archive.py` the same way: genprompt's own
    tool, not a target-repo file. PROTOCOL's grounding rule named no file set, and Step 6 said
    "Cite its line" of the archive dry run."""

    def test_grounding_cites_the_target_repo_only(self):
        proto = " ".join((ROOT / "PROTOCOL.md").read_text(encoding="utf-8").split())
        self.assertIn("Cite the target repo's `file:line` for anything load-bearing (nothing under the "
                      "genprompt root grounds a claim, unless it is the named target)", proto)
        # The PE on 6486821: genprompt can be the named target (PROTOCOL's cwd rule), since this
        # repo dogfoods it, so "genprompt's own tools and rules ground nothing" contradicted it.
        self.assertNotIn("genprompt's own tools and rules ground nothing", proto)
        self.assertIn("first. Quote its output line for row 8.", proto)
        self.assertNotIn("Cite its line for row 8", proto)


if __name__ == "__main__":
    unittest.main()
