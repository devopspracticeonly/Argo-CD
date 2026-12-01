1..30 | ForEach-Object { curl.exe -sS --max-time 15 -o NUL -w "%{http_code} %{time_total}`n" http://localhost:18090/order; Start-Sleep 1 }
