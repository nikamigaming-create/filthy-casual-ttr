@echo off
setlocal
call "%~dp0..\..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0"
if not exist ..\build mkdir ..\build
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD play.cpp /D_CRT_SECURE_NO_WARNINGS /Fo:..\build\play.obj /Fe:..\build\play.exe
exit /b %errorlevel%
