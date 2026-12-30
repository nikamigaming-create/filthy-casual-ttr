. "$PSScriptRoot/runtime-helpers.ps1"
. "$PSScriptRoot/driver-rim-helpers.ps1"
Send-XR @('input clear','profile touch','head pose 0 1.1 0 0 -8 0')
Send-Game 'load FC_RC18_Clean_Goodsprings' | Out-Null
Start-Sleep -Seconds 7
Send-Game @('CloseAllMenus','set GameHour to 11','player.SetWeaponOut 0') | Out-Null
$truck='FF002D90'
Assert-Equal (Get-Native "IsFormValid (StringToRef `"$truck`")") 1 'Saved truck is present'
Send-Game "player.MoveTo $truck 0 -135 0" | Out-Null
Start-Sleep -Seconds 2
Get-Native ('Call (CompileScript "FCVehicleTest.txt") "'+$truck+'" 3') | Out-Null
Park-Hands
$file = "$script:Session/vehicle-state.json"
$before = [datetime]::UtcNow
Get-Native ('Call (CompileScript "FCVehicleTest.txt") "'+$truck+'" 1') | Out-Null
$deadline=$before.AddSeconds(10)
do { Start-Sleep -Milliseconds 250 } until (((Test-Path -LiteralPath $file) -and (Get-Item -LiteralPath $file).LastWriteTimeUtc -gt $before -and (Wheel).active) -or [datetime]::UtcNow -gt $deadline)
Assert-Equal ((Get-Item -LiteralPath $file).LastWriteTimeUtc -gt $before) $true 'Wheel telemetry is from this boarding'
Assert-Equal (Wheel).car ([Convert]::ToUInt32($truck,16)) 'The driver wheel belongs to the saved truck'
Assert-Equal (Get-Addon).seatContext 1 'Player is in the driver context'
Send-Game 'player.SetWeaponOut 0'|Out-Null
$w=Wheel
$script:wheelYaw=[Math]::Atan2(-$w.center[0],-$w.center[2])*180/[Math]::PI
Send-XR ('head to 0 1.1 0 {0:F4} -24 0 900' -f $script:wheelYaw)
Start-Sleep -Milliseconds 1050
Move-Rim 0
Move-Rim 0
Send-XR @('grip l .94','grip r .94'); Start-Sleep -Milliseconds 600
$held=Wheel
Assert-Equal ($held.grabbed[0] -eq 1 -and $held.grabbed[1] -eq 1) $true 'Both hands grip the truck wheel'
try {
    Move-Rim 31
    Assert-Equal ([Math]::Abs((Wheel).steer) -gt .15) $true 'Turning the rim steers the car'
    Start-Sleep -Milliseconds 800
    Move-Rim 0
    $origin=(Wheel).position
    Send-XR 'trigger r .76'; Start-Sleep -Milliseconds 2200
    $moving=Wheel
    Assert-Equal ($moving.gas -gt .2) $true 'The right trigger reaches the throttle'
    Assert-Equal (([math]::Abs($moving.position[0]-$origin[0])+[math]::Abs($moving.position[1]-$origin[1])) -gt 10) $true 'The occupied truck moves down the road'
    Send-XR 'trigger r 0'; Start-Sleep -Milliseconds 650
    $coast=Wheel
    Assert-Equal (([math]::Abs($moving.position[0]-$coast.position[0])+[math]::Abs($moving.position[1]-$coast.position[1])) -gt 1) $true 'Vehicle coasts after releasing the throttle'
    Send-XR 'trigger l .9'; Start-Sleep -Milliseconds 900
} finally { Send-XR @('trigger r 0','trigger l 0','grip l 0','grip r 0') }
Send-XR 'btn b press 180'; Start-Sleep -Seconds 2
Assert-Equal (Get-Addon).seatContext 0 'B exits driving'
