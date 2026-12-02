1..30 | ForEach-Object {
 curl.exe --max-time 8 -sS -o NUL -w "HTTP %{http_code} time %{time_total}s`n" http://localhost:18100/checkout
 Start-Sleep -Seconds 1
}
