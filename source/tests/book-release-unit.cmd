@echo off
setlocal
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0.."
for %%T in (controls-book features controls controls-ini menu-clicks sticky-food) do (
 cl /nologo /std:c++17 /EHsc /W4 /O2 /I. tests\%%T-unit.cpp /Fo:build\%%T-unit.obj /Fe:build\%%T-unit.exe
 if errorlevel 1 exit /b 1
 build\%%T-unit.exe
 if errorlevel 1 exit /b 1
)
