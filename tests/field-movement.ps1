# Measure the player in the running game after the stick filter and TTWVR.
. "$PSScriptRoot/runtime-helpers.ps1"
if(!$privateQA -or $env:FC_QA_INITIAL_SAVE -ne 'FC_RC18_Clean_Goodsprings'){
    throw 'Field movement needs its private save'
}

function Reset-StreetStart {
    Send-Game @('player.SetPosEx -53775 -78192 5316','player.SetAngle Z 0') | Out-Null
    Start-Sleep -Milliseconds 1150
}

function Get-StreetSample {
    # One command file is consumed on one game update. Use the game's own
    # timestamps so PowerShell and the two input acknowledgements add no time.
    $lines=Send-Game @('expr player.GetPos X','expr player.GetPos Y','expr player.GetPos Z','expr player.GetAV ActionPoints')
    $sample=@{}
    foreach($line in $lines) {
        if($line -match '^\[(\d+)\] TEST EXPR player\.(?:GetPos|GetAV) (X|Y|Z|ActionPoints) => ok=1 type=1 number=([^ ]+) '){
            if(!$sample.Count){$sample.ms=[long]$Matches[1]}
            $sample[$Matches[2]]=[double]::Parse($Matches[3],[Globalization.CultureInfo]::InvariantCulture)
        }
    }
    if($sample.Count -ne 5){throw 'Incomplete game movement sample'}
    return $sample
}

function Measure-StreetTravel([string]$Label,[string]$Stick,[switch]$Click) {
    if($Stick){
        Reset-StreetStart
        Send-XR "stick l $Stick"
    }
    try {
        if($Click){Send-XR 'click l press 160'}
        Start-Sleep -Milliseconds 450
        $from=Get-StreetSample
        Start-Sleep -Milliseconds 1000
        $to=Get-StreetSample
    } finally {
        if($Stick){Send-XR 'stick l 0 0'}
    }
    $dt=($to.ms-$from.ms)/1000.0
    if($dt -lt 1 -or $dt -gt 2){throw "Unstable game timing for $Label ($dt s)"}
    $dx=$to.X-$from.X
    $dy=$to.Y-$from.Y
    $speed=[Math]::Sqrt($dx*$dx+$dy*$dy)/$dt
    Write-Host ('Movement {0} XY=({1:F1},{2:F1}) speed={3:F1} AP={4:F1}->{5:F1} time={6:F2} Z={7:F1}->{8:F1}' -f $Label,$dx,$dy,$speed,$from.ActionPoints,$to.ActionPoints,$dt,$from.Z,$to.Z)
    return [PSCustomObject]@{dx=$dx;dy=$dy;speed=$speed;cost=$from.ActionPoints-$to.ActionPoints}
}

function Invoke-TurnStick([string]$Axes) {
    try {
        Send-XR "stick r $Axes"
        Start-Sleep -Milliseconds 190
    } finally { Send-XR 'stick r 0 0' }
    Start-Sleep -Milliseconds 400
}

try {
    Send-XR @('input clear','profile touch','head valid on','head pose 0 1.1 0 0 0 0')
    Park-Hands
    Send-Game @('CloseAllMenus','player.SetWeaponOut 0') | Out-Null
    Assert-Equal (Get-Addon).menu 0 'Gameplay accepts movement'
    Assert-Equal (Get-Native 'player.IsInInterior') 0 'Movement test reached exterior'
    Assert-Equal ((Get-Native 'player.GetAV InventoryWeight') -lt (Get-Native 'player.GetAV CarryWeight')) $true 'Player is below carry capacity'
    Assert-Equal (Get-Native 'player.IsSneaking') 0 'Player starts standing'
    $normal=Get-Native 'player.GetAV SpeedMult'
    $idle=Measure-StreetTravel 'deadzone' '0 .12'
    $walk=Measure-StreetTravel 'walk' '0 .42'
    $run=Measure-StreetTravel 'run' '0 1'
    $back=Measure-StreetTravel 'reverse' '0 -.42'
    $right=Measure-StreetTravel 'strafe' '.42 0'
    $sprint=Measure-StreetTravel 'sprint' '0 1' -Click
    # Stay on the same patch of ground. A reset can itself move the player.
    $stopped=Measure-StreetTravel 'released' ''
    $rise=Get-Native 'player.GetPos Z'
    try {
        Send-XR 'stick r 0 1'
        Start-Sleep -Milliseconds 130
        $mid=Get-Native 'player.GetPos Z'
    } finally { Send-XR 'stick r 0 0' }
    Start-Sleep -Milliseconds 1200
    $land=Get-Native 'player.GetPos Z'
    Invoke-TurnStick '0 -1'
    $crouch=Get-Native 'player.IsSneaking'
    Invoke-TurnStick '0 -1'
    $stand=Get-Native 'player.IsSneaking'
    $before=Get-Native 'player.GetAngle Z'
    Invoke-TurnStick '1 0'
    $turn=Get-Native 'player.GetAngle Z'
    $delta=($turn-$before+540)%360-180
    Write-Host ('Movement jump Z={0:F1}/{1:F1}/{2:F1} sneak={3}/{4} heading={5:F1}->{6:F1}' -f $rise,$mid,$land,$crouch,$stand,$before,$turn)
    Assert-Equal ($idle.speed -lt 2) $true 'Small stick input does not cause drift'
    Assert-Equal ($walk.speed -gt 10) $true 'Walking covers ground'
    Assert-Equal ($run.speed -gt 1.1*$walk.speed) $true 'Running is faster than walking'
    Assert-Equal ($walk.dx*$back.dx+$walk.dy*$back.dy -lt 0 -and $back.speed -gt 10) $true 'Reverse moves the opposite way'
    Assert-Equal ($right.speed -gt 10 -and $walk.dy*$right.dx-$walk.dx*$right.dy -gt 0) $true 'Right strafe moves across the path'
    Assert-Equal ($stopped.speed -lt 2) $true 'Releasing the stick stops travel'
    Assert-Equal ($mid-$rise -gt 5 -and [Math]::Abs($land-$rise) -lt 3) $true 'Stick up jumps and lands'
    Assert-Equal $crouch 1 'Stick down enters sneak'
    Assert-Equal $stand 0 'Second down returns to standing'
    Assert-Equal ($delta -gt 2) $true 'Right stick turns the player clockwise'
    Assert-Equal ($sprint.speed -gt 1.1*$run.speed) $true 'Left click at full stick increases speed'
    Assert-Equal ($sprint.cost -gt 0) $true 'Sprint spends action points'
    Assert-Equal (Get-Native 'player.GetAV SpeedMult') $normal 'Player speed modifier returns to baseline'
    Assert-Equal (Get-Addon).menu 0 'Movement leaves player in gameplay'
} finally { Send-XR 'input clear' }
