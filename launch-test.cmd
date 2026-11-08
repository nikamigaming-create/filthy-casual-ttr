@echo off
setlocal
set "SC_TEST_NO_UPSCALER="
set "SEATED_TEST_DIR="
set "BVR_XRSIM_DIR="
set "XR_RUNTIME_JSON=C:\Program Files (x86)\Steam\steamapps\common\SteamVR\steamxr_win32.json"
set "XR_API_LAYER_PATH=D:\TTWVR\MO2\mods\TTWVR - Seated Controls\NVSE\Plugins\SeatedControls"
set "XR_ENABLE_API_LAYERS=XR_APILAYER_LOCAL_seated_controls"
start "" "C:\Program Files (x86)\Steam\steamapps\common\SteamVR\bin\win64\vrstartup.exe"
cd /d "D:\TTWVR\MO2"
"D:\TTWVR\MO2\ModOrganizer.exe" -p "TTWVR - Seated Custom" "D:\SteamLibrary\steamapps\common\Fallout New Vegas\FalloutNV.exe"
endlocal
