import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from repomind.index import scan
from repomind.history import git, changes, history


class GitChanges(unittest.TestCase):
    def test_local_diff(self):
        with TemporaryDirectory() as root:
            git(root, "init")
            path = Path(root, "store.py")
            path.write_text("class Cart:\n def price(self): return 1\n def test_total(self): self.price()\n")
            git(root, "add", "store.py")
            git(root, "-c", "user.name=Test", "-c", "user.email=test@example.org",
                "-c", "commit.gpgsign=false", "commit", "-m", "baseline")
            self.assertIn("baseline", history(root,"store.py")[0])
            self.assertFalse(changes(root,scan(root)[0])["changes"])
            path.write_text(path.read_text().replace("return 1","return 2"))
            report = changes(root,scan(root)[0])
            price = next(row for row in report["changes"] if row["name"]=="store.Cart.price")
            self.assertEqual(price["tests"], ["store.Cart.test_total"])
