@echo off
setlocal
rem Connect the Quest to Meta Link, then run this launcher.
set "XR_RUNTIME_JSON=C:\Program Files (x86)\Steam\steamapps\common\SteamVR\steamxr_win32.json"
set "XR_API_LAYER_PATH=D:\TTWVR\MO2\mods\TTWVR - Seated Controls\NVSE\Plugins\SeatedControls"
set "XR_ENABLE_API_LAYERS=XR_APILAYER_LOCAL_seated_controls"
set "SC_TEST_NO_UPSCALER="
set "SEATED_TEST_DIR="
set "BVR_XRSIM_DIR="
if not exist "%XR_API_LAYER_PATH%\SeatedInput.dll" (
 echo The seated addon is missing from D:\TTWVR\MO2. Reinstall TTWVR - Seated Controls.
 pause
 exit /b 1
)
if not exist "%XR_RUNTIME_JSON%" (
 echo SteamVR's 32-bit OpenXR runtime is missing. Repair SteamVR in Steam.
 pause
 exit /b 1
)
start "" "C:\Program Files (x86)\Steam\steamapps\common\SteamVR\bin\win64\vrstartup.exe"
cd /d "D:\TTWVR\MO2"
"D:\TTWVR\MO2\ModOrganizer.exe" -p "TTWVR - Seated Custom" "Tale of Two Wastelands"
endlocal
