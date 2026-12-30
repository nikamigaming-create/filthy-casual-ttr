@echo off
setlocal
cd /d "%~dp0"
if not exist "outputs\Filthy-Casuals-1.3-Checklist.html" (
    echo Missing checklist. Run python -B tools\headset_checklist.py
    pause
    exit /b 1
)
start "" "%~dp0outputs\Filthy-Casuals-1.3-Checklist.html"
