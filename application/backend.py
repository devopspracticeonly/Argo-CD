import json, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROLE = os.getenv("ROLE", "catalog")

class Handler(BaseHTTPRequestHandler):
    def reply(self, status, payload):
        data = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        if self.path == "/health":
            return self.reply(200, {"status":"ok","component":ROLE})
        if ROLE == "catalog" and self.path == "/catalog":
            return self.reply(200, {"products":[{"sku":"BOOK-01","name":"Notebook","price":150,"currency":"INR"}]})
        self.reply(404, {"error":"not_found"})
    def do_POST(self):
        if ROLE != "checkout" or self.path != "/checkout":
            return self.reply(404, {"error":"not_found"})
        try:
            length = int(self.headers.get("Content-Length","0"))
            if not 0 < length <= 65536: raise ValueError()
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload,dict) or payload.get("sku") != "BOOK-01" or type(payload.get("quantity")) is not int or not 1 <= payload["quantity"] <= 10:
                raise ValueError()
        except (ValueError,TypeError):
            return self.reply(400, {"error":"invalid_cart"})
        print(json.dumps({"request_id":self.headers.get("X-Request-ID"),"event":"checkout_completed"}),flush=True)
        self.reply(200,{"status":"completed","sku":payload["sku"],"quantity":payload["quantity"],"simulation":True})

if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0",int(os.getenv("PORT","8080"))),Handler).serve_forever()
