@echo off
setlocal
cd /d "%~dp0"
python tools\headset_candidate.py --play
if errorlevel 1 (
    echo Headset test did not complete. See the message above.
    pause
    exit /b 1
)
