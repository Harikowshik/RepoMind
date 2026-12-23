import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from repomind.index import scan
from repomind.explore import impact


class Scopes(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root/"stages").mkdir()
        (self.root/"stages/__init__.py").write_text("from .core import Worker as Stage")
        (self.root/"stages/core.py").write_text("class Worker:\n def run(self): pass")

    def test_fields_exports_and_cache(self):
        (self.root/"pipeline.py").write_text("""from stages import Stage as Task
class Pipeline:
    def __init__(self):
        self.worker = Task()
    def query(self):
        self.worker.run()
        self.worker.run()
""")
        cache = {}
        items,_ = scan(self.root,cache)
        self.assertEqual(items["pipeline.Pipeline.query"].sites,{"stages.core.Worker.run":[6,7]})
        self.assertEqual(next(impact(items,"stages.core.Worker.run"))["name"],"pipeline.Pipeline.query")
        (self.root/"stages/__init__.py").write_text("from .core import Worker")
        self.assertFalse(scan(self.root,cache)[0]["pipeline.Pipeline.query"].calls)

    def test_nested_recursion(self):
        (self.root/"a.py").write_text("""def outer():
    def inside():
        inside()
    inside()
""")
        items,_ = scan(self.root)
        self.assertEqual(items["a.outer"].sites,{"a.outer.inside":[4]})
        self.assertEqual(items["a.outer.inside"].sites,{"a.outer.inside":[3]})

    def test_ambiguous(self):
        (self.root/"a.py").write_text("""from stages import Stage
def run(flag):
    task = Stage()
    if flag:
        task = None
    task.run()
""")
        self.assertNotIn("stages.core.Worker.run",scan(self.root)[0]["a.run"].calls)
