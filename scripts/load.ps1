param([string]$Url)
$ok = 0; $ko = 0
$body = '{"hour": 18, "temperature": 5, "humidity": 60}'
while ($true) {
    try {
        Invoke-RestMethod -Method Post -Uri "$Url/predict" -ContentType "application/json" -Body $body -TimeoutSec 2 | Out-Null
        $ok++
    } catch { $ko++ }
    Write-Host "OK=$ok ERREURS=$ko"
    Start-Sleep -Milliseconds 200
}