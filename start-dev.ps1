
# ==========================================
# AgentSentinel - Development Startup
# Uses the test database with 2,033 activities
# ==========================================

$ErrorActionPreference = "Stop"

$ProjectRoot = $PSScriptRoot
$BackendPath = Join-Path $ProjectRoot "backend"
$FrontendPath = Join-Path $ProjectRoot "frontend"

$VenvPython = Join-Path $BackendPath "venv314\Scripts\python.exe"
$TestDatabase = Join-Path $BackendPath "agentsentinel_test.db"

Write-Host ""
Write-Host "======================================" -ForegroundColor Cyan
Write-Host "   AgentSentinel Development Startup" -ForegroundColor Cyan
Write-Host "======================================" -ForegroundColor Cyan

# Check required files
if (!(Test-Path $VenvPython)) {
    throw "Backend virtual environment not found: $VenvPython"
}

if (!(Test-Path $TestDatabase)) {
    throw "Test database not found: $TestDatabase"
}

if (!(Test-Path (Join-Path $FrontendPath "package.json"))) {
    throw "Frontend package.json not found."
}

# Select the test database
$env:AGENTSENTINEL_DB = $TestDatabase

Write-Host ""
Write-Host "Database selected:" -ForegroundColor Green
Write-Host $env:AGENTSENTINEL_DB -ForegroundColor Yellow

# Verify database connection and activity count
Push-Location $BackendPath

try {
    $Check = & $VenvPython -c "from database import DB_PATH, connect; con=connect(); print('DATABASE:', DB_PATH); print('ACTIVITIES:', con.execute('SELECT COUNT(*) FROM activities').fetchone()[0]); print('ALERTS:', con.execute('SELECT COUNT(*) FROM alerts').fetchone()[0]); con.close()"

    if ($LASTEXITCODE -ne 0) {
        throw "Database verification failed."
    }

    $Check | ForEach-Object {
        Write-Host $_ -ForegroundColor Green
    }
}
finally {
    Pop-Location
}

Write-Host ""
Write-Host "Starting AgentSentinel servers..." -ForegroundColor Cyan

# Start backend
$BackendCommand = "Set-Location '$BackendPath'; `$env:AGENTSENTINEL_DB='$TestDatabase'; & '$VenvPython' -m uvicorn main:app --reload"

Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-ExecutionPolicy", "Bypass",
    "-Command", $BackendCommand
)

Start-Sleep -Seconds 3

# Start frontend
$FrontendCommand = "Set-Location '$FrontendPath'; npm.cmd run dev"

Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-ExecutionPolicy", "Bypass",
    "-Command", $FrontendCommand
)

Write-Host ""
Write-Host "======================================" -ForegroundColor Green
Write-Host " AgentSentinel servers are starting!" -ForegroundColor Green
Write-Host "======================================" -ForegroundColor Green
Write-Host "Backend:  http://localhost:8000" -ForegroundColor Cyan
Write-Host "Frontend: http://localhost:5173" -ForegroundColor Cyan
Write-Host ""
Write-Host "Using agentsentinel_test.db" -ForegroundColor Yellow


#http://127.0.0.1:8000/docs - Backend
#http://localhost:5173/  - Frontend         .\start-dev.ps1     