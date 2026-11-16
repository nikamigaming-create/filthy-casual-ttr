@echo off
setlocal
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0.."
cl /nologo /std:c++17 /EHsc /W4 tests\world-lighting-shaders.cpp /Fo:build\world-lighting-shaders.obj /Fe:build\world-lighting-shaders.exe
if errorlevel 1 exit /b 1
build\world-lighting-shaders.exe
exit /b %errorlevel%
