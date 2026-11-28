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


if __name__ == "__main__":
    unittest.main()
