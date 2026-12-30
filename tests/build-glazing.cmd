@echo off
setlocal
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0.."
cl /nologo /std:c++17 /EHsc /W4 tests\glazing-hit.cpp /Fo:build\vehicle-vr\glazing-hit.obj /Fe:build\vehicle-vr\glazing-hit.exe
if errorlevel 1 exit /b 1
build\vehicle-vr\glazing-hit.exe
