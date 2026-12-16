param([string[]]$Chapters)
. "$PSScriptRoot/runtime-helpers.ps1"
$output = 'C:/Users/Developer/Documents/Codex/2026-11-07/ho/current-showcase'
$sessionPid = (Get-Content "$script:Session/state.json" -Raw | ConvertFrom-Json).pid
$takes = [ordered]@{
    equipment = 'equipment-devices.ps1'
    book = 'controls-book-pickup.ps1'
    road = 'ttr117-road-runtime.ps1'
    riding = 'combined-bighorner-smoke.ps1'
    flight = 'flight-bespoke-controls.ps1'
    catalog = 'build-catalog-devices.ps1'
    magazines = 'native-worldmag-runtime.ps1'
    sprint = 'sprint-runtime.ps1'
    food = 'native-consume.ps1'
    fingers = 'wheel-fingers.ps1'
    tutorial = 'tutorial-visual-smoke.ps1'
    eyebot = 'eyebot-native-capture.ps1'
    tack = 'bighorner-tack-qa.ps1'
    nativeSettings = 'film-general-on-wrist.ps1'
    street = 'film-street-sprint.ps1'
    jeep = 'film-goodsprings-driver.ps1'
    truck = 'film-parked-truck.ps1'
    pilot = 'film-tutorial-and-flight.ps1'
    reload = 'ttr117-core.ps1'
    captions = 'caption-opt-in-runtime.ps1'
    bottles = 'bottle-handoff.ps1'
}
if (!$Chapters) { $Chapters = $takes.Keys }
$results = @()
foreach ($chapter in $Chapters) {
    $name = $takes[$chapter]
    if (!$name) { throw "Unknown chapter $chapter" }
    $stem = Join-Path $output "$chapter-$sessionPid"
    $ready = "$stem.ready.json"
    $stop = "$stem.stop"
    Send-XR @('spectator off','input clear','video on')
    $clock = [Diagnostics.Stopwatch]::StartNew()
    $recorder = Start-Process -FilePath py.exe -ArgumentList @('-3.11',("`"$PSScriptRoot/record-eyes.py`""),'--pid',$sessionPid,'--eye','right','--fps',24,'--seconds',180,'--out',("`"$stem.mp4`""),'--stop-file',("`"$stop`"")) -RedirectStandardError "$stem-recorder.log" -WindowStyle Hidden -PassThru
    $problem = ''
    try {
        while (!(Test-Path -LiteralPath $ready)) {
            if ($recorder.HasExited -or $clock.Elapsed.TotalSeconds -gt 15) { throw 'Final-eye recorder did not start' }
            Start-Sleep -Milliseconds 120
        }
        & (Join-Path $PSScriptRoot $name) | Tee-Object -FilePath "$stem.log" | Out-Host
        Start-Sleep -Seconds 1
    } catch {
        $problem = $_.Exception.Message
        Write-Warning "$chapter - $problem"
    } finally {
        Set-Content -LiteralPath $stop -Value 'stop'
        if (!$recorder.WaitForExit(10000)) { $recorder.Kill(); $problem += ' recorder timed out' }
        if ($recorder.ExitCode -ne 0 -or !(Test-Path -LiteralPath "$stem.json")) { $problem += ' missing complete capture' }
        $results += [ordered]@{ chapter=$chapter; test=$name; pid=$sessionPid; video="$stem.mp4"; error=$problem }
        $results | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath "$output/results-$sessionPid.json"
        Send-XR @('input clear','spectator off','video off')
    }
}
