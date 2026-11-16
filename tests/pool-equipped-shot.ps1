$check=Get-Content "$PSScriptRoot\pool-equip-check.ps1" -Raw
$end=$check.IndexOf("Send-XR @('hand r to grip .08")
if($end -lt 0){throw 'Reviewed cue setup boundary changed'}
$setup=$check.Substring(0,$end).Replace('$PSScriptRoot',$PSScriptRoot)
Invoke-Expression $setup
Send-Game @('player.SetPos X 208','player.SetPos Y -290','player.SetPos Z 3457')|Out-Null
Send-XR @('input clear','head to 0 .65 -.55 0 -25 0 900','hand r to grip .08 .30 -.10 0 0 0 900','hand l to grip -.20 .30 -.25 0 0 0 900')
Start-Sleep -Milliseconds 1300
Send-Game @('player.SetPos X 208','player.SetPos Y -290','player.SetPos Z 3457')|Out-Null
Start-Sleep -Seconds 2
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 1 'Pool remains active with the cue drawn at the table'
Send-Game @('CloseAllMenus')|Out-Null
Start-Sleep -Milliseconds 2000
Ensure-PoolGameplay
Start-Sleep -Milliseconds 500
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 1 'Pool survives a native dialogue interruption'
Face-PoolItem 8

$e=Get-PoolEquipment;Pool-Look $e.items[8].tracking 700
& python "$PSScriptRoot\pool-native-cue-fit.py"
if($LASTEXITCODE -ne 0){throw 'Native cue fit failed'}
for($i=0;$i -lt 2;$i++){Cue-Pose 'bridge' 'l'}
function Shot-Bridge([string]$mode){
 $pose=(& python "$PSScriptRoot\pool-weapon-pose.py" $mode .70)|ConvertFrom-Json
 if($LASTEXITCODE -ne 0){throw 'Bridge controller fit failed'}
 $state=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
 $reach=0.;for($j=0;$j -lt 3;$j++){$reach+=[Math]::Pow($pose.position[$j]-$state.head.pos[$j],2)}
 if($reach -gt .90*.90){throw 'Bridge target exceeds a natural arm reach; restage body'}
 Send-XR @(("hand l to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 600" -f $pose.position[0],$pose.position[1],$pose.position[2],$pose.angles[0],$pose.angles[1],$pose.angles[2]))
 Start-Sleep -Milliseconds 850
}
for($i=0;$i -lt 3;$i++){Shot-Bridge 'bridge_place'}
Get-Content "$script:Session\pool-weapon.json" -Raw|Set-Content "$script:Repo\work\pool-equipment\pre-bridge.json"
Save-Eyes 'pool-equipped-pre-bridge'|Out-Host
Send-XR @('grip l .65');Start-Sleep -Milliseconds 500
for($i=0;$i -lt 3;$i++){Shot-Bridge 'bridge_place'}
$w=Get-Content "$script:Session\pool-weapon.json" -Raw|ConvertFrom-Json
$e=Get-PoolEquipment
$delta=@(0.,0.,0.);$error=0.
for($j=0;$j -lt 3;$j++){$delta[$j]=$w.tip[$j]-($e.items[8].tracking[$j]-.12*$w.axis[$j]);$error+=$delta[$j]*$delta[$j]}
Assert-Equal ([Math]::Sqrt($error) -lt .018) $true 'Two-hand bridge aims the real cue tip at the ball'
Save-Eyes 'pool-equipped-shot-address'|Out-Host
$w=Get-Content "$script:Session\pool-weapon.json" -Raw|ConvertFrom-Json
Assert-Equal $w.bridgeLatched $true 'Bridge remains engaged at the table'
$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json;$pos=$s.handR.pos;$angles=$s.handR.ypr;$axis=$w.axis
Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 850" -f ($pos[0]-.10*$axis[0]),($pos[1]-.10*$axis[1]),($pos[2]-.10*$axis[2]),$angles[0],$angles[1],$angles[2]))
Start-Sleep -Milliseconds 1050
Save-Eyes 'pool-equipped-shot-backswing'|Out-Host
Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 300" -f ($pos[0]+.20*$axis[0]),($pos[1]+.20*$axis[1]),($pos[2]+.20*$axis[2]),$angles[0],$angles[1],$angles[2]))
Start-Sleep -Milliseconds 850
Save-Eyes 'pool-equipped-shot-followthrough'|Out-Host
$match=Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json
$match|ConvertTo-Json -Depth 10|Set-Content "$script:Repo\work\pool-equipment\equipped-shot-result.json"
Assert-Equal $match.shots 1 'Equipped cue drives one actual pool shot'
Send-XR @('grip l 0','btn b press 180');Start-Sleep -Milliseconds 600
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 'Exit after a real shot restores normal play'
Send-XR @('grip r 1');Start-Sleep -Milliseconds 350
Assert-Equal (Get-Addon).weaponHand -1 'Cue squeeze releases convenience hold to native TTR'
Send-XR @('grip r 0');Start-Sleep -Milliseconds 700
Assert-Equal (Get-Native 'player.GetEquippedObject 5') 17222 'Native release keeps the cue in the weapon slot'
