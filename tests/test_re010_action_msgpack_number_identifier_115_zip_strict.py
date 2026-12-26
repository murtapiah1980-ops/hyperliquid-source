"""Strict zip tests for re010-action-msgpack-number-identifier-115.

Bare zip(a, b) silently truncates to the shorter iterable, so a
length-mismatched packet/evidence row set loses its tail with no
error. These tests pin the hardened behaviour: no bare
multi-argument zip() site remains outside the _strict_zip helper
(slice/range/enumerate truncation-idiom sites are intentional and
untouched), equal-length inputs pair identically (positive
control), and any length mismatch is refused.
"""
import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "re010_action_msgpack_number_identifier_115.py"


def load_helper(tree, source):
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) \
                and node.name == "_strict_zip":
            ns = {}
            exec(ast.get_source_segment(source, node), ns)
            return ns["_strict_zip"]
    raise AssertionError("_strict_zip helper not found")


def bare_sites(tree):
    bad = []

    def excluded(call):
        for node in ast.walk(call):
            if isinstance(node, ast.Slice):
                return True
            if isinstance(node, ast.Call) and node is not call \
                    and isinstance(node.func, ast.Name) \
                    and node.func.id in ("range", "enumerate"):
                return True
        return False

    def visit(node, in_helper):
        if isinstance(node, ast.FunctionDef) \
                and node.name == "_strict_zip":
            in_helper = True
        if isinstance(node, ast.Call) \
                and isinstance(node.func, ast.Name) \
                and node.func.id == "zip" and not in_helper \
                and len(node.args) >= 2 and not node.keywords \
                and not any(isinstance(a, ast.Starred)
                            for a in node.args) \
                and not excluded(node):
            bad.append(node.lineno)
        for child in ast.iter_child_nodes(node):
            visit(child, in_helper)

    visit(tree, False)
    return bad


class StrictZipTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = TOOL.read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.source)
        cls.z = staticmethod(load_helper(cls.tree, cls.source))

    def test_no_bare_zip_sites_remain(self):
        self.assertEqual(bare_sites(self.tree), [])

    def test_equal_lengths_pair_identically(self):
        cases = [([1, 2, 3], ["a", "b", "c"]),
                 ((1, 2), (3, 4)),
                 ("ab", b"xy"),
                 ([], []),
                 ([1], [2], [3]),
                 (range(3), "abc")]
        for args in cases:
            self.assertEqual(list(self.z(*args)), list(zip(*args)))
        self.assertEqual(
            list(self.z((x for x in [1, 2]), [3, 4])),
            [(1, 3), (2, 4)])

    def test_mismatched_lengths_refused(self):
        # Bare zip silently drops the tail of every one of these.
        cases = [([1, 2, 3], ["a", "b"]),
                 ([1], ["a", "b"]),
                 ([1, 2], [3, 4], [5]),
                 ("abc", "xy"),
                 ([], [1]),
                 ([1], [])]
        for args in cases:
            self.assertIsInstance(list(zip(*args)), list)
            with self.assertRaises(ValueError):
                list(self.z(*args))


if __name__ == "__main__":
    unittest.main()
