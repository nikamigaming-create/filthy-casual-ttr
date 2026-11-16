. "$PSScriptRoot\runtime-helpers.ps1"
Start-Sleep -Seconds 10
Send-XR @('capture off','spectator off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -8 0','btn a press 150')
Send-Game 'load SC_QA_scope_autosave'|Out-Null;Start-Sleep -Seconds 12
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Park-Hands
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0')|Out-Null
function Features([int[]]$Ids){
 Send-Game 'sc_features'|Out-Null;Start-Sleep -Milliseconds 450
 Send-Game 'sc_feature_event 23'|Out-Null;Start-Sleep -Milliseconds 140
 foreach($id in $Ids){Send-Game "sc_feature_event $id"|Out-Null;Start-Sleep -Milliseconds 140}
 Send-Game 'sc_feature_event 24'|Out-Null;Start-Sleep -Milliseconds 200
}
$all=@(0..17)+@(21,22)
foreach($id in 0..22){
 Features @($id)
 $expected=if($id -in $all){1 -shl $id}else{0}
 Assert-Equal (Get-Addon).featureMask $expected "Independent feature choice $id"
}
Features @()
Send-Game 'sc_perf_begin'|Out-Null;Start-Sleep -Seconds 8;Send-Game 'sc_perf_end'|Out-Null
$off=Get-Content "$script:Session\core-perf.json" -Raw|ConvertFrom-Json
Assert-Equal $off.emptyPolls 0 'Disabled bottles perform no event polling'
Assert-Equal $off.speakerQueries 0 'Disabled dialogue performs no speaker lookup'
Assert-Equal $off.mouthMeshes 0 'Disabled mouth interaction performs no mesh work'
Assert-Equal ($off.samples -gt 100) $true 'Disabled-path timing sampled'
Features $all
Send-Game 'sc_perf_begin'|Out-Null;Start-Sleep -Seconds 8;Send-Game 'sc_perf_end'|Out-Null
$on=Get-Content "$script:Session\core-perf.json" -Raw|ConvertFrom-Json
Assert-Equal ($on.samples -gt 100) $true 'Enabled-idle timing sampled'
Assert-Equal ($on.emptyPolls -gt 0) $true 'Enabled bottle events run'
Assert-Equal ($on.speakerQueries -gt 0) $true 'Enabled dialogue path runs'
@{off=$off;enabledIdle=$on;scope='Core MainLoop only; no render thread, vehicle DLL, headset or active interaction certification'}|ConvertTo-Json -Depth 5|Set-Content "$script:Repo\work\feature-performance.json"
# Reload must republish the empty-bottle event flag after the optimization.
Send-Game 'load SC_QA_scope_autosave'|Out-Null;Start-Sleep -Seconds 12
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Send-Game 'player.AddItem 00032C75 2'|Out-Null
$before=Get-Native 'player.GetItemCount 0005B6CE'
Send-Game 'player.EquipItem 00032C75'|Out-Null;Start-Sleep -Milliseconds 700
Assert-Equal (Get-Native 'player.GetItemCount 0005B6CE') ($before+1) 'Native consumption still awards an empty after load'
Features @()
$before=Get-Native 'player.GetItemCount 0005B6CE'
Send-Game 'player.EquipItem 00032C75'|Out-Null;Start-Sleep -Milliseconds 700
Assert-Equal (Get-Native 'player.GetItemCount 0005B6CE') $before 'Disabled empty feature leaves consumption native'
Write-Output 'PASS all 23 feature choices, disabled work guards, core idle timing and bottle reload regression'
