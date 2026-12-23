@echo off
call .\msvc32.cmd
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /I. /Ithird_party\openxr\include\openxr tests\comfort-unit.cpp /Fo:build\comfort-unit.obj /Fe:build\comfort-unit.exe
if errorlevel 1 exit /b 1
build\comfort-unit.exe
if errorlevel 1 exit /b 1
call tests\check-controls.cmd
exit /b %errorlevel%
