$script:CaptureAddonPath='D:\TTWVR\MO2\mods\Filthy Casual Combined QA\NVSE\Plugins\SeatedControls.dll'
$script:CaptureNativePath='D:\TTWVR\MO2\mods\TTWVR 1.1.7 - Compatibility Test\NVSE\Plugins\TTWVR.dll'
. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -10 0','btn a press 180')
Send-Game @('load SC_QA_scope_autosave')|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 180');Start-Sleep -Milliseconds 400}
Park-Hands
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','set GameHour to 12')|Out-Null
$road=Get-Native 'GetTerrainHeight -54000 -81000'
Send-Game @('player.SetPos X -54000','player.SetPos Y -81000',('player.SetPos Z '+($road+10)),'player.SetAngle Z 0')|Out-Null;Start-Sleep -Seconds 2
$car=Get-Native 'player.PlaceAtMe (GetFormFromMod "UmDrivingVIIIb.esp" "008966") 1 300 0'
$id=('{0:X8}' -f $car)
$fn='Call (CompileScript "FCVehicleTest.txt") "'+$id+'" '
Assert-Equal (Get-Native ($fn+'4')) $car 'Fixture targets the actual spawned Jeep'
Get-Native ($fn+'3')|Out-Null
$a=Get-Addon
$rx=$a.nativeGripPoints[1][0]-$a.nativeGripPoints[0][0];$ry=$a.nativeGripPoints[1][1]-$a.nativeGripPoints[0][1]
$heading=[Math]::Atan2(-$ry,$rx)*180/[Math]::PI
Get-Native ('Call (CompileScript "FCVehicleAlign.txt") "'+$id+'" '+$heading.ToString('F3',[Globalization.CultureInfo]::InvariantCulture))|Out-Null
Get-Native ($fn+'1')|Out-Null
Start-Sleep -Seconds 5
Save-Eyes 'jeep-entry-front'|Out-Host
Send-XR @('head pose 0 1.1 0 0 -55 0','hand l grip pose -0.20 0.95 -0.3 0 0 0','hand r grip pose 0.20 0.95 -0.3 0 0 0')
Start-Sleep -Seconds 1
Save-Eyes 'jeep-entry-down'|Out-Host
Get-Addon|ConvertTo-Json -Depth 8|Set-Content "$script:Repo\work\jeep-entry-state.json"
$rig=Get-Content "$script:Session\car-rig.jsonl" -Tail 10|Where-Object {$_ -match '^\{.*\}$'}|Select-Object -Last 1|ConvertFrom-Json
Assert-Equal ($rig.epochPid -eq (Get-Addon).pid) $true 'Driver camera frame belongs to this run'
function Wheel {Get-Content "$script:Session\vehicle-state.json" -Raw|ConvertFrom-Json}
Assert-Equal (Wheel).active $true 'Original Jeep reaches VR steering update without private meshes'
Assert-Equal (Wheel).arcadeHandling 0 'Jeep stays on native handling'
$p0=(Wheel).position
Send-XR @('head pose 0 1.1 0 0 -10 0','trigger r 1','stick l 0.4 0')
Start-Sleep -Seconds 3
Assert-Equal ((Wheel).gas -gt .5) $true 'Right trigger reaches vehicle accelerator'
Assert-Equal ((Wheel).steer -gt .2) $true 'Left stick reaches vehicle steering'
$p1=(Wheel).position
$travel=[Math]::Sqrt([Math]::Pow($p1[0]-$p0[0],2)+[Math]::Pow($p1[1]-$p0[1],2))
Assert-Equal ($travel -gt 20) $true 'Jeep moves through native vehicle handling'
Send-XR @('trigger r 0','stick l 0 0','trigger l 1')
Start-Sleep -Seconds 2
Send-XR @('trigger l 0','head pose 0 1.1 0 25 -40 0')
Save-Eyes 'jeep-moving-look'|Out-Host
Send-XR @('btn b press 180');Start-Sleep -Seconds 2
Save-Eyes 'jeep-exit'|Out-Host
Assert-Equal (Get-Addon).seatContext 0 'Leaving Jeep restores on-foot controls'
$calibrations=@(Select-String -LiteralPath 'D:\SteamLibrary\steamapps\common\Fallout New Vegas\FilthyCasualVehicles.log' -SimpleMatch 'camera anchor calibrated').Count
Assert-Equal ($calibrations -le 2) $true 'Boarding calibration remains stable rather than resetting every frame'

Get-Native ($fn+'1')|Out-Null;Start-Sleep -Seconds 3
Assert-Equal (Get-Addon).seatContext 1 'Re-entering Jeep restores driver context'
Assert-Equal (Wheel).active $true 'Re-entering Jeep restores controls'
Send-XR @('btn b press 180');Start-Sleep -Seconds 2
Assert-Equal (Get-Addon).seatContext 0 'Second B exit restores on-foot context'
