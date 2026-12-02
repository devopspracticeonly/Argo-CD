#!/usr/bin/env bash
for i in {1..30}; do
 curl --max-time 8 -sS -o /dev/null -w "HTTP %{http_code} time %{time_total}s\n" http://localhost:18100/checkout
 sleep 1
done
