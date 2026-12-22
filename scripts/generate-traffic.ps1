param([ValidateRange(1,10000)][int]$Count=180,[string]$BaseUrl='http://127.0.0.1:18080')
$ErrorActionPreference='Stop'
if (-not (Get-Command curl.exe -ErrorAction SilentlyContinue)) { throw 'curl.exe is required' }
# Use a file instead of inline JSON to avoid Windows PowerShell native quote conversion.
$payload=New-TemporaryFile
try {
  [System.IO.File]::WriteAllText($payload.FullName,'{"sku":"BOOK-01","quantity":1}')
  for ($i=1; $i -le $Count; $i++) {
    Write-Host "$(Get-Date -Format o) catalog"
    & curl.exe -sS --max-time 8 -o NUL -w 'HTTP %{http_code} time=%{time_total}s\n' "$BaseUrl/api/v1/catalog"
    Write-Host "$(Get-Date -Format o) checkout"
    & curl.exe -sS --max-time 8 -o NUL -w 'HTTP %{http_code} time=%{time_total}s\n' -X POST -H 'Content-Type: application/json' --data "@$($payload.FullName)" "$BaseUrl/api/v1/checkout"
    Start-Sleep -Seconds 1
  }
} finally { Remove-Item -LiteralPath $payload.FullName -Force }
