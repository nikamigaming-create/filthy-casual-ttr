@echo off
setlocal
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0.."
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD tests\pool-native-probe.cpp /Fo:build\pool-vr\probe.obj /Fe:build\pool-vr\PoolNativeProbe.dll /link /DEF:tests\pool-native-probe.def /IMPLIB:build\pool-vr\probe.lib
exit /b %errorlevel%
