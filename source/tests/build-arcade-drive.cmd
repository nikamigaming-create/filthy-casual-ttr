@echo off
setlocal
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0.."
cl /nologo /std:c++17 /EHsc /O2 /MD tests\arcade-drive-unit.cpp /Fo:build\vehicle-vr\arcade-test.obj /Fe:build\vehicle-vr\arcade-test.exe
if errorlevel 1 exit /b 1
build\vehicle-vr\arcade-test.exe
exit /b %errorlevel%
