@echo off
echo ========================================
echo Starting Hybrid Pump Scheduler UI
echo ========================================
cd /d "%~dp0"
echo Current directory: %CD%
echo.
echo Starting Streamlit...
echo UI will open automatically in your browser
echo URL: http://localhost:8501
echo.
echo Press Ctrl+C to stop the server
echo ========================================
streamlit run app/ui.py
pause
