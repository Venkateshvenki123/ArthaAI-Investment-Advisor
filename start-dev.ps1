# Launch ArthaAI Backend (FastAPI :8000) and Frontend (Vite :5173) in parallel windows
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Write-Host "Starting ArthaAI Backend on http://127.0.0.1:8000 ..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\backend'; python -m uvicorn app.main:app --reload --port 8000"
Write-Host "Starting ArthaAI Frontend on http://localhost:5173 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\frontend'; & 'C:\Program Files\nodejs\npm.cmd' run dev"
