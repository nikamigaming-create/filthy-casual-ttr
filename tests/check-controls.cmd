@echo off
call .\msvc32.cmd
cl /nologo /std:c++17 /EHsc /W4 /O2 /I. tests\controls-unit.cpp /Fo:build\controls-unit.obj /Fe:build\controls-unit.exe
if not "%errorlevel%"=="0" exit /b 1
build\controls-unit.exe

if not "%errorlevel%"=="0" exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /I. tests\controls-ini-unit.cpp /Fo:build\controls-ini-unit.obj /Fe:build\controls-ini-check.exe
if not "%errorlevel%"=="0" exit /b 1
build\controls-ini-check.exe

if not "%errorlevel%"=="0" exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /I. tests\menu-clicks-unit.cpp /Fo:build\menu-clicks-unit.obj /Fe:build\menu-clicks-unit.exe
if not "%errorlevel%"=="0" exit /b 1
build\menu-clicks-unit.exe
exit /b %errorlevel%
