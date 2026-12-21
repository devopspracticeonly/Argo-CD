#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
check
owned
[[ "${1:-}" == --yes ]] || { echo "Uninstalls lab gateway only. Use --yes after removing app resources via Argo CD."; exit 1; }
if h status bookinfo-ingress -n "$NS" >/dev/null 2>&1; then
  h uninstall bookinfo-ingress -n "$NS" --wait
fi
echo "Namespace, mesh CRDs, Istiod and all unrelated applications are retained."
