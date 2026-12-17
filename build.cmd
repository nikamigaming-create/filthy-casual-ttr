@echo off
setlocal
call "%~dp0msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0"
if not exist build mkdir build
if /i "%~1"=="easy-pete" goto easy_pete
if /i "%~1"=="saloon" goto saloon
if /i "%~1"=="pete-expression" goto pete_expression
if /i "%~1"=="easy-pete-core" goto easy_pete_core
if /i "%~1"=="scope-test" goto scope_test
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD /I"third_party\openxr\include\openxr" comfort-vr\plugin.cpp /Fo:build\field-comfort.obj /Fe:build\FilthyFieldComfort.dll /link /DEF:comfort-vr\plugin.def /IMPLIB:build\field-comfort.lib
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD plugin.cpp /Fo:build\plugin.obj /Fe:build\SeatedControls.dll /link /DEF:plugin.def /IMPLIB:build\SeatedControls.lib
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD /I"third_party\openxr\include\openxr" input_layer.cpp third_party\miniz\miniz_tinfl.c /Fo:build\ /Fe:build\SeatedInput.dll /link /DEF:layer.def /IMPLIB:build\SeatedInput.lib
if errorlevel 1 exit /b 1
if not exist build\support mkdir build\support
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD support\support.cpp /Fo:build\support\support.obj /Fe:build\support\000_FilthyCasualsSupport.dll /link /DEF:support\support.def /IMPLIB:build\support\support.lib advapi32.lib
exit /b %errorlevel%

:saloon
if not exist build\saloon\pool\NVSE\Plugins mkdir build\saloon\pool\NVSE\Plugins
if not exist build\saloon\robot\NVSE\Plugins mkdir build\saloon\robot\NVSE\Plugins
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD /DFC_SALOON_BUILD pool-vr\plugin.cpp /Fo:build\saloon\pool.obj /Fe:build\saloon\pool\NVSE\Plugins\FilthyCasualPool.dll /link /DEF:pool-vr\plugin.def /IMPLIB:build\saloon\pool.lib
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD easy-pete\plugin.cpp /Fo:build\saloon\robot.obj /Fe:build\saloon\robot\NVSE\Plugins\FCEasyPeasy.dll /link /DEF:easy-pete\plugin.def /IMPLIB:build\saloon\robot.lib
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD tests\pool-match-page.cpp /Fo:build\saloon\settings.obj /Fe:build\saloon\settings.exe
if errorlevel 1 exit /b 1
build\saloon\settings.exe
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD tests\saloon-nine.cpp /Fo:build\saloon\nine.obj /Fe:build\saloon\nine.exe
if errorlevel 1 exit /b 1
build\saloon\nine.exe
exit /b %errorlevel%

:pete_expression
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD tests\pete-expression.cpp /Fo:build\pete-expression.obj /Fe:build\pete-expression.exe
if errorlevel 1 exit /b 1
build\pete-expression.exe
exit /b %errorlevel%

:easy_pete_core
if not exist build\easy-pete-core mkdir build\easy-pete-core
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD plugin.cpp /Fo:build\easy-pete-core\plugin.obj /Fe:build\easy-pete-core\SeatedControls.dll /link /DEF:plugin.def /IMPLIB:build\easy-pete-core\SeatedControls.lib
exit /b %errorlevel%

:easy_pete
if not exist build\easy-pete\NVSE\Plugins mkdir build\easy-pete\NVSE\Plugins
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD easy-pete\plugin.cpp /Fo:build\easy-pete.obj /Fe:build\easy-pete\NVSE\Plugins\FCEasyPeasy.dll /link /DEF:easy-pete\plugin.def /IMPLIB:build\easy-pete.lib
exit /b %errorlevel%

:scope_test
if not exist build\scope-test mkdir build\scope-test
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD /DFC_SCOPE_DIAGNOSTICS plugin.cpp /Fo:build\scope-test\plugin.obj /Fe:build\scope-test\SeatedControls.dll /link /DEF:plugin.def /IMPLIB:build\scope-test\SeatedControls.lib
exit /b %errorlevel%
