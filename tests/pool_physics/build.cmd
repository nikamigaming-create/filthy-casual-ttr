@echo off
setlocal
rem run.py supplies a dedicated scratch working directory and the header root.
if not defined POOL_AUDIT_HEADERS exit /b 2
call "%~dp0..\..\msvc32.cmd"
if errorlevel 1 exit /b 2
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /I"%POOL_AUDIT_HEADERS%" "%~dp0probe.cpp" /Fo:pool-audit.obj /Fe:pool-audit.exe
exit /b %errorlevel%
