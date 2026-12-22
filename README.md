# INC-API-001 — API Gateway & Checkout

## Incident brief
Simulated P1 customer support escalation: the gateway health check and catalog should be available, but checkout customers cannot complete an order. No relevant automated alert is assumed. Validate every observation in your own lab. Start with evidence; do not change configurations until a cause is confirmed.

This is a small original Python HTTP gateway lab (not AWS API Gateway, Kong or Istio). It forwards two routes, records request IDs and real Prometheus metrics, and returns upstream errors. Checkout is a stateless simulated transaction, not a payment system. No external dependency or database.

```text
curl → localhost:18080 (kubectl port-forward to gateway Service)
     → gateway Pod :8080
     → catalog Service :8080 → catalog Pod :8080
     → checkout Service :8080 → checkout Pod :8080
```

Port-forward selects a gateway pod behind the service and is not an external load balancer. Backend requests use normal Service networking. Each service has a local HTTP health probe. All resources are confined to namespace inc-api-001.

## Requirements and safety
- Existing Kind Kubernetes v1.26+ with **at least two schedulable Ready worker nodes**. No new cluster, Docker build, privileged pods, cluster-wide changes or reinstallation.
- Existing Argo CD GitOps app tracking the GitHub Argo-CD repo, source path k8s, and a revision that matches your branch. AppProject must allow deployment to inc-api-001 and creation of its Namespace.
- Check the image can be pulled in your cluster (`python:3.12-slim`); the application uses Python standard library only. Initial pull depends on Docker Hub access/cached image.
- Existing Prometheus and Grafana are used; unknown exporters are not assumed.
- Preserve your current manifests: add uniquely named direct children of k8s. Do not remove existing files, clear the folder, enable pruning or change application destination. If Argo has auto-prune, a deleted tracked manifest could delete its live resource. These instructions deliberately add only.
- Review the whole Argo app diff and ensure no unrelated changes, before sync. If the app is out of sync or your git tree is dirty, stop; resolve those separately. If auto-sync is enabled, review before pushing.
- AppProject destination restrictions, manifest include/exclude settings, separate applications managing the same objects, multi-source settings, or an Argo namespace mismatch can require an administrator. Do not bypass policy.

## Windows PowerShell (deployment)
Run this in Windows PowerShell and adjust only the ZIP location. Stop when any preflight fails.

```powershell
$Zip = "$env:USERPROFILE\Downloads\INC-API-001.zip"
$Lab = "C:\WS\labs\INC-API-001"
New-Item -ItemType Directory -Path "C:\WS\labs" -Force | Out-Null
if (Test-Path $Lab) { throw "Lab folder already exists; choose a new extraction location." }
Expand-Archive -LiteralPath $Zip -DestinationPath "C:\WS\labs"
Get-ChildItem $Lab -Recurse -File

kubectl config current-context
kubectl get nodes
kubectl get applications.argoproj.io -A -o 'custom-columns=NS:.metadata.namespace,NAME:.metadata.name,REPO:.spec.source.repoURL,PATH:.spec.source.path,REV:.spec.source.targetRevision,SYNC:.status.sync.status,HEALTH:.status.health.status'
# Replace YOUR_APP and namespace below with the actual values just listed.
kubectl get application YOUR_APP -n argocd -o yaml
# Check repoURL, path, targetRevision, project, destination, syncPolicy, directory filters.
# Only proceed if context is kind-dev-cluster and at least two workers are Ready and schedulable.

Set-Location C:\WS\Argo-CD
git remote -v
git branch --show-current
git status --short
if (git status --porcelain) { throw "Working tree not clean; stop." }
$branch = git branch --show-current
if (-not $branch) { throw "Detached HEAD; stop." }
# Check origin and ensure this branch is Argo's tracked targetRevision (HEAD means default branch).
if ((kubectl config current-context) -ne 'kind-dev-cluster') { throw "Unexpected context." }
$backup = "C:\WS\backups\argo-k8s-$(Get-Date -Format yyyyMMdd-HHmmss)"
New-Item -ItemType Directory -Path $backup -Force | Out-Null
Copy-Item -Path .\k8s\* -Destination $backup -Recurse
$files = Get-ChildItem "$Lab\k8s\*.yaml" -File
if ($files.Count -ne 9) { throw "Unexpected manifest count." }
foreach ($f in $files) { if (Test-Path (Join-Path .\k8s $f.Name)) { throw "Manifest collision: $($f.Name)" } }
$files | Copy-Item -Destination .\k8s
git add -- 'k8s/inc-api-001-*.yaml'
git diff --cached --stat
git diff --cached --name-status
git diff --cached
# Verify ONLY nine new lab manifests are staged. Do not proceed if other changes appear.
git commit -m "Add INC-API-001 gateway practice lab"
git push origin $branch
```

## Git Bash (deployment)
Use Git Bash instead of PowerShell if preferred. Do not run both deployment sequences. Stop if checks disagree with the intended context, branch, application or repository.

```bash
ZIP="$HOME/Downloads/INC-API-001.zip"
LAB=/c/WS/labs/INC-API-001
mkdir -p /c/WS/labs
[ ! -e "$LAB" ] || { echo "Lab exists; choose a new location"; exit 1; }
unzip "$ZIP" -d /c/WS/labs
find "$LAB" -type f | sort

kubectl config current-context
kubectl get nodes
kubectl get applications.argoproj.io -A -o 'custom-columns=NS:.metadata.namespace,NAME:.metadata.name,REPO:.spec.source.repoURL,PATH:.spec.source.path,REV:.spec.source.targetRevision,SYNC:.status.sync.status,HEALTH:.status.health.status'
kubectl get application YOUR_APP -n argocd -o yaml
# Check repoURL, path, targetRevision, project, destination, syncPolicy, directory filters.

cd /c/WS/Argo-CD || exit 1
git remote -v
git branch --show-current
git status --short
[ -z "$(git status --porcelain)" ] || { echo "Working tree not clean"; exit 1; }
BRANCH="$(git branch --show-current)"
[ -n "$BRANCH" ] || { echo "Detached HEAD"; exit 1; }
[ "$(kubectl config current-context)" = kind-dev-cluster ] || { echo "Wrong context"; exit 1; }
# Verify origin, branch/revision and at least two schedulable Ready workers before proceeding.
BACKUP="/c/WS/backups/argo-k8s-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BACKUP"
cp -a k8s/. "$BACKUP/"
shopt -s nullglob
files=("$LAB"/k8s/*.yaml)
[ "${#files[@]}" -eq 9 ] || { echo "Unexpected manifest count"; exit 1; }
for f in "${files[@]}"; do
  [ ! -e "k8s/${f##*/}" ] || { echo "Manifest collision: $f"; exit 1; }
done
cp "${files[@]}" k8s/
git add -- 'k8s/inc-api-001-*.yaml'
git diff --cached --stat
git diff --cached --name-status
git diff --cached
# Verify only nine new manifests are staged.
git commit -m "Add INC-API-001 gateway practice lab"
git push origin "$BRANCH"
```

## Synchronize and verify
1. Open your existing Argo CD UI; select the app whose source path is k8s.
2. Refresh. Inspect the diff. If new resources are the only expected changes, sync (unless auto-sync has already synced); leave Prune off.
3. Confirm Healthy and Synced after deployment. If anything is Pending or unavailable, share the output and pause.
4. Read-only commands (both shells):
```bash
kubectl get namespace inc-api-001
kubectl -n inc-api-001 get deployment,service,pod
kubectl -n inc-api-001 rollout status deployment/gateway --timeout=120s
kubectl -n inc-api-001 rollout status deployment/catalog --timeout=120s
kubectl -n inc-api-001 rollout status deployment/checkout --timeout=120s
kubectl get nodes
```
5. Keep this running in a dedicated terminal:
```bash
kubectl -n inc-api-001 port-forward service/gateway 18080:8080
```
If the port is already in use, choose another unused port and update all URLs/scripts. Do not expose the port to your LAN.

## Monitoring prerequisites (read-only)
Inspect existing Prometheus targets in its UI (Status → Targets). These commands help determine installation type; a missing CRD is expected with standalone Prometheus.
```bash
kubectl get svc -A
kubectl get crd servicemonitors.monitoring.coreos.com
kubectl get prometheus -A -o yaml
```
Check from a second terminal:
```bash
curl http://127.0.0.1:18080/metrics
```
Use curl.exe on PowerShell. The metrics path is part of the gateway, no other exporter needed for the included dashboard.

In Prometheus, search for `lab_gateway_http_requests_total` and `lab_gateway_request_duration_seconds_count`. If present, inspect actual labels: namespace=inc-api-001. If missing, **do not treat empty panels as zeros**. Determine which one of these approaches applies:
- Prometheus configured for annotated Kubernetes services: the Service already has prometheus.io annotations, but annotations only work if your scrape configuration uses them. Confirm one target with /metrics.
- Prometheus Operator: review the Prometheus CR's serviceMonitorSelector and serviceMonitorNamespaceSelector. Only if the CRD is installed and the selectors allow inc-api-001, copy monitoring/servicemonitor.yaml into the GitOps k8s directory as inc-api-001-10-servicemonitor.yaml, add the exact selector labels required by your installation, review/commit/push/sync. If the installation requires a monitoring namespace, ask for help rather than changing the shared operator selectors. Keep only one scrape path to avoid double-counting.
- Standalone Prometheus inside Kubernetes: monitoring/prometheus-scrape-example.yaml supplies a single static scrape job to merge into an existing centrally managed config if network reachability and approval permit. Do not replace the Prometheus config or restart Prometheus without approval. For a Prometheus process on the Windows host, use the existing port-forward address 127.0.0.1:18080 instead; localhost in a container means that container, so don't use it blindly. If unknown, share the monitoring install details.

After selecting one method confirm the gateway target is UP. Explore application metric names and verify kube-state-metrics, kubelet/cAdvisor, CoreDNS and node exporter separately using monitoring/dashboard-guide.md. No Ingress or blackbox exporter is needed. No Prometheus alerting rule is installed; support reported the simulated incident.

## Import Grafana
Open Dashboards → New → Import, upload monitoring/grafana-dashboard.json, choose your Prometheus datasource using the datasource dropdown (DS_PROMETHEUS), then select route All and time range last 15 minutes. Allow at least two scrapes and generate traffic for 2–3 minutes. Select checkout or catalog independently. Detailed exact queries, sample targets and interpretation are in monitoring/dashboard-guide.md. Existing infrastructure dashboards are intentionally separate because their scrape metrics were not verified.

## Traffic generation (new terminal)
Git Bash:
```bash
cd /c/WS/labs/INC-API-001
bash scripts/generate-traffic.sh 180
```
PowerShell:
```powershell
Set-Location C:\WS\labs\INC-API-001
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\generate-traffic.ps1 -Count 180
```
ExecutionPolicy Bypass applies only to this child process; review script before running. Ctrl+C stops either script. It sends one catalog request and one simulated checkout request per iteration, with a one-second pause and bounded HTTP timeouts. The healthy catalog request is a useful comparison.

## First troubleshooting step: customer request verification
Use HTTP status, response JSON and X-Request-ID; don't change Kubernetes resources.
Git Bash:
```bash
curl -i --max-time 8 http://127.0.0.1:18080/health
curl -i --max-time 8 http://127.0.0.1:18080/api/v1/catalog
curl -i --max-time 8 -X POST -H 'Content-Type: application/json' --data '{"sku":"BOOK-01","quantity":1}' http://127.0.0.1:18080/api/v1/checkout
kubectl -n inc-api-001 get pods
```
PowerShell:
```powershell
curl.exe -i --max-time 8 http://127.0.0.1:18080/health
curl.exe -i --max-time 8 http://127.0.0.1:18080/api/v1/catalog
$f = New-TemporaryFile
[System.IO.File]::WriteAllText($f.FullName,'{"sku":"BOOK-01","quantity":1}')
curl.exe -i --max-time 8 -X POST -H "Content-Type: application/json" --data "@$($f.FullName)" http://127.0.0.1:18080/api/v1/checkout
Remove-Item -LiteralPath $f.FullName
kubectl -n inc-api-001 get pods
```
Share actual output including status, body, request ID and pods. A healthy checkout would return HTTP 200 with status completed. If you see 5xx for checkout and 200 for catalog/health, scope is narrowed but cause is not established. If HTTP 000 (curl transport failure), check the port-forward terminal first. If checkout is healthy, share the outputs instead of assuming the incident reproduced.

## Validation of package
Source and manifests were checked locally. Full Kubernetes/Argo CD deployment, PowerShell execution, image pull and Prometheus/Grafana rendering were not performed in the generation environment. Image pull and app sync must be checked in the user's cluster. No live cluster was changed.

## Lab removal (only when requested)
Do not prune your shared Argo CD application. After the exercise, remove only the nine incident manifests and optional dedicated ServiceMonitor from Git, review the staged diff, commit and push. With auto-prune off, those resources may remain until explicitly removed; if approved, deleting ONLY namespace inc-api-001 removes its lab workloads. Confirm namespace content and no unrelated resources before any deletion. Keep other namespaces and apps untouched.
