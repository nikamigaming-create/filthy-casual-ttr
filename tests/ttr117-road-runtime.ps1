. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -10 0','btn a press 180')
Send-Game @('load SC_QA_scope_autosave')|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 180');Start-Sleep -Milliseconds 400}
Park-Hands
Send-Game @('player.SetGhost 1')|Out-Null
$road=Get-Native 'GetTerrainHeight -54000 -81000'
Send-Game @('player.SetWeaponOut 0','set GameHour to 12','player.SetPos X -54000','player.SetPos Y -81000',('player.SetPos Z '+($road+10)),'player.SetAngle Z 0')|Out-Null;Start-Sleep -Seconds 2
$car=Get-Native 'player.PlaceAtMe (GetFormFromMod "UmDrivingVIIIb.esp" "00E6BC") 1 300 0'
Assert-Equal ($car -ne 0) $true 'Native roadster spawned from original car mod'
$id=('{0:X8}' -f $car)
$fn='Call (CompileScript "FCVehicleTest.txt") "'+$id+'" '
Get-Native ($fn+'4')|Write-Output
Get-Native ($fn+'5')|Write-Output
Get-Native ($fn+'3')|Write-Output
Start-Sleep -Seconds 2
$a=Get-Addon
$rx=$a.nativeGripPoints[1][0]-$a.nativeGripPoints[0][0];$ry=$a.nativeGripPoints[1][1]-$a.nativeGripPoints[0][1]
$heading=[Math]::Atan2(-$ry,$rx)*180/[Math]::PI
Get-Native ('Call (CompileScript "FCVehicleAlign.txt") "'+$id+'" '+$heading.ToString('F3',[Globalization.CultureInfo]::InvariantCulture))|Write-Output
Start-Sleep -Milliseconds 500
Get-Native ($fn+'1')|Write-Output
$boardDeadline=[DateTime]::UtcNow.AddSeconds(15)
do {
 Start-Sleep -Milliseconds 200
 $boardState=Get-Content "$script:Session\vehicle-probe.json" -Raw|ConvertFrom-Json
}while($boardState.driving -ne 3 -and [DateTime]::UtcNow -lt $boardDeadline)
Assert-Equal ((Get-Content "$script:Session\vehicle-probe.json" -Raw|ConvertFrom-Json).driving) 3 'Native vehicle driving state entered'
function Wheel-State {Get-Content "$script:Session\vehicle-state.json" -Raw|ConvertFrom-Json}


function Wheel {Get-Content "$script:Session\vehicle-state.json" -Raw|ConvertFrom-Json}
function Drive {Get-Content "$script:Session\arcade-drive.json" -Raw|ConvertFrom-Json}
Start-Sleep -Seconds 1
Assert-Equal (Drive).active $true 'Continuous handling acquired native car animation'
Assert-Equal ((Drive).wheelHits -ge 2) $true 'Native wheel casts find road support'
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
Get-Native ($fn+'2')|Out-Null;Start-Sleep -Seconds 2
Assert-Equal (Get-Addon).seatContext 0 'Native dismount restores default context'
