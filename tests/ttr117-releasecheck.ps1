$ErrorActionPreference='Stop'
. "$PSScriptRoot\runtime-helpers.ps1"
Start-Sleep -Seconds 10
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\Filthy Casual Combined QA\NVSE\Plugins\SeatedControls.dll'
$script:CaptureNativePath='D:\TTWVR\MO2\mods\TTWVR 1.1.7 - Compatibility Test\NVSE\Plugins\TTWVR.dll'
Send-XR @('capture off','spectator off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -8 0','btn a press 150')
Send-Game 'load SC_QA_scope_autosave'|Out-Null
Start-Sleep -Seconds 8
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Park-Hands
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','set gamehour to 12','TogglePipBoyLight 0')|Out-Null
Start-Sleep -Seconds 2
$a=Get-Addon
Assert-Equal $a.worldLighting.requested 0 'Saved experimental flags are ignored by release gate'
foreach($key in 'sun','lamp','volume','cacheBytes'){Assert-Equal $a.lightingResources.$key 0 "No world lighting allocation: $key"}
Assert-Equal $a.headVisibility.killRequested 0 'Withdrawn shadows do not enable camera head changes'
Send-Game 'sc_settings'|Out-Null;Start-Sleep -Milliseconds 250
Park-Hands
for($i=0;$i -lt 5;$i++){Send-XR 'stick l 0 -1';Start-Sleep -Milliseconds 130;Send-XR 'stick l 0 0';Start-Sleep -Milliseconds 130}
Assert-Equal (Get-Addon).settingsRow 5 'Save and close occupies former world-lighting row'
Save-Eyes 'ttr117-release-settings'|Out-Null
Send-XR 'btn a press 150';Start-Sleep -Milliseconds 300
Assert-Equal (Get-Addon).heightMenu $false 'No experimental submenu remains in release settings'
Send-Game 'coc SLGoodspringsCaveINT'|Out-Null;Start-Sleep -Seconds 8
Send-Game @('player.SetPosEx 384 7056 384.1','player.SetAngle Z 0','TogglePipBoyLight 1')|Out-Null
Send-XR 'hand l to grip -0.22 .95 -.46 0 50 0 700';Start-Sleep -Seconds 2
$a=Get-Addon
Assert-Equal $a.worldLighting.lamp 1 'Wrist flashlight retains its independent shadow map'
Assert-Equal $a.worldLighting.sun 0 'Flashlight does not revive sun shadows'
Assert-Equal $a.worldLighting.roomMaps 0 'Flashlight does not revive room shadows'
Assert-Equal $a.lightingResources.volume 0 'Flashlight does not revive world volumes'
Save-Eyes 'ttr117-release-flashlight'|Out-Null
Send-Game 'TogglePipBoyLight 0'|Out-Null;Start-Sleep -Seconds 2
Assert-Equal (Get-Addon).lightingResources.cacheBytes 0 'Lamp-off releases shadow resources'
$failures=[Collections.Generic.List[string]]::new()
foreach($test in 'ttr117-shortcuts.ps1','ttr117-roadster.ps1'){
 try {Write-Output ('BEGIN '+$test);& (Join-Path $PSScriptRoot $test);Write-Output ('PASSED '+$test)}
 catch{$failures.Add($test+': '+$_.Exception.Message);Write-Output ('FAILED '+$failures[$failures.Count-1])}
}
@{host='1.1.7';passed=($failures.Count -eq 0);failures=@($failures)}|ConvertTo-Json|Set-Content "$script:Repo\work\ttr117\releasecheck.json"
if($failures.Count){throw ($failures -join "`n")}
Write-Output 'PASS withdrawn world effects, independent flashlight, settings and road controls on 1.1.7'
