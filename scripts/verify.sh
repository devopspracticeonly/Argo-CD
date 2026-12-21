#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
check
owned
k get pods,svc -n "$NS" -o wide
k get gateway.networking.istio.io,virtualservice,destinationrule -n "$NS"
k get endpointslices -n "$NS"
k get pods -n "$NS" -l lab-gateway=gitops-bookinfo
pods="$(k get pods -n "$NS" -l practice-lab=istio-bookinfo -o name)"
[[ -n "$pods" ]] || { echo "No lab pods"; exit 1; }
while IFS= read -r pod; do
  names="$(k get "$pod" -n "$NS" -o 'jsonpath={.spec.containers[*].name} {.spec.initContainers[*].name}')"
  [[ "$names" == *istio-proxy* ]] || { echo "Missing sidecar: $pod"; exit 1; }
  k wait --for=condition=Ready "$pod" -n "$NS" --timeout=300s
done <<< "$pods"
echo "Sidecar and readiness checks completed. Test via local tunnel."
