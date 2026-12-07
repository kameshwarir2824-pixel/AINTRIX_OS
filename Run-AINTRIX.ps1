# AINTRIX OS one-click local runner (Windows, development/synthetic data only)
# Usage: put this file inside the AINTRIX_OS folder (next to docker-compose.yml),
# then right-click it -> "Run with PowerShell".

$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

function Pause-Exit($msg) { Write-Host $msg -ForegroundColor Yellow; Read-Host "Press Enter to close"; exit 1 }
function Rand($n) { -join ((48..57 + 97..122) | Get-Random -Count $n | ForEach-Object { [char]$_ }) }

if (-not (Test-Path "docker-compose.yml")) { Pause-Exit "docker-compose.yml not found. Put this script inside the AINTRIX_OS folder." }

# 1. Docker
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Host "Docker not found. Installing Docker Desktop with winget (approve the admin prompt)..." -ForegroundColor Cyan
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) { Pause-Exit "winget not available. Install Docker Desktop manually from docker.com, restart, then run this script again." }
    winget install -e --id Docker.DockerDesktop --accept-package-agreements --accept-source-agreements
    Pause-Exit "Docker Desktop installed. RESTART your PC, open Docker Desktop once and wait until it says Running, then run this script again."
}

Write-Host "Waiting for the Docker engine..." -ForegroundColor Cyan
$ok = $false
for ($i = 0; $i -lt 40; $i++) { docker info *> $null; if ($LASTEXITCODE -eq 0) { $ok = $true; break }; Start-Sleep 5 }
if (-not $ok) { Pause-Exit "Docker engine is not running. Open Docker Desktop, wait until it says Running, then run this script again." }

# 2. .env with random passwords
if (-not (Test-Path ".env")) {
    $e = Get-Content ".env.example" -Raw
    $e = $e.Replace("change_this_db_root_password_here", (Rand 24))
    $e = $e.Replace("change_this_db_user_password_here", (Rand 24))
    $e = $e.Replace("change_this_to_a_strong_password_here", (Rand 16))
    $e = $e.Replace("generate_a_random_32_byte_secret_key_here", (Rand 48))
    [System.IO.File]::WriteAllText("$PSScriptRoot\.env", $e)
    Write-Host "Created .env with random passwords." -ForegroundColor Green
}
$envMap = @{}
Get-Content ".env" | Where-Object { $_ -match "^\s*[A-Z_]+=" } | ForEach-Object { $k, $v = $_ -split "=", 2; $envMap[$k.Trim()] = $v.Trim() }

New-Item -ItemType Directory -Force -Path deploy\backups, deploy\logs, deploy\ssl | Out-Null

# 3. Build and start (first time takes 10-30 minutes)
Write-Host "Building images (first time is slow)..." -ForegroundColor Cyan
docker compose build
docker compose up -d db redis-cache redis-queue
docker compose up -d configurator
docker compose up -d

# 4. Wait for backend, then create the site once
Write-Host "Waiting for backend..." -ForegroundColor Cyan
Start-Sleep 30
$site = $envMap["AINTRIX_SITE_NAME"]
docker compose exec -T backend bash -c "test -d sites/$site" *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Creating site $site ..." -ForegroundColor Cyan
    docker compose exec -T backend bench new-site $site --admin-password $envMap["ADMIN_PASSWORD"] --db-root-password $envMap["DB_ROOT_PASSWORD"] --install-app erpnext --install-app aintrix_os
}

$port = $envMap["AINTRIX_HTTP_PORT"]; if (-not $port) { $port = "80" }
Write-Host ""
Write-Host "DONE. Open http://localhost:$port  (user: Administrator, password is ADMIN_PASSWORD in the .env file)" -ForegroundColor Green
Write-Host "Stop later with:  docker compose down" -ForegroundColor Gray
Start-Process "http://localhost:$port"
Read-Host "Press Enter to close"
