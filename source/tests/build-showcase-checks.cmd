@echo off
setlocal
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0.."
if not exist build\showcase mkdir build\showcase
for %%T in (cabin-seat-test equipment-wheels-test vehicle-companion-creature-test equipment-kits-test fort-messages-test arcade-drive-unit jean-motion jean-travel) do (
 cl /nologo /std:c++17 /EHsc /MD /O2 /I. tests\%%T.cpp /Fo:build\showcase\%%T.obj /Fe:build\showcase\%%T.exe
 if errorlevel 1 exit /b 1
 build\showcase\%%T.exe
 if not errorlevel 0 exit /b 1
 if errorlevel 1 exit /b 1
 echo Verified %%T
)
