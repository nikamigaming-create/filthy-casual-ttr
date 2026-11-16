. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -20 0','btn a press 180')
function Snapshot([string]$n){Send-Game @('sc_rig_snapshot')|Out-Null;Copy-Item -LiteralPath "$script:Session\rig-state.json" -Destination "$script:Repo\evidence\$n.bones.json";Save-Eyes $n|Out-Host}
function Load-Baseline {
 Send-Game @('load FC_RobCo_Fort_Showcase')|Out-Null;Start-Sleep -Seconds 7
 for($i=0;$i -lt 8;$i++){if((Get-Addon).menu){Send-XR @('btn a press 140')};Start-Sleep -Milliseconds 400}
 Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','set GameHour to 10')|Out-Null
 Send-XR @('hand l to grip -.28 .72 -.28 -8 50 -8 900','hand r to grip .2 .8 -.3 5 48 5 900');Start-Sleep -Seconds 2
}
Load-Baseline
Snapshot 'rig-gestures-before'
Send-XR @('stick l 0 -.6');Start-Sleep -Seconds 3;Send-XR @('stick l 0 0');Start-Sleep -Seconds 1
Snapshot 'rig-gestures-after'
Send-Game @('sc_fingers_off')|Out-Null
Load-Baseline
Snapshot 'rig-native-before'
Send-XR @('stick l 0 -.6');Start-Sleep -Seconds 3;Send-XR @('stick l 0 0');Start-Sleep -Seconds 1
Snapshot 'rig-native-after'
Send-Game @('sc_fingers_on')|Out-Null
