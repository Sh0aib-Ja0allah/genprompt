"""BU-55: no test class, method or function is defined twice. Python keeps the last definition,
so the first never runs and nothing fails: a merge kept `class TeamKind` twice in
test_build_shims.py, and five tests were declared twice and run once (Worker E's b89f392).
Each file is parsed with ast and never imported, so one broken module cannot hide the rest."""
from __future__ import annotations

import ast
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import ROOT  # noqa: E402

FOLDERS = (ROOT / "tools" / "tests", ROOT / "evals" / "lint")
DEFS = (ast.FunctionDef, ast.AsyncFunctionDef)


def twice(body: list[ast.stmt], kinds: tuple[type, ...], what: str, rel: str) -> list[str]:
    """One line per name defined again among body's direct children of the given kinds."""
    first, hits = {}, []
    for node in body:
        if isinstance(node, kinds):
            if node.name in first:
                hits.append(f"{rel}:{first[node.name]} and {rel}:{node.lineno}: {what}{node.name}")
            else:
                first[node.name] = node.lineno
    return hits


def shadowed(path: Path) -> list[str]:
    rel = path.relative_to(ROOT).as_posix()
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=rel)
    hits = twice(tree.body, (ast.ClassDef,), "class ", rel) + twice(tree.body, DEFS, "function ", rel)
    for cls in (n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)):
        hits += twice(cls.body, DEFS, f"method {cls.name}.", rel)
    return hits


class Shadowing(unittest.TestCase):
    def test_no_test_class_method_or_function_is_defined_twice(self):
        files = sorted(f for folder in FOLDERS for f in folder.rglob("*.py"))
        self.assertTrue(files)
        hits = [h for f in files for h in shadowed(f)]
        self.assertEqual(hits, [])

    def test_a_def_inside_a_script_string_is_not_a_module_def(self):
        """1.12.0: a grep for `^def slow` found two in test_team.py, but both sit in child-process
        script strings (WRITER, INIT_RACE), so neither overrides the other. The ast scan sees only
        real module-level defs, and still catches a real second one."""
        src = 'A = """\ndef slow():\n    pass\n"""\nB = """\ndef slow():\n    pass\n"""\n'
        self.assertEqual(twice(ast.parse(src).body, DEFS, "function ", "x.py"), [])
        src += "def go():\n    pass\ndef go():\n    pass\n"
        self.assertEqual(twice(ast.parse(src).body, DEFS, "function ", "x.py"),
                         ["x.py:9 and x.py:11: function go"])


if __name__ == "__main__":
    unittest.main()
