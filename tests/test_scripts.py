import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from repomind.index import scan
from repomind.explore import impact
from repomind.overview import overview


class Scripts(unittest.TestCase):
    def test_module_and_repeated_calls(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            (root/"ui.py").write_text("""import streamlit as st
def upload(): return 1
def setup(): return upload()
setup()
if st.button("A"):
    upload()
else:
    upload()
""")
            (root/"README.md").write_text("Example")
            (root/"requirements.txt").write_text("streamlit>=1.0\n")
            metadata = {}
            items,_ = scan(root,metadata=metadata)
            self.assertEqual(items["ui.<module>"].sites,{"ui.setup":[4],"ui.upload":[6,8]})
            self.assertEqual(items["ui.setup"].sites,{"ui.upload":[3]})
            self.assertEqual(next(x for x in impact(items,"ui.upload") if x["name"]=="ui.<module>")["lines"],[6,8])
            info = overview(root,metadata)
            self.assertEqual(info["libraries"],{"streamlit":["ui.py"]})
            self.assertEqual(info["events"][0]["line"],5)
            self.assertEqual(info["requirements"],["streamlit>=1.0"])
            self.assertEqual(info["readme"],"Example")

    def test_imported_alias(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            (root/"lib.py").write_text("def run(): pass")
            (root/"app.py").write_text("from lib import run as execute\nif __name__=='__main__': execute(); execute()")
            items,_ = scan(root)
            self.assertEqual(items["app.<module>"].sites,{"lib.run":[2,2]})
