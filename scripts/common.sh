#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CTX="${KUBE_CONTEXT:-kind-dev-cluster}"
NS=istio-bookinfo
VERSION="${ISTIO_VERSION:-1.32.2}"
k() { kubectl --context "$CTX" "$@"; }
h() { helm --kube-context "$CTX" "$@"; }
check() {
  command -v kubectl >/dev/null || { echo "kubectl required"; exit 1; }
  [[ "$CTX" == kind-* && "$(kubectl config current-context)" == "$CTX" ]] || { echo "Select the intended Kind context: $CTX"; exit 1; }
  k get nodes
}
owned() {
  [[ "$(k get ns "$NS" -o 'jsonpath={.metadata.labels.bookinfo-lab}' 2>/dev/null)" == true ]] || { echo "Unowned or missing namespace $NS; stopping."; exit 1; }
}
