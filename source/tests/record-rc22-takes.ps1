. "$PSScriptRoot/runtime-helpers.ps1"

$takes = [ordered]@{
    roadster = 'dependency-only-roadster-wheel.ps1'
    flight = 'dependency-only-flight-controls.ps1'
    wrist = 'wrist-native-handoff.ps1'
    settings = 'rc22-showcase-settings.ps1'
    full = 'rc22-showcase-full-pipboy.ps1'
    equipment = 'equipment-layout-devices.ps1'
    book = 'controls-book-pickup.ps1'
    sprint = 'sprint-runtime.ps1'
    bottles = 'bottle-handoff.ps1'
    riding = 'combined-bighorner-smoke.ps1'
    controls = 'ttr117-core.ps1'
    hands = 'wheel-fingers.ps1'
    light = 'rc22-showcase-light.ps1'
}
$selection = @($env:FC_RELEASE_VIDEO_TAKES -split ',' | Where-Object { $_ })
if (!$selection.Count) { throw 'Select the exact RC22 takes in FC_RELEASE_VIDEO_TAKES' }
$out = Join-Path $script:Repo 'work/release-video'
$eye = if ($env:FC_RELEASE_VIDEO_STEREO -eq '1') { 'stereo' } else { 'right' }
New-Item -ItemType Directory -Path $out -Force | Out-Null
$gameId = (Get-SimulatorState).pid
$elapsed = [Diagnostics.Stopwatch]::new()
$failed = @()

foreach ($take in $selection) {
    $test = $takes[$take]
    if (!$test) { throw "Unknown RC22 take: $take" }
    $base = Join-Path $out $take
    $stop = "$base.stop"
    foreach ($previous in $stop, "$base.ready.json", "$base.failed.txt", "$base.mp4", "$base.json") {
        if (Test-Path -LiteralPath $previous) { Remove-Item -LiteralPath $previous }
    }
    $seconds = if ($take -eq 'equipment') { 320 } else { 100 }
    Send-XR @('spectator off','video on')
    $process = Start-Process -FilePath python.exe -WindowStyle Hidden -PassThru -ArgumentList @(
        '-B', ('"{0}/record-eyes.py"' -f $PSScriptRoot), '--pid', $gameId,
        '--eye', $eye, '--fps', '24', '--seconds', $seconds, '--encoder', 'libx264',
        '--out', ('"{0}.mp4"' -f $base), '--stop-file', ('"{0}"' -f $stop)) -RedirectStandardError "$base-recorder.log"
    $problem = $null
    try {
        $elapsed.Restart()
        while (!(Test-Path -LiteralPath "$base.ready.json")) {
            if ($process.HasExited -or $elapsed.Elapsed.TotalSeconds -gt 12) { throw 'Final-eye capture failed to start' }
            Start-Sleep -Milliseconds 100
        }
        $arguments = @{}
        if ($take -in 'book','sprint','controls') { $arguments.Showcase = $true }
        & "$PSScriptRoot/$test" @arguments 2>&1 | ForEach-Object {
            '{0:F3} {1}' -f $elapsed.Elapsed.TotalSeconds, $_
        } | Tee-Object -FilePath "$base-actions.log" | Out-Host
        Start-Sleep -Milliseconds 500
    } catch {
        $problem = $_.Exception.Message
    } finally {
        Set-Content -LiteralPath $stop -Value 'stop'
        if (!$process.WaitForExit(12000)) { $process.Kill() }
        if ((Get-SimulatorState).sessionRunning) {
            try { Send-XR @('input clear','video off') }
            catch { if (!$problem) { $problem = $_.Exception.Message } }
        }
    }
    if ($problem) {
        Set-Content -LiteralPath "$base.failed.txt" -Value $problem
        Write-Warning "$take failed: $problem"
        $failed += $take
        continue
    }
    if ($process.ExitCode -ne 0) { throw "$take did not finish encoding" }
    $meta = Get-Content -LiteralPath "$base.json" -Raw | ConvertFrom-Json
    Assert-Equal $meta.pid $gameId "$take uses the active game process"
    Assert-Equal $meta.eye $eye "$take uses the requested composed-eye transport"
    Assert-Equal (($meta.encodedFrames - $meta.repeatedFrames) -gt 100) $true "$take contains live eye frames"
}
if ($failed.Count) { throw ('Incomplete takes: '+($failed -join ', ')) }
