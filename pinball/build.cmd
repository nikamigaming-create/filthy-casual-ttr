@echo off
setlocal
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0"
if not exist build mkdir build
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD plugin.cpp /Fo:build\plugin.obj /Fe:build\FCPinball.dll /link /DEF:plugin.def /IMPLIB:build\plugin.lib
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD input_layer.cpp /Fo:build\input_layer.obj /Fe:build\FCPinballInput.dll /link /DEF:input.def /IMPLIB:build\input_layer.lib
exit /b %errorlevel%
