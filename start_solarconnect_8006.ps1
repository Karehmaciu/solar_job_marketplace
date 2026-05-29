$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = Join-Path $Root ".venv\Scripts\python.exe"
$Log = Join-Path $Root "flask-live.log"
$ErrorLog = Join-Path $Root "flask-live-error.log"

Set-Location -LiteralPath $Root

if (-not (Test-Path -LiteralPath $Python)) {
    Write-Host "Virtual environment was not found. Creating it now..."
    python -m venv .venv
    & $Python -m pip install -r requirements.txt
}

Write-Host "Starting Off Grid Energy Alternative Technologies..."
Write-Host "URL: http://127.0.0.1:8006"
Write-Host "Keep this window open while using the site."
Write-Host ""

$env:FLASK_APP = "run.py"
Start-Process -FilePath $Python `
    -ArgumentList @("-m", "flask", "--app", "run.py", "run", "--host", "127.0.0.1", "--port", "8006") `
    -WorkingDirectory $Root `
    -RedirectStandardOutput $Log `
    -RedirectStandardError $ErrorLog `
    -WindowStyle Hidden

Start-Sleep -Seconds 3

try {
    Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:8006/" -TimeoutSec 5 | Out-Null
    Write-Host "Server is running. Opening browser..."
    Start-Process "http://127.0.0.1:8006/login"
} catch {
    Write-Host "Server did not respond yet. Error log:"
    if (Test-Path -LiteralPath $ErrorLog) {
        Get-Content -Tail 80 -LiteralPath $ErrorLog
    } else {
        Write-Host "No error log was created."
    }
}

Write-Host ""
Write-Host "Press Enter to close this launcher window. The server may keep running in the background."
Read-Host
