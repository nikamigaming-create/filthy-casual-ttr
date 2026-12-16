. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -10 0','btn a press 180')
Send-Game @('load FC_Settlement_Ready')|Out-Null
Start-Sleep -Seconds 7
for($i=0;$i -lt 12;$i++){if((Get-Addon).menu){Send-XR @('btn a press 140')};Start-Sleep -Milliseconds 500}
Park-Hands
Send-XR @('hand l grip pose -.25 .8 -.32 -8 50 -8','hand r grip pose .2 .85 -.35 5 55 5')
Start-Sleep -Milliseconds 600
Save-Eyes 'field-stock-before-kit'|Out-Host

Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','set GameHour to 14','player.AddItem J3XECRadioCommandToken 1')|Out-Null
Send-Game @('ResetQuest J3XRadioMenu','StartQuest J3XRadioMenu')|Out-Null
Start-Sleep -Seconds 2
Send-XR @('hand l to grip -.12 1.0 -.4 -8 50 -8 900','hand r to grip .22 .85 -.35 5 55 5 900','grip l 1','head to 0 1.1 0 0 -20 0 900')
Start-Sleep -Seconds 1
Start-Sleep -Seconds 1
function Snapshot {Get-Content "$script:Session\enclave-state.json" -Raw|ConvertFrom-Json}
Write-Output (Snapshot|ConvertTo-Json -Compress)
Save-Eyes 'field-command-live-screen'|Out-Host
Assert-Equal (Snapshot).deviceMenu 1 'Original Enclave radio choices are on device'
Assert-Equal (Get-Native 'MenuMode') 0 'No separate native pop-up'
function Point-Screen([double]$u,[double]$v){
 for($j=0;$j -lt 4;$j++){
  $pose=python "$PSScriptRoot\field-probe-aim.py" $u $v | ConvertFrom-Json
  if(!$pose){throw 'Native screen aim solver failed'}
  Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F4} {4:F4} {5:F4} 500" -f $pose.position[0],$pose.position[1],$pose.position[2],$pose.angles[0],$pose.angles[1],$pose.angles[2]))
  Start-Sleep -Milliseconds 700
 }
}
Send-XR @('hand r to grip .22 .92 -.12 5 55 5 900');Start-Sleep -Seconds 1
Point-Screen .40 .39
Write-Output (Snapshot|ConvertTo-Json -Compress)
Assert-Equal (Snapshot).hovered 201 'Physical probe hits Squad commands on screen'
Save-Eyes 'field-probe-command-hover'|Out-Host
Send-XR @('trigger r 1');Start-Sleep -Milliseconds 180;Send-XR @('trigger r 0');Start-Sleep -Seconds 2
Save-Eyes 'field-command-squad-orders'|Out-Host
Assert-Equal (Snapshot).deviceMenu 1 'Probe opens nested squad orders on device'
Assert-Equal (Get-Native 'MenuMode') 0 'Probe selection opens no separate pop-up'
Send-XR @('btn b press 180');Start-Sleep -Seconds 1
Assert-Equal (Snapshot).deviceMenu 0 'B cancels native orders back to device home'
Assert-Equal (Get-Native 'MenuMode') 0 'Back opens no separate pop-up'
Send-XR @('btn b press 180');Start-Sleep -Seconds 1
Send-XR @('btn b press 180');Start-Sleep -Seconds 1
Assert-Equal (Get-Native 'GetQuestRunning J3XRadioMenu') 0 'Native command menu closes cleanly'
Save-Eyes 'field-command-stowed'|Out-Host
Write-Output 'PASS: actual probe, native nested menus, Back, stow'
