"""BU6-22: the prompt-writer agent (agents/prompt-writer.md), doctor's check over agents/*.md
frontmatter, and the skill bundle leaving agents/ out. Synthetic agents in temporary folders.
"""
from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import ROOT  # noqa: E402


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


DOC = load("doctor_agents_under_test", ROOT / "tools" / "doctor.py")
BUNDLE = load("bundle_agents_under_test", ROOT / "tools" / "build_skill_bundle.py")
AGENT = ROOT / "agents" / "prompt-writer.md"


class AgentGrants(unittest.TestCase):
    def errors(self, agents: Path) -> list[str]:
        DOC.findings.clear()
        DOC.check_agent_grants(agents)
        return [msg for sev, _area, msg in DOC.findings if sev == "ERROR"]

    def agent(self, tools: str | None) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = Path(tmp.name) / "agents"
        d.mkdir()
        line = "" if tools is None else f"tools: {tools}\n"
        (d / "probe.md").write_text(f"---\nname: probe\ndescription: \"x\"\n{line}---\n\nBody.\n",
                                    encoding="utf-8")
        return d

    def test_an_agent_granting_sendmessage_is_an_error(self):
        errs = self.errors(self.agent("Read, Grep, SendMessage"))
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("agents/probe.md: SendMessage", errs[0])

    def test_an_agent_writing_outside_the_boundary_is_an_error(self):
        errs = self.errors(self.agent("Read, Write(~/.genprompt/tmp/**), Edit(~/projects/**)"))
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("Edit(~/projects/**)", errs[0])

    def test_an_agent_with_no_tools_line_is_an_error(self):
        # no `tools:` line means the agent may call every tool, SendMessage included
        errs = self.errors(self.agent(None))
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("no tools: line", errs[0])

    def test_the_shipped_agent_passes_and_never_sends(self):
        self.assertEqual(self.errors(ROOT / "agents"), [])
        text = AGENT.read_text(encoding="utf-8")
        fm = text.split("\n---", 1)[0]
        for word in ("SendMessage", "ListAgents", "Agent,", "Edit"):
            self.assertNotIn(word, fm)
        self.assertIn("python3 \"${CLAUDE_PLUGIN_ROOT}/tools/archive.py\"", text)
        self.assertIn("with `python`", text)                     # the retry, stated in full


class BundleLeavesOutAgents(unittest.TestCase):
    def test_bundle_has_no_agent_host_so_agents_stay_out(self):
        self.assertIn("agents/", BUNDLE.EXCLUDE_PREFIXES)
        self.assertTrue(AGENT.is_file())
        self.assertEqual([p for p in BUNDLE.bundle_files(ROOT) if p.startswith("agents/")], [])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for rel in ("agents/x.md", "guide/x.md"):
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_text("x\n", encoding="utf-8")
            self.assertEqual(BUNDLE.bundle_files(root, use_git=False), ["guide/x.md"])


if __name__ == "__main__":
    unittest.main()
