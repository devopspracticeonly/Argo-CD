param([string]$BaseUrl='http://127.0.0.1:18080')
$ErrorActionPreference='Stop'
if (-not (Get-Command curl.exe -ErrorAction SilentlyContinue)) { throw 'curl.exe required' }
foreach ($route in @('users','orders','payments')) {
  Write-Host "`n=== GET /$route ==="
  & curl.exe --fail-with-body --silent --show-error --max-time 10 --include "$BaseUrl/$route"
  if ($LASTEXITCODE -ne 0) { throw "API test failed: $route" }
}
Write-Host 'All three routes returned successful HTTP responses.'
