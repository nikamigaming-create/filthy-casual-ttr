@echo off
setlocal
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0.."
cl /nologo /std:c++17 /EHsc /O2 tests\shadow-visibility.cpp /Fo:build\shadow-visibility.obj /Fe:build\shadow-visibility.exe
if errorlevel 1 exit /b 1
build\shadow-visibility.exe
