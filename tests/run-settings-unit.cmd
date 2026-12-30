@echo off
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0.."
cl /nologo /std:c++17 /EHsc /W4 tests\settings-navigation.cpp /Fo:build\settings-navigation.obj /Fe:build\settings-navigation.exe
if errorlevel 1 exit /b 1
build\settings-navigation.exe
