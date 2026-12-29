@echo off
setlocal
cd /d "%~dp0"
call "..\..\msvc32.cmd"
if errorlevel 1 exit /b 1
if not exist build\mod\NVSE\Plugins mkdir build\mod\NVSE\Plugins
cl /nologo /std:c++17 /EHsc /W4 /WX /O2 /MT /LD /I"..\.." plugin.cpp /Fo:build\plugin.obj /Fe:build\mod\NVSE\Plugins\OpenNVWire.dll /link /DEF:plugin.def /IMPLIB:build\plugin.lib
exit /b %errorlevel%
