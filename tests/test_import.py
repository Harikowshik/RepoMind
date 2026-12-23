import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from repomind.import_repo import clone_command


class Import(unittest.TestCase):
    def test_destination_and_url(self):
        with TemporaryDirectory() as root:
            path = Path(root, "new")
            cmd = clone_command("Harikowshik/RepoMind", path)
            self.assertEqual(cmd[-2], "https://github.com/Harikowshik/RepoMind.git")
            with self.assertRaises(ValueError):
                clone_command("test/repo",root)
            for bad in ("../repo","https://example.org/org/repo","--flag","a/b/c"):
                with self.assertRaises(ValueError):
                    clone_command(bad,path)
