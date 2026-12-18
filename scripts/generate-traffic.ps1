param(
    [string]$Url = "http://127.0.0.1:18023/checkout",
    [ValidateRange(1,10000)][int]$Count = 120,
    [ValidateRange(100,60000)][int]$DelayMs = 1000
)
if (-not (Get-Command curl.exe -ErrorAction SilentlyContinue)) { throw "curl.exe is required." }
$results = @{}
for ($i = 1; $i -le $Count; $i++) {
    $line = & curl.exe --silent --show-error --max-time 5 --output NUL --write-out "%{http_code} %{time_total}" -X POST -H "Content-Type: application/json" --data "{}" $Url
    $code = if ($LASTEXITCODE -eq 0 -and $line -match '^\d{3} ') { ($line -split ' ')[0] } else { "transport_error" }
    if (-not $results.ContainsKey($code)) { $results[$code] = 0 }
    $results[$code]++
    Write-Host "$(Get-Date -Format o) request=$i status_latency=$line"
    Start-Sleep -Milliseconds $DelayMs
}
$results.GetEnumerator() | Sort-Object Name | Format-Table Name, Value
