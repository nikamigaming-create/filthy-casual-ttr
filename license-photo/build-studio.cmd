@echo off
setlocal
cd /d "%~dp0.."
call msvc32.cmd
if errorlevel 1 exit /b 1
set "TEMPBUILD=build\license-studio"
set "BIN=%TEMPBUILD%\mod\NVSE\Plugins"
if not exist "%BIN%" mkdir "%BIN%"
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /WX /O2 /MT /I. /DFC_LICENSE_STUDIO tests\license-studio.cpp /Fo:%TEMPBUILD%\test.obj /Fe:%TEMPBUILD%\test.exe
if errorlevel 1 exit /b 1
"%TEMPBUILD%\test.exe"
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /WX /O2 /MT /LD /I. /DFC_LICENSE_STUDIO license-photo\plugin.cpp /Fo:%TEMPBUILD%\plugin.obj /Fe:%BIN%\FCLicensePhoto.dll /link /DEF:license-photo\plugin.def /IMPLIB:%TEMPBUILD%\plugin.lib
exit /b %errorlevel%
