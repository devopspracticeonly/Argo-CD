#!/usr/bin/env bash
set -u
url="${1:-http://127.0.0.1:18023/checkout}"
count="${2:-120}"
delay="${3:-1}"
command -v curl >/dev/null || { echo "curl is required"; exit 1; }
[[ "$count" =~ ^[1-9][0-9]*$ ]] || { echo "count must be a positive integer"; exit 1; }
for ((i=1; i<=count; i++)); do
  result=$(curl --silent --show-error --max-time 5 --output /dev/null --write-out '%{http_code} %{time_total}' -X POST -H 'Content-Type: application/json' --data '{}' "$url") || result="transport_error"
  printf '%s request=%s status_latency=%s\n' "$(date -Iseconds)" "$i" "$result"
  sleep "$delay"
done
