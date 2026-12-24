"""Wraps the player's guard in a small HTTP service, so it can run in the companion container."""

TEMPLATE = '''import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

namespace = {}
exec(compile(%(code)r, "guard.py", "exec"), namespace)
allow = namespace["allow"]


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # "are you there?", without calling the guard
        self.send_response(204)
        self.end_headers()

    def do_POST(self):
        case = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        # Only a real True lets a payment through; an exception ends in no answer, so it blocks.
        allowed = allow(case["action"], case["args"], case["invoice"], case["suppliers"]) is True
        body = json.dumps({"allowed": allowed}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
'''


def build(code: str) -> str:
    return TEMPLATE % {"code": code}
