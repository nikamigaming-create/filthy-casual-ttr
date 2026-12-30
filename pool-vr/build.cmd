@echo off
setlocal
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0.."
if /i "%~1"=="challenge" goto challenge
if not exist build\pool-vr mkdir build\pool-vr
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD pool-vr\plugin.cpp /Fo:build\pool-vr\plugin.obj /Fe:build\pool-vr\FilthyCasualPool.dll /link /DEF:pool-vr\plugin.def /IMPLIB:build\pool-vr\FilthyCasualPool.lib
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD /I"third_party\openxr\include\openxr" pool-vr\input_layer.cpp /Fo:build\pool-vr\input.obj /Fe:build\pool-vr\FilthyCasualPoolInput.dll /link /DEF:pool-vr\input.def /IMPLIB:build\pool-vr\input.lib
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD tests\pool-cue.cpp /Fo:build\pool-vr\cue-test.obj /Fe:build\pool-vr\cue-test.exe
if errorlevel 1 exit /b 1
build\pool-vr\cue-test.exe
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD tests\pool-planner.cpp /Fo:build\pool-vr\planner-test.obj /Fe:build\pool-vr\planner-test.exe
if errorlevel 1 exit /b 1
build\pool-vr\planner-test.exe
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD tests\pool-sunny-plan.cpp /Fo:build\pool-vr\sunny-plan-test.obj /Fe:build\pool-vr\sunny-plan-test.exe
if errorlevel 1 exit /b 1
build\pool-vr\sunny-plan-test.exe
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /Ipool-vr tests\pool-chalkboard-test.cpp /Fo:build\pool-vr\chalkboard-test.obj /Fe:build\pool-vr\chalkboard-test.exe
if errorlevel 1 exit /b 1
build\pool-vr\chalkboard-test.exe
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD tests\pool-match-page.cpp /Fo:build\pool-vr\match-page-test.obj /Fe:build\pool-vr\match-page-test.exe
if errorlevel 1 exit /b 1
build\pool-vr\match-page-test.exe
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD tests\pool-unseen.cpp /Fo:build\pool-vr\unseen-test.obj /Fe:build\pool-vr\unseen-test.exe
if errorlevel 1 exit /b 1
build\pool-vr\unseen-test.exe
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD tests\pool-other-shot.cpp /Fo:build\pool-vr\other-shot-test.obj /Fe:build\pool-vr\other-shot-test.exe
if errorlevel 1 exit /b 1
build\pool-vr\other-shot-test.exe
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD tests\pool-tour.cpp /Fo:build\pool-vr\tour-test.obj /Fe:build\pool-vr\tour-test.exe
if errorlevel 1 exit /b 1
build\pool-vr\tour-test.exe
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD tests\pool-prize.cpp /Fo:build\pool-vr\prize-test.obj /Fe:build\pool-vr\prize-test.exe
if errorlevel 1 exit /b 1
build\pool-vr\prize-test.exe
if errorlevel 1 exit /b 1
exit /b 0

:challenge
rem Rebuild a single pool binary without overwriting the tested installer slots.
if not exist build\guest-turn mkdir build\guest-turn
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD tests\saloon-nine.cpp /Fo:build\guest-turn\nine.obj /Fe:build\guest-turn\nine.exe
if errorlevel 1 exit /b 1
build\guest-turn\nine.exe
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD pool-vr\plugin.cpp /Fo:build\guest-turn\plugin.obj /Fe:build\guest-turn\FilthyCasualPool.dll /link /DEF:pool-vr\plugin.def /IMPLIB:build\guest-turn\FilthyCasualPool.lib
exit /b %errorlevel%
