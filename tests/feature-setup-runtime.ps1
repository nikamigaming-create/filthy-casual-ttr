. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 0 0','btn a press 180')
Send-Game 'load SC_QA_fixture' | Out-Null
Start-Sleep -Seconds 6
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Park-Hands
Start-Sleep -Milliseconds 650
$a=Get-Addon
Assert-Equal $a.featureMenu $true 'First gameplay opens feature setup'
Assert-Equal $a.featureMask 0 'Fresh install starts with no optional features'
Save-Eyes 'feature-setup-first-launch' | Out-Null
Send-Game 'sc_feature_event 18' | Out-Null
Start-Sleep -Milliseconds 250
Send-Game 'sc_feature_event 19' | Out-Null
Start-Sleep -Milliseconds 250
Send-Game 'sc_feature_event 20' | Out-Null
Start-Sleep -Milliseconds 250
Send-Game 'sc_feature_event 24' | Out-Null
Start-Sleep -Milliseconds 450
Assert-Equal (Get-Addon).featureMask 0 'Locked pool workshop command cannot enable'
Assert-Equal (Get-Addon).featureMenu $false 'Save closes setup'
Send-Game 'sc_weapons' | Out-Null
Start-Sleep -Milliseconds 300
Assert-Equal (Get-Addon).openHand -1 'Disabled weapon wheel stays closed'
Send-Game 'sc_features' | Out-Null
Start-Sleep -Milliseconds 450
foreach($id in @(1,2,7,11,12,13,14)){Send-Game "sc_feature_event $id"|Out-Null;Start-Sleep -Milliseconds 160}
Send-Game 'sc_feature_event 24' | Out-Null
Start-Sleep -Milliseconds 450
$expected=2+4+128+2048+4096+8192+16384
Assert-Equal (Get-Addon).featureMask $expected 'Core selections apply independently'
Assert-Equal (((Get-Addon).featureMask -band (1 -shl 21)) -eq 0) $true 'Remapping remains off without opting in'
# JIP native consumption path; no mouth gesture or selector involved.
Send-Game @('player.AddItem 00032C75 3','player.SetWeaponOut 0')|Out-Null
$before=Get-Native 'player.GetItemCount 0005B6CE'
$drinkBefore=Get-Native 'player.GetItemCount 00032C75'
Send-Game 'player.EquipItem 00032C75'|Out-Null
Start-Sleep -Milliseconds 700
Assert-Equal (Get-Native 'player.GetItemCount 00032C75') ($drinkBefore-1) 'Native drink was consumed'
Assert-Equal (Get-Native 'player.GetItemCount 0005B6CE') ($before+1) 'Normal whiskey consumption awards one empty'
foreach($pair in @(@('000151A1','0005B6CD'),@('0001519E','00022103'),@('00103B1E','00103B1B'))){
 $drink=$pair[0];$empty=$pair[1];$count=Get-Native "player.GetItemCount $empty"
 Send-Game @("player.AddItem $drink 1","player.EquipItem $drink")|Out-Null;Start-Sleep -Milliseconds 700
 Assert-Equal (Get-Native "player.GetItemCount $empty") ($count+1) "Normal drink $drink awards one matching empty"
}
Send-Game 'sc_features'|Out-Null;Start-Sleep -Milliseconds 400
Send-Game 'sc_feature_event 12'|Out-Null;Start-Sleep -Milliseconds 200
Send-Game 'sc_feature_event 24'|Out-Null;Start-Sleep -Milliseconds 350
$before=Get-Native 'player.GetItemCount 0005B6CE'
Send-Game 'player.EquipItem 00032C75'|Out-Null;Start-Sleep -Milliseconds 650
Assert-Equal (Get-Native 'player.GetItemCount 0005B6CE') $before 'Empty bottles disabled leaves native consumption alone'
Send-Game 'load SC_QA_fixture'|Out-Null;Start-Sleep -Seconds 5
for($i=0;$i -lt 3 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Assert-Equal (Get-Addon).featureMenu $false 'Load does not reopen completed setup'
Assert-Equal (Get-Addon).featureMask ($expected-4096) 'Selections survive game reload'
Write-Output 'PASS feature setup and normal consumption'
