"""Локальний вебінтерфейс. Дані справи обробляються в пам'яті і не зберігаються."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .engine import CATALOGUE, STATUS_UK, InputError, assess

PAGE = (Path(__file__).parent / "web.html").read_text(encoding="utf-8")
LIMIT = 1_000_000


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        raw = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", f"{ctype}; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path == "/":
            self._send(200, PAGE, "text/html")
        elif self.path == "/api/criteria":
            self._send(200, json.dumps({**CATALOGUE, "status": STATUS_UK}, ensure_ascii=False))
        else:
            self._send(404, '{"error":"Не знайдено"}')

    def do_POST(self):
        if self.path != "/api/assess":
            return self._send(404, '{"error":"Не знайдено"}')
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= LIMIT:
                raise InputError("Неприпустимий розмір запиту")
            result = assess(json.loads(self.rfile.read(size)))
        except (ValueError, UnicodeDecodeError) as exc:
            return self._send(400, json.dumps({"error": str(exc)}, ensure_ascii=False))
        self._send(200, json.dumps(result, ensure_ascii=False))

    def log_message(self, *args):
        pass  # дані справ не потрапляють до журналу


def serve(port=8000):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Радник працює: http://127.0.0.1:{server.server_port} (Ctrl+C, щоб зупинити)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
