import os
import time
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from repomind.studio import create_app


class Studio(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        self.root = self.path/"repo"
        self.root.mkdir()
        (self.root/"core.py").write_text("def hello(): return 1\ndef caller(): hello()")
        self.data = self.path/"data"
        base = "http://127.0.0.1:8780"
        self.client = TestClient(create_app(self.root,data=self.data),base_url=base,headers={"Origin":base})
        self.client.__enter__()
        self.addCleanup(self.client.__exit__,None,None,None)

    def job(self,r):
        key = r.json()["job"]
        for _ in range(100):
            data = self.client.get("/api/jobs/"+key).json()
            if data["status"] in ("ready","error"):
                return data
            time.sleep(.04)
        self.fail("Indexing did not finish")

    def test_graph_and_review(self):
        d = self.client.get("/api/search?q=hello").json()
        self.assertEqual(d["stats"]["queries"],1)
        self.assertEqual(d["impact"][0]["name"],"core.caller")
        body = dict(project="local",q="hello",fingerprint=d["fingerprint"])
        response = self.client.post("/api/ask",json=body).json()
        self.assertIn("core.caller",response["response"])
        with patch("repomind.workflow.answer",return_value="See [8]") as model:
            r = self.client.post("/api/ask",json={**body,"online":True}).json()
            self.assertIn("Unknown",r["citations"])
            self.assertEqual(model.call_count,2)
            self.assertEqual(model.call_args_list[0].args,("hello",d["evidence"]))
            self.assertEqual(model.call_args_list[1].args[1],d["evidence"])
            body["fingerprint"]="stale"
            self.assertEqual(self.client.post("/api/ask",json=body).status_code,409)
        self.assertEqual(len(self.client.get("/api/graph?project=local").json()),2)

    def test_project_questions(self):
        def ask(**args):
            return self.client.post("/api/explain",json={"project":"local",**args})
        preview = ask(q="Explain this project in detail").json()
        self.assertIn("core.caller",preview["response"])
        self.assertIn("core.hello",preview["response"])
        with patch("repomind.studio.answer",return_value="Answer [1]") as model:
            self.assertEqual(ask(q="hello",online=True,fingerprint=preview["fingerprint"]).status_code,409)
            model.assert_not_called()
            response = ask(q="Explain this project in detail",online=True,key="dummy-private",
                           model="gemini-test",fingerprint=preview["fingerprint"])
            self.assertEqual(response.status_code,200)
            self.assertEqual(model.call_count,2)
            self.assertNotIn("dummy-private",response.text)

    def test_refresh(self):
        (self.root/"other.py").write_text("class New: pass")
        self.assertEqual(self.job(self.client.post("/api/refresh?project=local",json={}))["status"],"ready")
        self.assertEqual(self.client.get("/api/search").json()["total"],3)

    @patch("repomind.jobs.checkout")
    def test_import_isolation(self,checkout):
        def fake(repo,root):
            root.mkdir()
            (root/"one.py").write_text("def function(): pass")
        checkout.side_effect = fake
        r = self.job(self.client.post("/api/import",json={"repo":"user/project"}))
        self.assertEqual(self.client.get("/api/search?project="+r["project"]).json()["total"],1)
        self.assertEqual(self.client.get("/api/search").json()["total"],2)
        self.assertEqual(self.client.post("/api/import",json={"repo":"bad"}).status_code,400)
        self.assertEqual(self.client.post("/api/import",json={"repo":"a/b"},headers={"Origin":"https://example.org"}).status_code,403)
