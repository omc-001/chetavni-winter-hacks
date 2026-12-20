$ErrorActionPreference = 'Continue'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

Write-Host 'Chetavni demo launcher' -ForegroundColor Cyan

# Start LocalStack when Docker Desktop is installed and its daemon is reachable.
$Docker = Get-Command docker -ErrorAction SilentlyContinue
if ($Docker) {
    docker info *> $null
    if ($LASTEXITCODE -eq 0) {
        docker compose up -d
        if ($LASTEXITCODE -eq 0) { Write-Host 'LocalStack started (S3 + DynamoDB).' -ForegroundColor Green }
        else { Write-Host 'Docker is available, but LocalStack could not start; API will use offline_fallback.' -ForegroundColor Yellow }
    } else { Write-Host 'Docker is installed but not running; start Docker Desktop for AWS persistence.' -ForegroundColor Yellow }
} else { Write-Host 'Docker not found; API will use offline_fallback.' -ForegroundColor Yellow }

try { Invoke-RestMethod http://127.0.0.1:8000/healthz -TimeoutSec 2 | Out-Null; Write-Host 'Backend already running.' }
catch {
    $py = Get-Command python -ErrorAction SilentlyContinue
    if (-not $py) { $py = Get-Command py -ErrorAction SilentlyContinue }
    if (-not $py) { throw 'Python was not found. Install Python 3.11+ and rerun run.ps1.' }
    $exe = $py.Source
    $args = if ($py.Name -eq 'py.exe' -or $py.Name -eq 'py') { @('-3.11','backend\app.py') } else { @('backend\app.py') }
    $logDir = Join-Path $Root 'work'
    New-Item -ItemType Directory -Force -Path $logDir | Out-Null
    Start-Process -FilePath $exe -ArgumentList $args -WorkingDirectory $Root -WindowStyle Hidden -RedirectStandardOutput (Join-Path $logDir 'backend.log') -RedirectStandardError (Join-Path $logDir 'backend-error.log')
    $ready = $false
    for ($i=0; $i -lt 30; $i++) {
        Start-Sleep -Milliseconds 500
        try { Invoke-RestMethod http://127.0.0.1:8000/healthz -TimeoutSec 1 | Out-Null; $ready=$true; break } catch {}
        if (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue) { $ready=$true; break }
    }
    if (-not $ready) {
        $details = Get-Content (Join-Path $logDir 'backend-error.log') -Raw -ErrorAction SilentlyContinue
        throw "Backend did not listen on port 8000. See work\backend-error.log. $details"
    }
    Write-Host 'Backend started on port 8000.' -ForegroundColor Green
}

$web = Get-NetTCPConnection -LocalPort 8080 -State Listen -ErrorAction SilentlyContinue
if (-not $web) {
    $py = Get-Command python -ErrorAction SilentlyContinue
    if (-not $py) { $py = Get-Command py -ErrorAction SilentlyContinue }
    $exe=$py.Source
    $args=if ($py.Name -eq 'py.exe' -or $py.Name -eq 'py') { @('-3.11','-m','http.server','8080','--bind','0.0.0.0') } else { @('-m','http.server','8080','--bind','0.0.0.0') }
    Start-Process -FilePath $exe -ArgumentList $args -WorkingDirectory $Root -WindowStyle Hidden
    Start-Sleep -Seconds 1
    Write-Host 'Static frontend server started on port 8080.' -ForegroundColor Green
} else { Write-Host 'Port 8080 already has a listener; using it for the frontend.' -ForegroundColor Yellow }

Write-Host ''
Write-Host 'Open: http://localhost:8080/frontend/' -ForegroundColor Cyan
Write-Host 'Backend health: http://localhost:8000/healthz'
