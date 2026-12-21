#!/usr/bin/env bash
# This is the one explicitly opt-in cluster-wide step.
source "$(dirname "$0")/common.sh"
check
command -v helm >/dev/null || { echo "helm required"; exit 1; }
if k get deployment istiod -n istio-system >/dev/null 2>&1; then
  k rollout status deployment/istiod -n istio-system --timeout=300s
  echo "Using existing default Istio control plane. No changes."
  exit 0
fi
if k get crd virtualservices.networking.istio.io >/dev/null 2>&1 || k get ns istio-system >/dev/null 2>&1; then
  echo "Partial or existing non-default Istio setup detected; stop and inspect."
  exit 1
fi
[[ "${1:-}" == --install-mesh ]] || { echo "No Istio found. Installing CRDs and Istiod affects cluster-wide configuration. Rerun with --install-mesh only if you approve."; exit 1; }
helm repo add istio https://blob.istio.io/istio-release/charts --force-update
helm repo update istio
h install istio-base istio/base -n istio-system --create-namespace --version "$VERSION" --set defaultRevision=default --wait --timeout 5m
h install istiod istio/istiod -n istio-system --version "$VERSION" -f "$ROOT/istio-installation/istiod-values.yaml" --wait --timeout 8m
