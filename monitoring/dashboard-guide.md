# Dashboard reference
Select the Prometheus datasource, namespace and route. All queries use actual gateway instrumentation; graph gaps mean missing scrape or insufficient traffic, not health. Percentiles are histogram estimates. Thresholds are lab guidance, not alerts. Generate traffic for at least 2–3 minutes; correlate errors, checkout, latency and dependency failures.

## HTTP request rate
Requests per second for selected business routes; health and metrics excluded.
Query:
~~~promql
sum(rate(lab_gateway_http_requests_total{namespace="$namespace",route=~"$route"}[2m]))
~~~
Unit: reqps. Positive while traffic generator runs; zero when idle. No fixed warning threshold.

## HTTP success rate
Share of selected requests that returned 2xx; no data when idle.
Query:
~~~promql
100 * sum(rate(lab_gateway_http_requests_total{namespace="$namespace",route=~"$route",code=~"2.."}[2m])) / (sum(rate(lab_gateway_http_requests_total{namespace="$namespace",route=~"$route"}[2m])) > 0)
~~~
Unit: percent. Healthy 99–100%; warning <99%, critical <95% during active traffic.

## HTTP 5xx rate
Share of selected business requests returning 5xx.
Query:
~~~promql
100 * sum(rate(lab_gateway_http_requests_total{namespace="$namespace",route=~"$route",code=~"5.."}[2m])) / (sum(rate(lab_gateway_http_requests_total{namespace="$namespace",route=~"$route"}[2m])) > 0)
~~~
Unit: percent. Healthy 0%; warning >1%, critical >5% during active traffic.

## Checkout transaction success
HTTP 2xx checkout transactions as a percentage of all checkout attempts; route-independent.
Query:
~~~promql
100 * sum(rate(lab_gateway_http_requests_total{namespace="$namespace",route="checkout",code=~"2.."}[2m])) / (sum(rate(lab_gateway_http_requests_total{namespace="$namespace",route="checkout"}[2m])) > 0)
~~~
Unit: percent. Healthy 99–100%; warning <99%, critical <95%.

## HTTP responses by status
Compare 2xx, 4xx and 5xx request rates by exact status code.
Query:
~~~promql
sum by (code) (rate(lab_gateway_http_requests_total{namespace="$namespace",route=~"$route"}[2m]))
~~~
Unit: reqps. 5xx should be zero; compare with success % and requests/s.

## P50 latency
Median duration observed inside gateway.
Query:
~~~promql
histogram_quantile(0.50, sum by (le) (rate(lab_gateway_request_duration_seconds_bucket{namespace="$namespace",route=~"$route"}[2m])))
~~~
Unit: s. Target <0.5s; critical >2s; histogram estimates.

## P95 latency
95th percentile duration; investigate tail latency.
Query:
~~~promql
histogram_quantile(0.95, sum by (le) (rate(lab_gateway_request_duration_seconds_bucket{namespace="$namespace",route=~"$route"}[2m])))
~~~
Unit: s. Target <0.5s; critical >2s; compare with upstream failures.

## P99 latency
99th percentile duration; sensitive to rare slow calls.
Query:
~~~promql
histogram_quantile(0.99, sum by (le) (rate(lab_gateway_request_duration_seconds_bucket{namespace="$namespace",route=~"$route"}[2m])))
~~~
Unit: s. Target <1s; critical >2s; low volume makes it noisy.

## Dependency failures by route and reason
Failures observed while forwarding requests; not a direct network probe.
Query:
~~~promql
sum by (route,reason) (rate(lab_gateway_dependency_failures_total{namespace="$namespace",route=~"$route"}[2m]))
~~~
Unit: reqps. Healthy zero; warning >0.01/s; critical >0.1/s with traffic.

## Mean request duration
Sum of recorded durations divided by completed requests.
Query:
~~~promql
sum(rate(lab_gateway_request_duration_seconds_sum{namespace="$namespace",route=~"$route"}[2m])) / (sum(rate(lab_gateway_request_duration_seconds_count{namespace="$namespace",route=~"$route"}[2m])) > 0)
~~~
Unit: s. Healthy <0.5s; warning >0.5s; critical >2s.

## Optional Kubernetes infrastructure checks (not added to the dashboard)
Verify these metric names in Prometheus Explore first:
~~~promql
count(kube_pod_status_phase{namespace="inc-api-001"})
count(kube_pod_status_ready{namespace="inc-api-001"})
count(kube_pod_container_status_restarts_total{namespace="inc-api-001"})
count(kube_deployment_status_replicas_available{namespace="inc-api-001"})
count(container_cpu_usage_seconds_total{namespace="inc-api-001"})
count(container_memory_working_set_bytes{namespace="inc-api-001"})
count(kube_node_status_condition)
count(coredns_dns_requests_total)
count(node_network_receive_errs_total)
~~~
These depend on kube-state-metrics, kubelet/cAdvisor, CoreDNS and node-exporter. Missing metrics are not zero. No Ingress, Blackbox or database exporter is required in this lab. Keep any existing infrastructure dashboard. Do not create automated alerts during the reproduction.
If the Prometheus labels differ due to relabeling, inspect the actual series before adapting queries.
