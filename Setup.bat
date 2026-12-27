@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" py -3 -m venv .venv
if not exist ".venv\Scripts\python.exe" goto failed
".venv\Scripts\python.exe" -m pip install --only-binary=:all: -r requirements.txt || goto failed
".venv\Scripts\python.exe" -B -c "import server, quickjs" || goto failed
echo Ready. Open Start Silksong Map.bat.
pause
exit /b 0
:failed
echo Setup failed. Check Python, the py launcher and your internet connection.
pause
exit /b 1
