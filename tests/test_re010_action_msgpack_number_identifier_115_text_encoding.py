"""Text-encoding tests for re010-action-msgpack-number-identifier-115.

Bare Path.read_text()/write_text() inherit the process locale
codec instead of the packet UTF-8: under LC_ALL=C they raise on
non-ASCII packet text, under a cp1252 locale they silently
mangle it. These tests pin the hardened behaviour: every
read_text/write_text site names encoding="utf-8" (write_text
also names newline="\n"), and well-formed packet text
round-trips byte-identically (positive control).
"""
import ast
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "re010_action_msgpack_number_identifier_115.py"


def bare_sites(tree):
    bad = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        f = node.func
        if not (isinstance(f, ast.Attribute)
                and f.attr in ("read_text", "write_text")):
            continue
        kws = {k.arg: k.value for k in node.keywords}
        enc = kws.get("encoding")
        if not (isinstance(enc, ast.Constant)
                and enc.value == "utf-8"):
            bad.append((node.lineno, f.attr, "encoding"))
        if f.attr == "write_text":
            nl = kws.get("newline")
            if not (isinstance(nl, ast.Constant)
                    and nl.value == "\n"):
                bad.append((node.lineno, f.attr, "newline"))
    return bad


class TextEncodingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree = ast.parse(TOOL.read_text(encoding="utf-8"))

    def test_no_bare_text_io_sites_remain(self):
        self.assertEqual(bare_sites(self.tree), [])

    def test_utf8_round_trip_byte_identical(self):
        text = "packet-\u00e9\u4e2d\nline2\n"
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "packet.txt"
            p.write_text(text, encoding="utf-8", newline="\n")
            self.assertEqual(p.read_bytes(),
                             text.encode("utf-8"))
            self.assertEqual(p.read_text(encoding="utf-8"), text)


if __name__ == "__main__":
    unittest.main()
