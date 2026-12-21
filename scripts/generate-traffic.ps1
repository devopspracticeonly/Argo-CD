param([ValidateRange(1,1000)][int]$Count=60,[int]$Port=8085)
$Url="http://127.0.0.1:$Port/productpage"
1..$Count | ForEach-Object {
  $Code = & curl.exe -sS --max-time 10 -o NUL -w '%{http_code}' $Url
  if ($LASTEXITCODE -ne 0) { $Code = '000' }
  Write-Output "$(Get-Date -Format HH:mm:ss) request=$_ http=$Code"
  Start-Sleep -Seconds 1
}
