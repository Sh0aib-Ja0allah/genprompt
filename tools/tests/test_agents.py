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

    def agent(self, tools: str | None, description: str = "x") -> Path:
        """agents/probe.md in a temp folder; `tools` is the text after `tools:` (None: no line),
        and may continue on the next lines as a YAML list."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = Path(tmp.name) / "agents"
        d.mkdir()
        line = "" if tools is None else f"tools:{'' if tools.startswith(chr(10)) else ' '}{tools}\n"
        (d / "probe.md").write_text(f"---\nname: probe\ndescription: \"{description}\"\n{line}---\n\n"
                                    "Body.\n", encoding="utf-8")
        return d

    def test_an_agent_granting_listagents_is_an_error(self):
        # F-BU622-2: an agent never lists sessions
        errs = self.errors(self.agent("Read, Grep, ListAgents"))
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("agents/probe.md: ListAgents", errs[0])

    def test_an_agent_granting_agent_is_an_error(self):
        # F-BU622-2: an agent never starts agents, by bare name or with a type specifier
        for tools in ("Read, Agent", "Read, Agent(prompt-writer)"):
            with self.subTest(tools=tools):
                errs = self.errors(self.agent(tools))
                self.assertEqual(len(errs), 1, errs)
                self.assertIn("agents/probe.md: Agent", errs[0])

    def test_a_description_naming_agent_or_listagents_is_no_grant(self):
        # only the tools: entries count, never a word elsewhere in the frontmatter
        self.assertEqual(self.errors(self.agent("Read", description="An Agent that never calls ListAgents")), [])

    def test_every_list_spelling_of_a_denied_name_is_an_error(self):
        # F-0835-1: a flow list, a column-0 list, a quoted entry and a flow list over two lines
        # hide nothing, for each of the three names
        forms = ("[{n}, Read]", "\n- Read\n- {n}", 'Read, "{n}"', "[Read,\n  {n}]")
        for name in ("SendMessage", "ListAgents", "Agent"):
            for form in forms:
                with self.subTest(name=name, form=form):
                    errs = self.errors(self.agent(form.format(n=name)))
                    self.assertEqual(len(errs), 1, errs)
                    self.assertIn(f"agents/probe.md: {name} must never", errs[0])

    def test_every_yaml_continuation_of_the_value_is_read(self):
        # F-0835R-1: a YAML value may continue past its line in many ways; each still names the
        # tool, so the field runs to the next top-level key
        forms = ("Read, Glob,\n  {n}",            # a plain value wrapped onto an indented line
                 "\n  Read, {n}",                  # the value on the next line
                 "\n  [Read, {n}]",                # a flow list on the next line
                 '"Read,\n  {n}"',                 # double-quoted, wrapped and indented
                 '"Read,\n{n}"',                   # double-quoted, wrapped at column 0
                 "'Read,\n{n}'",                   # single-quoted, wrapped at column 0
                 ">\n  Read,\n  {n}",              # a folded block
                 "|\n  Read\n  {n}",               # a literal block
                 "\n- Read\n# a note\n- {n}",      # a comment line inside a block list
                 "\n- Read\n\n- {n}")              # a blank line inside a block list
        for name in ("SendMessage", "ListAgents", "Agent"):
            for form in forms:
                with self.subTest(name=name, form=form):
                    errs = self.errors(self.agent(form.format(n=name)))
                    self.assertEqual(len(errs), 1, errs)
                    self.assertIn(f"agents/probe.md: {name} must never", errs[0])

    def test_an_empty_tools_field_counts_as_omitted(self):
        # F-0835R-2: an empty value may mean "omitted", which inherits every tool
        for tools in ("", "[]"):
            with self.subTest(tools=tools):
                errs = self.errors(self.agent(tools))
                self.assertEqual(len(errs), 1, errs)
                # R7-23: the field is there, so the message says it names no tools
                self.assertIn("no tools named in the tools: field, so the agent may call every tool", errs[0])

    def test_an_alias_in_the_tools_field_is_an_error(self):
        # F-0835R-3: `*t` stands for a value set elsewhere, which this check cannot read
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = Path(tmp.name) / "agents"
        d.mkdir()
        (d / "probe.md").write_text('---\nname: probe\ndescription: &t "SendMessage"\ntools: *t\n---\n\n'
                                    "Body.\n", encoding="utf-8")
        errs = self.errors(d)
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("alias", errs[0])

    def test_a_denied_name_in_lower_or_upper_case_is_an_error(self):
        # F-0835-3: tool names are compared case-blind on the deny side
        for tools in ("Read, agent", "Read, AGENT", "Read, sendmessage"):
            with self.subTest(tools=tools):
                self.assertEqual(len(self.errors(self.agent(tools))), 1)

    def test_the_missing_field_error_names_every_denied_tool(self):
        # F-0835-4
        errs = self.errors(self.agent(None))
        for name in ("SendMessage", "ListAgents", "Agent"):
            self.assertIn(name, errs[0])

    def test_tools_as_a_yaml_list_are_read(self):
        errs = self.errors(self.agent("\n  - Read\n  - ListAgents"))
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("ListAgents", errs[0])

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
        # IMP-05 (BU6-11): the agent archives through the launcher, the commands' one grant
        self.assertIn("sh \"${CLAUDE_PLUGIN_ROOT}/tools/genprompt-archive\" <parts file>", text)
        self.assertNotIn("python3", text)

    def test_the_parts_file_goes_under_the_home_archive_py_prints(self):
        # F-BU622-3: with GENPROMPT_HOME set, the home is elsewhere; Step 0's --where names it
        text = AGENT.read_text(encoding="utf-8")
        self.assertIn("genprompt-archive\" --where", text)
        self.assertNotIn("~/.genprompt/tmp/", text)

    def test_the_unenforced_limits_are_stated_in_the_agent_and_security(self):
        # F-BU622-1: tools: takes names only, so Bash and Write are limited by text alone
        # outside the launching command's turn; both files say so
        self.assertIn("not enforced", AGENT.read_text(encoding="utf-8"))
        security = (ROOT / "SECURITY.md").read_text(encoding="utf-8")
        self.assertIn("prompt-writer", security)
        self.assertIn("not enforced", security)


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
