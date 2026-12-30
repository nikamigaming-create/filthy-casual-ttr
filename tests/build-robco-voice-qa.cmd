@echo off
setlocal
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0.."
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD /DFC_VOICE_TEST eyebot\plugin.cpp /Fo:build\eyebot\voice-qa.obj /Fe:build\eyebot\RobCoEyebotVoiceQA.dll /link mfplat.lib mfreadwrite.lib mfuuid.lib ole32.lib shell32.lib gdi32.lib user32.lib msimg32.lib winmm.lib
exit /b %errorlevel%
