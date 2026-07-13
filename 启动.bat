@echo off
chcp 65001 >nul
echo ========================================
echo   FineLab V1.0 - System 5 Starting...
echo ========================================
echo.
echo [1/2] Starting server...
start "FineLab" /min cmd /c ".venv\Scripts\python.exe main.py"
echo [2/2] Waiting for server to be ready...
timeout /t 4 /nobreak >nul
start http://localhost:8005
echo.
echo Browser opened. If it doesn't load, refresh the page.
echo Close the "FineLab" window or press Ctrl+C there to stop.
pause
