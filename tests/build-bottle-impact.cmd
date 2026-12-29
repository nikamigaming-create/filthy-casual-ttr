@echo off
setlocal
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0.."
for %%t in (bottle-impact bottle-shards) do (
    cl /nologo /std:c++17 /EHsc /O2 /W4 tests\%%t.cpp /Fo:build\%%t.obj /Fe:build\%%t.exe || exit /b 1
    build\%%t.exe || exit /b 1
)
