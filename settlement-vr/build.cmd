@echo off
setlocal
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0.."
if not exist build\settlement-vr mkdir build\settlement-vr
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD settlement-vr\plugin.cpp /Fo:build\settlement-vr\plugin.obj /Fe:build\settlement-vr\FilthyCasualSettlements.dll /link /DEF:settlement-vr\plugin.def /IMPLIB:build\settlement-vr\FilthyCasualSettlements.lib
exit /b %errorlevel%
