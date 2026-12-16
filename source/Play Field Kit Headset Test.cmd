@echo off
setlocal
set "XR_RUNTIME_JSON=C:\Program Files\Virtual Desktop Streamer\OpenXR\virtualdesktop-openxr-32.json"
set "XR_API_LAYER_PATH="
set "XR_ENABLE_API_LAYERS="
set "SC_TEST_NO_UPSCALER="
set "SC_TEST_PRESENTATION="
set "SC_TEST_META_PROJECTION="
set "SEATED_TEST_DIR="
set "BVR_XRSIM_DIR="
set "SteamPath=C:\Program Files (x86)\Steam"
set "PATH=%SteamPath%;%PATH%"
cd /d "D:\TTWVR\MO2"
"D:\TTWVR\MO2\ModOrganizer.exe" -p "TTWVR - Field Kit Headset Test" "Tale of Two Wastelands"