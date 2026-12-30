@echo off
setlocal
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0.."
if not exist build\settlement-vr mkdir build\settlement-vr
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD settlement-vr\plugin.cpp /Fo:build\settlement-vr\plugin.obj /Fe:build\settlement-vr\FilthyCasualSettlements.dll /link /DEF:settlement-vr\plugin.def /IMPLIB:build\settlement-vr\FilthyCasualSettlements.lib
if errorlevel 1 exit /b 1
set "fortScripts=build\settlement-vr\NVSE\user_defined_functions\FilthyCasual\Forts"
if not exist "%fortScripts%" mkdir "%fortScripts%"
copy /y native-scripts\FilthyCasual\Forts\OpenCatalog.txt "%fortScripts%\OpenCatalog.txt" >nul
if errorlevel 1 exit /b 1
copy /y native-scripts\FilthyCasual\Forts\BrowsePieces.txt "%fortScripts%\BrowsePieces.txt" >nul
if errorlevel 1 exit /b 1
copy /y native-scripts\FilthyCasual\Forts\Company.txt "%fortScripts%\Company.txt" >nul
if errorlevel 1 exit /b 1
copy /y native-scripts\FilthyCasual\Forts\GuardPost.txt "%fortScripts%\GuardPost.txt" >nul
if errorlevel 1 exit /b 1
copy /y native-scripts\FilthyCasual\Forts\ResidentRival.txt "%fortScripts%\ResidentRival.txt" >nul
exit /b %errorlevel%
