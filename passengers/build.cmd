@echo off
setlocal
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0.."
if not exist build\passengers\NVSE\Plugins mkdir build\passengers\NVSE\Plugins
if not exist build\passengers-obj mkdir build\passengers-obj
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD passengers\plugin.cpp /Fo:build\passengers-obj\plugin.obj /Fe:build\passengers\NVSE\Plugins\FCPassengers.dll /link /DEF:passengers\plugin.def /IMPLIB:build\passengers-obj\plugin.lib
exit /b %errorlevel%
