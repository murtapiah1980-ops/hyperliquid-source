"""Text-encoding tests for action-wire-variant-dispatch-crosswalk-115.

Bare Path.read_text()/write_text() inherit the process locale
codec instead of the packet encoding: under LC_ALL=C they raise
on non-ASCII packet text, under a cp1252 locale they silently
mangle it. A write_text without newline="\\n" also
translates "\\n" to os.linesep (CRLF on Windows) in a
byte-exact packet. These tests pin the hardened behaviour:
every read_text/write_text site names an explicit encoding,
every write_text site names newline="\\n", and
well-formed packet text round-trips byte-identically
(positive control).
"""
import ast
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "action_wire_variant_dispatch_crosswalk_115.py"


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
                and isinstance(enc.value, str) and enc.value):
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
