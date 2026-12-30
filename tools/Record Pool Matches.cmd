@echo off
where py.exe >nul 2>&1
if errorlevel 1 (
    echo Install Python 3 and enable its Windows launcher before using this recorder.
    pause
    exit /b 1
)
py -3 "%~dp0record-pool-matches.py" %*
pause
