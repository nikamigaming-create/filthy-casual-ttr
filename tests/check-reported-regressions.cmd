@echo off
call .\msvc32.cmd
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /O2 /I. tests\height-sample-unit.cpp /Fo:build\height-sample-unit.obj /Fe:build\height-sample-unit.exe
if errorlevel 1 exit /b 1
build\height-sample-unit.exe
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /O2 /I. tests\projected-pixel-gpu.cpp /Fo:build\projected-pixel-gpu.obj /Fe:build\projected-pixel-gpu.exe
if errorlevel 1 exit /b 1
build\projected-pixel-gpu.exe
exit /b %errorlevel%
