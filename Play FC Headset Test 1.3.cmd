@echo off
setlocal
set "FC_TTR_VERSION=1.3"
set "FC_TTR_REVISION=1.3.1"
cd /d "%~dp0"
echo Filthy Casuals - TTR 1.3.1 headset playtest
echo Start Steam and connect Virtual Desktop. Checking the separate test profile...
python -B tools\headset_candidate.py --play
if errorlevel 1 (
    echo Headset test did not complete. See the message above.
    pause
    exit /b 1
)
