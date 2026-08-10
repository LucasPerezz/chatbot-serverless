import json
import http.server
import urllib.request
import urllib.error
import urllib.parse
import os

CHAT_RIE_URL = "http://localhost:9000/2015-03-31/functions/function/invocations"
HISTORY_RIE_URL = "http://localhost:9001/2015-03-31/functions/function/invocations"
PORT = 8090


class Handler(http.server.SimpleHTTPRequestHandler):
    def _cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _send_json(self, status, body):
        self.send_response(status)
        self._cors_headers()
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body.encode("utf-8"))

    def _invoke(self, rie_url, event):
        """Invoca un contenedor RIE y devuelve (status, body) ya listos para el cliente."""
        payload = json.dumps(event).encode("utf-8")
        req = urllib.request.Request(
            rie_url, data=payload, method="POST",
            headers={"Content-Type": "application/json"},
        )

        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                lambda_response = json.loads(resp.read())
        except urllib.error.URLError as e:
            return 502, json.dumps({
                "error": f"No se pudo contactar al contenedor en {rie_url}: {e.reason}"
            })

        return lambda_response.get("statusCode", 500), lambda_response.get("body", "{}")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors_headers()
        self.end_headers()

    def do_GET(self):
        # /api/chat/<session_id> -> historial. El resto sigue siendo estático (index.html).
        prefix = "/api/chat/"
        if not self.path.startswith(prefix):
            super().do_GET()
            return

        session_id = urllib.parse.unquote(self.path[len(prefix):])
        status, body = self._invoke(
            HISTORY_RIE_URL, {"pathParameters": {"session_id": session_id}}
        )
        self._send_json(status, body)

    def do_POST(self):
        if self.path != "/api/chat":
            self.send_response(404)
            self.end_headers()
            return

        length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(length)

        status, body = self._invoke(CHAT_RIE_URL, {"body": raw_body.decode("utf-8")})
        self._send_json(status, body)

    def log_message(self, format, *args):
        print("[client-server]", format % args)


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    print(
        f"Cliente en http://localhost:{PORT}/  "
        f"(chat -> {CHAT_RIE_URL}, historial -> {HISTORY_RIE_URL})"
    )
    http.server.HTTPServer(("", PORT), Handler).serve_forever()
