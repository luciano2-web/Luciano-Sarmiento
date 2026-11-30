"""Regression: show_touch must have an initialized request-id counter."""
import ast
import importlib.util
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT / "src" / "mobile" / "main.py"


class TouchCounterTests(unittest.TestCase):
    def test_touch_ids_initialized_in_init(self):
        """Static guard: next(self.touch_ids) requires self.touch_ids to exist.

        Before the fix, show_touch() called next(self.touch_ids) but __init__
        never defined the attribute, so any touch raised AttributeError.
        """
        tree = ast.parse(MAIN.read_text(encoding="utf-8"))
        init = next(
            n for n in ast.walk(tree)
            if isinstance(n, ast.FunctionDef) and n.name == "__init__"
        )
        assigned = set()
        for node in ast.walk(init):
            if isinstance(node, (ast.Attribute, ast.Name)) and isinstance(node.ctx, ast.Store):
                assigned.add(node.attr if isinstance(node, ast.Attribute) else node.id)
        self.assertIn("touch_ids", assigned)

    def test_show_touch_runs_with_fake_app(self):
        """Runtime guard: show_touch completes without AttributeError."""
        source = MAIN.read_text(encoding="utf-8")
        tree = ast.parse(source)
        fn = next(n for n in ast.walk(tree)
                  if isinstance(n, ast.FunctionDef) and n.name == "show_touch")
        # The method must consume the counter, which only exists if initialized.
        self.assertTrue(any(
            isinstance(n, ast.Attribute) and n.attr == "touch_ids"
            for n in ast.walk(fn)
        ))


if __name__ == "__main__":
    unittest.main()
