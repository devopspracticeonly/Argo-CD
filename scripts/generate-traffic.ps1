1..20 | ForEach-Object { curl.exe -sS --max-time 10 -o NUL -w "HTTP %{http_code} time=%{time_total}s`n" http://127.0.0.1:18091/checkout; Start-Sleep -Seconds 1 }
