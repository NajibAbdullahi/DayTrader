# DayTrader System Starter
# Starts bot and dashboard in separate PowerShell windows

$botPath = "c:\Users\NAJIB\Downloads\DayTrader\trading_bot"

# Check if venv exists
if (-not (Test-Path "$botPath\.venv")) {
    Write-Host "[ERROR] Virtual environment not found at $botPath\.venv"
    exit 1
}

# Start bot in new window
Write-Host "[OK] Starting bot..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$botPath'; .\.venv\Scripts\python.exe orchestrator.py"
Start-Sleep -Seconds 2

# Start dashboard in new window
Write-Host "[OK] Starting dashboard..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$botPath'; .\.venv\Scripts\python.exe run_dashboard.py"
Start-Sleep -Seconds 2

# Open browser
Write-Host "[OK] Opening dashboard..." -ForegroundColor Green
Start-Process "http://localhost:5000"

Write-Host ""
Write-Host "[OK] System started!" -ForegroundColor Green
Write-Host "Bot:       Running (check Terminal 1)" -ForegroundColor Cyan
Write-Host "Dashboard: http://localhost:5000 (check Terminal 2)" -ForegroundColor Cyan
Write-Host ""
Write-Host "To stop: Close each terminal window or press CTRL+C" -ForegroundColor Yellow
