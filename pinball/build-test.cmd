@echo off
setlocal
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0"
if not exist build mkdir build
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD ..\tests\pinball-table.cpp /Fo:build\table-test.obj /Fe:build\table-test.exe
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD ..\tests\pinball-night-haul.cpp /Fo:build\night-haul-test.obj /Fe:build\night-haul-test.exe
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD ..\tests\pinball-hands.cpp /Fo:build\hands-test.obj /Fe:build\hands-test.exe
exit /b %errorlevel%
