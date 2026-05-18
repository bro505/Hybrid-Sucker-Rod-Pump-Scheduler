@echo off
echo ========================================
echo Starting Hybrid Pump Scheduler API
echo ========================================
cd /d "%~dp0"
echo Current directory: %CD%
echo.
echo Starting uvicorn server...
echo API will be available at: http://127.0.0.1:8000
echo API Documentation: http://127.0.0.1:8000/docs
echo.
echo Press Ctrl+C to stop the server
echo ========================================
uvicorn app.main:app --reload
pause
