@echo off
setlocal
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0.."
set "out=build\enclave-vr"
if not exist %out% mkdir %out%
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD enclave-vr\plugin.cpp /Fo:%out%\plugin.obj /Fe:%out%\FilthyCasualEnclave.dll /link gdi32.lib user32.lib /DEF:enclave-vr\plugin.def /IMPLIB:%out%\FilthyCasualEnclave.lib
if errorlevel 1 exit /b 1
set "fortScripts=%out%\NVSE\user_defined_functions\FilthyCasual\Forts"
if not exist "%fortScripts%" mkdir "%fortScripts%"
copy /y native-scripts\FilthyCasual\Forts\OpenCatalog.txt "%fortScripts%\OpenCatalog.txt" >nul
exit /b %errorlevel%
