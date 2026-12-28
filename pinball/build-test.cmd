@echo off
setlocal
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0"
if not exist build mkdir build
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD ..\tests\pinball-table.cpp /Fo:build\table-test.obj /Fe:build\table-test.exe
exit /b %errorlevel%
