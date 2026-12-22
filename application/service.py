"""Small in-memory, read-only APIs for Kong routing practice (no real data)."""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

ROLE = os.environ["SERVICE_ROLE"]
DATA = {
    "users": [{"id": 101, "name": "Demo User"}],
    "orders": [{"id": "ORD-001", "user_id": 101, "status": "confirmed"}],
    "payments": [{"id": "PAY-001", "order_id": "ORD-001", "amount": 500, "currency": "INR", "status": "simulated_paid"}],
}
if ROLE not in DATA:
    raise RuntimeError("Unknown service role")

class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, payload):
        body = json.dumps(payload, separators=(",", ":")).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlsplit(self.path).path.rstrip("/") or "/"
        if path == "/health":
            return self.send_json(200, {"status": "healthy", "service": ROLE})
        if path == f"/{ROLE}":
            return self.send_json(200, {"service": ROLE, "data": DATA[ROLE]})
        return self.send_json(404, {"error": "not_found", "service": ROLE})

if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(os.getenv("PORT", "8080"))), Handler).serve_forever()
