. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 0 0','btn a press 180')
Send-Game 'load SC_QA_fixture'|Out-Null;Start-Sleep -Seconds 6
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Park-Hands
Send-Game @('player.SetGhost 1','player.SetAV CarryWeight 5000','player.RestoreAV ActionPoints 500','player.MoveTo 0010A47F 0 -45 0','player.SetAngle Z 180')|Out-Null
Start-Sleep -Milliseconds 300
$before=(Get-Addon).sprint.notifications
Send-XR 'stick l 0 1';Start-Sleep -Milliseconds 150
Save-Eyes 'sprint-native-notice'|Out-Null
Assert-Equal (Get-Addon).sprint.active $true 'Sprint engages at tip'
Assert-Equal (Get-Addon).sprint.notifications ($before+1) 'VR notification fires once at sprint entry'
Start-Sleep -Milliseconds 600
Assert-Equal (Get-Addon).sprint.notifications ($before+1) 'Held sprint does not repeat notification'
Send-XR 'stick l 0 0';Start-Sleep -Milliseconds 300
Send-Game 'sc_settings'|Out-Null
Send-XR 'click r press 120';Start-Sleep -Milliseconds 300
Send-XR 'btn y press 120';Start-Sleep -Milliseconds 300
Assert-Equal (Get-Addon).sprint.showNotification $false 'Y disables sprint notifications'
Send-XR 'btn b press 120';Start-Sleep -Milliseconds 300;Send-XR 'btn b press 120';Start-Sleep -Milliseconds 300
Send-XR 'stick l 0 1';Start-Sleep -Milliseconds 400
Assert-Equal (Get-Addon).sprint.active $true 'Muted notification leaves sprint working'
Assert-Equal (Get-Addon).sprint.notifications ($before+1) 'Disabled notification stays silent'
Send-XR 'input clear'
Send-Game @('player.MoveTo 0010A47F 0 -45 0','player.SetAngle Z 0','player.SetWeaponOut 0','TogglePipBoyLight 1')|Out-Null;Start-Sleep -Seconds 2
Send-XR @('head pose 0 1.1 0 0 -25 0','hand r grip pose .3 .7 -.15 0 0 0')
foreach($roll in @(0,60,-60,120,-120,170,-170)){
 Send-XR "hand l grip pose -.18 .92 -.38 -8 50 $roll";Start-Sleep -Milliseconds 650
 Save-Eyes "lamp-glove-$roll"|Out-Null
 Assert-Equal (Get-Addon).wristLight.lampBound $true "Lamp remains bound at roll $roll"
}
Send-Game 'TogglePipBoyLight 0'|Out-Null;Start-Sleep -Milliseconds 300
Assert-Equal (Get-Addon).wristLight.beamVisible $false 'Lamp band and beam hide with native toggle'

Send-Game 'sc_features'|Out-Null;Start-Sleep -Milliseconds 350
foreach($id in @(4,14)){Send-Game "sc_feature_event $id"|Out-Null;Start-Sleep -Milliseconds 200}
Send-Game 'sc_feature_event 24'|Out-Null;Start-Sleep -Milliseconds 350
. "$PSScriptRoot\controls-book-pickup.ps1"
