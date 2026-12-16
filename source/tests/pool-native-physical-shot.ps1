. "$PSScriptRoot\pool-equipment-helpers.ps1"
if(!$script:PoolSessionReady){Load-ReadyPool}
Send-Game @('player.SetPos X 440','player.SetPos Y -580','player.SetPos Z 3457','CloseAllMenus')|Out-Null
Start-Sleep -Seconds 1
Send-XR @('hand l grip pose -.25 .65 -.15 0 40 0','hand r grip pose .25 .65 -.15 0 -30 0','head pose 0 1.1 0 -15 -45 0')
Start-Sleep -Milliseconds 600
Ensure-PoolGameplay
Face-PoolItem 0
for($i=0;$i -lt 3;$i++){
 Get-Addon|Out-Null
 $pose=(& python "$PSScriptRoot\pool-equipment-pose.py" aim --cue 0 --hand R --max-angle 45)|ConvertFrom-Json; if($LASTEXITCODE -ne 0){throw 'Glove aim failed'}; $angles=$pose.target_ypr
 $s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
 Send-XR @(("hand r to grip {0:F4} {1:F4} {2:F4} {3:F3} {4:F3} {5:F3} 500" -f $s.handR.pos[0],$s.handR.pos[1],$s.handR.pos[2],$angles[0],$angles[1],$angles[2]))
 Start-Sleep -Milliseconds 650
}
Send-XR @('grip r 1')
Start-Sleep -Milliseconds 400
$a=Get-Addon;$e=Get-PoolEquipment
$a|ConvertTo-Json -Depth 15|Set-Content "$script:Repo\work\pool-equipment\glove-candidate.json"
Save-Eyes 'pool-cue-glove-target'
Write-Output "Target $($a.gloves[1].candidate) desired $($e.items[0].ref)"
$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json;$f=$a.gloves[1].forward
Send-XR @(("hand r to grip {0:F4} {1:F4} {2:F4} {3:F3} {4:F3} {5:F3} 180" -f ($s.handR.pos[0]-.30*$f[0]),($s.handR.pos[1]-.30*$f[1]),($s.handR.pos[2]-.30*$f[2]),$angles[0],$angles[1],$angles[2]))
Start-Sleep -Seconds 3
$e=Get-PoolEquipment;$e|ConvertTo-Json -Depth 10|Set-Content "$script:Repo\work\pool-equipment\glove-held.json"
Save-Eyes 'pool-cue-glove-held'
$held=@($e.items|Select-Object -First 4|Where-Object held -eq 2)
Assert-Equal $held.Count 1 'Native gravity glove catches a real cue in the right hand'
$cueIndex=0;for($j=0;$j -lt 4;$j++){if($e.items[$j].ref -eq $held[0].ref){$cueIndex=$j}}

Send-Game @('PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" 1')|Out-Null
Start-Sleep -Seconds 3
Start-Sleep -Milliseconds 700
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 1 'Practice accepts a natively held cue'
Write-Output ('Motion getter: '+(Get-Native 'Call ({ref item} => item.GetCollProp (sv_Construct "%e") 8) (GetFormFromMod "Filthy Casual Pool Equipment.esp" "920")'))
Write-Output ('Named motion: '+(Get-Native 'Call ({ref item} => item.GetCollProp "PoolBall00" 8) (GetFormFromMod "Filthy Casual Pool Equipment.esp" "920")'))
Write-Output ('Motion marker: '+(Get-Native 'Call ({ref item} => item.AuxVarGetFlt "_FC_PoolMotion") (GetFormFromMod "Filthy Casual Pool Equipment.esp" "920")'))
Write-Output ('Motion UDF: '+(Get-Native 'Call (CompileScript "FilthyCasualPool/EquipmentMotion.txt") (GetFormFromMod "Filthy Casual Pool Equipment.esp" "920") 4'))

Send-Game @('player.SetPos X 208','player.SetPos Y -305','player.SetPos Z 3457')|Out-Null
Send-XR @('head to 0 .50 -.35 0 -25 0 1200','hand r to grip .15 .2 -.15 0 40 0 1200','hand l to grip -.18 .2 -.25 0 60 -85 1200','thumbrest l off','touch l index off')
Start-Sleep -Milliseconds 1500
for($turn=0;$turn -lt 8;$turn++){
 $a=Get-Addon;$e=Get-PoolEquipment;$ball=$e.items[8].tracking
 $bearing=[Math]::Atan2(-($ball[0]-$a.nativeHeadTracking[0]),-($ball[2]-$a.nativeHeadTracking[2]))*180/[Math]::PI
 if([Math]::Abs($bearing) -lt 25){break}
 $direction=-[Math]::Sign($bearing)
 Send-XR @("stick r $direction 0");Start-Sleep -Milliseconds 180
 Send-XR @('stick r center');Start-Sleep -Milliseconds 650
}
Assert-Equal ([Math]::Abs($bearing) -lt 25) $true 'Native body faces the table'
$t=Get-Content "$script:Session\pool-tracking.json" -Raw|ConvertFrom-Json
$axis=$t.forward
$e=Get-PoolEquipment;Pool-Look $e.items[8].tracking 700
for($i=0;$i -lt 7;$i++){
 $pose=(& python "$PSScriptRoot\pool-equipment-pose.py" align --cue $cueIndex --hand R --axis $axis[0] $axis[1] $axis[2] --max-angle 35)|ConvertFrom-Json
 if($LASTEXITCODE -ne 0){throw 'Cue alignment failed'}
 Write-Output "Cue axis error $($pose.axis_error_degrees) degrees"
 if($pose.axis_error_degrees -lt 1){break}
 $p=$pose.keep_position;$r=$pose.target_ypr
 Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 500" -f $p[0],$p[1],$p[2],$r[0],$r[1],$r[2]))
 Start-Sleep -Milliseconds 650
}
$e=Get-PoolEquipment;$ball=$e.items[8].tracking
$target=@(($ball[0]-.08*$axis[0]),($ball[1]-.08*$axis[1]),($ball[2]-.08*$axis[2]))
for($i=0;$i -lt 12;$i++){
 $pose=(& python "$PSScriptRoot\pool-equipment-pose.py" place --cue $cueIndex --hand R --tip $target[0] $target[1] $target[2] --max-step .13 --gain .85)|ConvertFrom-Json
 if($LASTEXITCODE -ne 0){throw 'Cue tip fit failed'}
 Write-Output "Tip error $($pose.tip_error_m)m"
 if($pose.tip_error_m -lt .025){break}
 $p=$pose.target_pos;$r=$pose.keep_ypr
 Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 500" -f $p[0],$p[1],$p[2],$r[0],$r[1],$r[2]))
 Start-Sleep -Milliseconds 650
}
$e=Get-PoolEquipment;$e|ConvertTo-Json -Depth 12|Set-Content "$script:Repo\work\pool-equipment\physical-address.json"
Save-Eyes 'pool-native-shot-address-check'
Assert-Equal ($pose.tip_error_m -lt .03) $true 'Actual native cue tip reaches the ball address'
# An open bridge rests alongside the real shaft; native right-hand grip remains owner.
$bridge=@(($ball[0]-.40*$axis[0]-.025),($ball[1]-.02),($ball[2]-.40*$axis[2]))
Pool-Palm 0 $bridge 700 @(0,60,-85)
Save-Eyes 'pool-native-shot-address'
$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json;$p=$s.handR.pos;$r=$s.handR.ypr
Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 850" -f ($p[0]-.15*$axis[0]),($p[1]-.15*$axis[1]),($p[2]-.15*$axis[2]),$r[0],$r[1],$r[2]))
Start-Sleep -Milliseconds 1100
Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 220" -f ($p[0]+.17*$axis[0]),($p[1]+.17*$axis[1]),($p[2]+.17*$axis[2]),$r[0],$r[1],$r[2]))
Start-Sleep -Seconds 2
$pool=Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json
$pool|ConvertTo-Json -Depth 10|Set-Content "$script:Repo\work\pool-equipment\physical-shot-result.json"
Save-Eyes 'pool-native-shot-result'
Assert-Equal $pool.shots 1 'A physical native-held cue stroke starts one real shot'
Send-XR @('grip r 0','btn b press 180')
Start-Sleep -Milliseconds 500
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 'Pool releases controls after the shot'
