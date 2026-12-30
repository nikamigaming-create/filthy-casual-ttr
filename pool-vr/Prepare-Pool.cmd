@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Prepare-Pool.ps1" %*
set "setupExit=%errorlevel%"
if not "%setupExit%"=="0" echo Setup failed. Read the message above; the original mod was not modified.
pause
exit /b %setupExit%
