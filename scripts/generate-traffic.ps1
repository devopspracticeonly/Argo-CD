1..30 | ForEach-Object {
  foreach ($port in @(18110,18111)) {
    curl.exe -sS --max-time 3 -o NUL -w "port=$port HTTP=%{http_code} time=%{time_total}\n" "http://127.0.0.1:$port/"
  }
  Start-Sleep -Seconds 1
}
