 . "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -10 0','btn a press 180')
Send-Game @('load SC_QA_scope_autosave')|Out-Null;Start-Sleep -Seconds 6
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 180');Start-Sleep -Milliseconds 400}
Park-Hands
Send-Game @('player.SetGhost 1')|Out-Null;Start-Sleep -Seconds 2
Assert-Equal ((Get-Content 'D:\SteamLibrary\steamapps\common\Fallout New Vegas\FilthyCasualVehicles.log' -Raw).Contains('Vehicle bridge ready')) $true 'Vehicle bridge initializes with Enclave active'
function Click-Shortcut([int]$n){foreach($i in 1..$n){Send-XR @('click l down');Start-Sleep -Milliseconds 100;Send-XR @('click l up');Start-Sleep -Milliseconds 100}}
$a=Get-Addon;Click-Shortcut 1;Start-Sleep -Milliseconds 650
Assert-Equal (Get-Addon).manualReload (!$a.manualReload) 'Left stick single click reload'
Assert-Equal (Get-Native 'MenuMode') 0 'Plain click does not open native Wait'
$a=Get-Addon;Click-Shortcut 2;Start-Sleep -Milliseconds 600
Assert-Equal (Get-Addon).tutorial.enabled (!$a.tutorial.enabled) 'Left stick double click tutorial'
Send-XR @('click l down');Start-Sleep -Milliseconds 1200;Send-XR @('click l up');Start-Sleep -Milliseconds 300
Assert-Equal (Get-Addon).heightMenu $true 'Left stick hold opens settings'
Send-XR @('btn b press 120');Start-Sleep -Milliseconds 300
Send-XR @('grip r 1');Start-Sleep -Milliseconds 200;Click-Shortcut 1;Start-Sleep -Milliseconds 500
Assert-Equal ((Get-Native 'MenuMode') -ne 0) $true 'Grip plus click reaches native Wait'
Send-XR @('grip r 0','btn b press 120');Start-Sleep -Milliseconds 500
Send-Game @('player.SetWeaponOut 0','set GameHour to 12','player.SetPos X -72500','player.SetPos Y 2000','player.SetAngle Z 0')|Out-Null;Start-Sleep -Seconds 2
$car=Get-Native 'player.PlaceAtMe (GetFormFromMod "UmDrivingVIIIb.esp" "00E6BC") 1 300 0'
Assert-Equal ($car -ne 0) $true 'Native roadster spawned from original car mod'
$id=('{0:X8}' -f $car)
$fn='Call (CompileScript "FCVehicleTest.txt") "'+$id+'" '
Get-Native ($fn+'4')|Write-Output
Get-Native ($fn+'5')|Write-Output
Get-Native ($fn+'3')|Write-Output
Start-Sleep -Seconds 2
$a=Get-Addon
$rx=$a.nativeGripPoints[1][0]-$a.nativeGripPoints[0][0];$ry=$a.nativeGripPoints[1][1]-$a.nativeGripPoints[0][1]
$heading=[Math]::Atan2(-$ry,$rx)*180/[Math]::PI
Get-Native ('Call (CompileScript "FCVehicleAlign.txt") "'+$id+'" '+$heading.ToString('F3',[Globalization.CultureInfo]::InvariantCulture))|Write-Output
Start-Sleep -Milliseconds 500
Get-Native ($fn+'1')|Write-Output;Start-Sleep -Seconds 3
Assert-Equal ((Get-Content "$script:Session\vehicle-probe.json" -Raw|ConvertFrom-Json).driving) 3 'Native vehicle driving state entered'
function Wheel-State {Get-Content "$script:Session\vehicle-state.json" -Raw|ConvertFrom-Json}

Send-Game @('player.AddItem 0000434F 1','player.AddItem 00004241 60','player.AddItem 00032C75 2')|Out-Null
Send-XR @('input clear');Park-Hands;Start-Sleep -Milliseconds 400
Send-XR @('stick r 0 1');Start-Sleep -Milliseconds 600
Assert-Equal ((Wheel-State).gas -eq 0) $true 'Right stick Y does not drive the car'
Send-XR @('stick l .6 0');Start-Sleep -Milliseconds 400
Assert-Equal ((Wheel-State).steer -gt .55) $true 'Left stick X steers'
Send-XR @('stick l 0 0','stick r .8 0');Start-Sleep -Milliseconds 400
Assert-Equal ([Math]::Abs((Wheel-State).steer) -lt .01) $true 'Right stick X does not steer'
Send-XR @('stick l 0 .5');Start-Sleep -Milliseconds 600
Assert-Equal ((Wheel-State).gas -gt .4) $true 'Left stick Y drives forward'

Assert-Equal (Get-Addon).seatContext 1 'Car seat context activates'
Send-Game @('sc_weapons','sc_pick 0000434F')|Out-Null;Start-Sleep -Milliseconds 900
Send-XR @('stick l .5 .6');Start-Sleep -Milliseconds 700
Assert-Equal ((Wheel-State).steer -gt .4 -and (Wheel-State).gas -gt .4) $true 'Car keeps steering and throttle with weapon drawn'
$rounds=Get-Native 'player.GetCurrentAmmoRounds'
Send-XR @('trigger r pull 160');Start-Sleep -Milliseconds 500
Assert-Equal ((Get-Native 'player.GetCurrentAmmoRounds') -lt $rounds) $true 'Native gun fires while driving'
Send-XR @('stick l 0 0','stick r 0 0')
Get-Native ($fn+'2')|Out-Null;Start-Sleep -Seconds 2
Assert-Equal (Get-Addon).seatContext 0 'Dismount restores ground height context'
Send-Game @('load SC_QA_scope_autosave')|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 180');Start-Sleep -Milliseconds 400}
Park-Hands
Send-Game @('set GameHour to 12')|Out-Null
Send-Game @('player.SetPos X -72500','player.SetPos Y 2000')|Out-Null
Get-Native 'Call (CompileScript "FCVertibirdTest.txt") 2'|Out-Null
Start-Sleep -Seconds 3
foreach($name in 'Player Vertibird.esm','Player Vertibird TTW Patch.esp','Vertibird Player Home - pilot inside.esp'){Assert-Equal (Get-Native ('IsModLoaded "'+$name+'"')) 1 ($name+' loaded')}
Assert-Equal ((Get-Native 'GetFormFromMod "Vertibird Player Home - pilot inside.esp" "000C20"') -ne 0) $true 'Pilot seat reference resolves'
Send-Game @('coc PVHVertibirdInteriorCell')|Out-Null;Start-Sleep -Seconds 4
# Interior already captured in the dependency smoke check.
Get-Native 'Call (CompileScript "FCVertibirdTest.txt") 0'|Write-Output
Start-Sleep -Seconds 2
# Pilot seat already captured.
Get-Native 'Call (CompileScript "FCVertibirdTest.txt") 1'|Write-Output
Start-Sleep -Seconds 2
# Prompt already captured.
(Get-Addon)|ConvertTo-Json -Depth 14|Set-Content "$script:Repo\work\vertibird\prompt-state.json"
Send-XR @('btn a press 180');Start-Sleep -Seconds 12
Assert-Equal (Get-Native 'GetVariable "Piloting" (GetFormFromMod "Player Vertibird.esm" "000AE7")') 1 'Native pilot seat starts flight'
function Flight-State {Get-Content "$script:Session\flight-state.json" -Raw|ConvertFrom-Json}
$until=[DateTime]::UtcNow.AddSeconds(35)
do{
 $f=Flight-State;if($f.live -eq 1 -and $f.controlling -eq 1){break}
 if((Get-Addon).menu){Send-XR @('btn a press 150');Start-Sleep -Milliseconds 350}
 Start-Sleep -Milliseconds 250
}while([DateTime]::UtcNow -lt $until)
$f|ConvertTo-Json|Write-Output
Assert-Equal $f.live 1 'Quest inputs are fresh and flight controls enabled'
Assert-Equal $f.controlling 1 'Native takeoff finished and pilot has control'

Assert-Equal (Get-Addon).seatContext 2 'Flight seat context activates'
$yaw=Get-Native 'player.GetAngle Z'
Send-XR @('stick l .65 0','stick r 0 .4');Start-Sleep -Seconds 2
Send-XR @('stick l 0 0','stick r 0 0')
$changed=Get-Native 'player.GetAngle Z'
Assert-Equal ([Math]::Abs($changed-$yaw) -gt 5) $true 'Left stick actually rotates pilot heading'
Assert-Equal ([Math]::Abs((Flight-State).x-$f.x)+[Math]::Abs((Flight-State).y-$f.y) -gt 10) $true 'Aircraft translates as well as rotates'
Send-Game @('load FC_RobCo_Fort_Showcase')|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 120');Start-Sleep -Milliseconds 400}
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','ResetQuest J3XRadioMenu','StartQuest J3XRadioMenu')|Out-Null;Start-Sleep -Seconds 2
Send-XR @('btn b press 120');Start-Sleep -Milliseconds 500
Send-Game @('set aaaWFBuildGround to 0','set aaaWFBuildCat to 6')|Out-Null
Get-Native 'Call aaaWFBuildCatFN 0'|Out-Null;Start-Sleep -Seconds 1
Send-XR @('hand l to grip -.22 .96 -.38 -8 45 -8 500','hand r to grip .28 .82 -.3 0 20 0 500','grip r 1');Start-Sleep -Seconds 1
function Field {Get-Content "$script:Session\enclave-state.json" -Raw|ConvertFrom-Json}
$before=Field
Send-XR @('hand r to grip .28 1.15 -.3 0 -15 0 700');Start-Sleep -Seconds 1
$after=Field
Assert-Equal ([Math]::Abs($after.point[2]-$before.point[2]) -gt 10) $true 'Held pointer moves preview vertically in free space'
Send-XR @('grip r 0');Start-Sleep -Milliseconds 300
$frozen=Field
Send-XR @('hand r to grip .35 .8 -.25 30 40 0 700');Start-Sleep -Seconds 1
$after=Field
Assert-Equal ([Math]::Abs($after.point[2]-$frozen.point[2]) -lt .1) $true 'Release freezes preview for inspection'
Save-Eyes 'headset-controls-field-device'|Out-Host
Write-Output 'PASS: combined shortcuts, vehicle startup, driving, firing, flight rotation, seat modes and free placement'
