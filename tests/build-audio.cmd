@echo off
cd /d "%~dp0.."
call .\msvc32.cmd || exit /b 1
if not exist build mkdir build
cl /nologo /std:c++17 /EHsc /O2 tests\game-audio.cpp /Fo:build\game-audio.obj /Fe:build\game-audio.exe mmdevapi.lib ole32.lib
