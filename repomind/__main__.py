import argparse
import json
import os
import subprocess
import tempfile
import threading
import secrets
from types import SimpleNamespace
from .import_repo import clone_command
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from .index import scan
from .history import changes, history
from .explore import impact
from .retrieval import Search
from .gemini import answer, context, citation_status


class Handler(BaseHTTPRequestHandler):
    def project(self, key):
        return self.server.projects.get(key) if key else self.server

    def import_project(self, repo):
        if not isinstance(repo, str) or not repo.strip():
            return self.send({"error":"Paste a GitHub repository URL."},400)
        if not self.server.import_lock.acquire(blocking=False):
            return self.send({"error":"Another import is running. Try again shortly."},409)
        folder = None
        try:
            clone_command(repo.strip(),Path(tempfile.gettempdir())/secrets.token_hex(12))
            folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
            root = Path(folder.name) / "source"
            cmd = clone_command(repo.strip(), root)
            label = cmd[-2].removeprefix("https://github.com/").removesuffix(".git")
            env = {k:v for k,v in os.environ.items() if not k.startswith("GEMINI_")}
            env.update(GIT_TERMINAL_PROMPT="0", GIT_LFS_SKIP_SMUDGE="1")
            subprocess.run(cmd, check=True, timeout=120, capture_output=True, env=env)
            items, skipped = scan(root)
            if not items:
                return self.send({"error":"No Python functions or classes found in this repository."},422)
            search = Search(items, self.server.hybrid and len(items)<=2000)
            key = secrets.token_hex(16)
            projects = self.server.projects
            projects[key] = SimpleNamespace(root=root, folder=folder, items=items,
                                            skipped=skipped, search=search, label=label)
            folder = None
            if len(projects)>3:
                projects.pop(next(iter(projects)))
            self.send({"project":key, "label":label})
        except ValueError:
            self.send({"error":"Use https://github.com/owner/repository without a branch or file path."},400)
        except subprocess.TimeoutExpired:
            self.send({"error":"Import timed out after two minutes. Try a smaller repository."},504)
        except (OSError, subprocess.SubprocessError):
            self.send({"error":"Could not download this repository. Check the URL, Git access and connection."},502)
        finally:
            self.server.import_lock.release()
            if folder:
                folder.cleanup()

    def log_message(self, *args):
        pass

    def send(self, value, status=200):
        html = isinstance(value, bytes)
        data = value if html else json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", ("text/html" if html else "application/json")+"; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def allowed(self):
        return self.headers.get("Host") == self.server.host

    def do_GET(self):
        if not self.allowed():
            return self.send({},403)
        url = urlsplit(self.path)
        if url.path == "/":
            return self.send(Path(__file__).with_name("app.html").read_bytes())
        params = parse_qs(url.query)
        project = self.project(params.get("project",[""])[0])
        if project is None:
            return self.send({"error":"Repository expired. Import it again."},404)
        if url.path == "/changes":
            base = "HEAD~1" if parse_qs(url.query).get("previous") == ["1"] else "HEAD"
            return self.send(changes(project.root, project.items, base))
        if url.path != "/search":
            return self.send({},404)
        q = params.get("q",[""])[0][:500]
        items = project.items
        names = project.search(q)
        name = params.get("name",[""])[0]
        if name not in items:
            name = names[0] if names else None
        log = history(project.root, items[name].file) if name else []
        self.send(dict(label=getattr(project,"label",project.root.name if isinstance(project.root,Path) else str(project.root)),
                       mode=project.search.mode, history=log, total=len(items), skipped=project.skipped, results=names[:100],
                       selected=vars(items[name]) if name else None,
                       impact=list(impact(items,name)), evidence=context(items,names) if q.strip() else "",
                       ready=bool(os.getenv("GEMINI_API_KEY") and os.getenv("GEMINI_MODEL"))))

    def do_POST(self):
        if (not self.allowed() or self.headers.get("Origin") != "http://"+self.server.host
                or self.path not in ("/ask","/import") or self.headers.get("Content-Type") != "application/json"):
            return self.send({},403)
        try:
            size = int(self.headers.get("Content-Length",0))
            if not 0 < size <= 8192:
                return self.send({},400)
            body = json.loads(self.rfile.read(size))
            if not isinstance(body,dict):
                return self.send({},400)
            if self.path == "/import":
                return self.import_project(body.get("repo"))
            project = self.project(body.get("project"))
            if project is None:
                return self.send(dict(answer="Repository expired. Import it again."),404)
            q = body["q"]
            if not isinstance(q,str) or not q.strip() or len(q)>500:
                return self.send({},400)
            items = project.items
            sources = project.search(q)[:4]
            evidence = context(items,sources)
            if not evidence:
                return self.send({},400)
            text = answer(q,evidence)
            self.send(dict(answer=text, citations=citation_status(text,len(sources))))
        except (OSError, KeyError, IndexError, TypeError, ValueError):
            self.send(dict(answer="Gemini unavailable. Check model, key, quota and network."),502)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("root", nargs="?", default="demo")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--hybrid", action="store_true", help="Enable local LSA with NumPy")
    args = parser.parse_args()
    if not Path(args.root).is_dir():
        parser.error("Choose a project directory")
    bind = "0.0.0.0" if os.getenv("REPOMIND_CONTAINER") == "1" else "127.0.0.1"
    with ThreadingHTTPServer((bind,args.port),Handler) as server:
        server.root = Path(args.root).resolve()
        server.projects = {}
        server.hybrid = args.hybrid
        server.import_lock = threading.Lock()
        server.items, server.skipped = scan(args.root)
        try:
            server.search = Search(server.items,args.hybrid)
        except ImportError:
            parser.error("Install requirements-hybrid.txt before using --hybrid")
        except ValueError as exc:
            parser.error(str(exc))
        server.host = f"127.0.0.1:{server.server_port}"
        print(f"http://{server.host} | {len(server.items)} symbols",flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
