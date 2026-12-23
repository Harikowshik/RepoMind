import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
from repomind.index import scan
from repomind.retrieval import Search


class Refresh(unittest.TestCase):
    def test_resolve_and_remove(self):
        with TemporaryDirectory() as tmp:
            cache = {}
            root = Path(tmp)
            (root/"consumer.py").write_text("from lib import fetch\ndef caller(): fetch()")
            scan(root,cache)
            with patch("repomind.index.ast.parse",side_effect=AssertionError):
                scan(root,cache)
            lib = root/"lib.py"
            lib.write_text("def fetch(): return 0")
            items,_ = scan(root,cache)
            self.assertIn("lib.fetch",items["consumer.caller"].calls)
            self.assertEqual(Search(items)("fetch")[0],"lib.fetch")
            lib.unlink()
            items,_ = scan(root,cache)
            self.assertFalse(items["consumer.caller"].calls)
