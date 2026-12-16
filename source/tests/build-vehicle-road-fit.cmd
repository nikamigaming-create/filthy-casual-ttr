@echo off
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0.."
cl /nologo /std:c++17 /EHsc /O2 tests\vehicle-road-fit.cpp /Fo:work\vehicle-road-fit.obj /Fe:work\vehicle-road-fit.exe
if errorlevel 1 exit /b 1
work\vehicle-road-fit.exe
exit /b %errorlevel%
