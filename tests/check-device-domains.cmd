@echo off
setlocal
cd /d "%~dp0.."
call .\msvc32.cmd
if errorlevel 1 exit /b 1
if not exist build mkdir build
cl /nologo /std:c++17 /EHsc /W4 tests\device-domains.cpp /Fo:build\device-domains.obj /Fe:build\device-domains.exe
if errorlevel 1 exit /b 1
build\device-domains.exe
exit /b %errorlevel%
