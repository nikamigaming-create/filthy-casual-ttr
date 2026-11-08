@echo off
setlocal
set "XR_RUNTIME_JSON=%~dp0xrsim\runtime.json"
set "BVR_XRSIM_DIR=%~dp0sim-session"
set "SEATED_TEST_DIR=%~dp0sim-session"
set "SC_TEST_NO_UPSCALER=1"
set "XR_API_LAYER_PATH=D:\TTWVR\MO2\mods\TTWVR - Seated Controls\NVSE\Plugins\SeatedControls"
set "XR_ENABLE_API_LAYERS=XR_APILAYER_LOCAL_seated_controls"
cd /d "D:\TTWVR\MO2"
"D:\TTWVR\MO2\ModOrganizer.exe" -p "TTWVR - Addon QA" "D:\SteamLibrary\steamapps\common\Fallout New Vegas\FalloutNV.exe"
endlocal
