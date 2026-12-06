"""The simplifier comparison page, on this Mac only (127.0.0.1). Read-only.

    python3 scripts/compare_page/server.py [--port 8092]      # or: just compare-page

It serves the page (scripts/compare_page/index.html), the gallery's variants sidebar and style kit, and what the
comparison wrote to evidence/simplify/ (manifest.json, the models' GLBs, the sheets). Nothing else in the repo is
reachable: a request is answered only from those places, and only for those kinds of file.
"""
import argparse
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
DATA = os.path.join(REPO, "evidence", "simplify")
GALLERY_FILES = {"variants.js", "variants.css", "vendor/b28-clay.css"}
KINDS = {".glb": "model/gltf-binary", ".json": "application/json", ".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp",
         ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".html": "text/html; charset=utf-8"}

ap = argparse.ArgumentParser()
ap.add_argument("--port", type=int, default=8092)
ap.add_argument("--data", default=DATA, help="where the comparison's results are (default evidence/simplify)")
opts = ap.parse_args()
DATA = os.path.abspath(opts.data)


class Handler(BaseHTTPRequestHandler):
    server_version = "compare"

    def log_message(self, fmt, *args):
        pass

    def answer(self, path):
        kind = KINDS.get(os.path.splitext(path)[1].lower())
        if not kind or not os.path.isfile(path):
            return self.missing()
        with open(path, "rb") as f:
            body = f.read()
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store" if path.endswith(".json") or path.endswith(".html") else "max-age=60")
        self.end_headers()
        self.wfile.write(body)

    def missing(self):
        self.send_response(404)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        path = self.path.split("?")[0].split("#")[0]
        if path in ("/", "/index.html"):
            return self.answer(os.path.join(HERE, "index.html"))
        if path.startswith("/gallery/") and path[len("/gallery/"):] in GALLERY_FILES:
            return self.answer(os.path.join(REPO, "gallery", path[len("/gallery/"):]))
        if path.startswith("/data/"):
            rel = path[len("/data/"):]
            # plain names only: no "..", no hidden files. (A model may be a link to an original elsewhere: the link
            # itself has to be in evidence/simplify, which this checks, and then it is followed.)
            if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*(/[A-Za-z0-9_][A-Za-z0-9_.-]*)*", rel) or ".." in rel:
                return self.missing()
            return self.answer(os.path.join(DATA, rel))
        return self.missing()


print("COMPARE page on http://127.0.0.1:%d/" % opts.port, flush=True)
ThreadingHTTPServer(("127.0.0.1", opts.port), Handler).serve_forever()
