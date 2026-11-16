. "$PSScriptRoot\runtime-helpers.ps1"
. "$PSScriptRoot\casual-guide-helpers.ps1"
. "$PSScriptRoot\showcase-navigation.ps1"
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\Filthy Casual Settlements - QA\NVSE\Plugins\SeatedControls.dll'
Send-XR @('spectator off','capture off','pace free 60','input clear','head pose 0 1.1 0 0 0 0','btn a press 150')
Send-Game 'load FC_Base_Clear_Access'|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 6 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 140';Start-Sleep -Milliseconds 350}
Park-Hands;Send-Game @('set GameHour to 11','player.SetWeaponOut 0')|Out-Null
$before=Get-Addon
Save-Eyes 'current-camera-normal'|Out-Null
Send-XR 'spectator pose 0 6 5 0 -30 0';Start-Sleep -Seconds 2
Save-Eyes 'current-camera-exterior'|Out-Null
$after=Get-Addon
@{before=$before;after=$after}|ConvertTo-Json -Depth 12|Set-Content "$script:Repo\work\spectator-camera-check.json"
Send-XR 'spectator off';Start-Sleep -Seconds 1
Save-Eyes 'current-camera-restored'|Out-Null
