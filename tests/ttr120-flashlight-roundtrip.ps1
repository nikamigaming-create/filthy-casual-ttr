# Invoked by ttr118-rt-baseline.ps1 after the native cave fixture is loaded.
# Reuse five fixed capture tags each phase. The parent owns cleanup and rollback.
$previousFrame = $raster.Frame
$floorPose = 'hand l grip pose -.15 .96 -.44 -25 0 -12'
$review = if ($ReviewImages) { $contactSheet } else { '-' }
function Move-MenuStick([string]$axis) {
    Send-XR "stick l $axis"
    Start-Sleep -Milliseconds 120
    Send-XR 'stick l 0 0'
    Start-Sleep -Milliseconds 360
}

function Switch-MenuRT([string]$value) {
    $first = @(Get-Content -LiteralPath $log).Count
    # xNVSE opens the game's Pause menu. XR controls then operate the stock UI.
    Send-Ttr 'console TapKey 1'
    Start-Sleep -Milliseconds 900
    if ((Get-SimulatorState).projectionViews -ne 0) { throw 'Pause menu did not open' }
    Send-XR 'head pose 0 1.11 0 0 0 0'
    # This isolated profile has VR Settings as the sixth pause-menu entry.
    # The sixth setting is Ray Tracing, below Fov Render and above Frame Gen.
    for ($i = 0; $i -lt 5; $i++) { Move-MenuStick '0 -1' }
    Send-XR 'btn a press 120'
    Start-Sleep -Milliseconds 800
    for ($i = 0; $i -lt 5; $i++) { Move-MenuStick '0 -1' }
    Move-MenuStick '1 0'
    $deadline = [DateTime]::UtcNow.AddSeconds(5)
    do {
        $messages = @(Get-Content -LiteralPath $log | Select-Object -Skip $first)
        if (($messages -match "\[vr menu\] Ray Tracing $value\b") -and
            ($messages -match "\[rt\] Ray Tracing $value\b")) { break }
        if ([DateTime]::UtcNow -ge $deadline) { throw "VR Settings did not apply Ray Tracing $value" }
        Start-Sleep -Milliseconds 100
    } while ($true)
    Write-Output "VR Settings and renderer confirmed Ray Tracing $value"
    Send-XR 'head pose 0 1.11 0 6 -48 0'
    for ($i = 0; $i -lt 3 -and (Get-SimulatorState).projectionViews -eq 0; $i++) {
        Send-XR 'btn b press 120'
        Start-Sleep -Milliseconds 1000
    }
    if ((Get-SimulatorState).projectionViews -ne 2) { throw 'Gameplay did not resume in stereo' }
}

foreach ($phase in 'initial','raster','restored') {
    $mode = if ($phase -eq 'raster') { 'Raster' } else { 'RT' }
    $firstLine = @(Get-Content -LiteralPath $addonLog).Count
    if ($phase -eq 'raster') { Switch-MenuRT 'Off' }
    if ($phase -eq 'restored') { Switch-MenuRT 'On' }
    $deadline = [DateTime]::UtcNow.AddSeconds(20)
    do {
        Start-Sleep -Milliseconds 200
        $fresh = @(Get-Content -LiteralPath $addonLog | Select-Object -Skip $firstLine)
        $found = $fresh -match "$mode wrist emitter .*housing=1 cord=64 socket=1"
        if ($found) { break }
    } while (!$game.HasExited -and [DateTime]::UtcNow -lt $deadline)
    if (!$found) { throw "No fresh $mode emitter with housing and cord in $phase" }
    $sampleStart = (Get-SimulatorState).frame
    $timer = [Diagnostics.Stopwatch]::StartNew()
    Start-Sleep -Seconds 3
    $sampleEnd = (Get-SimulatorState).frame
    Write-Output ("{0} submitted stereo frames/s {1:F1}" -f $phase,(($sampleEnd-$sampleStart)/$timer.Elapsed.TotalSeconds))

    # The first image after the switch must already contain the lit wall.
    # Touch neither the lamp control nor the controller pose before that image.
    $poses = 'wall','floor','floorOff','wallOff','relit'
    $shots = foreach ($pose in $poses) {
        switch ($pose) {
            'floor'    { Send-XR $floorPose }
            'floorOff' { Send-Ttr 'console TogglePipBoyLight 0' }
            'wallOff'  { Send-XR $lampPose }
            'relit'    { Send-Ttr 'console TogglePipBoyLight 1' }
        }
        Start-Sleep -Milliseconds 950
        $index = $poses.IndexOf($pose)
        $shot = & "$Repo/xrsim/xrsim-shot.ps1" -Dir $Session -Tag $tags[3+$index] -Quiet
        $state = Get-SimulatorState
        if ($game.HasExited -or !$state.sessionRunning -or $state.pid -ne $game.Id -or
            $shot.Frame -le $previousFrame -or $shot.ProjViews -ne 2 -or
            $shot.NonBlackPctL -le 1 -or $shot.NonBlackPctR -le 1) {
            throw "Lost live stereo at $phase / $pose"
        }
        $previousFrame = $shot.Frame
        $shot
    }
    Write-Output "$phase $mode PID $($game.Id) frames $($shots[0].Frame)..$previousFrame"
    $pairs = @($shots | ForEach-Object { $_.Left; $_.Right })
    & python "$PSScriptRoot/ttr120-flashlight-roundtrip.py" $phase $review @pairs
    if ($LASTEXITCODE) { throw "Flashlight image check failed in $phase" }
}
