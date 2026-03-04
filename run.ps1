# Clara AI - Quick Run Script
# Runs the full pipeline on sample data

param(
    [switch]$DemoOnly,
    [switch]$OnboardingOnly,
    [switch]$Server,
    [switch]$DiffReport,
    [int]$Port = 8080
)

$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Clara AI Automation Pipeline" -ForegroundColor Cyan  
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Ensure we're in the right directory
Set-Location $PSScriptRoot

# Check if virtual environment exists
if (Test-Path ".venv\Scripts\Activate.ps1") {
    Write-Host "Activating virtual environment..." -ForegroundColor Yellow
    .\.venv\Scripts\Activate.ps1
}

if ($Server) {
    Write-Host "Starting API server on port $Port..." -ForegroundColor Green
    python scripts/api_server.py $Port
    exit
}

if ($DiffReport) {
    Write-Host "Generating diff reports..." -ForegroundColor Green
    python scripts/diff_viewer.py
    Write-Host ""
    Write-Host "Diff reports generated in outputs/accounts/*/diff_report.html" -ForegroundColor Green
    Write-Host "Index at: outputs/diff_report.html" -ForegroundColor Green
    exit
}

if ($DemoOnly) {
    Write-Host "Running Pipeline A (Demo Calls)..." -ForegroundColor Green
    Write-Host ""
    python scripts/pipeline_a.py data/demo_calls --batch --output outputs/demo_summary.json
} 
elseif ($OnboardingOnly) {
    Write-Host "Running Pipeline B (Onboarding Calls)..." -ForegroundColor Green
    Write-Host ""
    python scripts/pipeline_b.py data/onboarding_calls --batch --output outputs/onboarding_summary.json
}
else {
    Write-Host "Running Full Pipeline..." -ForegroundColor Green
    Write-Host ""
    python scripts/batch_processor.py --demo-dir data/demo_calls --onboarding-dir data/onboarding_calls
    
    Write-Host ""
    Write-Host "Generating diff reports..." -ForegroundColor Yellow
    python scripts/diff_viewer.py
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Pipeline Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Outputs saved to: outputs/accounts/" -ForegroundColor White
Write-Host "Summary report:   outputs/full_run_report.json" -ForegroundColor White
Write-Host "Diff index:       outputs/diff_report.html" -ForegroundColor White
Write-Host ""
