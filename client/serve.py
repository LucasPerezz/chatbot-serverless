import json
import http.server
import urllib.request
import urllib.error
import os

RIE_URL = "http://localhost:9000/2015-03-31/functions/function/invocations"
PORT = 8090


class Handler(http.server.SimpleHTTPRequestHandler):
    def _cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors_headers()
        self.end_headers()

    def do_POST(self):
        if self.path != "/api/chat":
            self.send_response(404)
            self.end_headers()
            return

        length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(length)

        event = json.dumps({"body": raw_body.decode("utf-8")}).encode("utf-8")
        req = urllib.request.Request(
            RIE_URL, data=event, method="POST",
            headers={"Content-Type": "application/json"},
        )

        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                lambda_response = json.loads(resp.read())
        except urllib.error.URLError as e:
            self.send_response(502)
            self._cors_headers()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({
                "error": f"No se pudo contactar al contenedor en {RIE_URL}: {e.reason}"
            }).encode("utf-8"))
            return

        status = lambda_response.get("statusCode", 500)
        body = lambda_response.get("body", "{}")

        self.send_response(status)
        self._cors_headers()
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body.encode("utf-8"))

    def log_message(self, format, *args):
        print("[client-server]", format % args)


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    print(f"Cliente en http://localhost:{PORT}/  (proxy -> {RIE_URL})")
    http.server.HTTPServer(("", PORT), Handler).serve_forever()
