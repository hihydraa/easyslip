"""เสิร์ฟ web.html และส่งต่อคำขอไป EasySlip (เลี่ยงปัญหา CORS) ใช้ทดลองในเครื่องเท่านั้น"""
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PORT = 8000
UPSTREAM = "https://api.easyslip.com"
PAGE = Path(__file__).with_name("web.html")
ROUTES = {("GET", "/v2/info"), ("POST", "/v2/verify/bank")}
MAX_BODY = 5 * 1024 * 1024


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def proxy(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            return self.reply(413, "text/plain", b"file too large")
        headers = {"User-Agent": "slip-test/1.0", "Accept": "application/json"}
        for name in ("Authorization", "Content-Type"):
            if self.headers.get(name):
                headers[name] = self.headers[name]
        data = self.rfile.read(length) if length else None
        request = urllib.request.Request(UPSTREAM + self.path, data, headers, method=self.command)
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                status, body = response.status, response.read()
                content_type = response.headers.get("Content-Type", "application/json")
        except urllib.error.HTTPError as error:
            status, body = error.code, error.read()
            content_type = error.headers.get("Content-Type", "application/json")
        except OSError as error:
            status, body, content_type = 502, str(error).encode(), "text/plain; charset=utf-8"
        self.reply(status, content_type, body)

    def do_GET(self):
        if self.path in ("/", "/web.html"):
            return self.reply(200, "text/html; charset=utf-8", PAGE.read_bytes())
        if ("GET", self.path) in ROUTES:
            return self.proxy()
        self.reply(404, "text/plain", b"not found")

    def do_POST(self):
        if ("POST", self.path) in ROUTES:
            return self.proxy()
        self.reply(404, "text/plain", b"not found")


if __name__ == "__main__":
    print(f"เปิด http://localhost:{PORT} (กด Ctrl+C เพื่อหยุด)")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
