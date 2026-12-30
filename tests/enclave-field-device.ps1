. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head height 1.1','btn a press 180')
Send-Game @('load FC_Settlement_Ready')|Out-Null
Start-Sleep -Seconds 7
for($i=0;$i -lt 6 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 120');Start-Sleep -Milliseconds 600}
# Wait for delayed first-install notifications to finish before testing inputs.
for($i=0;$i -lt 12;$i++) { if((Get-Addon).menu){Send-XR @('btn a press 140')}; Start-Sleep -Milliseconds 500 }
Park-Hands
Assert-Equal (Get-Native 'ar_Size (GetArrayVariable "wfJMark" aaaWFDwellers)') 30 'Native settler job catalog initialized after load'
Assert-Equal ((Get-Native 'GetModIndex "EnclaveCommanderNV.esm"') -lt 255) $true 'Original Enclave Commander loaded only in QA'
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','J3XVertibirdMarkerRed.Disable','J3XVertibirdMarkerRed.MoveTo player','J3XVertibirdMarkerRed.Enable','set J3XVertibirdMarkerQuest.activemarker to J3XVertibirdMarkerRed','set J3XVertibirdMarkerQuest.setup to 0')|Out-Null
Send-XR @('hand r aim pose 0.25 1.0 -0.30 0 -30 0');Start-Sleep -Seconds 2
Write-Output ("Native marker="+(Get-Native 'J3XVertibirdMarkerQuest.activemarker')+" menu="+(Get-Native 'MenuMode'))
$state=Get-Content "$script:Session\enclave-state.json" -Raw|ConvertFrom-Json
Assert-Equal $state.selected 1 'Enclave marker mode discovered'
Assert-Equal $state.marker 1 'Original marker is active'
Assert-Equal $state.valid 1 'Tracked controller ray hits world surface'
Send-Game @('sc_controls_state')|Out-Null
$controls=Get-Content "$script:Session\controls-state.json" -Raw|ConvertFrom-Json
Assert-Equal $controls.liveMode 'enclave.markers' 'Enclave mode appears in remapper automatically'
$before=Get-Native 'J3XVertibirdMarkerQuest.distance'
Send-XR @('stick r 0 0.8');Start-Sleep -Milliseconds 650;Send-XR @('stick r 0 0');Start-Sleep -Milliseconds 250
Assert-Equal ((Get-Native 'J3XVertibirdMarkerQuest.distance') -gt $before) $true 'Thumbstick increases marker distance'
$x=Get-Native 'J3XVertibirdMarkerRed.GetPos X'
Send-XR @('hand r aim pose -0.40 1.0 -0.3 -25 -35 0');Start-Sleep -Milliseconds 650
Assert-Equal ([Math]::Abs((Get-Native 'J3XVertibirdMarkerRed.GetPos X')-$x) -gt 10) $true 'Marker follows controller pointing'
Save-Eyes 'enclave-marker-pointer'|Out-Host
Send-XR @('trigger r 1');Start-Sleep -Milliseconds 200;Send-XR @('trigger r 0');Start-Sleep -Milliseconds 600
Assert-Equal (Get-Native 'J3XVertibirdMarkerQuest.activemarker') 0 'Trigger confirms native marker placement'
Assert-Equal (Get-Native 'J3XVertibirdMarkerRed.GetDisabled') 0 'Placed marker remains in world'
Send-XR @('head pose 0 1.1 0 0 -18 0','hand l grip pose -0.23 0.95 -0.44 0 0 0','grip l 0.85')
Start-Sleep -Seconds 1
Save-Eyes 'field-device-neutral'|Out-Host
Send-XR @('hand l grip pose -0.23 0.95 -0.44 0 0 90')
Start-Sleep -Milliseconds 500
Save-Eyes 'field-device-roll'|Out-Host
Send-XR @('hand l grip pose -0.23 0.95 -0.44 0 60 0')
Start-Sleep -Milliseconds 500
Save-Eyes 'field-device-pitch'|Out-Host
Send-XR @('btn b press 140');Start-Sleep -Milliseconds 400
Write-Output 'PASS: Enclave dependency, discovered mapping mode, tracked surface pointer, range adjustment, native marker placement'
