@echo off
setlocal
cd /d "%~dp0"
python -B tools\regular_flashlight.py --play
if errorlevel 1 pause
