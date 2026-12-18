"""1.13.0 load diet: each cut moves or drops text a command loads, and keeps every rule.

One class per cut (C1, C2, ... in the 1.13.0 plan). Each pins where the rule now lives, that the
loaded files no longer carry the moved text, and that a run is still pointed at it when it applies.
"""
from __future__ import annotations

import importlib.util
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import ROOT  # noqa: E402


def load_build_shims():
    spec = importlib.util.spec_from_file_location("build_shims_diet", ROOT / "tools" / "build_shims.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def flat(text: str) -> str:
    return " ".join(text.split())


def loaded(cmd: str) -> str:
    """Everything a command @-includes, joined: what a run of it has in context."""
    shim = read(f"commands/{cmd}.md")
    return "".join(read(rel) for rel in re.findall(r"^@\$\{CLAUDE_PLUGIN_ROOT\}/(\S+)$", shim, re.M))


class OccupiedOnDemand(unittest.TestCase):
    """C1: §4.27 OCCUPIED TREE is read from its own small file when the occupancy check fires.
    Before, P and Z INSERTed it, so every :review and :sync run loaded its 1.7 KB, and an occupied
    run of the other 25 commands read all of guide/03-blocks.md (34 KB) for it."""

    def test_the_file_is_the_block_verbatim(self):
        bs = load_build_shims()
        self.assertEqual(bs.ON_DEMAND_FILES, {"4.27": "guide/blocks/occupied.md"})
        self.assertIn("4.27", bs.ON_DEMAND_BLOCKS)
        src = bs.block_sections()["4.27"].rstrip("\n")
        self.assertIn(src, read("guide/blocks/occupied.md"))
        self.assertIn("OCCUPIED TREE. Another session is working in this repository right now", src)

    def test_no_command_loads_it_and_no_excerpt_carries_it(self):
        bs = load_build_shims()
        for shim in (ROOT / "commands").glob("*.md"):
            self.assertNotIn("guide/blocks/occupied.md", shim.read_text(encoding="utf-8"), shim.name)
        for r in bs.ARCHETYPES:
            self.assertNotIn("4.27", bs.excerpt_ids(r), r.stem)
            self.assertNotIn("### 4.27 ", read(f"guide/blocks/{r.stem}.md"), r.stem)

    def test_protocol_names_the_file_at_the_trigger(self):
        step4 = flat(read("PROTOCOL.md")).split("## Step 4", 1)[1].split("## Step 5", 1)[0]
        self.assertIn("Read §4.27 (`guide/blocks/occupied.md`) only when the tree is dirty or the latest "
                      "shard row is such a prompt with no commit after it (kickoff skips it: its "
                      "archetype rules occupancy).", step4)
        for cmd in ("review", "sync"):
            self.assertIn("(`guide/blocks/occupied.md`)", loaded(cmd), cmd)

    def test_review_and_sync_still_insert_it_when_occupied(self):
        for stem in ("P-review", "Z-sync"):
            text = read(f"archetypes/{stem}.md")
            self.assertIn("- §4.27 when occupied", text, stem)
            self.assertIn("[INSERT §4.27 OCCUPIED TREE, if the occupancy check fired]", text, stem)

    def test_an_insert_of_an_on_demand_block_without_a_file_still_fails(self):
        bs = load_build_shims()
        saved = dict(bs.ON_DEMAND_FILES)
        try:
            bs.ON_DEMAND_FILES.clear()
            errs = bs.excerpt_errors()
        finally:
            bs.ON_DEMAND_FILES.update(saved)
        self.assertIn("archetypes/P-review.md INSERTs §4.27, missing from its excerpt", errs)
        self.assertIn("archetypes/Z-sync.md INSERTs §4.27, missing from its excerpt", errs)
        self.assertEqual(bs.excerpt_errors(), [])


if __name__ == "__main__":
    unittest.main()
