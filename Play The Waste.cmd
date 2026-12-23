@echo off
setlocal
cd /d "%~dp0"
echo The Waste - local headset playtest
echo Start Steam and connect Virtual Desktop. Checking the separate test profile...
python -B tools\play_waste.py --play
if errorlevel 1 (
    echo The Waste playtest did not close cleanly. See the message above.
    pause
    exit /b 1
)
