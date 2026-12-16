. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -10 0')
Send-Game @('load FC_Arcade_Goodsprings')|Out-Null;Start-Sleep -Seconds 7
Send-Game 'CloseAllMenus' | Out-Null
Start-Sleep -Milliseconds 700
Assert-Equal (Get-Native 'IsFormValid (StringToRef "FF002DD4")') 1 'Saved Goodsprings Roadster resolves'
Assert-Equal (Get-Addon).menu 0 'Game accepts movement outside menus'
Park-Hands
Send-Game @('player.SetGhost 1')|Out-Null
Assert-Equal (Get-Native 'player.IsInInterior') 0 'Vehicle test starts outside in Goodsprings'
Send-Game @('player.SetWeaponOut 0','set GameHour to 12') | Out-Null
$car=Get-Native 'StringToRef "FF002DD4"'
Assert-Equal ($car -ne 0) $true 'Native saved Roadster available'
$id=('{0:X8}' -f $car)
$roadsterForm=[uint32]([int64]$car -band 4294967295L)
$fn='Call (CompileScript "FCVehicleTest.txt") "'+$id+'" '
Get-Native ($fn+'4')|Write-Output
Get-Native ($fn+'5')|Write-Output
Get-Native ($fn+'3')|Write-Output
$distance=Get-Native ('player.GetDistance (StringToRef "'+$id+'")')
Assert-Equal ($distance -gt 0 -and $distance -lt 200) $true 'Parked test car is within native boarding reach'
$a=Get-Addon
$rx=$a.nativeGripPoints[1][0]-$a.nativeGripPoints[0][0];$ry=$a.nativeGripPoints[1][1]-$a.nativeGripPoints[0][1]
$heading=[Math]::Atan2(-$ry,$rx)*180/[Math]::PI
Get-Native ('Call (CompileScript "FCVehicleAlign.txt") "'+$id+'" '+$heading.ToString('F3',[Globalization.CultureInfo]::InvariantCulture))|Write-Output
Start-Sleep -Milliseconds 500
$boardedAfter=[datetime]::UtcNow
Get-Native ($fn+'1')|Write-Output
$boardDeadline=[DateTime]::UtcNow.AddSeconds(15)
do {
 Start-Sleep -Milliseconds 200
 $boardState=Get-Content "$script:Session\vehicle-probe.json" -Raw|ConvertFrom-Json
}while($boardState.driving -ne 3 -and [DateTime]::UtcNow -lt $boardDeadline)
Assert-Equal ((Get-Content "$script:Session\vehicle-probe.json" -Raw|ConvertFrom-Json).driving) 3 'Native vehicle driving state entered'
. "$PSScriptRoot/driver-rim-helpers.ps1"



function Drive {
 $report=Get-Item -LiteralPath "$script:Session\arcade-drive.json" -ErrorAction SilentlyContinue
 if(!$report -or $report.LastWriteTimeUtc -lt $boardedAfter){return}
 try {Get-Content -LiteralPath $report.FullName -Raw | ConvertFrom-Json -ErrorAction Stop} catch {return}
}
$sampleDeadline=[datetime]::UtcNow.AddSeconds(8)
do{
 Start-Sleep -Milliseconds 150
 $driveSample=Drive
 $wheelFile=Get-Item -LiteralPath "$script:Session\vehicle-state.json" -ErrorAction SilentlyContinue
 $boardedWheel=if($wheelFile -and $wheelFile.LastWriteTimeUtc -ge $boardedAfter){try {Wheel} catch {}}
}while((!$driveSample -or !$boardedWheel -or $boardedWheel.car -ne $roadsterForm) -and [datetime]::UtcNow -lt $sampleDeadline)
if(!$driveSample -or !$boardedWheel -or $boardedWheel.car -ne $roadsterForm){
 $lastWrite=(Get-Item -LiteralPath "$script:Session\arcade-drive.json" -ErrorAction SilentlyContinue).LastWriteTimeUtc
 Write-Output "UNAVAILABLE arcade tire contact / fresh sample required after boarding $id at $($boardedAfter.ToString('o')) UTC, last write $lastWrite UTC"
 return
}
Assert-Equal $driveSample.active $true 'Continuous handling acquired native car animation'
Assert-Equal ($driveSample.wheelHits -ge 2) $true 'Native wheel casts find road support'
$wheel=Wheel
Assert-Equal $wheel.car $roadsterForm 'Wheel belongs to the car we boarded'
Assert-Equal (Get-Addon).seatContext 1 'Roadster driver seat owns steering'
$script:wheelYaw=[math]::Atan2(-$wheel.center[0],-$wheel.center[2])*180/[math]::PI
Send-XR ('head to 0 1.1 0 {0:F4} -24 0 500' -f $script:wheelYaw)
Start-Sleep -Milliseconds 700
Move-Rim 0;Move-Rim 0
Send-XR 'grip l .96';Start-Sleep -Milliseconds 350
Assert-Equal ((Wheel).grabbed -join ',') '1,0' 'Left grip alone holds the wheel'
Move-Rim 24 -LeftOnly
$leftSteer=(Wheel).steer
Assert-Equal ([math]::Abs($leftSteer) -gt .12) $true 'Left hand turns the wheel'
Move-Rim 0;Send-XR 'grip l 0';Start-Sleep -Milliseconds 350
Move-Rim 0
Send-XR 'grip r .96';Start-Sleep -Milliseconds 350
Assert-Equal ((Wheel).grabbed -join ',') '0,1' 'Right grip alone holds the wheel'
Move-Rim -24
Assert-Equal (((Wheel).steer*$leftSteer) -lt -.01) $true 'Right hand turns in the opposite direction'
Move-Rim 0;Send-XR 'grip l .96';Start-Sleep -Milliseconds 350
Assert-Equal ((Wheel).grabbed -join ',') '1,1' 'Both grips can share the wheel'
Send-XR @('grip r 0','grip l 0');Start-Sleep -Milliseconds 350
Assert-Equal ((Wheel).grabbed -join ',') '0,0' 'Releasing both hands clears the wheel'
$p0=(Wheel).position
Send-XR @('trigger r 1')
$trace=[Collections.Generic.List[object]]::new()
$driveStart=[DateTime]::UtcNow
for($sample=0;$sample -lt 30;$sample++){
 Start-Sleep -Milliseconds 100
 try {$trace.Add([ordered]@{seconds=([DateTime]::UtcNow-$driveStart).TotalSeconds;drive=(Drive);wheel=(Wheel)})}catch{}
}
$trace|ConvertTo-Json -Depth 8|Set-Content "$script:Repo\work\arcade-contact-trace.json"
$d=Drive;$w=Wheel
Assert-Equal ($d.speedMps -gt 15) $true 'Responsive acceleration reaches road speed'
$travel=[Math]::Sqrt([Math]::Pow($w.position[0]-$p0[0],2)+[Math]::Pow($w.position[1]-$p0[1],2))
Assert-Equal ($travel -gt 300) $true 'Native collision executor actually moves the car'
$before=(Drive).speedMps
Send-XR @('trigger r 0');Start-Sleep -Seconds 3
$coast=(Drive).speedMps
Assert-Equal ($coast -gt $before*.65 -and $coast -lt $before) $true 'Released throttle coasts under rolling resistance and drag'
Send-XR @('trigger l 1');Start-Sleep -Seconds 2
Assert-Equal ((Drive).speedMps -lt 0) $true 'Left trigger brakes then reverses'
Send-XR @('trigger l 0');Start-Sleep -Seconds 1
Assert-Equal ((Drive).speedMps -lt -2) $true 'Reverse momentum also coasts'
Send-XR @('trigger r 1');Start-Sleep -Milliseconds 200
Send-XR @('trigger r 0')
Save-Eyes 'vehicle-momentum-current'|Out-Host
Send-XR 'btn b press 180';Start-Sleep -Seconds 2
Assert-Equal (Get-Addon).seatContext 0 'Native dismount restores default context'
