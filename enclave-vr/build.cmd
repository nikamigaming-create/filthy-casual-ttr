@echo off
setlocal
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0.."
if not exist build\enclave-vr mkdir build\enclave-vr
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD enclave-vr\plugin.cpp /Fo:build\enclave-vr\plugin.obj /Fe:build\enclave-vr\FilthyCasualEnclave.dll /link gdi32.lib user32.lib /DEF:enclave-vr\plugin.def /IMPLIB:build\enclave-vr\FilthyCasualEnclave.lib
exit /b %errorlevel%
