@echo off
setlocal
cd /d "%~dp0.."
call .\msvc32.cmd
if errorlevel 1 exit /b 1
if not exist build\showcase mkdir build\showcase
for %%T in (field-menu-unit settings-navigation heavy-throws-unit) do (
 cl /nologo /std:c++17 /EHsc /MD /O2 /W4 /I. tests\%%T.cpp /Fo:build\showcase\%%T.obj /Fe:build\showcase\%%T.exe
 if errorlevel 1 exit /b 1
 build\showcase\%%T.exe
 if not errorlevel 0 exit /b 1
 if errorlevel 1 exit /b 1
)
exit /b 0
