# TechStore single-project local launcher - Windows PowerShell 5.1+
# Includes the 2.20 GiB demo dataset within this project; no download/install step.
$ErrorActionPreference = 'Stop'

try {
    $root = Split-Path -Parent $MyInvocation.MyCommand.Path
    Set-Location -LiteralPath $root
    Write-Host ''
    Write-Host '======= TECHSTORE DEVOPS: CHAY TOAN BO DU AN =======' -ForegroundColor Cyan

    $db = Join-Path $root 'backend\prisma\data\techstore.db'
    $gallery = Join-Path $root 'backend\public\images\products\demo-gallery'
    $manifest = Join-Path $root 'backend\prisma\data\demo-manifest.json'
    foreach ($path in @($db, $gallery, $manifest)) {
        if (-not (Test-Path -LiteralPath $path)) {
            throw "Thieu du lieu: $path. Hay giai nen ZIP FULL, khong phai ZIP source-only."
        }
    }
    $expected = (Get-Content -LiteralPath $manifest -Raw | ConvertFrom-Json).photos
    $found = @(Get-ChildItem -LiteralPath $gallery -Recurse -File -Filter '*.jpg').Count
    if ($found -ne $expected) {
        throw "Thieu anh san pham: tim thay $found/$expected. Kiem tra viec giai nen ZIP."
    }
    Write-Host "[OK] Anh san pham: $found; database: $([math]::Round((Get-Item -LiteralPath $db).Length / 1MB, 1)) MiB" -ForegroundColor Green
    $devopsLog = Join-Path $root "data\devops\nginx-access-simulated.jsonl"
    if (-not (Test-Path -LiteralPath $devopsLog)) { throw "Thieu log DevOps mo phong: $devopsLog" }
    Write-Host "[OK] Log DevOps mo phong: $([math]::Round((Get-Item $devopsLog).Length / 1GB, 2)) GiB" -ForegroundColor Green

    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
        throw 'Khong tim thay Docker. Hay cai Docker Desktop va mo Docker Desktop truoc.'
    }
    & docker compose version | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Docker Compose khong kha dung.' }
    & docker info --format '{{.ServerVersion}}' | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Docker Engine chua chay. Hay mo Docker Desktop va thu lai.' }
    Write-Host '[OK] Docker Engine va Docker Compose' -ForegroundColor Green

    # Keep existing .env and secrets. If no secret is set, generate a secure local value.
    $envFile = Join-Path $root '.env'
    if (-not (Test-Path -LiteralPath $envFile)) {
        Copy-Item -LiteralPath (Join-Path $root '.env.example') -Destination $envFile
    }
    $content = [System.IO.File]::ReadAllText($envFile)
    if ($content -notmatch '(?m)^JWT_SECRET\s*=') {
        $content += "`r`nJWT_SECRET=`r`n"
    }
    # Treat JWT_SECRET=, JWT_SECRET="" and JWT_SECRET='' as unset.
    if ($content -match '(?m)^JWT_SECRET[ \t]*=[ \t]*(?:""|\x27\x27)?[ \t]*(?:#.*)?$') {
        $bytes = New-Object byte[] 48
        $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
        try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
        $secret = [Convert]::ToBase64String($bytes)
        $content = [regex]::Replace($content, '(?m)^JWT_SECRET[ \t]*=[ \t]*(?:""|\x27\x27)?[ \t]*(?:#.*)?$', "JWT_SECRET=$secret")
        [System.IO.File]::WriteAllText($envFile, $content, (New-Object System.Text.UTF8Encoding $false))
        Write-Host '[OK] Da tao JWT_SECRET ngau nhien trong .env (khong hien thi secret).' -ForegroundColor Green
    } else {
        Write-Host '[OK] Su dung .env hien co.' -ForegroundColor Green
    }

    Write-Host '[INFO] Neu muon kiem tra sau SQLite, chay: py scripts/verify_demo_dataset.py --samples 0 (tuy chon).'

    Write-Host '[INFO] Dang build va khoi dong backend + frontend...'
    & docker compose up -d --build
    if ($LASTEXITCODE -ne 0) { throw 'Docker Compose that bai. Xem log bang: docker compose logs --tail=100' }
    & docker compose ps
    Write-Host ''
    Write-Host 'Mo trang web:       http://localhost:8080' -ForegroundColor Green
    Write-Host 'Kiem tra backend:   http://localhost:4000/api/ready' -ForegroundColor Green
    Write-Host 'Tai khoan demo:     admin@gmail.com / admin123 (chi su dung local)' -ForegroundColor Yellow
    Write-Host 'Dung website:       docker compose down'
    Write-Host ''
} catch {
    Write-Host ''
    Write-Host ('LOI: ' + $_.Exception.Message) -ForegroundColor Red
    Write-Host 'Xem huong dan: HUONG_DAN_CHAY_WINDOWS.md' -ForegroundColor Yellow
    exit 1
}
