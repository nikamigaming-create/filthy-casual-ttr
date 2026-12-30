. "$PSScriptRoot\runtime-helpers.ps1"

Send-XR @('capture off','pace free 60','input clear','head valid on','head pose 0 1.10 0 0 -25 0','btn a press 180')
Send-Game 'load FC_RC16_Base_And_Squad'|Out-Null
Start-Sleep -Seconds 6
for($i=0;$i -lt 6 -and (Get-Addon).nativeTopMenu -eq 1001;++$i){Send-XR 'btn a press 145';Start-Sleep -Milliseconds 400}
Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'RC16 reaches live gameplay'
$pose=@('head pose 0 1.10 0 0 -28 0','hand l grip pose -.29 .84 -.39 -12 50 7','hand r grip pose .29 .84 -.39 8 50 -5')
Send-XR $pose
Start-Sleep -Seconds 2
Send-Game 'sc_rig_snapshot'|Out-Null
$before=Get-Content "$script:Session\rig-state.json" -Raw|ConvertFrom-Json
Save-Eyes 'rc16-body-before'|Out-Host

Send-XR 'head valid off'
Start-Sleep -Milliseconds 1100
Assert-Equal ([bool](Select-String -LiteralPath $script:GameLog -SimpleMatch 'head tracking lost' -Quiet)) $true 'Tracking loss is written to the game log'
Send-XR @('head valid on','head pose 0 1.10 0 32 -28 0','recenter')
Start-Sleep -Milliseconds 1200
Send-XR @('head pose 0 1.10 0 0 -28 0','recenter')
Send-XR $pose
Start-Sleep -Seconds 2
Assert-Equal @(Select-String -LiteralPath $script:GameLog -SimpleMatch 'head tracking valid').Count 2 'Tracking reacquisition is recorded after loss'
Assert-Equal @(Select-String -LiteralPath $script:GameLog -SimpleMatch 'tracking origin changed').Count 2 'Both recenter events are written to the game log'
for($i=0;$i -lt 4 -and (Get-Addon).nativeTopMenu -eq 1001;++$i){
    Send-XR 'btn a press 150'
    Start-Sleep -Milliseconds 550
}
Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'Reacquisition returns to live gameplay'
Send-Game 'sc_rig_snapshot'|Out-Null
$after=Get-Content "$script:Session\rig-state.json" -Raw|ConvertFrom-Json
Assert-Equal ($before.Count -gt 10 -and $after.Count -eq $before.Count) $true 'Native rig is published after tracking reacquisition'
foreach($name in 'Bip01 L UpperArm','Bip01 R UpperArm'){
    $initial=($before|Where-Object name -eq $name|Select-Object -First 1).local
    $current=($after|Where-Object name -eq $name|Select-Object -First 1).local
    $shift=[Math]::Sqrt([Math]::Pow($current[9]-$initial[9],2)+[Math]::Pow($current[10]-$initial[10],2)+[Math]::Pow($current[11]-$initial[11],2))
    Write-Output "$name translation shift after reacquisition: $shift"
    Assert-Equal ($initial.Count -eq 13 -and $current.Count -eq 13 -and $shift -lt 1.0) $true "$name stays on its original shoulder rig"
}
Save-Eyes 'rc16-body-after'|Out-Host
