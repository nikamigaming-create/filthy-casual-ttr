@echo off
setlocal
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0.."
if not exist build\bottles\NVSE\Plugins mkdir build\bottles\NVSE\Plugins
if not exist build\bottles-obj mkdir build\bottles-obj
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD bottles\plugin.cpp /Fo:build\bottles-obj\plugin.obj /Fe:build\bottles\NVSE\Plugins\FCBottles.dll /link /DEF:bottles\plugin.def /IMPLIB:build\bottles-obj\plugin.lib
if errorlevel 1 exit /b 1
rem The shards of each bottle.
python -B tools\build_bottle_shards.py || exit /b 1
xcopy /y /q /s /i build\bottle-shards\meshes build\bottles\meshes >nul || exit /b 1
xcopy /y /q /i native-scripts\FilthyCasual\Empty*.txt build\bottles\NVSE\user_defined_functions\FilthyCasual >nul || exit /b 1
