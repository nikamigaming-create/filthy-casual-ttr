@echo off
setlocal
call "%~dp0..\msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0"
if not exist build mkdir build
cl /nologo /std:c++17 /EHsc /O2 /MD /LD /DNOMINMAX /I"..\third_party\openxr\include" xrsim_actions.cpp xrsim_compositor.cpp xrsim_control.cpp xrsim_frame.cpp xrsim_instance.cpp xrsim_log.cpp xrsim_session.cpp /Fo:build\ /Fe:build\bvr_xrsim32.dll /link /DEF:xrsim.def /IMPLIB:build\bvr_xrsim32.lib d3d11.lib dxgi.lib d3dcompiler.lib windowscodecs.lib ole32.lib shell32.lib user32.lib advapi32.lib
exit /b %errorlevel%
