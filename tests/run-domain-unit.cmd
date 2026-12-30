@echo off
setlocal
cd /d "%~dp0.."
call .\msvc32.cmd
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /I. /Ipool-vr "tests\%~1.cpp" /Fo:"%~2\%~1.obj" /Fe:"%~2\%~1.exe"
if errorlevel 1 exit /b 1
"%~2\%~1.exe"
exit /b %errorlevel%
