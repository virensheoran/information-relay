$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    Write-Host "Missing .venv. Run the setup steps in README.md first." -ForegroundColor Red
    exit 1
}
if (-not (Get-Command cloudflared -ErrorAction SilentlyContinue)) {
    Write-Host "cloudflared not found. Install it with: winget install Cloudflare.cloudflared" -ForegroundColor Red
    exit 1
}

Write-Host "Starting Information on http://127.0.0.1:8000 ..."
$server = Start-Process -FilePath $python `
    -ArgumentList "-m", "uvicorn", "app.main:create_app", "--factory", "--host", "127.0.0.1", "--port", "8000" `
    -PassThru -NoNewWindow

$ready = $false
for ($i = 0; $i -lt 20; $i++) {
    Start-Sleep -Milliseconds 500
    if ($server.HasExited) { break }
    try {
        $response = Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8000/ -TimeoutSec 2
        if ($response.StatusCode -eq 200) { $ready = $true; break }
    } catch {
        # not up yet
    }
}

if (-not $ready) {
    Write-Host "The server did not start. Scroll up for the error and fix it." -ForegroundColor Red
    if (-not $server.HasExited) { Stop-Process -Id $server.Id -Force }
    Read-Host "Press Enter to close"
    exit 1
}

try {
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
