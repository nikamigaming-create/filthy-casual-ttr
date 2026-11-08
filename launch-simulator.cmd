@echo off
setlocal
set "XR_RUNTIME_JSON=%~dp0xrsim\runtime.json"
set "BVR_XRSIM_DIR=%~dp0sim-session"
set "SEATED_TEST_DIR=%~dp0sim-session"
set "SC_TEST_NO_UPSCALER=1"
rem Exercise the addon's automatic process-local layer discovery.
set "XR_API_LAYER_PATH="
set "XR_ENABLE_API_LAYERS="
cd /d "D:\TTWVR\MO2"
"D:\TTWVR\MO2\ModOrganizer.exe" -p "TTWVR - Addon QA" "Tale of Two Wastelands"
endlocal
