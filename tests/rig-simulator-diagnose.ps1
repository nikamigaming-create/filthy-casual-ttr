. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -18 0','btn a press 180')
Send-Game @('load SC_QA_scope_autosave')|Out-Null
Start-Sleep -Seconds 7
Save-Eyes 'rig-diagnose-loading'|Out-Host
$stable=0
for($i=0;$i -lt 40 -and $stable -lt 4;$i++){
 $a=Get-Addon
 if($a.nativeTopMenu -eq 1001){Send-XR @('btn a press 180');$stable=0}elseif(!$a.menu){$stable++}else{$stable=0}
 Start-Sleep -Milliseconds 800
}
Assert-Equal ($stable -ge 4) $true 'Rig fixture reached stable gameplay'
Send-Game @('tgm','player.SetGhost 1','set GameHour to 12','player.SetPos X -72500','player.SetPos Y 2000','player.SetAngle z 180','player.SetWeaponOut 0')|Out-Null
function RigShot([string]$name){
 Send-Game @('sc_rig_snapshot')|Out-Null
 Copy-Item -LiteralPath "$script:Session\rig-state.json" -Destination "$script:Repo\evidence\rig-diagnose-$name-bones.json"
 Get-Addon|ConvertTo-Json -Depth 20|Set-Content "$script:Repo\evidence\rig-diagnose-$name-addon.json"
 Save-Eyes "rig-diagnose-$name"|Out-Host
}
Send-XR @('hand r to grip .20 .96 -.43 0 55 0 700','hand l to grip -.25 .78 -.25 0 55 0 700')
Start-Sleep -Seconds 2
RigShot 'fresh-state'
Send-Game @('sc_fingers_off')|Out-Null
Start-Sleep -Seconds 2
RigShot 'fresh-no-fingers'
Send-XR @('head to 0 1.1 0 0 0 0 500','hand l to grip -.22 .91 -.55 0 0 0 700','hand r to grip .22 .91 -.55 0 0 0 700')
Start-Sleep -Seconds 1
Send-XR @('trigger l 1','trigger r 1')
Start-Sleep -Seconds 4
Send-XR @('trigger l 0','trigger r 0','head to 0 1.1 0 0 -18 0 500','hand r to grip .20 .96 -.43 0 55 0 700','hand l to grip -.25 .78 -.25 0 55 0 700')
Start-Sleep -Seconds 2
RigShot 'native-calibrated'
Send-Game @('sc_fingers_on')|Out-Null
Start-Sleep -Seconds 2
RigShot 'calibrated-fingers'
Copy-Item -LiteralPath (Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games\FalloutNV\TTWVR.state') -Destination "$script:Repo\evidence\rig-diagnose-native.state"
