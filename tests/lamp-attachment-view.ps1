Start-Sleep -Seconds 10
. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -20 0','btn a press 180')
Send-Game 'load FC_Night_Fleet_Test_20261114'|Out-Null;Start-Sleep -Seconds 8
for($i=0;$i -lt 8 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 140';Start-Sleep -Milliseconds 500}
Park-Hands
Send-Game @('set GameHour to 11','player.SetGhost 1','TogglePipBoyLight 1')|Out-Null
foreach($roll in @(0,60,-60)){
 Send-XR @("hand l to grip -.12 1.0 -.38 -8 50 $roll 900",'hand r grip pose .28 .75 -.2 0 40 0','grip l .15','trigger l 0')
 Start-Sleep -Seconds 2
 Save-Eyes ('lamp-clear-'+$roll)|Out-Null
 Send-Game 'sc_rig_snapshot'|Out-Null
 Copy-Item "$script:Session\rig-state.json" "$script:Repo\work\lamp-rig-$roll.json" -Force
 Get-Addon|ConvertTo-Json -Depth 16|Set-Content "$script:Repo\work\lamp-state-$roll.json"
}
Write-Output 'Lamp attachment inspection captured in daylight at three wrist rolls.'
