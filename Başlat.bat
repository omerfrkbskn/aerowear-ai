@echo off
chcp 65001 >nul
echo HavaStil AI (Ag Erisimi Acik) baslatiliyor...

start "HavaStil Backend" cmd /k "cd /d "%~dp0backend" && .venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000"
timeout /t 2 /nobreak >nul

start "HavaStil Frontend" cmd /k "cd /d "%~dp0frontend" && npm run build && npm run start -- -H 0.0.0.0"
timeout /t 12 /nobreak >nul

start "" "http://localhost:3000"