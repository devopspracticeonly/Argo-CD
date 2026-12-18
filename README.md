# INC-023 — Checkout unavailable

Blind SRE training lab. Simulated data only. Do not inspect the manifest contents or application logs until directed by your mentor if you want to preserve the exercise.

## Safety and prerequisites

- This package uses a dedicated namespace, `inc-023`, and two small Python services, each with two replicas.
- It works with a single-node Kind cluster. It does not require Ingress, privileged containers, a database, real credentials, or cluster-wide changes.
- It requires reachable container registry access for `python:3.12-alpine` or that image already available on the Kind nodes.
- Checkout uses simulated authorization; there are no actual financial transactions.
- Use separate Git branch/worktree and a separate Argo CD Application to prevent existing applications from being pruned or overwritten. Never point the existing application at the lab branch.
- Existing manifest files in the original checkout remain untouched.
- This lab intentionally has a customer-visible issue immediately after deployment; green probes are not proof that the transaction works.

## 1. Extract and preflight (PowerShell)

Save the ZIP to Downloads. Open PowerShell and run:

```powershell
$Extract = 'C:\WS\LABS'
Expand-Archive -LiteralPath "$env:USERPROFILE\Downloads\INC-023.zip" -DestinationPath $Extract
$Lab = Join-Path $Extract 'INC-023'
Get-ChildItem "$Lab\k8s"
kubectl config current-context
kubectl get nodes
kubectl get applications.argoproj.io -A
git -C C:\WS\Argo-CD status --short
git -C C:\WS\Argo-CD remote -v
git -C C:\WS\Argo-CD branch --show-current
```

Verify the context is your intended Kind cluster and the repository remote is your intended GitHub URL. Stop if the namespace `inc-023` or the proposed Argo CD application already exists unexpectedly. Run `kubectl get namespace inc-023` to check. A NotFound result is expected for a new lab.

The original Git checkout should remain intact. If it has uncommitted changes, the worktree below starts from the committed HEAD, not those uncommitted changes. Do not commit or delete existing work automatically.

## 2. Prepare a separate Git branch (PowerShell)

The worktree path and branch must not already exist.

```powershell
$Repo = 'C:\WS\Argo-CD'
$Worktree = 'C:\WS\Argo-CD-inc-023'
$Branch = 'lab/inc-023'
git -C $Repo worktree add -b $Branch $Worktree HEAD
if ($LASTEXITCODE -ne 0) { throw "Worktree creation failed" }
$ManifestDir = Join-Path $Worktree 'k8s'
if (Test-Path -LiteralPath $ManifestDir) {
    Move-Item -LiteralPath $ManifestDir -Destination (Join-Path $Extract 'INC-023-original-k8s')
}
New-Item -ItemType Directory -Path $ManifestDir | Out-Null
Copy-Item -Path "$Lab\k8s\*" -Destination $ManifestDir
git -C $Worktree status --short
git -C $Worktree add -- k8s
git -C $Worktree diff --cached --stat
git -C $Worktree commit -m "Add isolated INC-023 checkout lab"
if ($LASTEXITCODE -ne 0) { throw "Commit failed" }
git -C $Worktree push -u origin $Branch
if ($LASTEXITCODE -ne 0) { throw "Push failed" }
```

Review the filename summary before committing. In blind mode, avoid reading the full diff; in real production, full peer review is required before deployment. The original directory inside the worktree is moved outside the repository as a backup. If the backup path exists, stop and select a fresh backup name. The primary checkout remains unaffected.

## Git Bash alternative (instead of the PowerShell deployment commands)

```bash
mkdir -p /c/WS/LABS
unzip "$HOME/Downloads/INC-023.zip" -d /c/WS/LABS
cd /c/WS/Argo-CD
git status --short
git remote -v
kubectl config current-context
kubectl get nodes
kubectl get applications.argoproj.io -A
git worktree add -b lab/inc-023 /c/WS/Argo-CD-inc-023 HEAD
cd /c/WS/Argo-CD-inc-023
# Stop if the backup path already exists.
if [ -d k8s ]; then mv k8s /c/WS/LABS/INC-023-original-k8s; fi
mkdir -p k8s
cp /c/WS/LABS/INC-023/k8s/* k8s/
git add -- k8s
git diff --cached --stat
git commit -m "Add isolated INC-023 checkout lab"
git push -u origin lab/inc-023
```

Stop if any command fails. Do not run both deployment alternatives.

## 3. Argo CD

In the existing Argo CD UI select **New App**:

| Field | Value |
|---|---|
| Application Name | inc-023 |
| Project | default (or approved project permitting this repo and namespace) |
| Sync Policy | Manual |
| Repository URL | https://github.com/devopspracticeonly/Argo-CD.git |
| Revision | lab/inc-023 |
| Path | k8s |
| Cluster URL | https://kubernetes.default.svc |
| Namespace | inc-023 |

Use the Git URL already configured in Argo CD if it differs only by an accepted equivalent form. This app includes a namespace manifest; the project's cluster resource permissions must allow that namespace creation. Do not change project permissions or delete unrelated resources without approval.

Create and sync. Leave pruning and force/replace disabled. Wait for Healthy and Synced.

```powershell
kubectl -n inc-023 rollout status deployment/checkout-api --timeout=180s
kubectl -n inc-023 rollout status deployment/payment-api --timeout=180s
kubectl -n inc-023 get pods,deploy,svc
```

If an image pull, admission, or Argo permission problem occurs, stop and share the output. Do not treat setup problems as the incident.

## 4. Access and generate traffic

Keep one terminal open:

```powershell
kubectl -n inc-023 port-forward svc/checkout-api 18023:8080
```

In a second:

```powershell
curl.exe -i http://127.0.0.1:18023/healthz
curl.exe -i -X POST -H "Content-Type: application/json" --data "{}" http://127.0.0.1:18023/checkout
```

To generate ~1 request per second for two minutes (adjust duration if needed):

```powershell
& 'C:\WS\LABS\INC-023\scripts\generate-traffic.ps1' -Count 120 -DelayMs 1000
```

If local script execution policy blocks this, use Git Bash instead:

```bash
bash /c/WS/LABS/INC-023/scripts/generate-traffic.sh http://127.0.0.1:18023/checkout 120 1
```

Port forwarding through the Service selects one backing pod. It is a local access path; it does not exercise a real external ingress or all replicas. The application still makes its normal in-cluster dependency call.

## 5. Monitoring setup

There are no alerting rules installed by this package. Infrastructure monitoring and business metrics are separate. The dashboard has no fabricated series. It uses only application-instrumented metrics.

First verify that metrics are exposed locally:

```powershell
curl.exe -s http://127.0.0.1:18023/metrics | Select-String sre_lab
kubectl get svc -A | Select-String prometheus
kubectl get crd servicemonitors.monitoring.coreos.com
```

The two Services carry common Prometheus scrape annotations; those annotations only work if your existing Prometheus discovery configuration supports them.

If you use Prometheus Operator and metrics are not collected, check:

```powershell
kubectl get prometheus -A
kubectl get servicemonitor -A --show-labels
kubectl get prometheus -A -o yaml
```

Inspect the Prometheus `serviceMonitorSelector` and `serviceMonitorNamespaceSelector`. The optional `monitoring/08-servicemonitor.yaml` targets only Services in inc-023. If the Prometheus selectors allow a monitor in inc-023, add only the required monitor labels (if any) and copy the edited monitor into the lab worktree's `k8s` directory, then commit/push and sync ONLY the inc-023 app. If namespaces are restricted or the ServiceMonitor CRD is missing, ask the mentor before proceeding; don't edit or restart existing Prometheus. Avoid double scraping if the annotations already work.

In the Prometheus expression browser or Grafana Explore, select the Prometheus data source and execute:

```promql
sre_lab_process_healthy{lab="inc-023"}
```

Verify both checkout and payment components are visible. Normally, there are two distinct scraped pods per component; labels differ by scrape configuration. If no series is shown, fix scrape discovery before interpreting dashboard panels. Do not infer a fault from a blank panel.

Then verify the business counter and latency buckets:

```promql
sre_lab_http_requests_total{lab="inc-023"}
sre_lab_http_request_duration_seconds_bucket{lab="inc-023"}
sre_lab_dependency_requests_total{lab="inc-023"}
```

Wait for at least two scrapes; generate continuous traffic for at least two minutes for the 2m rate windows. Open Grafana → Dashboards → New → Import → Upload JSON file, select `monitoring/grafana-dashboard.json`, choose the existing Prometheus data source, and select Import. Use the last 15 minutes and refresh every 15s.

The dashboard includes business success and 5xx percentage, status codes by component, request rate, latency percentiles, dependency outcomes, process health and CPU. Health counters exclude synthetic probes and metrics scrapes. A no-traffic division may be NaN; it is not a 0% error rate. Percentile results may also be absent on idle series. Thresholds (99% success, 1%/5% errors) are training targets, not production SLAs. Exact queries are viewable in each panel's Edit > Queries.

Optional Kubernetes metrics can be checked separately in Explore if your installed exporters provide them. This dashboard does not assume these exporters exist:

```promql
kube_pod_status_ready{namespace="inc-023",condition="true"}
kube_deployment_status_replicas_available{namespace="inc-023"}
kube_pod_container_status_restarts_total{namespace="inc-023"}
container_cpu_usage_seconds_total{namespace="inc-023",container!=""}
container_memory_working_set_bytes{namespace="inc-023",container!=""}
```

Verify actual scrape metric names and labels before building infra panels. No production Prometheus configuration changes or cluster-wide modifications are included.

## 6. First investigation

After successful Argo sync and the customer request test, share the actual output of:

```powershell
kubectl -n inc-023 get pods -o wide
kubectl -n inc-023 get deployments
```

Stop here and wait for the mentor. Do not change resources or restart anything.

## Cleanup (only after your mentor closes the incident)

Stop the traffic generator and port-forward with Ctrl+C. Remove the dedicated Argo CD application using the UI, verifying its name and managed resources before confirming cascading deletion. Never delete the original application. If the lab namespace remains after removing that application, inspect its contents and remove it only if all resources belong to INC-023. The optional monitor is lab-scoped; ensure it is removed too. Keep the Git branch until you have saved your practice notes. No cluster-wide changes are required.

## Validation scope

The setup was statically checked for resource consistency, the Python application syntax was checked, and the HTTP application/metrics paths were tested using local Python processes. The actual Kind deployment, container image retrieval, Argo CD synchronization, live Prometheus scraping, Grafana import and PowerShell execution were not runtime-tested in your environment.
