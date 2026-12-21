#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
check
command -v helm >/dev/null || { echo "helm required"; exit 1; }
k rollout status deployment/istiod -n istio-system --timeout=300s
image="$(k get deployment istiod -n istio-system -o 'jsonpath={.spec.template.spec.containers[?(@.name=="discovery")].image}')"
mesh_version="${image##*:}"
[[ "$mesh_version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "Cannot infer Istio chart version. Stop."; exit 1; }
if k get ns "$NS" >/dev/null 2>&1; then
  owned
else
  k apply -f "$ROOT/k8s/01-namespace.yaml"
fi
helm repo add istio https://blob.istio.io/istio-release/charts --force-update
helm repo update istio
h upgrade --install bookinfo-ingress istio/gateway -n "$NS" --version "$mesh_version" -f "$ROOT/istio-installation/gateway-values.yaml" --wait --timeout 8m
