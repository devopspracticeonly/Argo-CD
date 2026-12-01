#!/usr/bin/env bash
for i in {1..30}; do curl -sS --max-time 15 -o /dev/null -w "%{http_code} %{time_total}\n" http://localhost:18090/order; sleep 1; done
