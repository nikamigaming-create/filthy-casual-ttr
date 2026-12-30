. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -10 0','btn a press 180')
Send-Game @('load FC_RobCo_Fort_Showcase')|Out-Null
Start-Sleep -Seconds 7
for($i=0;$i -lt 12;$i++){if((Get-Addon).menu){Send-XR @('btn a press 140')};Start-Sleep -Milliseconds 500}
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','set GameHour to 10')|Out-Null
Send-XR @('hand l to grip -.12 1.0 -.4 -8 50 -8 900','hand r to grip .20 .85 -.35 12 48 5 900','grip l .82','grip r .82','head to 0 1.1 0 0 -20 0 900')
Start-Sleep -Seconds 2
Save-Eyes 'field-matched-native-grip'|Out-Host
Send-Game @('ResetQuest J3XRadioMenu','StartQuest J3XRadioMenu')|Out-Null
Start-Sleep -Seconds 2
Save-Eyes 'field-matched-device-grip'|Out-Host
Send-XR @('stick l 0 -.6');Start-Sleep -Seconds 3;Send-XR @('stick l 0 0');Start-Sleep -Seconds 1
Save-Eyes 'field-walk-device-grip'|Out-Host
Send-XR @('hand l to grip -.24 .90 -.45 -8 35 -25 1200','hand r to grip .20 .85 -.35 5 40 10 1200')
Start-Sleep -Seconds 2
Save-Eyes 'field-relaxed-device-grip'|Out-Host
Send-XR @('btn b press 180');Start-Sleep -Seconds 1;Send-XR @('btn b press 180');Start-Sleep -Seconds 1
Save-Eyes 'field-relaxed-native-grip'|Out-Host
