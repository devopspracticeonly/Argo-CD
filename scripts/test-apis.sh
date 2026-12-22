#!/usr/bin/env bash
set -euo pipefail
BASE="${BASE_URL:-http://127.0.0.1:18080}"
command -v curl > /dev/null || { echo "curl not found"; exit 1; }
for route in users orders payments; do
  printf '\n=== GET /%s ===\n' "$route"
  curl --fail-with-body --silent --show-error --max-time 10 --include "$BASE/$route"
  printf '\n'
done
echo "All three routes returned successful HTTP responses."
