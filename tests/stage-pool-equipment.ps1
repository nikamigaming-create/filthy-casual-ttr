$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot -Parent
if(Get-Process FalloutNV -ErrorAction SilentlyContinue){throw 'Close the game before staging pool binaries'}
$dev='D:\TTWVR\MO2\mods\Filthy Casual Pool - Equipment Development'
New-Item -ItemType Directory -Force "$dev\NVSE\user_defined_functions","$dev\NVSE\Plugins\FilthyCasualPool" | Out-Null
# Stale build/mod contains historical binaries. Never copy its Plugins tree.
Copy-Item -LiteralPath "$repo\build\pool-vr\mod\Filthy Casual Pool.esp" -Destination $dev -Force
Copy-Item -LiteralPath "$repo\build\pool-vr\mod\meshes" -Destination $dev -Recurse -Force
Copy-Item -Path "$repo\build\pool-vr\mod\NVSE\user_defined_functions\*" -Destination "$dev\NVSE\user_defined_functions" -Recurse -Force
Copy-Item -Path "$repo\work\pool-equipment\mod\*" -Destination $dev -Recurse -Force
$legacy="$dev\NVSE\Plugins\SeatedControls\SeatedInput.dll"
if(Test-Path -LiteralPath $legacy){Remove-Item -LiteralPath $legacy}
Copy-Item -LiteralPath "$repo\build\pool-vr\FilthyCasualPool.dll" -Destination "$dev\NVSE\Plugins\FilthyCasualPool.dll" -Force
Copy-Item -LiteralPath "$repo\build\pool-vr\FilthyCasualPoolInput.dll" -Destination "$dev\NVSE\Plugins\FilthyCasualPool\FilthyCasualPoolInput.dll" -Force
Copy-Item -LiteralPath "$repo\pool-vr\FilthyCasualPoolInput.json" -Destination "$dev\NVSE\Plugins\FilthyCasualPool\FilthyCasualPoolInput.json" -Force
$actual=(Get-FileHash -LiteralPath "$dev\NVSE\Plugins\FilthyCasualPool.dll").Hash
$expected=(Get-FileHash -LiteralPath "$repo\build\pool-vr\FilthyCasualPool.dll").Hash
if($actual -ne $expected){throw 'Pool DLL staging mismatch'}
Write-Output "Staged exact pool DLL $actual"
