import argparse
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from .index import scan
from .history import changes, history
from .explore import impact
from .retrieval import Search
from .gemini import answer, context, citation_status


class Handler(BaseHTTPRequestHandler):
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
        if url.path == "/changes":
            base = "HEAD~1" if parse_qs(url.query).get("previous") == ["1"] else "HEAD"
            return self.send(changes(self.server.root, self.server.items, base))
        if url.path != "/search":
            return self.send({},404)
        params = parse_qs(url.query)
        q = params.get("q",[""])[0][:500]
        items = self.server.items
        names = self.server.search(q)
        name = params.get("name",[""])[0]
        if name not in items:
            name = names[0] if names else None
        log = history(self.server.root, items[name].file) if name and hasattr(self.server, "root") else []
        self.send(dict(mode=self.server.search.mode, history=log, total=len(items), skipped=self.server.skipped, results=names[:100],
                       selected=vars(items[name]) if name else None,
                       impact=list(impact(items,name)), evidence=context(items,names) if q.strip() else "",
                       ready=bool(os.getenv("GEMINI_API_KEY") and os.getenv("GEMINI_MODEL"))))

    def do_POST(self):
        if (not self.allowed() or self.headers.get("Origin") != "http://"+self.server.host
                or self.path != "/ask" or self.headers.get("Content-Type") != "application/json"):
            return self.send({},403)
        try:
            size = int(self.headers.get("Content-Length",0))
            if not 0 < size <= 8192:
                return self.send({},400)
            q = json.loads(self.rfile.read(size))["q"]
            if not isinstance(q,str) or not q.strip() or len(q)>500:
                return self.send({},400)
            items = self.server.items
            sources = self.server.search(q)[:4]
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
