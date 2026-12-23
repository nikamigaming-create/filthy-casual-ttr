@echo off
call .\msvc32.cmd
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /I. /Ithird_party\openxr\include\openxr tests\height-space-unit.cpp /Fo:build\height-space-unit.obj /Fe:build\height-space-unit.exe
if errorlevel 1 exit /b 1
build\height-space-unit.exe
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /I. tests\menu-clicks-unit.cpp /Fo:build\menu-clicks-unit.obj /Fe:build\menu-clicks-unit.exe
if errorlevel 1 exit /b 1
build\menu-clicks-unit.exe
exit /b %errorlevel%
