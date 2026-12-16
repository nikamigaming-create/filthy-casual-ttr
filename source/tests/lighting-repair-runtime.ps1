. "$PSScriptRoot\runtime-helpers.ps1"
Start-Sleep -Seconds 10
Send-XR @('capture off','spectator off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -15 0','btn a press 150')
Send-Game 'load SC_QA_scope_autosave'|Out-Null;Start-Sleep -Seconds 12
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Park-Hands
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','set gamehour to 12','TogglePipBoyLight 0','sc_rig_snapshot')|Out-Null
Copy-Item "$script:Session\rig-state.json" "$script:Repo\work\lighting-head-scene.json" -Force
Start-Sleep -Seconds 3
function Down {Send-XR 'stick r 0 -1';Start-Sleep -Milliseconds 100;Send-XR 'stick r 0 0';Start-Sleep -Milliseconds 120}
function Press([string]$Button='a'){Send-XR "btn $Button press 100";Start-Sleep -Milliseconds 230}
function Set-Lighting([int]$wanted){
 $current=(Get-Addon).worldLighting.requested
 Send-Game 'sc_settings'|Out-Null;Start-Sleep -Milliseconds 250
 for($i=0;$i -lt 5;$i++){Down};Press
 if(($wanted -band 1) -ne ($current -band 1)){Press}
 Down
 if(($wanted -band 2) -ne ($current -band 2)){Press}
 Press b;Press b;Start-Sleep -Seconds 1
 for($i=0;$i -lt 3 -and (Get-Addon).heightMenu;$i++){Press b;Start-Sleep -Milliseconds 400}
 Assert-Equal (Get-Addon).heightMenu $false 'Lighting panel closed before scene capture'
 Start-Sleep -Seconds 4
 Assert-Equal (Get-Addon).worldLighting.requested $wanted 'Indoor lighting toggle applied'
 
}
Set-Lighting 0
Save-Eyes 'lighting-repair-exterior-off'|Out-Null
Set-Lighting 1
Save-Eyes 'lighting-repair-exterior-shadows'|Out-Null
foreach($yaw in 90,180,270,360){
 Send-XR "head to 0 1.1 0 $yaw -20 0 1500";Start-Sleep -Seconds 2
 Save-Eyes "lighting-repair-shadow-$yaw"|Out-Null
}
$a=Get-Addon
Assert-Equal $a.headVisibility.shadowReady 1 'Copied native head pose for shadows'
Assert-Equal $a.headVisibility.killVisible 0 'Normal VR head stays hidden'
Send-XR 'head to 0 1.1 0 180 -55 0 800';Start-Sleep -Seconds 2
Save-Eyes 'lighting-repair-player-shadow'|Out-Null
Send-Game 'sc_rig_snapshot'|Out-Null
Copy-Item "$script:Session\rig-state.json" "$script:Repo\work\lighting-head-after.json" -Force
Send-XR @('head to 0 1.1 0 0 -15 0 800','video on');Start-Sleep -Seconds 1
$gamePid=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid
$video="$script:Repo\work\lighting-motion.mp4"
$recorder=Start-Process -FilePath 'C:\Users\Developer\AppData\Local\Programs\Python\Python311\python.exe' -ArgumentList @('tests/record-eyes.py','--pid',$gamePid,'--out',$video,'--seconds',16,'--fps',20) -WindowStyle Hidden -PassThru
Send-XR 'stick l 0 .45';Start-Sleep -Seconds 4
Send-XR @('stick l 0 0','head to 0 1.1 0 95 -15 0 2200');Start-Sleep -Seconds 3
Send-XR 'head to 0 1.1 0 -95 -15 0 2800';Start-Sleep -Seconds 3
Send-XR 'head to 0 1.1 0 0 -15 0 2000';Start-Sleep -Seconds 6
$recorder.WaitForExit(5000)|Out-Null;Send-XR 'video off'
Set-Lighting 3
Save-Eyes 'lighting-repair-exterior-both' |Out-Null
Send-Game @('player.SetGhost 0','player.Kill')|Out-Null;Start-Sleep -Milliseconds 600
$death=@()
for($i=0;$i -lt 4;$i++){$death+=Get-Addon;Save-Eyes "lighting-repair-death-$i"|Out-Null;Start-Sleep -Milliseconds 300}
$death|ConvertTo-Json -Depth 6|Set-Content "$script:Repo\work\lighting-death.json"
Send-Game 'load SC_QA_scope_autosave'|Out-Null;Start-Sleep -Seconds 12
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0')|Out-Null
Assert-Equal (Get-Addon).headVisibility.killVisible 0 'First-person head hidden after reload'
Send-Game 'coc GSProspectorSaloonInterior' |Out-Null;Start-Sleep -Seconds 8
Send-XR 'head to 0 1.1 0 -90 -12 0 800';Start-Sleep -Seconds 2
Save-Eyes 'lighting-repair-saloon-both'|Out-Null
Set-Lighting 1
Save-Eyes 'lighting-repair-saloon-shadows'|Out-Null
Set-Lighting 0
Save-Eyes 'lighting-repair-saloon-off'|Out-Null
Set-Lighting 2
Save-Eyes 'lighting-repair-saloon-volume'|Out-Null
$a=Get-Addon
$a.worldLighting|ConvertTo-Json|Set-Content "$script:Repo\work\lighting-repair-runtime.json"
Assert-Equal $a.worldLighting.failures 0 'No renderer failures in exterior/interior toggle checks'
Send-Game 'sc_rig_snapshot'|Out-Null
Copy-Item "$script:Session\rig-state.json" "$script:Repo\work\lighting-head-scene-indoor.json" -Force
Set-Content "$script:Repo\work\lighting-repair-ready" 'ready'
Start-Sleep -Seconds 2
