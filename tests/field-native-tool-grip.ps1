. "$PSScriptRoot\casual-guide-helpers.ps1"
$script:Guide="$script:Repo\outputs\field-kit"
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\Filthy Casual Enclave - Development\NVSE\Plugins\FilthyCasualEnclave.dll'
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -10 0','btn a press 180')
Send-Game @('load FC_RobCo_Fort_Showcase')|Out-Null
Start-Sleep -Seconds 7
for($i=0;$i -lt 10;$i++){if((Get-Addon).menu){Send-XR @('btn a press 140')};Start-Sleep -Milliseconds 400}
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','set GameHour to 10')|Out-Null
Send-XR @('hand l to grip -.12 1.0 -.4 -8 50 -8 900','hand r to grip .20 .85 -.35 12 48 5 900','grip l 0','grip r 0','head to 0 1.1 0 0 -20 0 900')
Start-Sleep -Seconds 2
Send-XR @('hand l to grip -.28 .72 -.28 -8 50 -8 1000','hand r to grip .2 .8 -.3 5 48 5 1000');Start-Sleep -Seconds 2
Save-Eyes 'field-native-baseline-low'|Out-Host
Send-XR @('stick l 0 -.6');Start-Sleep -Seconds 3;Send-XR @('stick l 0 0');Start-Sleep -Seconds 2
Save-Eyes 'field-native-baseline-walk'|Out-Host
Send-XR @('stick l 0 .6');Start-Sleep -Seconds 3;Send-XR @('stick l 0 0')
Send-XR @('hand l to grip -.12 1.0 -.4 -8 50 -8 900','hand r to grip .20 .85 -.35 12 48 5 900');Start-Sleep -Seconds 2
Send-Game @('ResetQuest J3XRadioMenu','StartQuest J3XRadioMenu')|Out-Null
Start-Sleep -Seconds 2
try {
 Start-Take 'robco-native-tool-grip-check' 80
 Save-Eyes 'field-grip-v4-front'|Out-Host
 Send-XR @('hand l to grip -.20 .95 -.43 -5 42 -30 1800','hand r to grip .12 .95 -.38 -18 48 25 1800')
 Start-Sleep -Seconds 3
 Save-Eyes 'field-grip-v4-side'|Out-Host
 Send-XR @('hand r to grip .24 .95 -.40 28 40 -25 1800','head to 0 1.1 0 10 -20 0 1800')
 Start-Sleep -Seconds 3
 Save-Eyes 'field-grip-v4-twist'|Out-Host
 Send-XR @('btn b press 180');Start-Sleep -Seconds 1
 Send-XR @('hand l to grip -.25 .8 -.32 -8 50 -8 1200','hand r to grip .2 .85 -.35 5 55 5 1200','head to 0 1.1 0 0 -15 0 1200')
 Send-Game @('set aaaWFBuildCat to 6','SpawningMarker.MoveTo player 0 0 500')|Out-Null
 Assert-Equal (Get-Native 'Call aaaWFBuildCatFN 0') 1 'Original builder opens'
 Start-Sleep -Seconds 3
 Save-Eyes 'field-grip-v4-build'|Out-Host
 Send-XR @('grip r 1','hand r to grip .20 .85 -.35 15 48 5 1500');Start-Sleep -Seconds 2
 Send-XR @('grip r 0');Start-Sleep -Seconds 1
 Send-XR @('btn b press 1800');Start-Sleep -Seconds 2
 Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.Stage') 0 'Builder exits'
 Send-Game @('ResetQuest J3XRadioMenu','StartQuest J3XRadioMenu')|Out-Null
 Start-Sleep -Seconds 1
 Send-XR @('btn b press 180');Start-Sleep -Seconds 1
 Send-XR @('stick l 0 -.6');Start-Sleep -Seconds 3;Send-XR @('stick l 0 0')
 Send-XR @('hand l to grip -.28 .72 -.28 -8 50 -8 1300','hand r to grip .2 .8 -.3 5 48 5 1300')
 Start-Sleep -Seconds 2
 Save-Eyes 'field-grip-v4-after-build-walk'|Out-Host
 Send-Game @('EnablePlayerControls')|Out-Null
 Start-Sleep -Seconds 2
 Save-Eyes 'field-grip-v4-controls-enabled'|Out-Host
 Send-XR @('grip l .82','grip r .82');Start-Sleep -Seconds 2
 Save-Eyes 'field-grip-v4-physical-grips'|Out-Host
 Finish-Take
}finally{Stop-Take}
