import json
import os
import threading
import time
import urllib.request
import urllib.error
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

COMPONENT = os.environ.get("COMPONENT", "checkout")
PORT = int(os.environ.get("PORT", "8080"))
PAYMENT_URL = os.environ.get("PAYMENT_URL", "http://payment-api:8081/authorize")
ROUTE = "/checkout" if COMPONENT == "checkout" else "/authorize"
LAB = "inc-023"
BUCKETS = [0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2, 5]
LOCK = threading.Lock()
requests = Counter({200: 0, 503: 0})
duration_buckets = Counter({b: 0 for b in BUCKETS})
duration_sum = 0.0
duration_count = 0
dependency = Counter({"success": 0, "failure": 0})

def metric_lines():
    tags = f'lab="{LAB}",component="{COMPONENT}"'
    route_tags = tags + f',route="{ROUTE}"'
    with LOCK:
        lines = [
            '# HELP sre_lab_process_healthy Process is serving metrics.',
            '# TYPE sre_lab_process_healthy gauge',
            f'sre_lab_process_healthy{{{tags}}} 1',
            '# HELP sre_lab_process_cpu_seconds_total Process CPU time in seconds.',
            '# TYPE sre_lab_process_cpu_seconds_total counter',
            f'sre_lab_process_cpu_seconds_total{{{tags}}} {time.process_time():.9f}',
            '# HELP sre_lab_http_requests_total Completed business HTTP requests.',
            '# TYPE sre_lab_http_requests_total counter',
        ]
        lines.extend(f'sre_lab_http_requests_total{{{route_tags},status="{code}"}} {n}' for code,n in sorted(requests.items()))
        lines += ['# HELP sre_lab_http_request_duration_seconds Business request duration.',
                  '# TYPE sre_lab_http_request_duration_seconds histogram']
        for b in BUCKETS:
            lines.append(f'sre_lab_http_request_duration_seconds_bucket{{{route_tags},le="{b:g}"}} {duration_buckets[b]}')
        lines += [f'sre_lab_http_request_duration_seconds_bucket{{{route_tags},le="+Inf"}} {duration_count}',
                  f'sre_lab_http_request_duration_seconds_sum{{{route_tags}}} {duration_sum:.9f}',
                  f'sre_lab_http_request_duration_seconds_count{{{route_tags}}} {duration_count}']
        if COMPONENT == "checkout":
            lines += ['# HELP sre_lab_dependency_requests_total Payment dependency calls.',
                      '# TYPE sre_lab_dependency_requests_total counter']
            lines.extend(f'sre_lab_dependency_requests_total{{{tags},dependency="payment",outcome="{result}"}} {n}'
                         for result,n in sorted(dependency.items()))
    return ("\n".join(lines) + "\n").encode()

class Handler(BaseHTTPRequestHandler):
    def send_body(self, status, body, content_type="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ("/healthz", "/readyz"):
            self.send_body(200, {"status": "ok", "component": COMPONENT})
        elif self.path == "/metrics":
            self.send_body(200, metric_lines(), "text/plain; version=0.0.4; charset=utf-8")
        else:
            self.send_body(404, {"error": "not_found"})

    def do_POST(self):
        global duration_count, duration_sum
        if self.path != ROUTE:
            self.send_body(404, {"error": "not_found"})
            return
        length = int(self.headers.get("Content-Length", "0"))
        if length:
            self.rfile.read(length)
        start = time.monotonic()
        status = 200
        outcome = None
        if COMPONENT == "checkout":
            try:
                req = urllib.request.Request(PAYMENT_URL, data=b"{}", method="POST",
                                             headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=2) as response:
                    answer = json.load(response)
                    if response.status != 200 or not answer.get("authorized"):
                        raise RuntimeError("payment authorization unsuccessful")
                outcome = "success"
                body = {"status": "completed", "transaction": "simulated"}
            except (OSError, ValueError, RuntimeError, urllib.error.URLError) as exc:
                outcome = "failure"
                status = 503
                body = {"status": "unavailable", "message": "Checkout temporarily unavailable"}
                print(f"component=checkout event=dependency_failure error={exc!s}", flush=True)
        else:
            body = {"authorized": True, "transaction": "simulated"}
        elapsed = time.monotonic() - start
        with LOCK:
            requests[status] += 1
            duration_sum += elapsed
            duration_count += 1
            for b in BUCKETS:
                if elapsed <= b:
                    duration_buckets[b] += 1
            if outcome:
                dependency[outcome] += 1
        self.send_body(status, body)

if __name__ == "__main__":
    print(f"component={COMPONENT} listening={PORT}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
