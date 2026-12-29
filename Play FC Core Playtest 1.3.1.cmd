@echo off
setlocal
cd /d "%~dp0"
echo FILTHY CASUALS CORE  /  TTWVR 1.3.1  /  HEADSET PLAYTEST
echo Connect Virtual Desktop first. The checklist opens in your browser.
start "" "%~dp0docs\Core-headset-checklist.html"
python -B tools\core_headset.py --play
if errorlevel 1 pause
