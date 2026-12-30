@echo off
setlocal
if "%~1"=="" exit /b 2
set "MASTER=%~f1"
cd /d "%~dp0..\..\pinball"
call "..\msvc32.cmd"
if errorlevel 1 exit /b 1
set "BASE=build\bottle-row"
set "STAGE=%BASE%\overlay"
if exist "%STAGE%" exit /b 2
if exist "%BASE%\objects" exit /b 2
python -B ..\tests\pinball-bottle-model.py --master "%MASTER%" --stage "%STAGE%"
if errorlevel 1 exit /b 1
mkdir "%BASE%\objects"
if errorlevel 1 exit /b 1
mkdir "%STAGE%\NVSE\Plugins"
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /WX /O2 /MD /LD plugin.cpp /Fo:%BASE%\objects\plugin.obj /Fe:%STAGE%\NVSE\Plugins\FCPinball.dll /link /DEF:plugin.def /IMPLIB:%BASE%\objects\plugin.lib
exit /b %errorlevel%
