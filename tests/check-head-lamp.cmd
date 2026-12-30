@echo off
setlocal
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0.."
cl /nologo /std:c++17 /EHsc /W4 /O2 tests\head-lamp.cpp /Fo:build\head-lamp.obj /Fe:build\head-lamp.exe
if errorlevel 1 exit /b 1
build\head-lamp.exe
exit /b %errorlevel%
