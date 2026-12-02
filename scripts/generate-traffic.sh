#!/usr/bin/env bash
for i in {1..20}; do curl -sS --max-time 10 -o /dev/null -w "HTTP %{http_code} time=%{time_total}s\n" http://127.0.0.1:18091/checkout; sleep 1; done
