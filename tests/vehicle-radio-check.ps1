. "$PSScriptRoot\runtime-helpers.ps1"
function Radio-State {Get-Content "$script:Session\vehicle-radio.json" -Raw|ConvertFrom-Json}
Park-Hands
$r=Radio-State
Assert-Equal $r.on 1 'Mounted vehicle radio starts on'
Assert-Equal $r.station (Get-Native 'RNVTARef') 'Vehicle defaults to native Radio New Vegas'
Assert-Equal ($r.available -gt 1) $true 'Native available-station list includes alternatives'
function Reach-Radio([int]$knob){
 $p=(Radio-State).knobs[$knob];$height=(Get-Addon).heightOffset
 Send-XR (("hand r to grip {0:F5} {1:F5} {2:F5} 0 20 0 800" -f $p[0],($p[1]-$height),$p[2]));Start-Sleep -Milliseconds 1000
 Assert-Equal (Radio-State).nearKnob[1] ($knob+1) 'Free hand reaches the intended physical radio knob'
}
Reach-Radio 0
Send-XR @('btn a press 150');Start-Sleep -Milliseconds 400
Assert-Equal (Radio-State).on 0 'Physical power knob switches radio off'
Send-XR @('btn a press 150');Start-Sleep -Milliseconds 400
Assert-Equal (Radio-State).on 1 'Physical power knob switches radio on'
Reach-Radio 1
$before=(Radio-State).station
Send-XR @('btn a press 150');Start-Sleep -Milliseconds 400
Assert-Equal ((Radio-State).station -ne $before) $true 'Tuning knob selects the next available station'
$before=(Radio-State).station
Send-XR @('btn a press 900');Start-Sleep -Milliseconds 1200
Assert-Equal ((Radio-State).station -ne $before) $true 'Holding the tuning knob selects a different random station'
Save-Eyes 'vehicle-radio-current'
Park-Hands
