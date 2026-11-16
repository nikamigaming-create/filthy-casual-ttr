@echo off
setlocal
rem Resolve the installed Steam client for normal Explorer launches.
set "SteamPath=C:\Program Files (x86)\Steam"
set "PATH=%SteamPath%;%PATH%"
rem Connect the Quest to Virtual Desktop, then run this launcher.
set "XR_RUNTIME_JSON=C:\Program Files\Virtual Desktop Streamer\OpenXR\virtualdesktop-openxr-32.json"
rem The addon enables its layer from inside MO2's virtual filesystem.
rem Listing the physical mod path here as well can load the same layer twice.
set "XR_API_LAYER_PATH="
set "XR_ENABLE_API_LAYERS="
set "SC_TEST_NO_UPSCALER="
set "SC_TEST_PRESENTATION="
set "SC_TEST_META_PROJECTION="
set "SEATED_TEST_DIR="
set "BVR_XRSIM_DIR="
if not exist "D:\TTWVR\MO2\mods\Filthy Casual TTR\NVSE\Plugins\SeatedControls\SeatedInput.dll" (
 echo The seated addon is missing from D:\TTWVR\MO2. Reinstall Filthy Casual TTR.
 pause
 exit /b 1
)
if not exist "%XR_RUNTIME_JSON%" (
 echo Virtual Desktop runtime is missing. Repair Virtual Desktop Streamer.
 pause
 exit /b 1
)
cd /d "D:\TTWVR\MO2"
"D:\TTWVR\MO2\ModOrganizer.exe" -p "TTWVR - Filthy Casuals Vehicle Test" "Tale of Two Wastelands" >>"%~dp0Vehicles-test-launch.log" 2>&1
set "SC_LAUNCH_EXIT=%errorlevel%"
if not "%SC_LAUNCH_EXIT%"=="0" (
 echo MO2 returned error %SC_LAUNCH_EXIT%. Details: %~dp0Vehicles-test-launch.log
 pause
)
exit /b %SC_LAUNCH_EXIT%
