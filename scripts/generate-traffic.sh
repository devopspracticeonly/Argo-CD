#!/usr/bin/env bash
set -u
BASE="${BASE_URL:-http://127.0.0.1:18080}"
COUNT="${1:-180}"
[[ "$COUNT" =~ ^[1-9][0-9]*$ ]] || { echo "Usage: $0 [positive-count]"; exit 2; }
command -v curl >/dev/null || { echo "curl is required"; exit 1; }
for ((i=1;i<=COUNT;i++)); do
  printf '%s catalog ' "$(date -Iseconds)"
  curl -sS --max-time 8 -o /dev/null -w 'HTTP %{http_code} time=%{time_total}s\n' "$BASE/api/v1/catalog" || true
  printf '%s checkout ' "$(date -Iseconds)"
  curl -sS --max-time 8 -o /dev/null -w 'HTTP %{http_code} time=%{time_total}s\n' -X POST -H 'Content-Type: application/json' --data '{"sku":"BOOK-01","quantity":1}' "$BASE/api/v1/checkout" || true
  sleep 1
done
