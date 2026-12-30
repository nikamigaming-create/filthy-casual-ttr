. "$PSScriptRoot\runtime-helpers.ps1"
Start-Sleep -Seconds 10
Send-XR @('capture off','spectator off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -15 0','btn a press 150')
Send-Game 'load SC_QA_scope_autosave'|Out-Null;Start-Sleep -Seconds 10
Park-Hands
Send-Game @('player.SetGhost 0','player.Kill')|Out-Null;Start-Sleep -Milliseconds 600
Send-Game 'sc_rig_snapshot'|Out-Null
Copy-Item "$script:Session\rig-state.json" "$script:Repo\work\death-head-scene.json" -Force
$a=Get-Addon;$a.headVisibility|ConvertTo-Json|Set-Content "$script:Repo\work\death-head-state.json"
Save-Eyes 'head-death-check'|Out-Null
Send-XR 'head to .6 1.1 -.4 0 -20 0 400';Start-Sleep -Milliseconds 500
Save-Eyes 'head-death-side-check'|Out-Null

Assert-Equal $a.headVisibility.killVisible 1 'Head visible only in the outside death camera'
Send-Game 'load SC_QA_scope_autosave'|Out-Null;Start-Sleep -Seconds 10
Assert-Equal (Get-Addon).headVisibility.killVisible 0 'Normal VR head hidden again after reload'
Save-Eyes 'head-return-check'|Out-Null

Send-Game 'sc_settings'|Out-Null;Start-Sleep -Milliseconds 250
for($i=0;$i -lt 5;$i++){Send-XR 'stick r 0 -1';Start-Sleep -Milliseconds 100;Send-XR 'stick r 0 0';Start-Sleep -Milliseconds 120}
Send-XR 'btn a press 100';Start-Sleep -Milliseconds 250
Send-XR 'btn a press 100';Start-Sleep -Milliseconds 250
Send-XR 'btn b press 100';Start-Sleep -Milliseconds 250
Send-XR 'btn b press 100';Start-Sleep -Seconds 1
Assert-Equal ((Get-Addon).worldLighting.requested -band 1) 0 'Shadow feature disabled'
Send-Game 'player.Kill'|Out-Null;Start-Sleep -Milliseconds 700
$a=Get-Addon
Assert-Equal $a.headVisibility.killRequested 0 'Head camera handling gated off with Shadows'
Assert-Equal $a.headVisibility.killVisible 0 'Disabled feature preserves native visibility'
