@echo off
setlocal
set "FC_TTR_VERSION=1.3"
set "FC_TTR_REVISION=1.3.1"
cd /d "%~dp0"
echo Filthy Casuals EVERYTHING, TTWVR 1.3.1 (Base + Archery + EZ-PZ + The Waste)
echo Start Steam and connect Virtual Desktop. Checking profile...
python -B tools\play_everything.py --with-waste --play
if errorlevel 1 (
    echo Launch did not close cleanly. See the message above.
    pause
    exit /b 1
)
