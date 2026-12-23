import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from repomind.index import scan
from repomind.explore import rank, impact


class Core(unittest.TestCase):
    def test_rank(self):
        items, _ = scan("demo")
        self.assertEqual(rank(items, "where is loyalty discount")[0], "pricing.discount")
        self.assertFalse(rank(items, "xyzzy"))

    def test_alias_chain(self):
        items, _ = scan("demo")
        self.assertEqual([x["depth"] for x in impact(items, "pricing.discount")], [1,2,3])

    def test_cycle_and_bad_file(self):
        with TemporaryDirectory() as d:
            Path(d,"bad.py").write_text("def")
            Path(d,"ok.py").write_text("raise Exception()\ndef a(): b()\ndef b(): a()")
            items, skipped = scan(d)
            self.assertEqual(skipped, ["bad.py"])
            self.assertEqual(len(list(impact(items,"ok.a"))), 1)
