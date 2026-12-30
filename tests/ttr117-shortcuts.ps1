. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('input clear','head pose 0 1.1 0 0 -20 0','btn a press 150')
Send-Game 'load SC_QA_fixture'|Out-Null;Start-Sleep -Seconds 6
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 120';Start-Sleep -Milliseconds 350}
Park-Hands
$before=Get-Addon
Send-XR 'click l press 100';Start-Sleep -Milliseconds 650
Assert-Equal (Get-Addon).manualReload (!$before.manualReload) 'Single left-stick click changes reload'
Assert-Equal (Get-Addon).menu 0 'Single click does not open Wait'
Send-XR 'click l press 100';Start-Sleep -Milliseconds 130;Send-XR 'click l press 100';Start-Sleep -Milliseconds 450
Assert-Equal (Get-Addon).tutorial.enabled (!$before.tutorial.enabled) 'Double left-stick click changes tutorial'
Send-XR 'click l down';Start-Sleep -Milliseconds 1300;Send-XR 'click l up';Start-Sleep -Milliseconds 300
Assert-Equal (Get-Addon).heightMenu $true 'Holding left-stick click opens settings'
Save-Eyes 'ttr117-current-settings'
# Current settings use selected rows, not the retired shortcut.
Park-Hands
for($row=0;$row -lt 4;$row++){Send-XR 'stick l 0 -1';Start-Sleep -Milliseconds 130;Send-XR 'stick l 0 0';Start-Sleep -Milliseconds 130}
Assert-Equal (Get-Addon).settingsRow 4 'Stick selects Controller mapping row'
Send-XR 'btn a press 150';Start-Sleep -Milliseconds 400
Send-Game 'sc_controls_state'|Out-Null
$c=Get-Content "$script:Session\controls-state.json" -Raw|ConvertFrom-Json
Assert-Equal $c.visible $true 'Selecting Controller mapping opens the editor'
Save-Eyes 'ttr117-current-remapping'
Send-XR 'btn b press 100';Start-Sleep -Milliseconds 300;Send-XR 'btn b press 100';Start-Sleep -Milliseconds 300
Send-XR 'input clear'
Write-Output 'PASS current shortcut and remapping controls on TTR1.1.7'
