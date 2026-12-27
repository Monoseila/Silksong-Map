@echo off
setlocal
cd /d "%~dp0"
title Pharloom - Local map and read-only game link
set "PYTHONUTF8=1"
if not exist "game.py" goto incomplete
if not exist "data\game.json" goto incomplete
if not exist "reader\codec.js" goto incomplete
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -B "server.py" --browser
) else (
    echo Run Setup.bat first.
    pause
    exit /b 1
)
if errorlevel 1 (
    echo Could not start the atlas. See README.md for troubleshooting.
    pause
    exit /b 1
)
exit /b 0
:incomplete
echo Missing map files. Extract the complete ZIP into one writable folder.
pause
exit /b 1
