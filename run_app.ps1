# SoilPeptide AI - One-command demo launcher
# Run from the project root: .\run_app.ps1

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
$FrontendDir = Join-Path $Root "frontend"
$FrontendUrl = "http://127.0.0.1:5173"

Write-Host ""
Write-Host "╔═══════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║       SoilPeptide AI - Demo Launcher      ║" -ForegroundColor Cyan
Write-Host "╚═══════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host ""

# -- Activate venv if it exists --
$VenvActivate = Join-Path $Root ".venv\Scripts\Activate.ps1"
if (Test-Path $VenvActivate) {
    Write-Host "[1/3] Activating virtual environment..." -ForegroundColor Green
    & $VenvActivate
} else {
    Write-Host "[1/3] No .venv found — using system Python." -ForegroundColor Yellow
}

# -- Install API dependencies --
Write-Host "[2/4] Installing API dependencies..." -ForegroundColor Green
pip install -q -r (Join-Path $Root "requirements-api.txt")

# -- Start FastAPI server in background --
Write-Host "[3/4] Starting FastAPI server on http://127.0.0.1:8000 ..." -ForegroundColor Green
$ApiJob = Start-Job -ScriptBlock {
    param($root)
    Set-Location $root
    & python -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
} -ArgumentList $Root

# -- Start Vite dev server (if npm is available) --
$UiJob = $null
if (Get-Command npm -ErrorAction SilentlyContinue) {
    if (Test-Path (Join-Path $FrontendDir "package.json")) {
        Write-Host "[4/4] Starting Vite dev server on $FrontendUrl ..." -ForegroundColor Green
        $UiJob = Start-Job -ScriptBlock {
            param($frontend)
            Set-Location $frontend
            if (-not (Test-Path "node_modules")) {
                npm install
            }
            npm run dev
        } -ArgumentList $FrontendDir
    } else {
        Write-Host "[4/4] Frontend package.json not found. Skipping UI." -ForegroundColor Yellow
    }
} else {
    Write-Host "[4/4] npm not found. Install Node.js to run the UI." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Waiting for servers to be ready..." -ForegroundColor Gray
Start-Sleep -Seconds 4

# -- Open frontend in browser --
if ($UiJob) {
    Write-Host "Opening frontend: $FrontendUrl" -ForegroundColor Cyan
    Start-Process $FrontendUrl
} else {
    Write-Host "Opening API docs: http://127.0.0.1:8000/docs" -ForegroundColor Cyan
    Start-Process "http://127.0.0.1:8000/docs"
}

Write-Host ""
Write-Host "✅  SoilPeptide AI is running!" -ForegroundColor Green
if ($UiJob) {
    Write-Host "   Frontend : $FrontendUrl" -ForegroundColor White
}
Write-Host "   API      : http://127.0.0.1:8000" -ForegroundColor White
Write-Host "   API Docs : http://127.0.0.1:8000/docs" -ForegroundColor White
Write-Host ""
Write-Host "Press Ctrl+C to stop the server." -ForegroundColor Gray

# -- Keep alive: stream server logs --
try {
    while ($true) {
        Receive-Job $ApiJob | Write-Host -ForegroundColor DarkGray
        if ($UiJob) {
            Receive-Job $UiJob | Write-Host -ForegroundColor DarkGray
        }
        Start-Sleep -Seconds 1
        if ($ApiJob.State -eq "Failed") {
            Write-Host "ERROR: API server crashed. Check logs above." -ForegroundColor Red
            break
        }
        if ($UiJob -and $UiJob.State -eq "Failed") {
            Write-Host "ERROR: UI server crashed. Check logs above." -ForegroundColor Red
            break
        }
    }
} finally {
    Stop-Job $ApiJob
    Remove-Job $ApiJob
    if ($UiJob) {
        Stop-Job $UiJob
        Remove-Job $UiJob
    }
    Write-Host "Server stopped." -ForegroundColor Gray
}
