import unittest
from importlib.util import find_spec
from repomind.index import scan
from repomind.retrieval import Search


class Retrieval(unittest.TestCase):
    @unittest.skipUnless(find_spec("numpy"), "optional NumPy")
    def test_hybrid(self):
        items, _ = scan("demo")
        search = Search(items, True)
        self.assertEqual(search.mode, "BM25 + LSA")
        self.assertEqual(search("delivery")[0], "orders.checkout")
        self.assertFalse(search("xyzzy"))
        self.assertEqual(search(""), sorted(items))
