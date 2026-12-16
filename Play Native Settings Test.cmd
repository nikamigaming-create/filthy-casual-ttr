@echo off
setlocal
set "SteamPath=C:\Program Files (x86)\Steam"
set "PATH=%SteamPath%;%PATH%"
set "XR_RUNTIME_JSON=C:\Program Files\Virtual Desktop Streamer\OpenXR\virtualdesktop-openxr-32.json"
set "FC_TEST_CONFIG=D:\TTWVR\MO2\profiles\TTWVR - Native Settings Test\Fleet-Play.ini"
set "XR_API_LAYER_PATH="
set "XR_ENABLE_API_LAYERS="
set "SC_TEST_ISOLATE_BODY="
set "SC_TEST_NO_UPSCALER="
set "SC_TEST_PRESENTATION="
set "SC_TEST_META_PROJECTION="
set "SEATED_TEST_DIR="
set "BVR_XRSIM_DIR="
if not exist "%XR_RUNTIME_JSON%" (
 echo The Virtual Desktop OpenXR runtime is missing.
 pause
 exit /b 1
)
if not exist "D:\TTWVR\MO2\profiles\TTWVR - Native Settings Test\saves\FC_Base_Grounded_Fleet.fos" (
 echo The restored fleet save is missing.
 pause
 exit /b 1
)
cd /d "D:\TTWVR\MO2"
"D:\TTWVR\MO2\ModOrganizer.exe" -p "TTWVR - Native Settings Test" "Tale of Two Wastelands"
exit /b %errorlevel%
