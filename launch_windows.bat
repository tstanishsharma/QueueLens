@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip install ".[ml]"
if errorlevel 1 goto failed
set "PYTHONPATH=%CD%\src"
set "QUEUELENS_DB=%CD%\queuelens.sqlite3"
".venv\Scripts\python.exe" examples\seed_dashboard.py
if errorlevel 1 goto failed
echo Open http://127.0.0.1:8000 in your browser when the server is ready.
echo Press Ctrl+C to stop.
".venv\Scripts\python.exe" -m queuelens.launch --port 8000
if errorlevel 1 goto failed
exit /b 0
:failed
echo Launch failed. Copy the error above into the project chat.
pause
exit /b 1
