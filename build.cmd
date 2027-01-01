@echo off
setlocal
call "%~dp0msvc32.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0"
if not exist build mkdir build
if /i "%~1"=="qa-terminal" (
    python -B qa-terminal\deck.py
    if errorlevel 1 exit /b 1
    cl /nologo /std:c++17 /EHsc /W4 /WX /O2 /MD /I"third_party\openxr\include\openxr" /I"build\qa-terminal" qa-terminal\checks.cpp /Fo:build\qa-terminal\checks.obj /Fe:build\qa-terminal\checks.exe
    if errorlevel 1 exit /b 1
    build\qa-terminal\checks.exe
    if errorlevel 1 exit /b 1
    if /i "%~2"=="test" exit /b 0
    if /i "%~2"=="preview" (
        cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /I"third_party\openxr\include\openxr" /I"build\qa-terminal" qa-terminal\preview.cpp /Fo:build\qa-terminal\preview.obj /Fe:build\qa-terminal\preview.exe /link d3d11.lib d3dcompiler.lib gdi32.lib user32.lib
        if errorlevel 1 exit /b 1
        build\qa-terminal\preview.exe
        if errorlevel 1 exit /b 1
        exit /b 0
    )
    cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD /I"third_party\openxr\include\openxr" /I"build\qa-terminal" qa-terminal\plugin.cpp /Fo:build\qa-terminal\plugin.obj /Fe:build\qa-terminal\RobCoFilthyQA.dll /link /DEF:qa-terminal\plugin.def /IMPLIB:build\qa-terminal\plugin.lib d3d11.lib d3dcompiler.lib gdi32.lib user32.lib
    if errorlevel 1 exit /b 1
    exit /b 0
)
if /i "%~1"=="qa-pair" (
    if not exist build\qa-pair mkdir build\qa-pair
    cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD /DFC_TWO_SEAT_TEST easy-pete\plugin.cpp /Fo:build\qa-pair\robot.obj /Fe:build\qa-pair\FCEasyPeasy.dll /link /DEF:easy-pete\plugin.def /IMPLIB:build\qa-pair\robot.lib
    if errorlevel 1 exit /b 1
    exit /b 0
)
if /i "%~1"=="races" goto races
if /i "%~1"=="archery" goto archery
if /i "%~1"=="easy-pete" goto easy_pete
if /i "%~1"=="saloon" goto saloon
if /i "%~1"=="pete-expression" goto pete_expression
if /i "%~1"=="easy-pete-core" goto easy_pete_core
if /i "%~1"=="scope-test" goto scope_test
if /i "%~1"=="core" goto core
if /i "%~1"=="core-release" goto core_release
if /i "%~1"=="flashlight-frame" (
    if not exist build\flashlight-frame mkdir build\flashlight-frame
    cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD /DFC_FLASHLIGHT_FRAME plugin.cpp /Fo:build\flashlight-frame\plugin.obj /Fe:build\flashlight-frame\SeatedControls.dll /link /DEF:plugin.def /IMPLIB:build\flashlight-frame\SeatedControls.lib
    if errorlevel 1 exit /b 1
    exit /b 0
)
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD /I"third_party\openxr\include\openxr" comfort-vr\plugin.cpp /Fo:build\field-comfort.obj /Fe:build\FilthyFieldComfort.dll /link /DEF:comfort-vr\plugin.def /IMPLIB:build\field-comfort.lib
if errorlevel 1 exit /b 1
:core
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD tests\tutorial-model-unit.cpp /Fo:build\tutorial-model-unit.obj /Fe:build\tutorial-model-unit.exe
if errorlevel 1 exit /b 1
build\tutorial-model-unit.exe
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD plugin.cpp /Fo:build\plugin.obj /Fe:build\SeatedControls.dll /link /DEF:plugin.def /IMPLIB:build\SeatedControls.lib
if errorlevel 1 exit /b 1
if /i "%~1"=="core" exit /b 0
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD /I"third_party\openxr\include\openxr" input_layer.cpp third_party\miniz\miniz_tinfl.c /Fo:build\ /Fe:build\SeatedInput.dll /link /DEF:layer.def /IMPLIB:build\SeatedInput.lib
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD tests\memory-notice.cpp /Fo:build\memory-notice.obj /Fe:build\memory-notice.exe
if errorlevel 1 exit /b 1
build\memory-notice.exe
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD tests\held-middle.cpp /Fo:build\held-middle.obj /Fe:build\held-middle.exe
if errorlevel 1 exit /b 1
build\held-middle.exe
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

:core_release
rem Build all three Core NVSE plugins and the glass of broken bottles.
call tests\build-bottle-impact.cmd
if errorlevel 1 exit /b 1
if not exist build\core-release mkdir build\core-release
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD /DFC_SETTINGS_ONLY eyebot\plugin.cpp /Fo:build\core-release\native-settings.obj /Fe:build\core-release\FilthyCasualNativeSettings.dll /link mfplat.lib mfreadwrite.lib mfuuid.lib ole32.lib shell32.lib gdi32.lib user32.lib msimg32.lib winmm.lib
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD plugin.cpp /Fo:build\core-release\plugin.obj /Fe:build\core-release\SeatedControls.dll /link /DEF:plugin.def /IMPLIB:build\core-release\SeatedControls.lib
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD /I"third_party\openxr\include\openxr" comfort-vr\plugin.cpp /Fo:build\core-release\comfort.obj /Fe:build\core-release\FilthyFieldComfort.dll /link /DEF:comfort-vr\plugin.def /IMPLIB:build\core-release\comfort.lib
if errorlevel 1 exit /b 1
python -B tools\build_bottle_shards.py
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

:races
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD tests\field-menu-unit.cpp /Fo:build\race-menu-checks.obj /Fe:build\race-menu-checks.exe
if errorlevel 1 exit /b 1
build\race-menu-checks.exe
if errorlevel 1 exit /b 1
python -B tools\build_playable_races.py
if errorlevel 1 exit /b 1
call "%~dp0races\build.cmd"
if errorlevel 1 exit /b 1
cd /d "%~dp0"
python -B tests\check-playable-races.py
exit /b %errorlevel%

:archery
set "ar=build\archery"
set "plug=build\archery\Data\NVSE\Plugins"
if not exist %plug%\SeatedControls mkdir %plug%\SeatedControls
python -B -m archery.spec
if errorlevel 1 exit /b 1
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD tests\archery.cpp /Fo:%ar%\checks.obj /Fe:%ar%\checks.exe
if errorlevel 1 exit /b 1
%ar%\checks.exe
if errorlevel 1 exit /b 1
if /i "%~2"=="checks" exit /b 0
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD /DFC_ARCHERY plugin.cpp /Fo:%ar%\plugin.obj /Fe:%plug%\SeatedControls.dll /link /DEF:plugin.def /IMPLIB:%ar%\SeatedControls.lib
if errorlevel 1 exit /b 1
if /i "%~2"=="core" exit /b 0
cl /nologo /std:c++17 /EHsc /W4 /O2 /MD /LD /DFC_ARCHERY /I"third_party\openxr\include\openxr" input_layer.cpp third_party\miniz\miniz_tinfl.c /Fo:%ar%\ /Fe:%plug%\SeatedControls\SeatedInput.dll /link /DEF:layer.def /IMPLIB:%ar%\SeatedInput.lib
if errorlevel 1 exit /b 1
if /i "%~2"=="dlls" exit /b 0
python -B -m archery.pack --models
exit /b %errorlevel%
