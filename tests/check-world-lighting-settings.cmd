@echo off
setlocal
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0.."
cl /nologo /std:c++17 /EHsc /W4 tests\world-lighting-settings.cpp /Fo:build\world-lighting-settings.obj /Fe:build\world-lighting-settings.exe
if errorlevel 1 exit /b 1
build\world-lighting-settings.exe
exit /b %errorlevel%
