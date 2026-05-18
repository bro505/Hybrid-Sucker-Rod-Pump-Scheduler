@echo off
echo ========================================
echo Starting Hybrid Pump Scheduler
echo Full System (API + UI)
echo ========================================
cd /d "%~dp0"
echo Current directory: %CD%
echo.
echo Starting both API and UI servers...
echo.
echo API: http://127.0.0.1:8000
echo UI:  http://localhost:8501
echo.
echo Two windows will open - DO NOT CLOSE THEM
echo Press Ctrl+C in either window to stop
echo ========================================
echo.

REM Start API in new window
start "Hybrid Pump API" cmd /k "echo Starting API Server... & uvicorn app.main:app --reload"

REM Wait 3 seconds for API to start
timeout /t 3 /nobreak >nul

REM Start UI in new window
start "Hybrid Pump UI" cmd /k "echo Starting UI... & streamlit run app/ui.py"

echo.
echo Both servers started successfully!
echo Close this window if you want (the servers will keep running)
echo.
pause
