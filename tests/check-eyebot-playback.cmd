@echo off
setlocal
cd /d "%~dp0.."
call .\msvc32.cmd
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /O2 /MD tests\eyebot-playback.cpp /Fo:build\eyebot\roundtrip.obj /Fe:build\eyebot\roundtrip.exe /link mfplat.lib mfreadwrite.lib mfuuid.lib ole32.lib
if errorlevel 1 exit /b 1
build\eyebot\roundtrip.exe
exit /b %errorlevel%
