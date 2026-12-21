# Istio Bookinfo — GitOps multi-microservice practice lab

This is a healthy baseline application, not a pre-broken incident. It follows the numbered YAML layout from your existing Argo CD repository, using raw Kubernetes manifests rather than a Helm application chart. The official Bookinfo images provide the frontend and backend services.

## Repository structure

```text
istio-bookinfo-gitops/
├── k8s/
│   ├── 01-namespace.yaml
│   ├── 02-config.yaml              # productpage service account
│   ├── 03-deployment.yaml          # productpage
│   ├── 04-service.yaml             # productpage
│   ├── 05-config.yaml              # backend service accounts
│   ├── 06-deployment.yaml          # details, ratings, reviews v1/v2
│   ├── 07-service.yaml             # details, ratings, reviews
│   ├── 08-gateway.yaml
│   ├── 09-destination-rule.yaml
│   └── 10-virtual-service.yaml
├── argocd/application.yaml
├── istio-installation/
│   ├── istiod-values.yaml
│   └── gateway-values.yaml
├── monitoring/grafana-dashboard.json
├── scripts/
│   ├── common.sh
│   ├── install-istio.sh
│   ├── install-gateway.sh
│   ├── verify.sh
│   ├── access.sh
│   ├── generate-traffic.sh
│   ├── generate-traffic.ps1
│   └── cleanup-gateway.sh
└── README.md
```

The config files hold service accounts; no unused ConfigMap or database is required.

## Request flow

```text
Browser -> localhost:8085 -> kubectl port-forward
 -> Bookinfo ingress gateway (Envoy)
 -> Gateway + VirtualService
 -> productpage service :9080 -> productpage-v1 + Envoy
     |-> details service -> details-v1 + Envoy
     |-> reviews service -> DestinationRule subsets
         |-> reviews-v1 + Envoy (no stars; default)
         |-> reviews-v2 + Envoy (black stars)
             |-> ratings service -> ratings-v1 + Envoy
```

Four logical microservices, five application pods initially, with one Envoy proxy per pod. The ingress gateway runs separately. Istiod is the control plane. No new Kind cluster, Docker build, external database or AWS load balancer is required.

## 1. Precheck on Windows

Extract the ZIP into C:\WS using Explorer, or PowerShell:

```powershell
Expand-Archive -Path "$HOME\Downloads\istio-bookinfo-gitops.zip" -DestinationPath C:\WS
```

Git Bash:

```bash
cd /c/WS/istio-bookinfo-gitops
kubectl config use-context kind-dev-cluster
kubectl get nodes
kubectl get pods -n argocd
helm version
kubectl version
```

Requirements: running Kind, kubectl, Helm, Git Bash, Git and access to the chart and image registries. For a different Kind context set `KUBE_CONTEXT` and switch to it first. Namespace `istio-bookinfo` is reserved for this lab. The five-pod setup reduces load on your small laptop, but memory availability depends on other workloads. The Istio 1.32 series supports Kubernetes 1.33–1.37; the bootstrap uses 1.32.2 if no Istio is installed. Bookinfo images use their own version 1.20.3.

## 2. Prepare the mesh and ingress (once)

```bash
bash scripts/install-istio.sh
```

If a healthy default Istiod already exists, the script reuses it without upgrading or reinstalling. If no mesh exists, the above command stops without changes. Installing mesh CRDs/webhooks and a new control plane is a cluster-wide change; only if you approve it and your cluster version is supported, run:

```bash
bash scripts/install-istio.sh --install-mesh
```

Do not delete existing Istio resources if the script identifies a partial or non-default installation. Inspect it first.

Install a dedicated namespace and ClusterIP ingress gateway:

```bash
bash scripts/install-gateway.sh
kubectl get pods -n istio-system
kubectl get pods,svc -n istio-bookinfo
```

This Helm gateway uses the existing Istiod's version. It is distinct from the application-managed Istio Gateway custom resource. Its workload selector label is `lab-gateway=gitops-bookinfo`. No AWS ALB or HAProxy changes. The namespace has automatic sidecar injection enabled before application pods are created.

## 3. Commit and push — safely isolate from your current repo

Your original checkout is C:\WS\Argo-CD; its existing application uses the `k8s` path. Do **not** replace that checkout's files or push to its active branch: existing Argo CD may auto-sync or prune other apps. Instead create a new clone and a dedicated branch with the same `k8s` source path. The original checkout and branch remain untouched.

```bash
cd /c/WS
git clone https://github.com/devopspracticeonly/Argo-CD.git Argo-CD-istio-lab
cd Argo-CD-istio-lab
git switch -c istio-bookinfo-lab
# These edits affect ONLY the fresh clone and new branch:
git rm -r -- k8s
mkdir -p k8s
cp -a /c/WS/istio-bookinfo-gitops/k8s/. k8s/
git add k8s
git status
git diff --cached --stat
git commit -m "Add isolated Istio Bookinfo practice manifests"
git push -u origin istio-bookinfo-lab
```

If the branch already exists, stop and check what it contains; do not force-push. The new clone acts as a working copy for this lab and the original repository remains your backup. You need push access to your GitHub repository. If using a different repo, change `repoURL` in argocd/application.yaml.

## 4. Create a separate Argo CD application and sync

```bash
cd /c/WS/istio-bookinfo-gitops
kubectl create -f argocd/application.yaml
```

This creates app **istio-bookinfo**, source branch **istio-bookinfo-lab**, source path **k8s**, destination namespace **istio-bookinfo**. No automatic pruning or self-heal is enabled. A preexisting app with the same name causes creation to fail, rather than overwrite it. For Argo CD installed in another namespace, edit the Application metadata namespace. If a private repo is inaccessible to Argo CD, use your existing repository credentials.

Open Argo CD UI → select istio-bookinfo → Refresh → Sync, with Prune unchecked → Synchronize. Alternatively, if Argo CD CLI is installed and authenticated:

```bash
argocd app sync istio-bookinfo
argocd app wait istio-bookinfo --health --timeout 600
```

Expect application workloads Healthy/Synced. Custom Istio resource health reporting depends on Argo CD version and customizations.

Only if you deliberately want manual deployment **instead of Argo CD**, after completing step 2 and checking the namespace:

```bash
kubectl apply -f k8s/01-namespace.yaml
kubectl apply -f k8s/
```

Do not mix manual apply with an active GitOps owner.

## 5. Verify and access

```bash
cd /c/WS/istio-bookinfo-gitops
bash scripts/verify.sh
bash scripts/access.sh
```

Open http://localhost:8085/productpage. Leave terminal open. In another Git Bash window:

```bash
curl -i http://127.0.0.1:8085/productpage
bash scripts/generate-traffic.sh 60
```

Or from PowerShell at the lab root:
```powershell
.\scripts\generate-traffic.ps1 -Count 60
```

Use PORT=8087 before access/traffic scripts if 8085 is in use. For PowerShell use -Port 8087. The scripts report HTTP response codes; a productpage HTTP 200 alone does not verify downstream reviews, so also inspect the actual HTML/page.

## 6. GitOps practice: traffic management

In **C:\WS\Argo-CD-istio-lab**, edit the reviews VirtualService in k8s/10-virtual-service.yaml. Only change the two weight fields for reviews.

| Exercise | v1 weight | v2 weight | Outcome |
| --- | ---: | ---: | --- |
| Stable (default) | 100 | 0 | No review stars |
| Canary | 90 | 10 | Most requests no stars |
| 50/50 | 50 | 50 | Approximately half have black stars |
| Blue/green traffic | 0 | 100 | Black review stars |
| Rollback | 100 | 0 | Stable again |

Weights must sum to 100. After each edit:

```bash
git add k8s/10-virtual-service.yaml
git commit -m "Change reviews traffic weights"
git push
```

Refresh and Sync the new Argo CD application. Generate requests and check the visible review version. Small samples will not match exact percentages. Do not edit the active cluster's VirtualService directly if GitOps manages it. Roll back by reverting your routing commit, pushing and syncing. This is safe baseline practice, not a blind failure scenario.

## 7. Monitoring: reuse your existing Prometheus/Grafana

No Prometheus or Grafana installation or modification is performed. Istio exports proxy telemetry, but your existing Prometheus must actually scrape the proxies. Start traffic and inspect Prometheus Targets and query:

```promql
istio_requests_total{destination_service_namespace="istio-bookinfo"}
istio_request_duration_milliseconds_bucket{destination_workload_namespace="istio-bookinfo"}
```

If these show data, Grafana → Dashboards → Import → select monitoring/grafana-dashboard.json → select your Prometheus data source. Panels include request rate, 5xx rate, status codes, p50/p95/p99 latency, review version traffic and response flags.

If there is no data, check that the Envoy proxy is exposing metrics:
```bash
kubectl get pod -n istio-bookinfo -l app=productpage
kubectl port-forward -n istio-bookinfo deploy/productpage-v1 15020:15020
# second terminal
curl -s http://127.0.0.1:15020/stats/prometheus | grep istio_requests_total | head
```

The mesh's default merged telemetry endpoint is 15020 /stats/prometheus. Confirm the actual scrape target, path, port and labels in your Prometheus configuration; Prometheus Operator may need a suitable PodMonitor. Do not alter your existing monitoring setup without approval. No thresholds claim to be production SLOs; compare stable baseline with changes. Source reporter metrics summarize proxy hops, not unique users, and destination latency is in milliseconds.

## 8. Useful troubleshooting commands

```bash
kubectl get pods -n istio-bookinfo
kubectl get svc -n istio-bookinfo
kubectl get endpointslices -n istio-bookinfo
kubectl get gateway.networking.istio.io,vs,dr -n istio-bookinfo
kubectl logs -n istio-bookinfo deploy/productpage-v1 -c istio-proxy --tail=100
```

If compatible istioctl is installed:
```bash
istioctl analyze -n istio-bookinfo
istioctl proxy-status
```

If pods show only one app container, check namespace injection, mesh webhook and pod creation timing. If no ingress access, check the gateway pod labels and local tunnel. If reviews fail, inspect their selected subset and ready endpoints. Start with read-only commands.

## 9. Cleanup

Stop the local tunnel with Ctrl+C. In Argo CD, remove **only** the istio-bookinfo application with cascading deletion of its app-owned resources; inspect resources before confirming. The namespace is marked Delete=false and Prune=false because it also contains the separately installed ingress gateway. Once application resources are removed:

```bash
bash scripts/cleanup-gateway.sh --yes
```

No script deletes the Kind cluster, namespace, Istio CRDs, Istiod, other apps, Git branches, or monitoring stack. If manual deployment was chosen instead, delete only the specific app manifest files 02 through 10 (not 01) after checking resource names.

## References and validation

- Istio Helm installation: https://istio.io/latest/docs/setup/install/helm/
- Supported releases: https://istio.io/latest/docs/releases/supported-releases/
- Bookinfo: https://istio.io/latest/docs/examples/bookinfo/
- Istio metrics: https://istio.io/latest/docs/reference/config/metrics/
- Argo CD application specification: https://argo-cd.readthedocs.io/en/stable/user-guide/application-specification/

The package contains original configuration around the public official Bookinfo container images. No container images, binaries, credentials or monitored incident data are bundled. Manifest syntax, selectors, service ports, account references, route weights and shell syntax are statically checked. No runtime Kind, Argo CD, Grafana or Helm installation has been tested in the creation environment.
