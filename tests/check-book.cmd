@echo off
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 "%~dp0controls-book-unit.cpp" /Fo:"%~dp0..\build\controls-book-unit.obj" /Fe:"%~dp0..\build\controls-book-unit.exe"
if errorlevel 1 exit /b 1
"%~dp0..\build\controls-book-unit.exe"
exit /b %errorlevel%
