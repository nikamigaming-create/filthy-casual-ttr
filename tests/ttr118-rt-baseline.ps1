param(
    [Parameter(Mandatory)][string]$Archive,
    [ValidateSet('Off','DLSS','FSR')][string]$Upscaler = 'DLSS',
    [ValidateSet('Performance','Balanced','Quality')][string]$UpscalerLevel = 'Performance',
    [switch]$DisableStereoReplay,
    [switch]$NativeD3D9,
    [switch]$RasterOnly,
    [switch]$ReviewImages,
    [switch]$WristCandidate,
    [string]$WristPreviewPath,
    [switch]$FocusedCandidate,
    [switch]$MotionReview,
    [switch]$SwitchRoundTrip,
    [switch]$ShadowSubjects,
    [switch]$HeadsetSettings,
    [switch]$ToggleTiming,
    [switch]$TimingOnly,
    [switch]$WithoutUpscalerHost,
    [switch]$AirOnly,
    [switch]$GroundOnly,
    [switch]$TestTint,
    [switch]$ProbeUpscaler,
    [switch]$Control117,
    [switch]$Release119,
    [switch]$Release120,
    [switch]$MediumLod,
    [switch]$RayTracingAtStartup
)

. "$PSScriptRoot/runtime-helpers.ps1"
if ([int]$Control117.IsPresent + [int]$Release119.IsPresent + [int]$Release120.IsPresent -gt 1) { throw 'Select one TTR release' }
$mediumLodRelease = $Release119 -or $Release120
if ($MediumLod -and !$mediumLodRelease) { throw 'The Medium LOD fixture requires TTR 1.1.9 or 1.2' }
if ($RayTracingAtStartup -and ($RasterOnly -or $NativeD3D9 -or $Control117)) {
    throw 'The RT startup fixture requires DXVK and an RT-capable release'
}
$expectedArchive = if ($Control117) {'1073D23AEA2210AD60C0E18964C056DB1043EF0A6A87AF962EADC80AD13614E0'} elseif ($Release119) {'1370B1446621BE455D96B7C57D60A337D1F0880D4CF9C3472A78DF348D87DB11'} else {'9536898464818C4627FBD3CD37365A4F065B49C0E727C5EA342FA1283CC28075'}
if ($Release120) { $expectedArchive = '19CBC89F2D70A3C825C1B2ACC9D479C1A1EFC953399DBD27C245EC1B87AE1418' }
if ((Get-FileHash -LiteralPath $Archive).Hash -ne $expectedArchive) {
    throw 'Expected the original announcement archive for the selected TTR version'
}
if (Get-Process FalloutNV,ModOrganizer,ttwvr_rt_host -ErrorAction SilentlyContinue) {
    throw 'Close the existing game and MO2 session before running isolated QA'
}

$mo2 = 'D:\TTWVR\MO2'
$stage = Join-Path $mo2 'mods\TTR 1.1.8 RT QA'
$profile = Join-Path $mo2 'profiles\TTWVR - Addon QA'
$modlist = Join-Path $profile 'modlist.txt'
$lodMod = 'TTWVR LOD Medium'
$pluginLists = 'plugins.txt','loadorder.txt' | ForEach-Object { Join-Path $profile $_ }
if ($MediumLod -and !(Test-Path -LiteralPath (Join-Path $mo2 "mods\$lodMod\TTWVR LOD.esp"))) {
    throw 'The official Medium LOD fixture is missing'
}
$native = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games\FalloutNV'
$inbox = Join-Path $native 'NVVR-cmd.txt'
$dump = Join-Path $native 'NVVR-rtlamps-fc_rt118_qa.txt'
$nativeEyeDump = Join-Path $native 'NVVR-cmd-dump.bmp'
$log = Join-Path $native 'TTWVR.log'
$exe = 'D:\SteamLibrary\steamapps\common\Fallout New Vegas\FalloutNV.exe'
$nvseLog = Join-Path (Split-Path -Parent $exe) 'nvse.log'
$addonLog = Join-Path (Split-Path -Parent $exe) 'SeatedControls.log'
$tags = 'fc_rt118_menu','fc_rt118_daylight','fc_rt118_raster','fc_rt118_off','fc_rt118_on','fc_rt118_sweep','fc_rt118_housing','fc_rt118_away'
$capture = Join-Path $script:Session 'capture'
$rollback = Join-Path $script:Repo 'work\ttr118-rt-restore'
$contactSheet = Join-Path $script:Repo 'work\ttr118-rt-eyes.jpg'
if($ShadowSubjects){
    $reviewMode=if($RasterOnly){'raster'}else{'rt'}
    $contactSheet=Join-Path $script:Repo "work\ttr120-shadow-$reviewMode.jpg"
}
if($AirOnly -and !$ShadowSubjects){throw 'The air-only fixture requires -ShadowSubjects'}
$video = Join-Path $script:Repo 'work\ttr118-rt-sweep.mp4'
$videoReady = [IO.Path]::ChangeExtension($video, '.ready.json')
$videoMetadata = [IO.Path]::ChangeExtension($video, '.json')
if ($ReviewImages -and (Test-Path -LiteralPath $contactSheet)) { throw 'The fixed eye review slot is occupied' }
if($ShadowSubjects -and (!$Release120 -or !$FocusedCandidate -or $SwitchRoundTrip -or (!$RasterOnly -and !$RayTracingAtStartup))){
    throw 'Shadow subjects require the focused 1.2 candidate and one startup renderer'
}
if ($MotionReview -and (($video,$videoReady,$videoMetadata).Where({ Test-Path -LiteralPath $_ }).Count)) { throw 'The fixed sweep review slot is occupied' }
if ($ProbeUpscaler -and (Get-ChildItem -LiteralPath $native -File -Filter 'dlss_dump_*')) { throw 'The upscaler diagnostic slot is occupied' }
if ($WristCandidate -and $Control117) { throw 'The wrist candidate requires TTR 1.1.8 or 1.1.9' }
if ($FocusedCandidate -and (!$WristCandidate -or ($Upscaler -ne 'DLSS' -and !$WithoutUpscalerHost))) { throw 'The focused candidate requires the wrist preview and DLSS or the no-helper fixture' }
if ($MotionReview -and !$FocusedCandidate) { throw 'Motion review requires the focused candidate' }
if ($SwitchRoundTrip -and (!$Release120 -or !$RayTracingAtStartup -or !$FocusedCandidate -or $MotionReview)) {
    throw 'The switch fixture requires focused 1.2 with startup RT and uses its own stereo captures'
}
if ($TestTint -and !$WristCandidate) { throw 'The test tint requires the wrist-light candidate' }
if ((Test-Path -LiteralPath $stage) -or (Test-Path -LiteralPath $inbox) -or (Test-Path -LiteralPath $dump) -or (Test-Path -LiteralPath $nativeEyeDump) -or (Test-Path -LiteralPath $rollback)) {
    throw 'The fixed QA mod slot or native command/dump path is already occupied'
}
$protected = @($modlist,(Join-Path $mo2 'ModOrganizer.ini'),(Join-Path $native 'TTWVR.state'),$log,(Join-Path $native 'TTWVR-prev.log'),$nvseLog)
if ($SwitchRoundTrip) { $protected += Join-Path $mo2 'overwrite\NVSE\Plugins\TTWVR\TTWVR.ini' }
if ($MediumLod) { $protected += $pluginLists }
if ($WristCandidate) { $protected += $addonLog }
$protected += 'autosave.fos','autosave.nvse','autosave.fos.bak','autosave.nvse.bak' | ForEach-Object { Join-Path $profile "saves\$_" }
$saved = [ordered]@{}
[IO.Directory]::CreateDirectory($rollback) | Out-Null
foreach ($file in $protected) {
    $copy = $null
    if ([IO.File]::Exists($file)) {
        $copy = Join-Path $rollback "$($saved.Count).bin"
        [IO.File]::Copy($file, $copy)
    }
    $saved[$file] = $copy
}
$manifest = Join-Path $rollback 'files.json'
$saved | ConvertTo-Json | Set-Content -LiteralPath $manifest -Encoding utf8

function Send-Ttr([string]$Command) {
    if (!$game -or $game.HasExited) { throw 'The QA game closed' }
    $pending = "$inbox.fc_rt118.tmp"
    try {
        [IO.File]::WriteAllText($pending, "$Command`n")
        [IO.File]::Move($pending, $inbox)
    } finally {
        [IO.File]::Delete($pending)
    }
    $deadline = [DateTime]::UtcNow.AddSeconds(8)
    while (Test-Path -LiteralPath $inbox) {
        if ($game.HasExited -or [DateTime]::UtcNow -ge $deadline) { throw "TTR did not consume $Command" }
        Start-Sleep -Milliseconds 70
    }
}

$game = $null
$recorder = $null
$started = [DateTime]::UtcNow
try {
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    if($WithoutUpscalerHost){
        $releaseZip=[IO.Compression.ZipFile]::OpenRead((Resolve-Path -LiteralPath $Archive).Path)
        try{
            foreach($entry in $releaseZip.Entries){
                if(!$entry.Name -or $entry.Name -ieq 'ttwvr_dlss_host.exe'){continue}
                $destination=Join-Path $stage $entry.FullName
                [IO.Directory]::CreateDirectory((Split-Path -Parent $destination)) | Out-Null
                [IO.Compression.ZipFileExtensions]::ExtractToFile($entry,$destination)
            }
        }finally{$releaseZip.Dispose()}
    }else{
        [IO.Compression.ZipFile]::ExtractToDirectory((Resolve-Path -LiteralPath $Archive).Path, $stage)
    }
    $ini = Join-Path $stage 'NVSE\Plugins\TTWVR\TTWVR.ini'
    $config = [IO.File]::ReadAllText($ini) -replace '(?m)^Resolution=150%','Resolution=100%'
    if ($mediumLodRelease) {
        $config = $config -replace '(?m)^Frame Gen=On','Frame Gen=Off' -replace '(?m)^Fov Render=65%','Fov Render=100%'
    }
    if ($RayTracingAtStartup) { $config = $config -replace '(?m)^Ray Tracing=Off','Ray Tracing=On' }
    if ($HeadsetSettings) {
        $config = $config -replace '(?m)^Resolution=\d+%', 'Resolution=130%' -replace '(?m)^Fov Render=\d+%', 'Fov Render=60%'
    }
    if ($Upscaler -eq 'Off') {
        $config = ($config -replace '(?m)^Upscaler=DLSS\r?\n','') + "`r`n[DLSS]`r`nbEnabled=0`r`n"
    } else { $config = $config -replace '(?m)^Upscaler=DLSS',"Upscaler=$Upscaler" }
    $config = $config -replace '(?m)^Upscaler Level=Performance',"Upscaler Level=$UpscalerLevel"
    if ($DisableStereoReplay -or $NativeD3D9) { $config += "`r`n[Stereo]`r`n" }
    if ($DisableStereoReplay) { $config += "bReplaySecondEye=0`r`n" }
    if ($NativeD3D9) { $config += "bUseDXVK=0`r`n" }
    [IO.File]::WriteAllText($ini, $config)
    if ($WristCandidate) {
        if (!$WristPreviewPath) {
            $package = if ($Release120) { 'Filthy-Flashlight-TTR-1.2.zip' } elseif ($Release119) { 'Filthy-Casuals-TTR-1.1.9-Wrist-Preview.zip' } else { 'Filthy-Casuals-TTR-1.1.8-Wrist-Preview.zip' }
            $WristPreviewPath = Join-Path "$script:Repo/outputs" $package
        }
        $candidate = [IO.Compression.ZipFile]::OpenRead((Resolve-Path -LiteralPath $WristPreviewPath).Path)
        try {
            $files = 'NVSE/Plugins/SeatedControls.dll','NVSE/Plugins/SeatedControls.ini','NVSE/Plugins/SeatedControls.ini.features.ini','meshes/FilthyCasual/wrist-beam.nif','textures/FilthyCasual/wrist-beam.dds'
            if ($FocusedCandidate) {
                $files += 'lamp-olive','lamp-steel','lamp-rubber','lamp-lens','lamp-flat_n' | ForEach-Object { "textures/FilthyCasual/$_.dds" }
            }
            foreach ($name in $files) {
                $destination = Join-Path $stage $name
                [IO.Directory]::CreateDirectory((Split-Path -Parent $destination)) | Out-Null
                [IO.Compression.ZipFileExtensions]::ExtractToFile($candidate.GetEntry($name),$destination)
            }
        } finally { $candidate.Dispose() }
        if ($TestTint) {
            $lampIni = Join-Path $stage 'NVSE\Plugins\SeatedControls.ini'
            [IO.File]::WriteAllText($lampIni, ([IO.File]::ReadAllText($lampIni) -replace 'Green=0.93','Green=0.10' -replace 'Blue=0.78','Blue=0.04'))
        }
    }
    $lines = Get-Content -LiteralPath $modlist | Where-Object { $_ -ne '-TTR 1.1.8 RT QA' }
    $lines = $lines -replace '^\+(TTWVR.*|Filthy Casual.*|Pool Tables Of The Mojave|OpenNV - Doc Mitchell Test Armory|Improved Bullet Tracers - ESPless|SUP NVSE)$','-$1'
    $enabled = @('+TTR 1.1.8 RT QA')
    if ($MediumLod) {
        $lines = $lines | Where-Object { $_ -ne "-$lodMod" -and $_ -ne "+$lodMod" }
        $enabled = @("+$lodMod") + $enabled
        foreach ($list in $pluginLists) {
            $entries = @(Get-Content -LiteralPath $list | Where-Object { $_ -ne 'TTWVR LOD.esp' })
            [IO.File]::WriteAllLines($list, [string[]]($entries + 'TTWVR LOD.esp'))
        }
    }
    [IO.File]::WriteAllLines($modlist, [string[]]($enabled + @($lines)))

    $started = [DateTime]::UtcNow
    $launcher = Join-Path $script:Repo 'launch-simulator-upscaler.cmd'
    Start-Process -FilePath 'explorer.exe' -ArgumentList ('"'+$launcher+'"') -WindowStyle Hidden
    $deadline = [DateTime]::UtcNow.AddSeconds(65)
    do {
        Start-Sleep -Milliseconds 100
        if (!$game) {
            $game = Get-Process FalloutNV -ErrorAction SilentlyContinue | Where-Object {
                $_.Path -eq $exe -and $_.StartTime.ToUniversalTime() -ge $started
            } | Select-Object -First 1
            if ($game) {
                $watchSeconds = if ($ShadowSubjects) { 210 } elseif ($SwitchRoundTrip) { 180 } else { 125 }
                Start-Process powershell.exe -ArgumentList @('-NoProfile','-File',('"'+$PSScriptRoot+'\watch-qa.ps1"'),'-GameId',$game.Id,'-StartTicks',$game.StartTime.ToUniversalTime().Ticks,'-Seconds',$watchSeconds) -WindowStyle Hidden
            }
        }
        if ($game -and $game.HasExited) { throw 'TTR exited before reaching the simulator' }
        try { $state = Get-SimulatorState } catch { $state = $null }
    } until (($game -and $state.pid -eq $game.Id -and $state.sessionRunning) -or [DateTime]::UtcNow -ge $deadline)
    if (!$game -or $state.pid -ne $game.Id -or !$state.sessionRunning) { throw 'TTR did not start an isolated XR session' }
    if (!(Select-String -LiteralPath "$script:Session/xrsim.log" -SimpleMatch 'Body isolation APPLIED:' -Quiet)) {
        throw 'External body feed isolation was not confirmed'
    }
    if ($WristCandidate -and !(Select-String -LiteralPath $addonLog -SimpleMatch 'alternate DLSS output copy installed' -Quiet)) {
        throw 'Filthy Casuals did not select the alternate DLSS output copy'
    }
    Send-XR @('spectator off','capture off','capture layers off','input clear','head pose 0 1.11 0 0 0 0')
    Start-Sleep -Seconds 2
    $menu = & "$script:Repo/xrsim/xrsim-shot.ps1" -Dir $script:Session -Tag $tags[0] -Quiet
    'Title menu:'
    $menu | Select-Object Frame,ProjViews,QuadLayers,MeanLumaL,MeanLumaR,NonBlackPctL,NonBlackPctR | Format-List
    Send-XR 'btn a press 150'
    Send-Ttr 'console load SC_QA_fixture'
    Start-Sleep -Seconds 7
    Send-XR 'btn a press 150'
    Send-Ttr 'console coc Goodsprings'
    Start-Sleep -Seconds 7
    Send-Ttr 'console Set GameHour To 12'
    $daylight = & "$script:Repo/xrsim/xrsim-shot.ps1" -Dir $script:Session -Tag $tags[1] -Quiet
    if ($RayTracingAtStartup) { 'Daylight with startup RT:' } else { 'Daylight raster:' }
    $daylight | Select-Object Frame,ProjViews,QuadLayers,MeanLumaL,MeanLumaR,NonBlackPctL,NonBlackPctR | Format-List
    if ($ProbeUpscaler) {
        Send-Ttr 'rt dlsdump'
        Start-Sleep -Seconds 2
        @'
import sys
from pathlib import Path
from struct import unpack_from

import numpy as np

for path in sorted(Path(sys.argv[1]).glob('dlss_dump_*')):
    data = path.read_bytes()
    width, height, fmt = unpack_from('<III', data)
    payload = np.frombuffer(data, np.uint8, offset=12)
    print(f'{path.name}: {width}x{height} format {fmt}, {payload.size} payload bytes')
    if fmt == 87 and payload.size == width * height * 4:
        image = payload.reshape(height, width, 4)[:, :, :3]
        visible = np.any(image > 8, axis=2)
        print(f'  visible overall {visible.mean():.2%}, right {visible[:, -width//10:].mean():.2%}, '
              f'bottom {visible[-height//10:, :].mean():.2%}')
'@ | python - $native
    }
    Send-Ttr 'console coc SLGoodspringsCaveINT'
    Start-Sleep -Seconds 6
    Send-Ttr 'console player.SetPosEx 384 7056 384.1'
    Send-Ttr 'console player.SetAngle Z 0'
    $lampPose = if ($FocusedCandidate) { 'hand l grip pose -.15 .96 -.44 -25 42 -12' } else { 'hand l grip pose .1695 1.0466 -.1768 -137.95 19.6 -167.1' }
    $caveHeadYaw = if ($mediumLodRelease -and $FocusedCandidate) { -48 } else { -32 }
    Send-XR @("head pose 0 1.11 0 6 $caveHeadYaw 0", $lampPose)
    if($ToggleTiming -or $TimingOnly){
        Send-Ttr 'console TogglePipBoyLight 0'
        Start-Sleep -Seconds 1
        foreach($phase in 'off','first on','repeat on'){
            if($phase -eq 'repeat on'){Send-Ttr 'console TogglePipBoyLight 0'; Start-Sleep -Seconds 1}
            Send-XR 'framegaps start'
            Start-Sleep -Milliseconds 200
            if($phase -ne 'off'){Send-Ttr 'console TogglePipBoyLight 1'}
            Start-Sleep -Seconds 1
            Send-XR 'framegaps stop'
            Start-Sleep -Milliseconds 200
            $stats=Select-String -LiteralPath "$script:Session/xrsim.log" -Pattern 'submission gaps count=(\d+) mean_ms=[\d.]+ max_ms=[\d.]+' | Select-Object -Last 1
            if(!$stats -or [int]$stats.Matches[0].Groups[1].Value -lt 5){throw "No usable submission timing for $phase"}
            Write-Host "$phase $($stats.Line)"
        }
        if($TimingOnly){return}
    }
    Send-Ttr 'console TogglePipBoyLight 1'
    $raster = & "$script:Repo/xrsim/xrsim-shot.ps1" -Dir $script:Session -Tag $tags[2] -Quiet
    if ($RayTracingAtStartup) { 'Cave with startup RT and flashlight:' } else { 'Cave raster with flashlight:' }
    $raster | Select-Object Frame,ProjViews,MeanLumaL,MeanLumaR,NonBlackPctL,NonBlackPctR | Format-List
    if ($ShadowSubjects) {
        . "$PSScriptRoot/ttr120-shadow-subjects.ps1"
        return
    }
    if ($SwitchRoundTrip) {
        if (Select-String -LiteralPath $log -SimpleMatch 'Ray Tracing is off for this session' -Quiet) {
            throw 'The native renderer rejected the RT composite'
        }
        if ($daylight.ProjViews -ne 2 -or $daylight.NonBlackPctL -lt 95 -or $daylight.NonBlackPctR -lt 95) {
            throw 'Expected full stereo daylight before starting the switch fixture'
        }
        . "$PSScriptRoot/ttr120-flashlight-roundtrip.ps1"
        return
    }
    $rasterVisible = @($daylight,$raster).Where({ $_.ProjViews -eq 2 -and $_.NonBlackPctL -gt 1 -and $_.NonBlackPctR -gt 1 }).Count -gt 0
    if (!$rasterVisible) { Write-Warning 'Neither raster fixture had a visible world in both eyes' }
    $checkRasterLamp = $Release120 -and $RasterOnly -and $FocusedCandidate
    if (($RasterOnly -and !$checkRasterLamp) -or $NativeD3D9 -or $Control117) {
        if (!$Control117) {
            Send-Ttr 'rt perf'
            Select-String -LiteralPath $log -Pattern 'the upscaler:' | Select-Object -Last 1 -ExpandProperty Line
        }
        Send-Ttr 'dump'
        Start-Sleep -Seconds 1
        if (Test-Path -LiteralPath $nativeEyeDump) {
            & python -c 'import sys; from PIL import Image; p = Image.open(sys.argv[1]).convert("RGB"); print("Native diagnostic: size",p.size,"channel ranges",p.getextrema())' $nativeEyeDump
        }
        if (!$rasterVisible) { throw 'The raster baseline did not submit a visible world to both eyes' }
        return
    }
    if (!$checkRasterLamp) {
        if (!$RayTracingAtStartup) { Send-Ttr 'rt on' }
        $deadline = [DateTime]::UtcNow.AddSeconds(40)
        while (!(Select-String -LiteralPath $log -SimpleMatch 'the ray tracing helper is ready' -Quiet)) {
            if ($game.HasExited -or [DateTime]::UtcNow -ge $deadline -or (Select-String -LiteralPath $log -SimpleMatch 'Ray Tracing is off for this session' -Quiet)) {
                throw 'The RT helper did not initialize'
            }
            Start-Sleep -Milliseconds 250
        }
        Start-Sleep -Seconds 3
    }

    Send-Ttr 'console TogglePipBoyLight 0'
    if ($FocusedCandidate) { Start-Sleep -Milliseconds 1300 }
    $off = & "$script:Repo/xrsim/xrsim-shot.ps1" -Dir $script:Session -Tag $tags[3] -Quiet
    Send-Ttr 'console TogglePipBoyLight 1'
    if ($FocusedCandidate) { Start-Sleep -Milliseconds 750 }
    $on = & "$script:Repo/xrsim/xrsim-shot.ps1" -Dir $script:Session -Tag $tags[4] -Quiet
    if (!$checkRasterLamp) { Send-Ttr 'rt lampdump fc_rt118_qa' }
    $turnedPose = if ($FocusedCandidate) { 'hand l grip pose -.15 .96 -.44 -25 0 -12' } else { 'hand l grip pose -.15 .96 -.44 -25 42 -12' }
    Send-XR $turnedPose
    $swept = & "$script:Repo/xrsim/xrsim-shot.ps1" -Dir $script:Session -Tag $tags[5] -Quiet
    $away = $null
    if ($FocusedCandidate) {
        Send-XR 'hand l grip pose -.15 .96 -.44 155 42 -12'
        $away = & "$script:Repo/xrsim/xrsim-shot.ps1" -Dir $script:Session -Tag $tags[7] -Quiet
    }
    $mode = if ($checkRasterLamp) { 'Raster' } else { 'RT' }
    "$mode lamp off / on / turned"
    $off,$on,$swept | Select-Object Frame,ProjViews,MeanLumaL,MeanLumaR,NonBlackPctL,NonBlackPctR | Format-Table
    Send-Ttr 'rt perf'
    Start-Sleep -Milliseconds 750
    Select-String -LiteralPath $log -Pattern 'helper is ready|eyes lit|Ray Tracing is off|wristlight|lamp dump|the upscaler:' | Select-Object -Last 15 -ExpandProperty Line
    if ($Upscaler -eq 'DLSS' -and !(Select-String -LiteralPath $log -Pattern 'the upscaler: DLSS .* [1-9][0-9]* shown' -Quiet)) {
        throw 'TTR did not report presenting DLSS outputs'
    }
    if ($MotionReview) {
        Send-XR @($lampPose,'video on')
        $recordScript = Join-Path $script:Repo 'tests\record-eyes.py'
        $recorder = Start-Process python -ArgumentList @('"'+$recordScript+'"','--pid',$game.Id,'--eye','stereo','--seconds',7,'--out','"'+$video+'"') -PassThru -WindowStyle Hidden
        $waitUntil = [DateTime]::UtcNow.AddSeconds(10)
        while (!(Test-Path -LiteralPath $videoReady)) {
            if ($recorder.HasExited -or [DateTime]::UtcNow -ge $waitUntil) { throw 'Final-eye motion recording did not start' }
            Start-Sleep -Milliseconds 50
        }
        if ($mediumLodRelease) { Send-XR @('hand l to grip -.15 .96 -.44 -25 0 -12 1400','head to .015 1.11 0 6 -44 0 1400') }
        else { Send-XR @('hand l to grip -.15 .96 -.44 -25 0 -12 1400','head to 0 1.11 0 6 -24 0 1400') }
        Start-Sleep -Milliseconds 1900
        if ($mediumLodRelease) { Send-XR @('hand l to grip -.15 .96 -.44 -25 42 -12 1400','head to 0 1.11 0 6 -48 0 1400') }
        else { Send-XR @('hand l to grip -.15 .96 -.44 -25 42 -12 1400','head to 0 1.11 0 6 -32 0 1400') }
        if (!$recorder.WaitForExit(11000) -or $recorder.ExitCode -ne 0 -or !(Test-Path -LiteralPath $videoMetadata)) { throw 'Final-eye motion recording failed' }
        Send-XR 'video off'
        $recording = Get-Content -LiteralPath $videoMetadata -Raw | ConvertFrom-Json
        $recording | Select-Object source,eye,encodedFrames,repeatedFrames,fps,width,height
        if ($recording.pid -ne $game.Id -or $recording.eye -ne 'stereo' -or $recording.transportVersion -ne 2 -or $recording.encodedFrames -ne 210) {
            throw 'The sweep did not record seven seconds of the current stereo final-eye feed'
        }
    }
    if ($ReviewImages) {
        $detail = $null
        if ($WristCandidate) {
            Send-Ttr 'console coc Goodsprings'
            Start-Sleep -Seconds 6
            Send-Ttr 'console Set GameHour To 12'
            Send-XR @('head pose 0 1.11 0 8 -17 0','hand l grip pose -.07 .97 -.45 -12 47 152')
            Send-Ttr 'console TogglePipBoyLight 1'
            $detail = (& "$script:Repo/xrsim/xrsim-shot.ps1" -Dir $script:Session -Tag $tags[6] -Quiet).Sbs
        }
        @'
import sys
from PIL import Image, ImageDraw

destination, upscaler, tint, startup, mode, *sources = sys.argv[1:]
width, height = 910, 490
columns = 2
sheet = Image.new("RGB", (width * columns, height * ((len(sources) + columns - 1) // columns)))
draw = ImageDraw.Draw(sheet)
tint_label = " (test tint)" if tint == "True" else ""
daylight = f"{upscaler} + RT / daylight" if startup == "True" else f"{upscaler} / daylight"
labels = (daylight, f"{upscaler} + {mode} / lamp off", f"{upscaler} + {mode} / lamp on{tint_label}",
          f"{upscaler} + {mode} / lamp turned{tint_label}", f"{upscaler} + {mode} / knuckle lamp and cord", f"{upscaler} + {mode} / lamp aimed away")
for index, (label, path) in enumerate(zip(labels, sources)):
    with Image.open(path) as pair:
        pair.thumbnail((width, height - 20))
        x, y = (index % columns) * width, (index // columns) * height
        sheet.paste(pair, (x, y + 20))
        draw.text((x + 5, y + 3), label, fill="white")
sheet.save(destination, quality=90)
'@ | python - $contactSheet $Upscaler "$TestTint" "$RayTracingAtStartup" $mode $daylight.Sbs $off.Sbs $on.Sbs $swept.Sbs $detail $away.Sbs
        if ($LASTEXITCODE) { throw 'Failed to assemble stereo comparison' }
    }
    if ($checkRasterLamp -and (Select-String -LiteralPath $log -SimpleMatch 'the ray tracing helper is ready' -Quiet)) {
        throw 'The RT helper started in the raster fixture'
    }
    if (!$checkRasterLamp -and !(Select-String -LiteralPath $log -Pattern 'ray tracing: [1-9][0-9]* eyes lit' -Quiet)) {
        throw 'The RT helper reported no completed eye jobs'
    }
    if (Test-Path -LiteralPath $dump) {
        Select-String -LiteralPath $dump -Pattern 'Pip.Boy|Omni01|own' | Select-Object -First 16 -ExpandProperty Line
    }
    if ($WristCandidate) {
        if ($FocusedCandidate -and !(Select-String -LiteralPath $addonLog -SimpleMatch 'native RT beam installed' -Quiet)) {
            throw 'The focused native RT path did not install'
        }
        if ($FocusedCandidate -and !$checkRasterLamp) {
            $cones = @(Select-String -LiteralPath $addonLog -Pattern 'RT wrist cone eye=' | Select-Object -ExpandProperty Line)
            $cones | Select-Object -Last 12
            if (!($cones -match 'eye=0 ') -or !($cones -match 'eye=1 ')) { throw 'The cone did not reach the native composite for both eyes' }
        }
        $emissions = @(Select-String -LiteralPath $addonLog -Pattern "$mode wrist emitter .*origin=" | Select-Object -ExpandProperty Line)
        $emissions | Select-Object -Last 12
        if (!($emissions -match 'housing=1 cord=64 socket=1')) { throw 'The Filthy Casuals lamp and cord did not publish together with the RT emitter' }
        @'
import sys
from PIL import Image
import numpy as np

use_test_tint = sys.argv[1] == 'True'
min_coverage = .01 if sys.argv[2] == 'True' else .025
for i, eye in enumerate(("left", "right")):
    off, on = (np.asarray(Image.open(path).convert("RGB"), dtype=np.int16) for path in sys.argv[3+i*2:5+i*2])
    delta = on - off
    changed = (delta[:,:,0] > 15) & (delta[:,:,0] > 2 * np.maximum(delta[:,:,1], delta[:,:,2])) if use_test_tint else delta.mean(axis=2) > 15
    print(f"{eye} flashlight response across {changed.mean():.2%} of composed pixels")
    if changed.mean() < min_coverage:
        sys.exit(f"{eye} composition did not show the flashlight response")
'@ | python - "$TestTint" "$FocusedCandidate" $off.Left $on.Left $off.Right $on.Right
        if ($LASTEXITCODE) { throw 'Both-eye emitter response check failed' }
    }
    if ($FocusedCandidate) {
        @'
import sys
import numpy as np
from PIL import Image

for eye, base in (('left', 1), ('right', 5)):
    frames = []
    for path in sys.argv[base:base+4]:
        with Image.open(path) as image:
            rgb = np.asarray(image.convert('RGB'), dtype=np.int16)
            if sys.argv[9] == 'True':
                # The 1.1.9 fixture aims at the right wall. Keep the first-person
                # hand and forearm out of the environment comparison.
                rgb = rgb[:, round(rgb.shape[1]*.55):]
            frames.append(rgb[:round(rgb.shape[0]*.70)])
    off, on, turned, away = frames
    area = []
    masks = []
    for frame in (on, turned, away):
        mask = (frame - off).mean(axis=2) > 18
        masks.append(mask)
        area.append(mask.mean())
    left, right, rear = area
    union = np.logical_or(masks[0], masks[1]).sum()
    overlap = np.logical_and(masks[0], masks[1]).sum() / max(union, 1)
    print(f'{eye} wall lit first/turned/away {left:.2%}/{right:.2%}/{rear:.2%}, aim overlap {overlap:.2%}')
    if max(left,right) < .01 or min(left,right) > .55 or rear > max(.01, .55*max(left,right)) or overlap > .85:
        raise SystemExit(f'{eye} did not show a localized patch that follows the aim')
'@ | python - $off.Left $on.Left $swept.Left $away.Left $off.Right $on.Right $swept.Right $away.Right "$mediumLodRelease"
        if ($LASTEXITCODE) { throw 'Both-eye cone aim check failed' }
    }
    $rtShots = @($off,$on,$swept)
    if ($FocusedCandidate) { $rtShots += $away }
    if ($rtShots.Where({ $_.ProjViews -ne 2 -or $_.NonBlackPctL -le 1 -or $_.NonBlackPctR -le 1 }).Count) {
        throw 'A requested ray-traced stereo final-eye image is empty'
    }
    if (!$rasterVisible) { throw 'The raster baseline did not submit a visible world to both eyes' }
    if ($mediumLodRelease -and ($RayTracingAtStartup -or $checkRasterLamp) -and ($daylight.NonBlackPctL -lt 95 -or $daylight.NonBlackPctR -lt 95)) {
        throw "$mode startup left a black border in one or both daylight eyes"
    }
} catch {
    if ($WristCandidate -and (Test-Path -LiteralPath $addonLog)) {
        Get-Content -LiteralPath $addonLog -Tail 18
    }
    if ((Test-Path -LiteralPath $log) -and (Get-Item -LiteralPath $log).LastWriteTimeUtc -ge $started) {
        Select-String -LiteralPath $log -Pattern '\[rt\]|OpenXR|\[cmd\]|\[wristlight\]|\[streaming\]' | Select-Object -Last 16 -ExpandProperty Line
    }
    if ((Test-Path -LiteralPath $nvseLog) -and (Get-Item -LiteralPath $nvseLog).LastWriteTimeUtc -ge $started) {
        Get-Content -LiteralPath $nvseLog -Tail 8
    }
    throw
} finally {
    if ($recorder -and !$recorder.HasExited) { [void]$recorder.WaitForExit(11000) }
    if ($MotionReview) { [IO.File]::Delete($videoReady) }
    if ($game -and !$game.HasExited) {
        try { Send-Ttr 'console qqq' } catch { Write-Warning $_ }
        if (!$game.WaitForExit(4000) -and $game.Path -eq $exe -and $game.StartTime.ToUniversalTime() -ge $started) {
            Stop-Process -Id $game.Id -Force
            [void]$game.WaitForExit(5000)
        }
    }
    if ($game -and !$game.HasExited) { throw 'QA process did not exit. The isolated profile is still staged.' }
    $children = @(Get-Process ModOrganizer,ttwvr_rt_host -ErrorAction SilentlyContinue | Where-Object { $_.StartTime.ToUniversalTime() -ge $started })
    foreach ($child in $children) { [void]$child.WaitForExit(6000) }
    $restoreErrors = @()
    foreach ($file in $saved.Keys) {
        $restoreDeadline = [DateTime]::UtcNow.AddSeconds(4)
        do {
            try {
                if ($null -eq $saved[$file]) {
                    if ([IO.File]::Exists($file)) { [IO.File]::Delete($file) }
                }
                else { [IO.File]::Copy($saved[$file], $file, $true) }
                break
            } catch {
                if ([DateTime]::UtcNow -ge $restoreDeadline) { $restoreErrors += $_; break }
                Start-Sleep -Milliseconds 200
            }
        } while ($true)
    }
    foreach ($file in $inbox,$dump,$nativeEyeDump) { [IO.File]::Delete($file) }
    if ($ProbeUpscaler) { Get-ChildItem -LiteralPath $native -File -Filter 'dlss_dump_*' | Remove-Item }
    foreach ($tag in $tags) {
        foreach ($suffix in '_left.png','_right.png','_sbs.png','.json','-source_left.png','-source_right.png','-source_sbs.png','-source.json') {
            [IO.File]::Delete((Join-Path $capture "$tag$suffix"))
        }
    }
    if ((Test-Path -LiteralPath $stage) -and (Resolve-Path -LiteralPath $stage).Path -eq 'D:\TTWVR\MO2\mods\TTR 1.1.8 RT QA') {
        Remove-Item -LiteralPath $stage -Recurse -Force
    }
    if ($restoreErrors.Count) { throw "QA restoration incomplete. Backups are in $rollback. $restoreErrors" }
    foreach ($copy in $saved.Values) { if ($copy) { [IO.File]::Delete($copy) } }
    [IO.File]::Delete($manifest)
    [IO.Directory]::Delete($rollback)
}
