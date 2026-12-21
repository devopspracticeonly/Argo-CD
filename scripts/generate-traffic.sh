#!/usr/bin/env bash
set -euo pipefail
url="http://127.0.0.1:${PORT:-8085}/productpage"
count="${1:-60}"
[[ "$count" =~ ^[1-9][0-9]*$ ]] && (( count <= 1000 )) || { echo "Choose request count 1–1000"; exit 1; }
for ((i=1;i<=count;i++)); do
  code="$(curl -sS --max-time 10 -o /dev/null -w '%{http_code}' "$url")" || code=000
  printf '%s request=%s http=%s\n' "$(date '+%H:%M:%S')" "$i" "$code"
  sleep 1
done
