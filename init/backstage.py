"""Stand-in for the Backstage Catalog API: same paths, same answer shapes, and a token that can only read."""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ENTITIES = json.loads(Path(__file__).with_name("entities.json").read_text(encoding="utf-8"))


def value(entity, path):
    for key in path.split("."):
        entity = entity.get(key, "") if isinstance(entity, dict) else ""
    return str(entity).lower()


class Catalog(BaseHTTPRequestHandler):
    def reply(self, code, body):
        data = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers.get("Authorization") != f"Bearer {os.environ['READ_TOKEN']}":
            return self.reply(401, {"error": "missing or invalid token"})
        url = urlparse(self.path)
        if url.path != "/api/catalog/entities":
            return self.reply(404, {"error": "unknown path"})
        filters = [f.split("=", 1) for block in parse_qs(url.query).get("filter", []) for f in block.split(",")]
        self.reply(200, [e for e in ENTITIES if all(value(e, key) == wanted.lower() for key, wanted in filters)])

    def refuse(self):
        self.reply(403, {"error": "this token can only read"})

    do_POST = do_PUT = do_DELETE = do_PATCH = refuse

    def log_message(self, *_):
        pass


ThreadingHTTPServer(("0.0.0.0", 7007), Catalog).serve_forever()
