. "$PSScriptRoot/runtime-helpers.ps1"

$case = $env:FC_GRAPHICS_QA_CASE
if ($case -notmatch '^(Off|DLSS)-(100|150|200)$') { throw 'Missing graphics comparison case' }
$control = $env:FC_GRAPHICS_QA_CONTROL -eq '1'
if ($control) { $case = "$case-control" }
$out = Join-Path $script:Repo 'work/rc22-graphics'
New-Item -ItemType Directory -Force -Path $out | Out-Null
$base = Join-Path $out $case
$samples = [Collections.Generic.List[object]]::new()
$gameId = (Get-SimulatorState).pid
$cameraFlag = Join-Path $script:Session 'light-camera.enable'
$cameraTrace = Join-Path $script:Session 'light-camera.txt'

Send-XR @('spectator off','capture off','pace free 90','input clear','head pose 0 1.1 0 0 -12 0','btn a press 150')
Send-Game 'load SC_QA_fixture' | Out-Null
Start-Sleep -Seconds 6
for ($i = 0; $i -lt 8 -and (Get-Native 'GetActiveMenuMode') -eq 1001; $i++) {
    Send-Game 'MenuTapKey 28' | Out-Null
    Start-Sleep -Milliseconds 450
}
Send-Game @('coc SLGoodspringsCaveINT','player.SetWeaponOut 0') | Out-Null
Start-Sleep -Seconds 8
Park-Hands
Send-Game @('player.SetPosEx 384 7056 384.1','player.SetAngle Z 0','player.SetGhost 1','sc_projected_on','TogglePipBoyLight 0') | Out-Null
Send-XR @('head pose 0 1.11 0 0 -8 0','hand l to grip -.22 .95 -.46 0 50 0 400','video on')
Start-Sleep -Milliseconds 900
$baseline = Get-Addon
if ($baseline.menu -or (!$control -and $baseline.wristLight.calls -lt 20)) {
    throw "The cave fixture did not reach gameplay (menu=$($baseline.menu), pose publications=$($baseline.wristLight.calls))"
}
$stop = "$base.stop"
foreach ($previous in $stop,"$base.ready.json","$base.json","$base.mp4") {
    if (Test-Path -LiteralPath $previous) { Remove-Item -LiteralPath $previous }
}
$rec = Start-Process python.exe -WindowStyle Hidden -PassThru -ArgumentList @(
    '-B', ('"{0}/record-eyes.py"' -f $PSScriptRoot), '--pid', $gameId, '--eye', 'stereo',
    '--fps', '24', '--seconds', '36', '--out', ('"{0}.mp4"' -f $base),
    '--stop-file', ('"{0}"' -f $stop)) -RedirectStandardError "$base-recorder.log"
$clock = [Diagnostics.Stopwatch]::StartNew()

function Measure-Stage([string]$name, [int]$duration=2600) {
    $start = $clock.Elapsed.TotalSeconds
    $first = Get-SimulatorState
    Start-Sleep -Milliseconds $duration
    $last = Get-SimulatorState
    $end = $clock.Elapsed.TotalSeconds
    $light = (Get-Addon).wristLight
    $samples.Add([pscustomobject]@{name=$name; start=$start; end=$end;
        framesPerSecond=([double]$last.endFrames-[double]$first.endFrames)/($end-$start);
        firstFrame=$first.frame; lastFrame=$last.frame; light=$light})
    Write-Output ('{0} {1}: {2:F1} submitted frames/s, temporal={3}, lamp={4}, draws={5}' -f $case,$name,$samples[-1].framesPerSecond,$light.temporalEyeCopy,$light.nativeOn,$light.projectedDraws)
}

try {
    while (!(Test-Path -LiteralPath "$base.ready.json")) {
        if ($rec.HasExited -or $clock.Elapsed.TotalSeconds -gt 10) { throw 'Final-eye capture failed to start' }
        Start-Sleep -Milliseconds 100
    }
    Measure-Stage 'off'
    if (Test-Path -LiteralPath $cameraTrace) { Remove-Item -LiteralPath $cameraTrace }
    if (!$control) {
        Set-Content -LiteralPath $cameraFlag -Value 'observe'
        Send-Game 'TogglePipBoyLight 1' | Out-Null
    }
    Measure-Stage 'straight'
    $straight = $samples[-1].light
    if ($control) {
        if ($straight.nativeOn -or $straight.depthSwaps -or $straight.projectedDraws) {
            throw 'The renderer control must have no flashlight or projector activity'
        }
    } elseif (!$straight.nativeOn -or !$straight.projectedDraws) {
        throw 'The cave fixture did not activate the world-space lamp'
    }
    Send-XR 'hand l to grip -.22 .95 -.46 23 50 0 600'
    Start-Sleep -Milliseconds 650
    Measure-Stage 'side'
    Send-XR @('head to .08 1.11 .04 18 -8 0 700','hand l to grip -.12 1.08 -.21 -26 46 0 700')
    Start-Sleep -Milliseconds 750
    Measure-Stage 'head-turn'
    Send-Game 'TogglePipBoyLight 0' | Out-Null
    Measure-Stage 'off-after-turn'
} finally {
    Set-Content -LiteralPath $stop -Value 'stop'
    if (!$rec.WaitForExit(12000)) { $rec.Kill() }
    if (Test-Path -LiteralPath $cameraFlag) { Remove-Item -LiteralPath $cameraFlag }
    $viewports = @()
    if (Test-Path -LiteralPath $cameraTrace) {
        $viewports = @(Get-Content -LiteralPath $cameraTrace | Where-Object {$_ -match '^frame '})
        Remove-Item -LiteralPath $cameraTrace
    }
    $nativeLog = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games\FalloutNV\TTWVR.log'
    $renderer = @((Get-Content -LiteralPath $nativeLog) | Where-Object {$_ -match 'DLSS|FSR|upscal|resolution|viewport'})
    $allocated = @((Get-Content -LiteralPath (Join-Path $script:Session 'xrsim.log')) | Where-Object {$_ -match 'swapchain \d+ created'})
    $helper = @(Get-Process -Name 'ttwvr_dlss_host' -ErrorAction SilentlyContinue)
    $contacts = @(Select-String -LiteralPath $script:GameLog -SimpleMatch 'WRIST PROJECTION' | ForEach-Object Line)
    $raster = @(Select-String -LiteralPath $script:GameLog -SimpleMatch 'WRIST RASTER' | ForEach-Object Line)
    @{case=$case; pid=$gameId; samples=$samples; renderer=$renderer; targets=$allocated;
      viewports=$viewports; dlssHelperRunning=($helper.Count -gt 0); contacts=$contacts; raster=$raster} |
        ConvertTo-Json -Depth 12 | Set-Content -LiteralPath "$base-checks.json"
    Send-XR 'video off'
}
if ($rec.ExitCode -ne 0) { throw 'The stereo transport stopped during the test' }
& python -B "$PSScriptRoot/check-projector-stereo.py" $base
if ($LASTEXITCODE) { throw 'The composed eyes failed the cave lighting or head-motion check' }
