. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 0 0','btn a press 150')
Send-Game @('load FC_Base_Fleet_Ready')|Out-Null;Start-Sleep -Seconds 8
for($i=0;$i -lt 6 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 140');Start-Sleep -Milliseconds 500}
Park-Hands
$m=Get-Content "$script:Repo\work\base-fleet-ready.json" -Raw|ConvertFrom-Json
function Ref([string]$h){'(StringToRef "'+$h+'")'}
function Aim-Ref([string]$hex){
 Send-Game @('sc_target '+$hex)|Out-Null
 $t=Get-Content "$script:Session\target-probe.json" -Raw|ConvertFrom-Json
 if(!$t.ok){throw "Missing bounds $hex"}
 $a=Get-Addon;$p=$t.tracking
 $dx=$p[0];$dy=$p[1]-(.95+$a.heightOffset);$dz=$p[2]+.35
 $yaw=[Math]::Atan2(-$dx,-$dz)*180/[Math]::PI
 $pitch=[Math]::Atan2($dy,[Math]::Sqrt($dx*$dx+$dz*$dz))*180/[Math]::PI
 Send-XR @('hand r aimtrim 0 0',"head pose 0 1.1 0 $yaw -5 0","hand r grip pose 0 .95 -.35 $yaw $pitch 0")
 Start-Sleep -Seconds 1
 Write-Output "Aim $hex yaw=$yaw pitch=$pitch"
}
$d=$m.headquartersDoor
$d.z=5396
$d.x=-55455
Assert-Equal (Get-Native ('Call (CompileScript "FCReadyPlaceStatic.txt") '+(Ref $d.ref)+" ($($d.x)) ($($d.y)) ($($d.z)) ($($d.yaw))")) 1 'Raised HQ doorway and rebuilt static collision'
Send-Game @('player.SetPos X -55345','player.SetPos Y -77900','player.SetPos Z 5324','player.SetWeaponOut 0')|Out-Null
Start-Sleep -Seconds 2
Aim-Ref $d.ref
Send-XR @('stick l 0 .7');Start-Sleep -Milliseconds 450;Send-XR @('stick l 0 0')
Start-Sleep -Milliseconds 500
Write-Output ('Door approach X='+ (Get-Native 'player.GetPos X')+' Y='+(Get-Native 'player.GetPos Y'))
Aim-Ref $d.ref
Write-Output ('Native crosshair='+(Get-Native 'GetCrosshairRef'))
Save-Eyes 'base-repaired-door'|Out-Host
$outside=Get-Native 'player.GetParentCell'
Send-XR @('btn a press 180');Start-Sleep -Seconds 4
if((Get-Native 'player.GetParentCell') -eq $outside){
 Write-Output ('Failed fitted door state: '+((Get-Addon|Select-Object menu,nativeTopMenu,worldHud)|ConvertTo-Json -Compress -Depth 5))
}
Assert-Equal ((Get-Native 'player.GetParentCell') -ne $outside) $true 'A on pointed HQ door enters interior without scripted activation'
Save-Eyes 'base-controller-interior'|Out-Host
$exit=Get-Native 'Call (CompileScript "FCSettlementFind.txt") aaaSettlementPlayerHomeInDoor'
Aim-Ref ('{0:X8}' -f $exit)
Send-XR @('btn a press 180');Start-Sleep -Seconds 4
Assert-Equal (Get-Native 'player.GetParentCell') $outside 'A on native exit returns outside without scripted activation'
$car=$m.vehicles[0];$r=Ref $car.ref
$floor=Get-Native 'GetTerrainHeight -54500 -78200'
Assert-Equal (Get-Native ('Call (CompileScript "FCReadyPlace.txt") '+$r+" (-54500) (-78200) ($($floor+80)) (0)")) 1 'Roadster staged beside courtyard workshop'
Start-Sleep -Seconds 2
$p=@();for($i=0;$i -lt 3;$i++){$p+=Get-Native ('Call (CompileScript "FCSettlementValue.txt") '+$r+' '+$i)}
Send-Game @(('player.SetPos X '+($p[0]-150)),('player.SetPos Y '+$p[1]),('player.SetPos Z '+($p[2]+10)))|Out-Null
Start-Sleep -Seconds 1
Aim-Ref $car.ref
Send-XR @('btn a press 180');Start-Sleep -Seconds 3
Assert-Equal ((Get-Content "$script:Session\vehicle-probe.json" -Raw|ConvertFrom-Json).driving) 3 'Point and A boards original Roadster'
$before=Get-Content "$script:Session\vehicle-state.json" -Raw|ConvertFrom-Json
Send-XR @('stick l 0 1');Start-Sleep -Seconds 3
$after=Get-Content "$script:Session\vehicle-state.json" -Raw|ConvertFrom-Json
$distance=[math]::Sqrt([math]::Pow($after.position[0]-$before.position[0],2)+[math]::Pow($after.position[1]-$before.position[1],2))
Assert-Equal ($distance -gt 100) $true "Left stick actually drives Roadster: $distance units"
Save-Eyes 'base-roadster-driving'|Out-Host
Send-XR @('stick l 0 0','btn b press 180');Start-Sleep -Seconds 3
Assert-Equal ((Get-Content "$script:Session\vehicle-probe.json" -Raw|ConvertFrom-Json).driving) 0 'B exits Roadster'
Assert-Equal (Get-Native 'player.GetDead') 0 'Player alive after entry drive exit'
Assert-Equal (Get-Native ('Call (CompileScript "FCReadyPlace.txt") '+$r+" (-54500) (-78200) ($($floor+80)) (0)")) 1 'Return tested Roadster to workshop parking bay'
$car.x=-54500;$car.y=-78200;$car.z=$floor+80
Send-Game @('player.SetPos X -55260','player.SetPos Y -77900','player.SetPos Z 5324')|Out-Null
Start-Sleep -Seconds 2
Aim-Ref $d.ref
Assert-Equal (Get-Native 'MenuMode') 0 'Repaired fixture can save'
Send-Game @('save FC_Base_Access_Fixed')|Out-Null;Start-Sleep -Seconds 3
$m.save='FC_Base_Access_Fixed'
$m|ConvertTo-Json -Depth 9|Set-Content "$script:Repo\work\base-access-fixed.json"
Write-Output 'PASS: CONTROLLER ENTRY / EXIT AND ROADSTER DRIVE; corrected save written'
