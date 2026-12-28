@echo off
setlocal
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0.."
if not exist build\races\NVSE\Plugins mkdir build\races\NVSE\Plugins
if not exist build\races-obj mkdir build\races-obj
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD races\plugin.cpp /Fo:build\races-obj\plugin.obj /Fe:build\races\NVSE\Plugins\FCPlayableRaces.dll /link /DEF:races\plugin.def /IMPLIB:build\races-obj\plugin.lib
exit /b %errorlevel%
