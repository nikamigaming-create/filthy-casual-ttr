@echo off
setlocal
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0.."
cl /nologo /std:c++17 /EHsc /W4 /O2 tests\features-unit.cpp /Fo:build\features-unit.obj /Fe:build\features-unit.exe
if errorlevel 1 exit /b 1
build\features-unit.exe
exit /b %errorlevel%
