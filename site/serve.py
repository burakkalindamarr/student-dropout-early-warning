"""Akademik İçgörü sitesini yerelde çalıştırır: sayfa dosyaları + /api/schema ve /api/predict.

Kullanım (depo kökünden):
    python site/serve.py            # http://127.0.0.1:8000
    python site/serve.py 8080       # başka bir port
"""
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "server"))
import api  # noqa: E402

SITE = Path(__file__).resolve().parent
STATIC = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/base.css": ("base.css", "text/css; charset=utf-8"),
    "/research.css": ("research.css", "text/css; charset=utf-8"),
    "/academic.css": ("academic.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "application/javascript; charset=utf-8"),
    "/research.js": ("research.js", "application/javascript; charset=utf-8"),
    "/academic.js": ("academic.js", "application/javascript; charset=utf-8"),
    "/variable-analysis.json": ("variable-analysis.json", "application/json; charset=utf-8"),
    "/shap_kayit_ortalama.csv": ("shap_kayit_ortalama.csv", "text/csv; charset=utf-8"),
}
MAX_BODY = 1024 * 1024
SECURITY = {"Referrer-Policy": "no-referrer", "X-Content-Type-Options": "nosniff"}


class Handler(BaseHTTPRequestHandler):
    server_version = "AkademikIcgoru"
    sys_version = ""

    def _send(self, status, body, content_type, extra=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        for k, v in {**SECURITY, **(extra or {})}.items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _api(self, body=b""):
        status, data = api.handle(self.command, self.path.split("?")[0], body)
        self._send(status, api.dumps(data), "application/json; charset=utf-8", {"Cache-Control": "no-store"})

    def do_GET(self):
        path = self.path.split("?")[0]
        if path.startswith("/api/"):
            return self._api()
        if path in STATIC:
            name, ctype = STATIC[path]
            return self._send(200, (SITE / name).read_bytes(), ctype)
        self._send(404, "Sayfa bulunamadı.".encode("utf-8"), "text/plain; charset=utf-8")

    do_HEAD = do_GET

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            return self._send(413, api.dumps({"detail": "İstek çok büyük."}), "application/json; charset=utf-8")
        body = self.rfile.read(length)
        if self.path.split("?")[0].startswith("/api/"):
            return self._api(body)
        self._send(405, b"", "text/plain; charset=utf-8")


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"Akademik İçgörü: http://127.0.0.1:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
