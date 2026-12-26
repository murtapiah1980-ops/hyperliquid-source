"""Strict bool-as-int tests for re010-action-msgpack-number-identifier-115.

bool is an int subclass, so a boolean packet field silently passes as
the integer 1/0 in numeric builtins (range(True) == range(1),
hex(True) == "0x1", abs(True) == 1, chr(True) == "\x01") and
isinstance(True, int) is True. These tests pin the hardened behaviour:
no bare variable-argument range/hex/oct/bin/abs/chr or isinstance(v, int)
site remains outside the strict_* helpers, legitimate values behave
identically (positive control), and bool input is refused.
"""
import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "re010_action_msgpack_number_identifier_115.py"
NAMES = {"range", "hex", "oct", "bin", "abs", "chr"}


def load_helpers(tree, source):
    ns = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name.startswith("strict_"):
            exec(ast.get_source_segment(source, node), ns)
    return ns


def bare_sites(tree):
    bad = []

    def visit(node, in_helper):
        if isinstance(node, ast.FunctionDef) and node.name.startswith("strict_"):
            in_helper = True
        n = node
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) \
                and not in_helper and n.args and not n.keywords \
                and not all(isinstance(a, ast.Constant) for a in n.args) \
                and not any(isinstance(a, ast.Starred) for a in n.args):
            if n.func.id in NAMES and \
                    (1 <= len(n.args) <= 3 if n.func.id == "range"
                     else len(n.args) == 1):
                bad.append((n.func.id, n.lineno))
            elif n.func.id == "isinstance" and len(n.args) == 2 \
                    and isinstance(n.args[1], ast.Name) \
                    and n.args[1].id == "int":
                bad.append(("isinstance-int", n.lineno))
        for child in ast.iter_child_nodes(node):
            visit(child, in_helper)

    visit(tree, False)
    return bad


class StrictBoolIntTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = TOOL.read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.source)
        cls.helpers = load_helpers(cls.tree, cls.source)

    def test_no_bare_sites_remain(self):
        self.assertEqual(bare_sites(self.tree), [])
        self.assertTrue(self.helpers)

    def test_legitimate_values_unchanged(self):
        h = self.helpers
        if "strict_range" in h:
            self.assertEqual(list(h["strict_range"](3)), [0, 1, 2])
            self.assertEqual(list(h["strict_range"](1, 9, 2)), [1, 3, 5, 7])
            self.assertEqual(list(h["strict_range"](0)), [])
        if "strict_hex" in h:
            self.assertEqual(h["strict_hex"](255), "0xff")
            self.assertEqual(h["strict_hex"](0), "0x0")
            self.assertEqual(h["strict_hex"](-16), "-0x10")
        if "strict_oct" in h:
            self.assertEqual(h["strict_oct"](8), "0o10")
            self.assertEqual(h["strict_oct"](-8), "-0o10")
        if "strict_bin" in h:
            self.assertEqual(h["strict_bin"](5), "0b101")
            self.assertEqual(h["strict_bin"](-5), "-0b101")
        if "strict_abs" in h:
            self.assertEqual(h["strict_abs"](-7), 7)
            self.assertEqual(h["strict_abs"](2.5), 2.5)
            self.assertEqual(h["strict_abs"](0), 0)
        if "strict_chr" in h:
            self.assertEqual(h["strict_chr"](65), "A")
            self.assertEqual(h["strict_chr"](0), "\x00")
        if "strict_isinstance_int" in h:
            self.assertTrue(h["strict_isinstance_int"](42))
            self.assertFalse(h["strict_isinstance_int"](4.2))
            self.assertFalse(h["strict_isinstance_int"]("42"))
            self.assertFalse(h["strict_isinstance_int"](None))

    def test_bool_refused(self):
        # Every builtin below silently accepts bool today.
        self.assertEqual(list(range(True)), [0])
        self.assertEqual(hex(True), "0x1")
        self.assertTrue(isinstance(True, int))
        h = self.helpers
        for name in ("strict_hex", "strict_oct", "strict_bin",
                     "strict_abs", "strict_chr"):
            if name in h:
                for value in (True, False):
                    with self.assertRaises(TypeError):
                        h[name](value)
        if "strict_range" in h:
            for args in [(True,), (False,), (True, 5), (0, True),
                         (0, 10, True)]:
                with self.assertRaises(TypeError):
                    h["strict_range"](*args)
        if "strict_isinstance_int" in h:
            self.assertFalse(h["strict_isinstance_int"](True))
            self.assertFalse(h["strict_isinstance_int"](False))


if __name__ == "__main__":
    unittest.main()
