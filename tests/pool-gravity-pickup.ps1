. "$PSScriptRoot\pool-equipment-helpers.ps1"
Load-PoolEquipment
Send-Game @('player.SetPos X 100','player.SetPos Y -245','player.SetPos Z 3457','CloseAllMenus')|Out-Null
Start-Sleep -Seconds 1
Send-XR @('hand l grip pose -.25 .65 -.15 0 40 0','hand r grip pose .25 .65 -.15 0 -30 0','head pose 0 1.1 0 -15 -45 0')
Start-Sleep -Milliseconds 600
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
Send-XR @('hand r to grip .25 .75 -.35 -20 45 0 1600')
Start-Sleep -Milliseconds 1800
Save-Eyes 'pool-cue-native-held'
Send-XR @('grip r 0')
Start-Sleep -Seconds 2
Assert-Equal @((Get-PoolEquipment).items|Where-Object held -gt 0).Count 0 'Normal grip release drops the recovered cue'
