# ==============================================================================
# IPO Bulletin Automation - Quick Start PowerShell Script
# ==============================================================================
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  IPO BULLETIN AI CONTENT ENGINE - ONE-CLICK SETUP" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# 1. Check Python
$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCmd) {
    Write-Host "`n[!] Python is not installed. Installing Python 3.12 via winget..." -ForegroundColor Yellow
    winget install -e --id Python.Python.3.12 --silent --accept-package-agreements --accept-source-agreements
    $env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
}

Write-Host "`n[✓] Python verified." -ForegroundColor Green

# 2. Install requirements
Write-Host "`n[2/3] Installing Python dependencies..." -ForegroundColor Cyan
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

# 3. Prompt for credentials if .env doesn't exist
$envFile = Join-Path $PSScriptRoot ".env"
if (-not (Test-Path $envFile)) {
    Write-Host "`n[3/3] Setting up your private credentials..." -ForegroundColor Cyan
    python setup_credentials.py
} else {
    Write-Host "`n[3/3] Credentials file (.env) already exists." -ForegroundColor Green
    Write-Host "To update credentials, run: python setup_credentials.py" -ForegroundColor Gray
}

Write-Host "`n[✓] Setup complete! To start publishing, run:" -ForegroundColor Green
Write-Host "    python run_pipeline.py`n" -ForegroundColor White
