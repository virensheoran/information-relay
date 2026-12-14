$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

Write-Host "Starting Information on http://127.0.0.1:8000 ..."
$server = Start-Process -FilePath $python `
    -ArgumentList "-m", "uvicorn", "app.main:create_app", "--factory", "--host", "127.0.0.1", "--port", "8000" `
    -PassThru -NoNewWindow

try {
    Start-Sleep -Seconds 2
    Write-Host ""
    Write-Host "Local site: http://127.0.0.1:8000"
    Write-Host "Starting Cloudflare quick tunnel (public URL prints below)..."
    Write-Host ""
    cloudflared tunnel --url http://127.0.0.1:8000
}
finally {
    Write-Host "Stopping server..."
    Stop-Process -Id $server.Id -Force -ErrorAction SilentlyContinue
}
