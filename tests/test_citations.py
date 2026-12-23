import unittest
from repomind.gemini import citation_status


class References(unittest.TestCase):
    def test_bounds(self):
        self.assertIn("Unknown",citation_status("See [5]",4))
        self.assertIn("No numbered",citation_status("No evidence",2))
        self.assertIn("1 source",citation_status("[1] and [1]",1))
