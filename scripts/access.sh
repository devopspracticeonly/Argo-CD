#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
check
owned
echo "Open http://localhost:${PORT:-8085}/productpage"
k port-forward -n "$NS" svc/bookinfo-ingress "${PORT:-8085}:80" --address 127.0.0.1
