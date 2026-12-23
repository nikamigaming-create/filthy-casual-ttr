@echo off
cd /d "%~dp0"
python tools\object-gallery\serve.py --open
if errorlevel 1 pause
