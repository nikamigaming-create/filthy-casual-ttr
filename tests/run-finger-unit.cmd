@echo off
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0.."
cl /nologo /std:c++17 /EHsc /W4 tests\finger-approach.cpp /Fo:build\finger-approach.obj /Fe:build\finger-approach.exe
if errorlevel 1 exit /b 1
build\finger-approach.exe
