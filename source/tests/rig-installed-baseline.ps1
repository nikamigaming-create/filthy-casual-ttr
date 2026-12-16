. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -20 0','btn a press 180')
function Load([string]$save){
 Send-Game @("load $save")|Out-Null;Start-Sleep -Seconds 6
 for($i=0;$i -lt 6;$i++){if((Get-Addon).menu){Send-XR @('btn a press 140')};Start-Sleep -Milliseconds 250}
 Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','set GameHour to 10')|Out-Null
 Send-XR @('hand l to grip -.28 .72 -.28 -8 50 -8 500','hand r to grip .2 .8 -.3 5 48 5 500');Start-Sleep -Seconds 1
}
function WalkShot([string]$n){Send-XR @('stick l 0 -.6');Start-Sleep -Seconds 3;Send-XR @('stick l 0 0');Start-Sleep -Seconds 1;Save-Eyes $n|Out-Host}
Load 'SC_QA_fixture'
WalkShot 'rig-original-fixture'
Load 'FC_RobCo_Fort_Showcase'
foreach($n in 1..3){Send-XR @('btn menu down');Start-Sleep -Milliseconds 100;Send-XR @('btn menu up');Start-Sleep -Milliseconds 100}
Start-Sleep -Milliseconds 400
Assert-Equal (Get-Addon).heightMenu $true 'Height settings opens'
Send-XR @('btn a press 120');Start-Sleep -Milliseconds 400
Assert-Equal ([Math]::Abs((Get-Addon).heightOffset-.55) -lt .002) $true 'Seated height calibrated'
Send-XR @('btn b press 120');Start-Sleep -Milliseconds 500
WalkShot 'rig-calibrated-addon'
# Native calibration held at a comfortable straight-ahead reach.
Send-XR @('hand l to grip -.25 1.05 -.55 0 0 0 600','hand r to grip .25 1.05 -.55 0 0 0 600')
Send-XR @('trigger l 1','trigger r 1');Start-Sleep -Seconds 3;Send-XR @('trigger l 0','trigger r 0')
Send-XR @('hand l to grip -.28 .72 -.28 -8 50 -8 500','hand r to grip .2 .8 -.3 5 48 5 500');Start-Sleep -Seconds 1
WalkShot 'rig-calibrated-native'