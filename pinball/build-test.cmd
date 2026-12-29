@echo off
setlocal
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0"
if not exist build mkdir build
for %%t in (table night-haul hands scrap-boxers repair bottle-row replay-time) do (
    cl /nologo /std:c++17 /EHsc /W4 /O2 /MD ..\tests\pinball-%%t.cpp /Fo:build\%%t-test.obj /Fe:build\%%t-test.exe
    if errorlevel 1 exit /b 1
)
