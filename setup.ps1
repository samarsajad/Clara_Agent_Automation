# Clara AI Automation Pipeline - Setup Script (Windows PowerShell)
# Run this script to set up the environment

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Clara AI Automation Pipeline Setup" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Check Python version
Write-Host "Checking Python installation..." -ForegroundColor Yellow
$pythonVersion = python --version 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host "  Found: $pythonVersion" -ForegroundColor Green
} else {
    Write-Host "  ERROR: Python not found. Please install Python 3.8+" -ForegroundColor Red
    exit 1
}

# Create virtual environment (optional)
Write-Host ""
Write-Host "Creating virtual environment..." -ForegroundColor Yellow
if (!(Test-Path ".venv")) {
    python -m venv .venv
    Write-Host "  Virtual environment created at .venv" -ForegroundColor Green
} else {
    Write-Host "  Virtual environment already exists" -ForegroundColor Green
}

# Activate and install dependencies
Write-Host ""
Write-Host "Installing dependencies..." -ForegroundColor Yellow
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt --quiet
Write-Host "  Dependencies installed" -ForegroundColor Green

# Create output directories
Write-Host ""
Write-Host "Creating output directories..." -ForegroundColor Yellow
$dirs = @(
    "outputs/accounts",
    "outputs",
    "changelog",
    "n8n_data"
)
foreach ($dir in $dirs) {
    if (!(Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
    }
}
Write-Host "  Directories created" -ForegroundColor Green

# Check Docker (for n8n)
Write-Host ""
Write-Host "Checking Docker installation..." -ForegroundColor Yellow
$dockerVersion = docker --version 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host "  Found: $dockerVersion" -ForegroundColor Green
    Write-Host ""
    Write-Host "  To start n8n, run: docker-compose up -d" -ForegroundColor Cyan
} else {
    Write-Host "  Docker not found (optional - for n8n workflows)" -ForegroundColor Yellow
    Write-Host "  You can still run the Python pipelines directly" -ForegroundColor Yellow
}

# Summary
Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Setup Complete!" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next steps:" -ForegroundColor White
Write-Host "  1. Activate environment: .\.venv\Scripts\Activate.ps1" -ForegroundColor Gray
Write-Host "  2. Run full pipeline:   python scripts/batch_processor.py" -ForegroundColor Gray
Write-Host "  3. Or run individually:" -ForegroundColor Gray
Write-Host "     - Pipeline A: python scripts/pipeline_a.py data/demo_calls --batch" -ForegroundColor Gray
Write-Host "     - Pipeline B: python scripts/pipeline_b.py data/onboarding_calls --batch" -ForegroundColor Gray
Write-Host ""
Write-Host "For n8n workflows (optional):" -ForegroundColor White
Write-Host "  1. Start n8n: docker-compose up -d" -ForegroundColor Gray
Write-Host "  2. Open: http://localhost:5678" -ForegroundColor Gray
Write-Host "  3. Import workflows from /workflows folder" -ForegroundColor Gray
Write-Host ""
