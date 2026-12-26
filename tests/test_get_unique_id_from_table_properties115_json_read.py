"""Exact JSON-read tests for get-unique-id-from-table-properties115.

Bare json.loads(value) silently accepts duplicate object keys (the
last value wins, masking the earlier record), NaN/Infinity/-Infinity
constants, overflow floats such as 1e999 (parsed as inf),
lone-surrogate escapes, and UTF-16/32 or UTF-8-BOM encoded bytes via
encoding auto-detection. These tests pin the hardened behaviour: no
bare variable-argument json.loads site remains outside the
_exact_json_loads helper (already-hooked sites are guarded upstream),
well-formed JSON parses identically (positive control), and the
fabricated records above are refused.
"""
import ast
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "get_unique_id_from_table_properties115.py"


def load_helper(tree, source):
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) \
                and node.name == "_exact_json_loads":
            ns = {"json": json}
            exec(ast.get_source_segment(source, node), ns)
            return ns["_exact_json_loads"]
    raise AssertionError("_exact_json_loads helper not found")


def bare_sites(tree):
    bad = []

    def visit(node, in_helper):
        if isinstance(node, ast.FunctionDef) \
                and node.name == "_exact_json_loads":
            in_helper = True
        if isinstance(node, ast.Call) \
                and isinstance(node.func, ast.Attribute) \
                and node.func.attr == "loads" \
                and isinstance(node.func.value, ast.Name) \
                and node.func.value.id == "json" and not in_helper \
                and node.args \
                and not isinstance(node.args[0], ast.Constant) \
                and not isinstance(node.args[0], ast.Starred) \
                and len(node.args) == 1 and not node.keywords:
            bad.append(node.lineno)
        for child in ast.iter_child_nodes(node):
            visit(child, in_helper)

    visit(tree, False)
    return bad


class ExactJsonLoadsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = TOOL.read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.source)
        cls.loads = staticmethod(load_helper(cls.tree, cls.source))

    def test_no_bare_json_loads_sites_remain(self):
        self.assertEqual(bare_sites(self.tree), [])

    def test_well_formed_json_parses_identically(self):
        cases = ['{"a": 1}', '[1, 2.5, "x", true, false, null]',
                 '{"nested": {"b": [{"c": -3}]}}', '"text"',
                 '42', '-0.25e2', '{}', '[]',
                 '  {"a": "\\u00e9"}  ']
        for text in cases:
            self.assertEqual(self.loads(text), json.loads(text), text)
            self.assertEqual(self.loads(text.encode("utf-8")),
                             json.loads(text), text)
            self.assertEqual(self.loads(bytearray(text.encode("utf-8"))),
                             json.loads(text), text)

    def test_duplicate_keys_refused(self):
        # Bare json.loads accepts every one of these today (last wins).
        for text in ['{"a": 1, "a": 2}',
                     '{"outer": {"a": 1, "a": 2}}',
                     '[{"a": 1, "a": 1}]']:
            self.assertIsInstance(json.loads(text), (dict, list))
            with self.assertRaises(ValueError):
                self.loads(text)

    def test_non_finite_values_refused(self):
        for text in ['{"a": NaN}', '{"a": Infinity}',
                     '{"a": -Infinity}', '[1e999]', '[-1e999]']:
            self.assertIsInstance(json.loads(text), (dict, list))
            with self.assertRaises(ValueError):
                self.loads(text)

    def test_lone_surrogates_refused(self):
        for text in ['{"a": "\\ud800"}', '{"\\ud800": 1}',
                     '["\\udcff"]']:
            self.assertIsInstance(json.loads(text), (dict, list))
            with self.assertRaises(ValueError):
                self.loads(text)

    def test_encoded_bytes_and_bom_refused(self):
        good = '{"a": 1}'
        for raw in [good.encode("utf-16"), good.encode("utf-32"),
                    b"\xef\xbb\xbf" + good.encode("utf-8")]:
            self.assertEqual(json.loads(raw), {"a": 1})
            with self.assertRaises(ValueError):
                self.loads(raw)
        with self.assertRaises(ValueError):
            self.loads("\ufeff" + good)

    def test_non_text_input_refused(self):
        for value in [42, 2.5, None, True, {"a": 1}, ["x"]]:
            with self.assertRaises(TypeError):
                self.loads(value)


if __name__ == "__main__":
    unittest.main()
