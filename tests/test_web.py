import json
import threading
import unittest
from unittest.mock import patch
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from repomind.retrieval import Search
from repomind.__main__ import Handler, ThreadingHTTPServer, scan


class Web(unittest.TestCase):
    def setUp(self):
        server = ThreadingHTTPServer(("127.0.0.1",0), Handler)
        server.host = f"127.0.0.1:{server.server_port}"
        server.items, server.skipped = scan("demo")
        server.root = "demo"
        server.projects = {}
        server.hybrid = False
        server.import_lock = threading.Lock()
        self.addCleanup(server.projects.clear)
        self.addCleanup(lambda: [p.folder.cleanup() for p in server.projects.values()])
        server.search = Search(server.items)
        self.url = "http://" + server.host
        threading.Thread(target=server.serve_forever,daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)

    def test_changes(self):
        with urlopen(self.url+"/changes?previous=1") as response:
            self.assertEqual(json.load(response)["base"], "HEAD~1")

    @patch("repomind.__main__.subprocess.run")
    def test_import(self, run):
        from pathlib import Path
        def checkout(cmd, **kwargs):
            root = Path(cmd[-1])
            root.mkdir()
            (root/"example.py").write_text("def greeting(): return 1")
        run.side_effect = checkout
        def submit(repo):
            return urlopen(Request(self.url+"/import",json.dumps({"repo":repo}).encode(),
                                   {"Origin":self.url,"Content-Type":"application/json"}))
        with self.assertRaises(HTTPError) as error:
            submit("https://example.com/a/b")
        self.assertEqual(error.exception.code,400)
        run.assert_not_called()
        with submit("https://github.com/example/project") as response:
            key = json.load(response)["project"]
        run.side_effect = OSError()
        with urlopen(self.url+"/search?project="+key+"&q=greeting") as response:
            self.assertEqual(json.load(response)["selected"]["name"],"example.greeting")
        with urlopen(self.url+"/search") as response:
            self.assertEqual(json.load(response)["total"],4)

    def test_search(self):
        with urlopen(self.url) as page:
            self.assertIn("Explore your codebase",page.read().decode())
        with urlopen(self.url+"/search?q=discount") as r:
            result = json.load(r)
            self.assertEqual(result["impact"][-1]["name"],"orders.receipt")
            self.assertIn("[1] pricing.py:1",result["evidence"])

    @patch.dict("os.environ",GEMINI_API_KEY="fake",GEMINI_MODEL="gemini-test")
    @patch("repomind.gemini.urlopen")
    def test_preview_matches_post(self, mock):
        mock.return_value.__enter__.return_value.read.return_value = json.dumps(
            {"candidates":[{"content":{"parts":[{"text":"Discount [1]"}]}}]})
        headers = {"Content-Type":"application/json","Origin":self.url}
        with urlopen(Request(self.url+"/ask",b'{"q":"discount"}',headers)) as r:
            self.assertEqual(json.load(r)["answer"],"Discount [1]")
        with urlopen(self.url+"/search?q=discount") as r:
            preview = json.load(r)["evidence"]
        sent = json.loads(mock.call_args.args[0].data)
        self.assertEqual(sent["contents"][0]["parts"][1]["text"],preview)

    def test_foreign_origin(self):
        with self.assertRaises(HTTPError) as e:
            urlopen(Request(self.url+"/ask",b"{}",{"Origin":"https://example.org","Content-Type":"application/json"}))
        self.assertEqual(e.exception.code,403)
