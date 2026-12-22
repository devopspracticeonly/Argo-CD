# Basic Kong API Gateway — Healthy Kubernetes lab

This is a healthy introductory API gateway deployment, with no incident or fault injection. It uses the existing Kind cluster and the existing Argo CD source directory `k8s`.

## Architecture
```text
curl / web client
    |
localhost:18080 (kubectl port-forward, local only)
    |
Kong Service :8000 (ClusterIP)
    |
Kong Gateway Pod :8000
    |-- GET /users    --> users-service:8080    --> users Pod
    |-- GET /orders   --> orders-service:8080   --> orders Pod
    |-- GET /payments --> payments-service:8080 --> payments Pod
```

All APIs use HTTP and return dummy JSON. The three backends are stateless and independent. There is no payment processing, database, authentication, rate limiting or HTTPS in this first lab. Kong is a real gateway, not a custom Python proxy. Only the backend API code uses Python. This installation uses DB-less declarative configuration, no Helm, PostgreSQL, Kong Ingress Controller, Gateway API CRDs or cloud load balancer. Nothing is exposed through NodePort or a public IP.

| Component | Port | Purpose |
|---|---:|---|
| Kong proxy | 8000 | Incoming API requests |
| Kong Admin API | 8001 | Local-only configuration inspection |
| Kong Status API | 8100 | Kubernetes liveness/readiness |
| All backend Services and Pods | 8080 | Business APIs |
| Local forwarded proxy | 18080 | Access from laptop |

Kong maps each path to a Gateway Service, whose URL points to a Kubernetes Service DNS name. `strip_path: false` keeps the incoming path intact. The Kong configuration is in the ConfigMap `api-gateway-02-kong-config.yaml`; the human-readable source copy is `gateway/kong.yml`. The backend source copy is `application/service.py`; the corresponding ConfigMap contains the deployable source. Argo CD needs only the files in k8s. To modify either source, update the matching ConfigMap and increment the relevant Deployment pod-template annotation `lab.example/config-revision` in Git (config is loaded during startup).

## Requirements and safe GitOps
- Existing Kind cluster, kubectl, Docker Desktop and Argo CD. At least one schedulable Ready node and available resource capacity.
- Namespace `api-gateway-demo` must be allowed by the existing Argo CD AppProject and must not contain unrelated resources.
- Image tags: `kong:3.9.5` and `python:3.12-slim`. Images must be pullable or already cached in the worker nodes. Kong itself uses one Nginx worker; this is sized for a laptop, not high availability.
- Keep existing k8s manifests. Add only these eleven uniquely named manifests. Do NOT delete or replace the whole existing folder.
- If automated pruning is enabled, deleting an existing manifest from Git can remove the corresponding live resource. This package adds new resources only. Review current application health and the whole Argo diff before syncing. If existing changes are pending, stop before proceeding. Ensure the app tracks the right branch and source directory and can manage the new namespace.
- Review existing resources/namespace and filename collisions before pushing; stop if anything unexpected is present.
- Read-only preflight: `kubectl config current-context`, `kubectl get nodes`, `kubectl get applications.argoproj.io -A`, `kubectl get namespace api-gateway-demo` (NotFound expected for a new lab).

## Git Bash — deploy using your existing Argo CD repository

Run these commands in order. Adjust ZIP path if needed. Choose one shell only.

```bash
ZIP="$HOME/Downloads/basic-kong-api-gateway.zip"
LAB=/c/WS/labs/basic-kong-api-gateway
mkdir -p /c/WS/labs
[ ! -e "$LAB" ] || { echo "Extraction directory already exists"; exit 1; }
unzip "$ZIP" -d /c/WS/labs || exit 1
find "$LAB" -type f | sort

kubectl config current-context
kubectl get nodes
kubectl get applications.argoproj.io -A
# Substitute actual application name/namespace.
kubectl -n argocd get application YOUR_APP -o yaml
kubectl get namespace api-gateway-demo
# Stop if the namespace already exists with unrelated resources.
# Verify tracked Git URL, targetRevision, path k8s, project, destination,
# directory include/exclude settings, syncPolicy, health and pending diffs.

cd /c/WS/Argo-CD || exit 1
git remote -v
git branch --show-current
git status --short
[ -z "$(git status --porcelain)" ] || { echo "Dirty repository; stop"; exit 1; }
BRANCH="$(git branch --show-current)"
[ -n "$BRANCH" ] || { echo "Detached HEAD; stop"; exit 1; }
[ "$(kubectl config current-context)" = "kind-dev-cluster" ] || { echo "Unexpected context; stop"; exit 1; }
# Proceed only if this branch matches Argo CD's tracked revision.
BACKUP="/c/WS/backups/argo-k8s-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BACKUP"
cp -a k8s/. "$BACKUP/" || exit 1
shopt -s nullglob
files=("$LAB"/k8s/*.yaml)
[ "${#files[@]}" -eq 11 ] || { echo "Unexpected manifest count"; exit 1; }
for f in "${files[@]}"; do
  [ ! -e "k8s/${f##*/}" ] || { echo "Filename collision: $f"; exit 1; }
done
cp "${files[@]}" k8s/ || exit 1
git add -- 'k8s/api-gateway-*.yaml'
git diff --cached --name-status
git diff --cached --stat
git diff --cached
```

Review the changes. Only eleven new lab manifests should be staged.

```bash
git commit -m "Add healthy Kong API Gateway practice lab"
git push origin "$BRANCH"
```

## Windows PowerShell — alternative deployment

```powershell
$Zip = "$env:USERPROFILE\Downloads\basic-kong-api-gateway.zip"
$Lab = "C:\WS\labs\basic-kong-api-gateway"
New-Item -ItemType Directory -Path "C:\WS\labs" -Force | Out-Null
if (Test-Path $Lab) { throw "Extraction directory already exists" }
Expand-Archive -LiteralPath $Zip -DestinationPath "C:\WS\labs"
Get-ChildItem $Lab -Recurse -File

kubectl config current-context
kubectl get nodes
kubectl get applications.argoproj.io -A
kubectl -n argocd get application YOUR_APP -o yaml
kubectl get namespace api-gateway-demo
# Verify tracked Git URL, targetRevision, path k8s, project, destination,
# directory include/exclude settings, syncPolicy, health and pending diffs.
# Stop if the namespace already exists with unrelated resources.

Set-Location C:\WS\Argo-CD
git remote -v
git branch --show-current
git status --short
if (git status --porcelain) { throw 'Dirty repository; stop' }
$branch = git branch --show-current
if (-not $branch) { throw 'Detached HEAD; stop' }
if ((kubectl config current-context) -ne 'kind-dev-cluster') { throw 'Unexpected context' }
# Proceed only if this branch matches Argo CD's tracked revision.
$backup = "C:\WS\backups\argo-k8s-$(Get-Date -Format yyyyMMdd-HHmmss)"
New-Item -ItemType Directory -Path $backup -Force | Out-Null
Copy-Item -Path .\k8s\* -Destination $backup -Recurse -ErrorAction Stop
$files = Get-ChildItem "$Lab\k8s\*.yaml" -File
if ($files.Count -ne 11) { throw 'Unexpected manifest count' }
foreach ($f in $files) {
    if (Test-Path (Join-Path .\k8s $f.Name)) { throw "Filename collision: $($f.Name)" }
}
$files | Copy-Item -Destination .\k8s -ErrorAction Stop
git add -- 'k8s/api-gateway-*.yaml'
git diff --cached --name-status
git diff --cached --stat
git diff --cached
```

Review the changes. Only eleven new lab manifests should be staged.

```powershell
git commit -m "Add healthy Kong API Gateway practice lab"
git push origin $branch
```

## Argo CD synchronization
1. Open your existing Argo CD UI and select your app pointing to k8s.
2. Refresh and examine the diff. Only new lab resources should appear.
3. If manual sync is configured, sync without Prune. If auto-sync is enabled, verify it completed. Never enable pruning for this lab just to resolve an unrelated diff.
4. Verify Healthy and Synced. Run from either shell:
```bash
kubectl -n api-gateway-demo get deployments,services,pods
kubectl -n api-gateway-demo rollout status deployment/kong --timeout=300s
kubectl -n api-gateway-demo rollout status deployment/users-service --timeout=180s
kubectl -n api-gateway-demo rollout status deployment/orders-service --timeout=180s
kubectl -n api-gateway-demo rollout status deployment/payments-service --timeout=180s
```
Expected result: four Deployments Available 1/1, four Services and four Running/Ready pods. If something fails, do not alter unrelated workloads; share the output.

## Access APIs
Keep a dedicated terminal running:
```bash
kubectl -n api-gateway-demo port-forward --address 127.0.0.1 svc/kong 18080:8000
```
Use a second terminal. Git Bash:
```bash
curl -i http://127.0.0.1:18080/users
curl -i http://127.0.0.1:18080/orders
curl -i http://127.0.0.1:18080/payments
```
PowerShell:
```powershell
curl.exe -i http://127.0.0.1:18080/users
curl.exe -i http://127.0.0.1:18080/orders
curl.exe -i http://127.0.0.1:18080/payments
```
All three must return HTTP 200 with service-specific JSON. Sample bodies:
```json
{"service":"users","data":[{"id":101,"name":"Demo User"}]}
{"service":"orders","data":[{"id":"ORD-001","user_id":101,"status":"confirmed"}]}
{"service":"payments","data":[{"id":"PAY-001","order_id":"ORD-001","amount":500,"currency":"INR","status":"simulated_paid"}]}
```
(Each line is a separate JSON response.) You can also open each URL directly in your browser. If 18080 is occupied, use a free port and update the base URL. Ctrl+C stops port forwarding.

Optional test script from extraction folder:
```bash
bash scripts/test-apis.sh
```
PowerShell:
```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\test-apis.ps1
```
This execution policy setting applies to the child process only. Review scripts before running.

## Inspect Kong (optional, read-only)
The Admin API is not exposed by a Kubernetes Service. To inspect it, run a separate localhost-only port-forward to the Kong deployment:
```bash
kubectl -n api-gateway-demo port-forward --address 127.0.0.1 deployment/kong 18001:8001
```
In another terminal:
```bash
curl http://127.0.0.1:18001/services
curl http://127.0.0.1:18001/routes
kubectl -n api-gateway-demo logs deployment/kong --tail=30
```
Use curl.exe in PowerShell. Close the Admin API port-forward when done; do not expose it externally. DB-less configuration changes belong in Git rather than Admin API writes.

## Validation notes
The package was statically checked for YAML, config consistency, service selectors, ports, namespace, scripts and route-to-service mappings. The three actual Python backend APIs were exercised via local HTTP. Kong's image tag and configuration approach were checked against official documentation, but Docker/Kind, Kong declarative schema parsing, PowerShell and Argo CD runtime were not available in the packaging environment. No cluster changes have been made. The next validation step is the actual deployment in your environment. Optional on your laptop: after deployment, verify Kong's loaded config using `kubectl -n api-gateway-demo exec deployment/kong -- kong config parse /etc/kong/declarative/kong.yml`.

If removing the lab later, remove only these eleven files from Git and review the diff; do not prune unrelated applications. Keep cleanup separate from the first deployment.

## References
- Kong DB-less mode: https://developer.konghq.com/gateway/db-less-mode/
- Kong readiness and liveness: https://developer.konghq.com/gateway/traffic-control/health-check-probes/
- Kong routes: https://developer.konghq.com/gateway/entities/route/
- Official Kong container image: https://hub.docker.com/_/kong/
