@echo off
call .\msvc32.cmd
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /I. tests\height-sample-unit.cpp /Fo:build\height-sample-unit.obj /Fe:build\height-sample-unit.exe
if errorlevel 1 exit /b 1
build\height-sample-unit.exe
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /I. tests\projected-pixel-gpu.cpp /Fo:build\projected-pixel-gpu.obj /Fe:build\projected-pixel-gpu.exe
if errorlevel 1 exit /b 1
build\projected-pixel-gpu.exe
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /I. tests\projected-stereo-depth-gpu.cpp /Fo:build\projected-stereo-depth-gpu.obj /Fe:build\projected-stereo-depth-gpu.exe
if errorlevel 1 exit /b 1
build\projected-stereo-depth-gpu.exe
if errorlevel 1 exit /b 1
if "%~1"=="" goto height_menu
cl /nologo /std:c++17 /EHsc /W4 /O2 /I. tests\ttr120-composite-gpu.cpp /Fo:build\ttr120-composite-gpu.obj /Fe:build\ttr120-composite-gpu.exe
if errorlevel 1 exit /b 1
build\ttr120-composite-gpu.exe "%~1"
if errorlevel 1 exit /b 1
:height_menu
call tests\check-height-menu.cmd
exit /b %errorlevel%
