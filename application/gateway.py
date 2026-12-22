import collections, http.client, json, os, socket, threading, time, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

NS = os.getenv("POD_NAMESPACE", "inc-api-001")
ROUTES = {
    ("GET", "/api/v1/catalog"): ("catalog", os.getenv("CATALOG_HOST", "catalog"), "/catalog"),
    ("POST", "/api/v1/checkout"): ("checkout", os.getenv("CHECKOUT_HOST", "checkout"), "/checkout"),
}
BUCKETS = (0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2, 3, 5, 10)
lock = threading.Lock()
requests = collections.Counter()
latency_count = collections.Counter()
latency_sum = collections.Counter()
hist = collections.Counter()
failures = collections.Counter()
for route in ("catalog", "checkout"):
    for code in (200, 400, 405, 500, 502, 504):
        requests[route, code] = 0
    for reason in ("timeout", "connection", "http_error"):
        failures[route, reason] = 0
    latency_count[route] = latency_sum[route] = 0
    for b in BUCKETS: hist[route, b] = 0

def label(route, **kwargs):
    return ",".join(f'{k}="{v}"' for k, v in dict(namespace=NS, route=route, **kwargs).items())

def metrics():
    lines = ["# TYPE lab_gateway_http_requests_total counter"]
    with lock:
        for (route, code), n in sorted(requests.items()):
            lines.append(f'lab_gateway_http_requests_total{{{label(route,code=code)}}} {n}')
        lines.append("# TYPE lab_gateway_dependency_failures_total counter")
        for (route, reason), n in sorted(failures.items()):
            lines.append(f'lab_gateway_dependency_failures_total{{{label(route,reason=reason)}}} {n}')
        lines.append("# TYPE lab_gateway_request_duration_seconds histogram")
        for route in ("catalog", "checkout"):
            for b in BUCKETS:
                lines.append(f'lab_gateway_request_duration_seconds_bucket{{{label(route,le=b)}}} {hist[route,b]}')
            lines.append(f'lab_gateway_request_duration_seconds_bucket{{{label(route,le="+Inf")}}} {latency_count[route]}')
            lines.append(f'lab_gateway_request_duration_seconds_count{{{label(route)}}} {latency_count[route]}')
            lines.append(f'lab_gateway_request_duration_seconds_sum{{{label(route)}}} {latency_sum[route]}')
    return ("\n".join(lines) + "\n").encode()

class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body, rid=None, ctype="application/json"):
        if not isinstance(body, bytes): body = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        if rid: self.send_header("X-Request-ID", rid)
        self.end_headers()
        try: self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError): pass

    def do_GET(self): self.handle_request()
    def do_POST(self): self.handle_request()

    def handle_request(self):
        path = self.path.split("?", 1)[0]
        if self.command == "GET" and path == "/health":
            return self.reply(200, {"status":"ok","component":"gateway"})
        if self.command == "GET" and path == "/metrics":
            return self.reply(200,metrics(),ctype="text/plain; version=0.0.4; charset=utf-8")
        target = ROUTES.get((self.command,path))
        if not target:
            return self.reply(405 if any(p == path for _,p in ROUTES) else 404, {"error":"route_not_found_or_method_not_allowed"})
        route, host, upstream_path = target
        rid = str(uuid.uuid4())
        start = time.monotonic()
        code, reason = 500, None
        conn = None
        try:
            length = int(self.headers.get("Content-Length","0"))
            if not 0 <= length <= 65536: raise ValueError("invalid request length")
            body = self.rfile.read(length) if length else None
            conn = http.client.HTTPConnection(host, int(os.getenv("UPSTREAM_PORT","8080")), timeout=2)
            conn.request(self.command,upstream_path,body=body,headers={"X-Request-ID":rid,"Content-Type":"application/json"})
            resp = conn.getresponse()
            code, result = resp.status, resp.read()
            if code >= 500: reason = "http_error"
        except ValueError:
            code,result = 400,b'{"error":"invalid_request"}'
        except (TimeoutError, socket.timeout):
            code,result,reason = 504,b'{"error":"upstream_timeout"}',"timeout"
        except (OSError,http.client.HTTPException):
            code,result,reason = 502,b'{"error":"upstream_unavailable"}',"connection"
        finally:
            if conn: conn.close()
        duration = time.monotonic()-start
        with lock:
            requests[route,code] += 1
            latency_count[route] += 1
            latency_sum[route] += duration
            for b in BUCKETS:
                if duration <= b: hist[route,b] += 1
            if reason: failures[route,reason] += 1
        print(json.dumps({"request_id":rid,"route":route,"status":code,"duration_ms":round(duration*1000),"error":reason}),flush=True)
        self.reply(code,result,rid)

if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0",int(os.getenv("PORT","8080"))),Handler).serve_forever()
