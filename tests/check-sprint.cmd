@echo off
call .\msvc32.cmd
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 tests\sprint-unit.cpp /Fo:build\sprint-unit.obj /Fe:build\sprint-unit.exe
if errorlevel 1 exit /b 1
build\sprint-unit.exe
exit /b %errorlevel%
