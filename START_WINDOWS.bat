@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  python -m venv .venv
  if errorlevel 1 goto failed
  .venv\Scripts\python.exe -m pip install -r requirements.txt
  if errorlevel 1 goto failed
)
echo Open http://127.0.0.1:8000 in your browser. To use live models, configure the environment variables described in README.md before launching.
.venv\Scripts\python.exe -m faultline serve
exit /b %errorlevel%
:failed
echo Setup failed. Check Python and internet access, then follow README.md.
pause
exit /b 1
