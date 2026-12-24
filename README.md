# Basic Kong API Gateway — with frontend

A lightweight, read-only microservice dashboard and request explorer for the existing Kind + Argo CD lab.

## Architecture

```text
Browser: http://localhost:18080
    |
kubectl port-forward -> Kong Service :8000
    |
Kong Gateway (DB-less)
    |-- GET /         --> frontend-service:8080 (static HTML)
    |-- GET /users    --> users-service:8080
    |-- GET /orders   --> orders-service:8080
    |-- GET /payments --> payments-service:8080
```

The three APIs are unchanged. Kong's new frontend route matches only / and /index.html, so unknown paths still test the gateway's unmatched-route behavior. The browser fetches all APIs using the same origin. No CORS, NodePort, extra port-forward, npm, database, or separate custom image is required. The frontend uses one Python slim pod with 10m CPU / 24Mi memory requests and 100m CPU / 64Mi limits.

## Upgrade your existing Argo CD deployment (Windows PowerShell)

1. Download and extract this ZIP to C:\WS\labs (choose a new extraction directory if the old lab folder already exists).
2. Ensure the target Git repo is C:\WS\Argo-CD, its tracked path is k8s, your branch is the branch Argo CD tracks, and the cluster/context is correct. Check for unrelated pending changes before editing.
3. Copy the two updated and three new YAML manifests only. If you have customized the existing Kong configuration or deployment, merge the frontend route and annotation change rather than overwriting those customizations.

```powershell
$Lab = "C:\WS\labs\basic-kong-api-gateway"
Set-Location C:\WS\Argo-CD
git status --short
git branch --show-current
kubectl config current-context
kubectl get nodes
kubectl -n argocd get application my-web-app
# Only continue after checking status, branch and cluster.
$files = @(
  "api-gateway-02-kong-config.yaml",
  "api-gateway-03-kong-deployment.yaml",
  "api-gateway-12-frontend-config.yaml",
  "api-gateway-13-frontend-deployment.yaml",
  "api-gateway-14-frontend-service.yaml"
)
foreach ($f in $files) {
  Copy-Item -LiteralPath (Join-Path "$Lab\k8s" $f) -Destination ".\k8s\$f" -ErrorAction Stop
}
foreach ($f in $files) { git add -- "k8s/$f" }
git diff --cached --stat
git diff --cached
```

Review the diff before committing. The three existing backend deployments and services should not change. The updated Kong Deployment reloads the declarative configuration.

```powershell
git commit -m "Add Kong API Gateway frontend"
git push
```

Auto-sync will deploy the frontend if enabled; otherwise sync my-web-app after reviewing its diff. A single Kong replica may briefly interrupt API access during rollout.

## Fresh installation

If the lab does not yet exist, copy all 14 manifests from the extracted k8s directory to your existing Git repository's k8s directory (do not delete the directory or overwrite other manifests). Check namespace and file-name collisions. Review the staged changes, commit and push. Do not copy the whole repo over Argo-CD. Existing users should use the five-file upgrade above.

## Argo CD synchronization
1. Open your existing Argo CD UI and select your app pointing to k8s.
2. Refresh and examine the diff. Expect three new frontend resources and updates to the existing Kong ConfigMap and Deployment when upgrading. Review all differences.
3. If manual sync is configured, sync without Prune. If auto-sync is enabled, verify it completed. Never enable pruning for this lab just to resolve an unrelated diff.
4. Verify Healthy and Synced. Run from either shell:
```bash
kubectl -n api-gateway-demo get deployments,services,pods
kubectl -n api-gateway-demo rollout status deployment/kong --timeout=300s
kubectl -n api-gateway-demo rollout status deployment/users-service --timeout=180s
kubectl -n api-gateway-demo rollout status deployment/orders-service --timeout=180s
kubectl -n api-gateway-demo rollout status deployment/payments-service --timeout=180s
kubectl -n api-gateway-demo rollout status deployment/frontend-service --timeout=180s
```
Expected result: five Deployments Available 1/1, five Services and five Running/Ready pods. If something fails, do not alter unrelated workloads; share the output.

## Access the frontend and APIs
Keep a dedicated terminal running:
```bash
kubectl -n api-gateway-demo port-forward --address 127.0.0.1 svc/kong 18080:8000
```
Open **http://localhost:18080/** in your browser. The frontend uses the same gateway URL and automatically requests /users, /orders and /payments. Use the request explorer to test /unknown (404).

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

## Validation and maintenance
The frontend uses a single HTML document (no npm, custom build, external CDN or image required) hosted using the existing Python slim image. The browser sends API requests directly to Kong through the same origin. All backend APIs remain read-only and return demo data. The frontend reports real HTTP responses, browser timing and Kong headers when present. Missing headers display a dash.

When editing frontend/index.html, update the index.html value in k8s/api-gateway-12-frontend-config.yaml and change the frontend Deployment pod-template config-revision annotation. When modifying gateway/kong.yml, keep the Kong ConfigMap contents identical and bump the Kong Deployment config-revision so the DB-less configuration is loaded on restart.

To validate the Kong config after deployment:
```bash
kubectl -n api-gateway-demo exec deployment/kong -- kong config parse /etc/kong/declarative/kong.yml
```
The UI and manifest relationships were checked locally; actual Kong/Kind/Argo CD deployment must be verified in your environment. No changes were made to your running cluster or GitHub repository.

To rollback this frontend upgrade, revert the Git commit that adds the three frontend files and updates the two Kong files. Review the Argo CD diff and prune only the three frontend resources if you want them removed. Do not delete the namespace (it contains your APIs).

## References
- Kong DB-less mode: https://developer.konghq.com/gateway/db-less-mode/
- Kong readiness and liveness: https://developer.konghq.com/gateway/traffic-control/health-check-probes/
- Kong routes: https://developer.konghq.com/gateway/entities/route/
- Official Kong container image: https://hub.docker.com/_/kong/
