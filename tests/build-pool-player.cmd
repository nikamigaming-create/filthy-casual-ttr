@echo off
setlocal
cd /d "%~dp0.."
call .\msvc32.cmd
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /O2 /EHsc tests\pool-player.cpp /Fo:build\pool-vr\player.obj /Fe:build\pool-vr\player.exe
exit /b %errorlevel%
