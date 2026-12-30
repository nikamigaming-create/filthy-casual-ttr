. "$PSScriptRoot\runtime-helpers.ps1"
Start-Sleep -Seconds 10
Send-XR @('capture off','spectator off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -8 0','btn a press 150')
Send-Game 'load SC_QA_fixture'|Out-Null;Start-Sleep -Seconds 12
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Park-Hands
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','TogglePipBoyLight 0')|Out-Null
Start-Sleep -Seconds 3
$a=Get-Addon
$a|Select-Object worldLighting,roomLightSources,nativeHeadTracking|ConvertTo-Json -Depth 5|Set-Content "$script:Repo\work\indoor-lighting-runtime.json"
Assert-Equal $a.worldLighting.requested 3 'Indoor shadows and volumetrics enabled together'
Assert-Equal $a.worldLighting.sun 0 'Indoor room does not use the exterior sun'
Assert-Equal $a.worldLighting.lamp 0 'Room test uses no wrist lamp'
Assert-Equal ($a.worldLighting.roomLights -gt 0) $true 'Native indoor point lights selected'
Assert-Equal $a.worldLighting.roomMaps $a.worldLighting.roomLights 'Each selected light has a complete omnidirectional map'
Assert-Equal $a.worldLighting.failures 0 'Indoor light rendering has no failures'
# Reuse the fixture's tested conversation standing position, not coordinates
# inferred from a ceiling light (which can lie inside furniture).
Send-Game @('player.MoveTo 00104C79 110 0 0','player.SetAngle Z 270')|Out-Null
Start-Sleep -Seconds 2
Send-Game 'expr Call ({ref actor} => actor.Activate player) (StringToRef "00104C79")'|Out-Null
Start-Sleep -Seconds 3
$actor=Get-Addon
$faceYaw=[Math]::Atan2(-($actor.speakerTracking[0]-$actor.nativeHeadTracking[0]),-($actor.speakerTracking[2]-$actor.nativeHeadTracking[2]))*180/[Math]::PI
Send-Game 'CloseAllMenus'|Out-Null
Send-XR "head pose 0 1.1 0 $faceYaw -18 0";Start-Sleep -Seconds 3
Save-Eyes 'indoor-room-both'|Out-Null
foreach($turn in 90,180,270,360){
 $yaw=$faceYaw+$turn
 Send-XR "head to 0 1.1 0 $yaw -8 0 1600";Start-Sleep -Seconds 2
 Save-Eyes "indoor-room-$yaw"|Out-Null
 Assert-Equal (Get-Addon).worldLighting.roomMaps $a.worldLighting.roomMaps 'Room light coverage survives head rotation'
}
function Down {Send-XR 'stick r 0 -1';Start-Sleep -Milliseconds 100;Send-XR 'stick r 0 0';Start-Sleep -Milliseconds 120}
function Press([string]$Button='a'){Send-XR "btn $Button press 100";Start-Sleep -Milliseconds 230}
function Set-Lighting([int]$wanted){
 $current=(Get-Addon).worldLighting.requested
 Send-Game 'sc_settings'|Out-Null;Start-Sleep -Milliseconds 250
 for($i=0;$i -lt 5;$i++){Down};Press
 if(($wanted -band 1) -ne ($current -band 1)){Press}
 Down
 if(($wanted -band 2) -ne ($current -band 2)){Press}
 Press b;Press b;Start-Sleep -Seconds 1
 for($i=0;$i -lt 3 -and (Get-Addon).heightMenu;$i++){Press b;Start-Sleep -Milliseconds 400}
 Assert-Equal (Get-Addon).heightMenu $false 'Lighting panel closed before scene capture'
 Start-Sleep -Seconds 4
 Assert-Equal (Get-Addon).worldLighting.requested $wanted 'Indoor lighting toggle applied'
 Save-Eyes "indoor-room-mode-$wanted"|Out-Null
}
Set-Lighting 1
Set-Lighting 2
Set-Lighting 0
$a=Get-Addon
Assert-Equal $a.worldLighting.roomMaps 0 'Both off releases indoor shadow maps'
$before=$a.worldLighting.draws;Start-Sleep -Seconds 1
Assert-Equal (Get-Addon).worldLighting.draws $before 'Both off stops indoor drawing'
Write-Output 'PASS native indoor lighting and independent controls; review both-eye images'
