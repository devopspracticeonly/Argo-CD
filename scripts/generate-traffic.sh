#!/usr/bin/env bash
for i in {1..30}; do
  for port in 18110 18111; do
    curl -sS --max-time 3 -o /dev/null -w "port=$port HTTP=%{http_code} time=%{time_total}\n" "http://127.0.0.1:$port/" || true
  done
  sleep 1
done
