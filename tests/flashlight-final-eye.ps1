$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('spectator off','capture off','pace free 60','input clear','head pose 0 1.1 0 0 -12 0','btn a press 150')
Send-Game 'load SC_QA_fixture' | Out-Null
Start-Sleep -Seconds 6
for ($i = 0; $i -lt 4 -and (Get-Addon).menu; $i++) {
    Send-XR 'btn a press 120'
    Start-Sleep -Milliseconds 450
}
Park-Hands
Send-Game @('coc SLGoodspringsCaveINT','player.SetWeaponOut 0') | Out-Null
Start-Sleep -Seconds 8
Send-Game @('player.SetPosEx 384 7056 384.1','player.SetAngle Z 0','player.SetGhost 1','sc_projected_on','TogglePipBoyLight 1') | Out-Null
Send-XR @('hand l to grip .1695 1.0466 -.1768 -137.95 19.6 -167.1 850','head to 0 1.11 0 6 -32 0 700')
Start-Sleep -Seconds 1

$out = Join-Path $script:Repo 'outputs\flashlight-final-eye'
New-Item -ItemType Directory -Path $out -Force | Out-Null
$video = Join-Path $out 'flashlight-stereo.mp4'
$ready = [IO.Path]::ChangeExtension($video, 'ready.json')
if (Test-Path -LiteralPath $ready) { Remove-Item -LiteralPath $ready }
$gameId = (Get-Content "$script:Session\state.json" -Raw | ConvertFrom-Json).pid
$record = $null
try {
    Send-XR 'video on'
    $record = Start-Process py.exe -ArgumentList @('-3.11',('"{0}\tests\record-eyes.py"' -f $script:Repo),'--pid',$gameId,'--seconds','16','--fps','24','--out',('"{0}"' -f $video)) -WindowStyle Hidden -PassThru -RedirectStandardError "$out\recorder.log"
    $deadline = [DateTime]::UtcNow.AddSeconds(12)
    while (!(Test-Path -LiteralPath $ready)) {
        if ($record.HasExited -or [DateTime]::UtcNow -gt $deadline) { throw 'Final-eye recorder did not become ready' }
        Start-Sleep -Milliseconds 75
    }
    Start-Sleep -Milliseconds 1300
    Send-XR 'hand l to grip .1695 1.0466 -.1768 -130 27 -147 1500'
    Start-Sleep -Milliseconds 1650
    Send-XR @('hand l to grip -.15 .96 -.44 -25 42 -12 2300','head to 0.025 1.1 0 -2 -13 0 2300')
    Start-Sleep -Milliseconds 2550
    Send-XR @('hand l to grip -0.22 0.95 -0.46 24 52 20 3000','head to -0.025 1.1 0 8 -11 0 3000')
    Start-Sleep -Milliseconds 3250
    $light = (Get-Addon).wristLight
    Assert-Equal ($light.projectedDraws -gt 0) $true 'Projected flashlight rendered while filming'
    $light | ConvertTo-Json -Depth 6 | Set-Content "$out\light-state.json"
    Send-XR @('hand l to grip -0.22 0.95 -0.46 0 50 0 1350','head to 0 1.1 0 0 -14 0 1350')
    Start-Sleep -Milliseconds 1450
    Send-Game 'TogglePipBoyLight 0' | Out-Null
    Start-Sleep -Milliseconds 1550
    Send-Game 'TogglePipBoyLight 1' | Out-Null
    if (!$record.WaitForExit(17000)) { throw 'Final-eye recorder timed out' }
    $meta = Get-Content ([IO.Path]::ChangeExtension($video, 'json')) -Raw | ConvertFrom-Json
    Assert-Equal $meta.pid $gameId 'Recording came from this Fallout session'
    Assert-Equal $meta.ffmpegExit 0 'Final-eye encoding completed'
    Assert-Equal $meta.transportVersion 2 'Flashlight footage uses the shared current compositor'
    Assert-Equal $meta.encodedFrames 384 'Continuous 16-second stereo take'
} finally {
    Send-XR @('video off','input clear')
    if ($record -and !$record.HasExited) { Stop-Process -Id $record.Id }
}
