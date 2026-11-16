@echo off
setlocal
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0.."
if not exist build\support mkdir build\support
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD support\support.cpp /Fo:build\support\support.obj /Fe:build\support\000_FilthyCasualsSupport.dll /link /DEF:support\support.def /IMPLIB:build\support\support.lib advapi32.lib
exit /b %errorlevel%
