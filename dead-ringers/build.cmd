@echo off
setlocal
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0.."
if not exist build\dead-ringers mkdir build\dead-ringers
rem The rules and everybody's bodies, one compiler each. tests\ringers_bodies.py runs the second one.
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /MP tests\dead-ringers.cpp tests\ringers-bodies.cpp /c /Fo:build\dead-ringers\
if errorlevel 1 exit /b 1
link /nologo build\dead-ringers\dead-ringers.obj /OUT:build\dead-ringers\test.exe
if errorlevel 1 exit /b 1
link /nologo build\dead-ringers\ringers-bodies.obj /OUT:build\dead-ringers\bodies.exe
if errorlevel 1 exit /b 1
build\dead-ringers\test.exe
if errorlevel 1 exit /b 1
if /i "%~1"=="test" exit /b 0
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD dead-ringers\plugin.cpp /Fo:build\dead-ringers\plugin.obj /Fe:build\dead-ringers\FCDeadRingers.dll /link /DEF:dead-ringers\plugin.def /IMPLIB:build\dead-ringers\FCDeadRingers.lib
exit /b %errorlevel%
