#!/usr/bin/env python3
"""Serve the stage deck without the backend, at the backend's own URLs, on 127.0.0.1 only.

    /static/...    -> hemy/src/web/...     (the deck at /static/stage/, Hemy's art at /static/shared/)
    /api/health    -> 200 {"ok": false, "mode": "static"}: the deck learns at once that there is no backend, without
                      a 404 in the browser console
    /api/...       -> 404 (the deck asks nothing else when there is no backend)
    /              -> 302 to /static/stage/

Usage: pitch/tools/stage_server.py [port]      default 8047. Ctrl+C stops it.
"""
import http.server
import json
import os
import sys
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(os.path.dirname(os.path.dirname(HERE)), "src", "web")


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=WEB, **k)

    def log_message(self, fmt, *args):
        if os.environ.get("STAGE_LOG"):
            super().log_message(fmt, *args)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def _json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urllib.parse.urlsplit(self.path).path
        if path in ("/", ""):
            self.send_response(302)
            self.send_header("Location", "/static/stage/")
            self.end_headers()
            return
        if path == "/api/health":
            return self._json(200, {"ok": False, "mode": "static", "note": "stage server: no backend, the deck plays its recordings"})
        if path.startswith("/api/"):
            return self._json(404, {"ok": False, "message": "no backend"})
        if not path.startswith("/static/"):
            self.send_error(404)
            return
        rest = self.path[len("/static"):]
        self.path = rest
        return super().do_GET()

    def do_HEAD(self):
        return self.do_GET()


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8047
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print("Stage deck, no backend: http://127.0.0.1:%d/static/stage/   (presenter view: press N; print: ?print=1)" % port, flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
