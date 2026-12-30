@echo off
setlocal
set "FC_TEST_CONFIG=D:\TTWVR\MO2\profiles\FC Private Arcade QA\RC17-Play.ini"
rem Isolate synthetic tracking from Virtual Desktop body shared memory.
set "SC_TEST_ISOLATE_BODY=1"
set "FC_POOL_QA_INI=D:\TTWVR\MO2\profiles\FC Private Arcade QA\Pool.ini"
set "XR_RUNTIME_JSON=%~dp0xrsim\runtime.json"
set "BVR_XRSIM_DIR=%~dp0sim-session"
set "SEATED_TEST_DIR=%~dp0sim-session"
set "SC_TEST_NO_UPSCALER=1"
if /i "%~1"=="native-upscaler" set "SC_TEST_NO_UPSCALER="
set "SC_TEST_META_PROJECTION="
set "FC_SIM_DESKTOP_EYE=1"
set "SC_TEST_PRESENTATION=1"
rem Exercise the addon's automatic process-local layer discovery.
set "XR_API_LAYER_PATH="
set "XR_ENABLE_API_LAYERS="
cd /d "D:\TTWVR\MO2"
"D:\TTWVR\MO2\ModOrganizer.exe" -p "FC Private Arcade QA" "Tale of Two Wastelands"
endlocal
