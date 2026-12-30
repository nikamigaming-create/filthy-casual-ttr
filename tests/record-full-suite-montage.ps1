$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot -Parent
$mo = 'D:\TTWVR\Filthy Flashlight'
$profile = Join-Path $mo 'profiles\TTWVR - Addon QA'
$qaMod = Join-Path $mo 'mods\Filthy Field QA'
$fortMod = Join-Path $mo 'mods\Filthy QA Forts'
$enclaveMod = Join-Path $mo 'mods\Filthy QA Enclave'
$carMod = Join-Path $mo 'mods\Filthy QA Uhmatt'
$session = Join-Path $repo 'work\montage-sim'
$clips = Join-Path $repo 'work\montage-clips'
$finalOut = Join-Path $repo 'outputs\Filthy-Casuals-TTR-1.2-Full-Suite-Montage.mp4'
$zip = Join-Path $repo 'outputs\Filthy-Casuals-TTR-1.2-Gameplay-QA.zip'

$native = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games\FalloutNV'
$inbox = Join-Path $native 'NVVR-cmd.txt'
$addonLog = 'D:\SteamLibrary\steamapps\common\Fallout New Vegas\SeatedControls.log'
$gameExe = Join-Path (Split-Path $addonLog) 'FalloutNV.exe'

$carSource = 'D:\TTW\Retired VR data\Previous profiles and mods\mods\Uhmatt Drivable Cars 8b'
$fortSource = 'D:\TTW\Retired VR data\Previous profiles and mods\mods\Wasteland Forts'
$enclaveSource = 'D:\TTW\Retired VR data\Previous profiles and mods\mods\Enclave Commander - Optional Original'

if (Get-Process FalloutNV, ModOrganizer -ErrorAction SilentlyContinue) { throw 'Play session is open' }
foreach ($slot in $profile, $qaMod, $fortMod, $enclaveMod, $carMod, $session, $clips, $inbox) {
    if (Test-Path -LiteralPath $slot) { Remove-Item -Recurse -Force -LiteralPath $slot }
}

$saved = @{}
foreach ($file in @(
    (Join-Path $mo 'ModOrganizer.ini'),
    (Join-Path $native 'TTWVR.state'),
    (Join-Path $native 'TTWVR.log'),
    (Join-Path $native 'TTWVR-prev.log'),
    (Join-Path (Split-Path $addonLog) 'FilthyCasualVehicles.log'),
    $addonLog
)) {
    $saved[$file] = if (Test-Path -LiteralPath $file) { [IO.File]::ReadAllBytes($file) }
}

function XR([string[]]$lines) { & "$repo\xrsim\xrsim-cmd.ps1" -Dir $session -Lines $lines -Quiet | Out-Null }
function TTR([string]$line) {
    if ($game.HasExited) { throw 'QA game exited' }
    $tmp = "$inbox.montage"
    [IO.File]::WriteAllText($tmp, "console $line"); [IO.File]::Move($tmp, $inbox)
    $until = [datetime]::UtcNow.AddSeconds(7)
    while (Test-Path -LiteralPath $inbox) {
        if ([datetime]::UtcNow -gt $until) { throw "Unconsumed command $line" }
        Start-Sleep -Milliseconds 80
    }
}
function CoreCmd([string]$command) {
    $reply = switch ($command) { 'sc_field_state' { 'field-play.txt' } }
    if ($reply) { $reply = Join-Path $session $reply; [IO.File]::Delete($reply) }
    $inputFile = Join-Path $session 'game-command.txt'; $tmp = "$inputFile.tmp"
    [IO.File]::WriteAllText($tmp, $command); [IO.File]::Move($tmp, $inputFile)
    $deadline = (Get-Date).AddSeconds(5)
    while ((Test-Path -LiteralPath $inputFile) -or ($reply -and !(Test-Path -LiteralPath $reply))) {
        if ((Get-Date) -gt $deadline) { throw "Core did not acknowledge $command" }
        Start-Sleep -Milliseconds 40
    }
}
function EvalGame([string]$expression) {
    $firstLine = @(Get-Content -LiteralPath $addonLog).Count
    CoreCmd "expr $expression"
    $deadline = (Get-Date).AddSeconds(3)
    do {
        $result = Get-Content -LiteralPath $addonLog | Select-Object -Skip $firstLine | Select-String -SimpleMatch "TEST EXPR $expression =>" | Select-Object -Last 1
        if (!$result) { Start-Sleep -Milliseconds 35 }
    } until ($result -or (Get-Date) -ge $deadline)
    if (!$result -or $result.Line -notmatch 'ok=1 type=(\d+) number=([^ ]+) form=([0-9A-F]+)') { throw "Game expression failed: $expression" }
    if ($Matches[1] -eq '2') { return $Matches[3] }
    return [double]::Parse($Matches[2], [cultureinfo]::InvariantCulture)
}

function Start-Take([string]$name, [int]$maxSeconds) {
    $mp4 = Join-Path $clips "$name.mp4"
    $stop = Join-Path $clips "$name.stop"
    $ready = Join-Path $clips "$name.ready.json"
    foreach ($f in $mp4, $stop, $ready) { if (Test-Path $f) { Remove-Item -Force $f } }
    $proc = Start-Process python -ArgumentList @(
        (Join-Path $repo 'tests\record-eyes.py'),
        '--pid', $game.Id,
        '--out', $mp4,
        '--seconds', $maxSeconds,
        '--fps', '30',
        '--eye', 'right',
        '--stop-file', $stop
    ) -PassThru -WindowStyle Hidden
    $deadline = (Get-Date).AddSeconds(12)
    while (!(Test-Path $ready)) {
        if ($proc.HasExited) { throw "Recorder exited early for $name (code $($proc.ExitCode))" }
        if ((Get-Date) -gt $deadline) { throw "Recorder never became ready for $name" }
        Start-Sleep -Milliseconds 50
    }
    Write-Host "REC START $name"
    return @{ Name = $name; Proc = $proc; Mp4 = $mp4; Stop = $stop }
}
function Stop-Take($take) {
    [IO.File]::WriteAllText($take.Stop, 'stop')
    $take.Proc.WaitForExit(15000) | Out-Null
    if (!$take.Proc.HasExited) { $take.Proc.Kill() }
    if (!(Test-Path $take.Mp4)) { throw "Missing recorded clip $($take.Mp4)" }
    Write-Host "REC STOP $($take.Name) ($([Math]::Round((Get-Item $take.Mp4).Length / 1MB, 2)) MB)"
}

function WheelGesture($hold, $tap) {
    XR "thumbrest $hold on"; Start-Sleep -Milliseconds 160
    foreach ($i in 1..2) { XR "thumbrest $tap on"; Start-Sleep -Milliseconds 75; XR "thumbrest $tap off"; Start-Sleep -Milliseconds 75 }
    XR "thumbrest $hold off"; Start-Sleep -Milliseconds 420
}
function CycleFilthy([bool]$worn) {
    XR 'trigger r .99'; Start-Sleep -Milliseconds 280
    for ($i = 0; $i -lt 6; $i++) {
        XR 'grip r 1'; Start-Sleep -Milliseconds 180; XR 'grip r 0'; Start-Sleep -Milliseconds 460
        $pageFile = Join-Path $session 'wrist-settings-state.json'
        if (Test-Path $pageFile) {
            try { $page = Get-Content -Raw $pageFile | ConvertFrom-Json } catch { continue }
            if ([bool]$page.onArm -eq $worn -and $page.title -like 'FILTHY*') {
                XR 'trigger r 0'; return
            }
        }
    }
    XR 'trigger r 0'; throw "Did not reach FILTHY onArm=$worn"
}

$game = $null
$junctions = @()
try {
    foreach ($d in $session, $clips, $profile, $qaMod) { [void][IO.Directory]::CreateDirectory($d) }
    Get-ChildItem -LiteralPath (Join-Path $mo 'profiles\TTWVR 1.2 - Filthy Flashlight') -File | Copy-Item -Destination $profile
    $save = [IO.Directory]::CreateDirectory((Join-Path $profile 'saves'))
    foreach ($ext in 'fos', 'nvse') {
        Copy-Item -LiteralPath "D:\TTW\Retired VR data\Previous profiles and mods\profiles\TTWVR - Addon QA\saves\SC_QA_fixture.$ext" -Destination $save.FullName
    }

    # Extract full modular suite (0.7.0-full)
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $arc = [IO.Compression.ZipFile]::OpenRead($zip)
    try {
        foreach ($entry in $arc.Entries) {
            if ($entry.FullName -notmatch '^([^/]+)/(.+)$') { continue }
            $folder = $Matches[1]; $relative = $Matches[2]
            if ($folder -eq 'fomod' -or $folder -eq 'Support') { continue }
            $dest = [IO.Path]::GetFullPath((Join-Path $qaMod $relative))
            [void][IO.Directory]::CreateDirectory((Split-Path $dest))
            [IO.Compression.ZipFileExtensions]::ExtractToFile($entry, $dest, $true)
        }
    } finally { $arc.Dispose() }

    # Copy vehicle test UDF
    $udf = Join-Path $qaMod 'NVSE\user_defined_functions'
    [void][IO.Directory]::CreateDirectory($udf)
    Copy-Item -LiteralPath "$PSScriptRoot\fixtures\FCVehicleTest.txt" -Destination $udf

    # Junction Uhmatt Cars, Wasteland Forts, Enclave Commander
    New-Item -ItemType Junction -Path $carMod -Target $carSource | Out-Null; $junctions += $carMod
    New-Item -ItemType Junction -Path $fortMod -Target $fortSource | Out-Null; $junctions += $fortMod
    New-Item -ItemType Junction -Path $enclaveMod -Target $enclaveSource | Out-Null; $junctions += $enclaveMod

    $list = Join-Path $profile 'modlist.txt'
    $old = [IO.File]::ReadAllText($list)
    $old = $old -replace '(?m)^\+(Filthy[^\r\n]*)', '-$1' -replace '(?m)^\+Uhmatt Drivable Cars 8b[\r]?$', '-Uhmatt Drivable Cars 8b'
    [IO.File]::WriteAllText($list, "+Filthy Field QA`r`n+Filthy QA Uhmatt`r`n+Filthy QA Forts`r`n+Filthy QA Enclave`r`n" + $old)

    foreach ($file in 'plugins.txt', 'loadorder.txt') {
        $p = Join-Path $profile $file
        $lines = @([IO.File]::ReadAllLines($p) | Where-Object { $_ -notin 'UmDrivingVIIIb.esp', 'Wasteland Forts.esm', 'EnclaveCommanderNV.esm', 'Filthy Saloon Supplies.esp', 'Filthy Casual Controls Book.esp' })
        # Insert ESMs right after YUP/TTW masters (at end of .esm block)
        $esms = @($lines | Where-Object { $_ -match '\.esm$' })
        $esps = @($lines | Where-Object { $_ -notmatch '\.esm$' })
        $merged = @() + $esms + @('Wasteland Forts.esm', 'EnclaveCommanderNV.esm') + $esps + @('UmDrivingVIIIb.esp', 'Filthy Saloon Supplies.esp', 'Filthy Casual Controls Book.esp')
        [IO.File]::WriteAllLines($p, $merged)
    }

    $launch = Join-Path $session 'launch.cmd'
    @(
        '@echo off',
        "set XR_RUNTIME_JSON=$repo\xrsim\runtime.json",
        "set BVR_XRSIM_DIR=$session",
        "set SEATED_TEST_DIR=$session",
        'set SC_TEST_PRESENTATION=1',
        'set SC_TEST_ISOLATE_BODY=1',
        'set XR_API_LAYER_PATH=',
        'set XR_ENABLE_API_LAYERS=',
        'set "PATH=C:\Program Files (x86)\Steam;%PATH%"',
        ('cd /d "' + $mo + '"'),
        '"ModOrganizer.exe" -p "TTWVR - Addon QA" "Tale of Two Wastelands"'
    ) | Set-Content -LiteralPath $launch -Encoding ASCII
    Start-Process explorer.exe -ArgumentList ('"' + $launch + '"') -WindowStyle Hidden

    $until = (Get-Date).AddSeconds(75)
    do {
        Start-Sleep -Milliseconds 300
        $game = Get-Process FalloutNV -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $gameExe } | Select-Object -First 1
    } until ($game -or (Get-Date) -gt $until)
    if (!$game) { throw 'Game did not start' }
    Write-Host "Game started PID=$($game.Id)"

    $until = (Get-Date).AddSeconds(90)
    while (!(Test-Path (Join-Path $session 'state.json'))) {
        if ($game.HasExited) { throw 'Game exited before XR ready' }
        if ((Get-Date) -gt $until) { throw 'XR simulator never became ready' }
        Start-Sleep -Milliseconds 250
    }
    Start-Sleep -Seconds 3
    TTR 'load SC_QA_fixture'
    Start-Sleep -Seconds 8
    # Dismiss any first-load mod message boxes (e.g. Enclave Commander NVSE check)
    XR @('profile touch', 'input clear', 'video on', 'head pose 0 1.15 0 0 -6 0', 'hand l grip pose -.28 .80 -.22 0 0 0', 'hand r grip pose .28 .80 -.22 0 0 0')
    Start-Sleep -Milliseconds 900
    for ($m = 0; $m -lt 3; $m++) {
        if ((EvalGame 'MenuMode') -ne 0) { XR 'btn a press 160'; Start-Sleep -Milliseconds 500 }
    }
    if ((EvalGame 'MenuMode') -ne 0) { TTR 'CloseAllMenus'; Start-Sleep -Milliseconds 500 }
    TTR 'player.SetGhost 1'
    TTR 'player.SetWeaponOut 0'
    TTR 'player.AddItem Weap10mmPistol 1 1'
    TTR 'player.AddItem NukaCola 4 1'
    Start-Sleep -Seconds 1

    # --- TAKE 1: PINE TREES + RT KNUCKLE FLASHLIGHT + ARTICULATED FINGERS (Jacobstown twilight) ---
    TTR 'coc Jacobstown'
    Start-Sleep -Seconds 4
    TTR 'set GameHour to 19.3'
    Start-Sleep -Milliseconds 800
    XR @('head pose 0 1.15 0 0 4 0', 'hand l grip pose -.18 .92 -.36 8 15 0', 'hand r grip pose .22 .88 -.30 0 -10 0')
    Start-Sleep -Milliseconds 700
    TTR 'player.SetPipBoyLight 1'
    Start-Sleep -Milliseconds 600
    $t1 = Start-Take '01_trees_flashlight' 14
    XR 'head to 0 1.15 0 -22 8 0 2200'; XR 'hand l to grip -.18 .95 -.40 12 28 0 2200'; Start-Sleep -Milliseconds 2400
    XR @('grip r .85', 'touch r index on', 'thumbrest r on', 'trigger r .6')
    XR 'head to 0 1.15 0 18 6 0 2400'; XR 'hand l to grip -.12 .94 -.40 10 -16 0 2400'; Start-Sleep -Milliseconds 2600
    XR @('grip r 0', 'touch r index off', 'thumbrest r off', 'trigger r 0')
    XR 'head to 0 1.15 0 0 16 0 2200'; XR 'hand l to grip -.18 .98 -.38 22 0 0 2200'; Start-Sleep -Milliseconds 2400
    Stop-Take $t1
    TTR 'player.SetPipBoyLight 0'

    # --- TAKE 2: DAYLIGHT PINE TREES + WRIST-BOY QUICK-DECK & FULL PIP-BOY DASHBOARD ---
    TTR 'set GameHour to 11.5'
    Start-Sleep -Milliseconds 800
    XR @('head pose 0 1.15 0 0 -4 0', 'hand l grip pose -.30 .78 -.20 0 0 0', 'hand r grip pose .30 .78 -.20 0 0 0')
    Start-Sleep -Milliseconds 500
    $t2 = Start-Take '02_menus_wrist_pipboy' 22
    XR @('head to 0 1.11 0 8 -29 0 700', 'hand l to grip -.07 .97 -.45 -12 47 152 700', 'hand r to grip -.045 .96 -.28 0 -15 0 700')
    Start-Sleep -Milliseconds 950
    CycleFilthy $true
    XR 'hand r to grip .35 .65 .05 0 0 0 350'; Start-Sleep -Milliseconds 1200
    foreach ($step in 1..3) {
        XR 'hand r to grip -.045 .96 -.28 0 -15 0 220'; Start-Sleep -Milliseconds 300
        XR 'btn x press 150'; Start-Sleep -Milliseconds 350
        XR 'hand r to grip .35 .65 .05 0 0 0 250'; Start-Sleep -Milliseconds 1000
    }
    XR @('head to 0 1.15 0 0 -4 0 400', 'hand l to grip -.30 .78 -.20 0 0 0 400', 'hand r grip pose .30 .78 -.20 0 0 0')
    Start-Sleep -Milliseconds 500
    TTR 'TogglePipBoy 1002'; Start-Sleep -Milliseconds 850
    CycleFilthy $false; Start-Sleep -Milliseconds 1200
    TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7152)'; Start-Sleep -Milliseconds 1100
    TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7171)'; Start-Sleep -Milliseconds 350
    TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7171)'; Start-Sleep -Milliseconds 800
    TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7153)'; Start-Sleep -Milliseconds 1000
    TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7155)'; Start-Sleep -Milliseconds 1300
    XR 'trigger r .98'; Start-Sleep -Milliseconds 250; XR 'grip r 1'; Start-Sleep -Milliseconds 220
    XR @('grip r 0', 'trigger r 0'); Start-Sleep -Milliseconds 550
    TTR 'CloseAllMenus'; Start-Sleep -Milliseconds 600
    Stop-Take $t2

    # --- TAKE 3: WEAPON WHEEL + AID WHEEL AMONG THE PINE TREES ---
    if ((EvalGame 'MenuMode') -ne 0) { TTR 'CloseAllMenus'; Start-Sleep -Milliseconds 500 }
    XR @('head pose 0 1.15 0 0 -5 0', 'hand l grip pose -.32 .75 -.17 0 0 0', 'hand r grip pose .32 .75 -.17 0 0 0')
    Start-Sleep -Milliseconds 400
    $t3 = Start-Take '03_wheels_gear' 12
    WheelGesture l r; Start-Sleep -Milliseconds 2200
    XR 'btn b press 150'; Start-Sleep -Milliseconds 700
    WheelGesture r l; Start-Sleep -Milliseconds 2200
    XR 'btn b press 150'; Start-Sleep -Milliseconds 700
    TTR 'player.EquipItem Weap10mmPistol 0 1'; TTR 'player.SetWeaponOut 1'; Start-Sleep -Milliseconds 1500
    TTR 'player.SetWeaponOut 0'; Start-Sleep -Milliseconds 500
    Stop-Take $t3

    # --- TAKE 4: OUTDOOR SETTLEMENT BUILDING & ENCLAVE TROOPS (wide-open sunlit Jacobstown plaza!) ---
    TTR 'player.SetWeaponOut 0'; TTR 'set GameHour to 13'
    XR @('head pose 0 1.15 0 0 4 0', 'hand l grip pose -.28 .80 -.22 0 0 0', 'hand r grip pose .28 .80 -.22 0 0 0')
    Start-Sleep -Milliseconds 800
    $t4 = Start-Take '04_settlements_troops' 15
    Start-Sleep -Milliseconds 600
    TTR 'player.PlaceAtMe aaaSettlementGuardTower 1 900 0'
    Start-Sleep -Milliseconds 1300
    XR 'head to 0 1.15 0 -24 6 0 1200'
    TTR 'player.PlaceAtMe aaaSettlementBarracks 1 950 2'
    Start-Sleep -Milliseconds 1400
    XR 'head to 0 1.15 0 24 6 0 1200'
    TTR 'player.PlaceAtMe aaaSettlementMarket 1 900 3'
    Start-Sleep -Milliseconds 1400
    TTR 'player.PlaceAtMe aaaSettlementWaterWell 1 480 0'
    Start-Sleep -Milliseconds 900
    TTR 'player.PlaceAtMe (GetFormFromMod "EnclaveCommanderNV.esm" "000ADE") 3 340 0'
    XR 'head to 0 1.15 0 -18 5 0 1800'; Start-Sleep -Milliseconds 2000
    XR 'head to 0 1.15 0 18 5 0 1800'; Start-Sleep -Milliseconds 2000
    Stop-Take $t4

    # --- TAKE 5: OUTDOOR CAR FLEET & LIVE DRIVING (sunlit Goodsprings road!) ---
    TTR 'coc Goodsprings'
    Start-Sleep -Seconds 4
    TTR 'player.SetWeaponOut 0'; TTR 'set GameHour to 15.5'
    Start-Sleep -Milliseconds 800
    XR @('head pose 0 1.15 0 0 -5 0', 'hand l grip pose -.28 .80 -.22 0 0 0', 'hand r grip pose .28 .80 -.22 0 0 0')
    Start-Sleep -Milliseconds 600
    $roadster = EvalGame 'player.PlaceAtMe (GetFormFromMod "UmDrivingVIIIb.esp" "00E6BC") 1 260 0'
    TTR 'player.PlaceAtMe (GetFormFromMod "UmDrivingVIIIb.esp" "00E0FC") 1 420 2'
    TTR 'player.PlaceAtMe (GetFormFromMod "UmDrivingVIIIb.esp" "008966") 1 420 3'
    TTR 'player.PlaceAtMe (GetFormFromMod "UmDrivingVIIIb.esp" "00EF58") 1 560 0'
    Start-Sleep -Milliseconds 1200

    $t5 = Start-Take '05_cars_driving' 20
    XR 'head to 0 1.15 0 -28 -4 0 1300'; Start-Sleep -Milliseconds 1400
    XR 'head to 0 1.15 0 28 -4 0 1500'; Start-Sleep -Milliseconds 1600
    XR 'head to 0 1.15 0 0 -8 0 800'; Start-Sleep -Milliseconds 900
    $null = EvalGame ('Call (CompileScript "FCVehicleTest.txt") "{0}" 3' -f $roadster)
    $null = EvalGame ('Call (CompileScript "FCVehicleTest.txt") "{0}" 1' -f $roadster)
    Start-Sleep -Milliseconds 1300
    XR @('trigger r .90', 'stick l .45 0'); Start-Sleep -Milliseconds 2200
    XR @('trigger r .95', 'stick l -.45 0'); Start-Sleep -Milliseconds 2200
    XR @('trigger r .85', 'stick l 0 0'); Start-Sleep -Milliseconds 1800
    XR @('trigger r 0', 'stick l center', 'trigger l .95'); Start-Sleep -Milliseconds 1200
    XR 'trigger l 0'
    XR 'btn b press 180'; Start-Sleep -Milliseconds 1500
    Stop-Take $t5

    # Stop game cleanly before ffmpeg assembly
    if ($game -and !$game.HasExited) { $game.Kill(); $game.WaitForExit(5000) | Out-Null }

    # Assemble 1920x1080 padded showcase montage with crisp lower-third chapter labels
    $ffmpeg = (Get-Command ffmpeg).Source
    $chapters = @(
        @{ File = '01_trees_flashlight.mp4'; Label = 'FILTHY FLASHLIGHT (RT) & ARTICULATED FINGERS - JACOBSTOWN PINES' },
        @{ File = '02_menus_wrist_pipboy.mp4'; Label = 'FLAT WRIST-BOY QUICK-DECK & PIP-BOY DASHBOARD - LIVE COMFORT TUNING' },
        @{ File = '03_wheels_gear.mp4'; Label = 'WEAPON WHEEL, AID WHEEL & HOLSTER PROFILES' },
        @{ File = '04_settlements_troops.mp4'; Label = 'SETTLEMENT BUILDING (WASTELAND FORTS) & ENCLAVE TROOPS' },
        @{ File = '05_cars_driving.mp4'; Label = 'CAR FLEET & LIVE ARCADE DRIVING (UHMATT 8B)' }
    )
    $staged = @()
    $concatList = Join-Path $clips 'concat.txt'
    $concatLines = @()
    foreach ($ch in $chapters) {
        $src = Join-Path $clips $ch.File
        $dst = Join-Path $clips ("labeled_" + $ch.File)
        $txt = $ch.Label.Replace(':', '\:').Replace("'", "\'")
        # Pad right-eye frame into 1920x1080 (no cropping of right eye) + crisp lower-third caption bar
        $vf = "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:black,drawbox=x=0:y=ih-78:w=iw:h=78:color=black@0.68:t=fill,drawtext=fontfile='C\:/Windows/Fonts/consolab.ttf':text='$txt':fontcolor=0xFFB642:fontsize=30:x=(w-text_w)/2:y=h-54"
        & $ffmpeg -y -v error -i $src -vf $vf -r 30 -c:v libx264 -preset fast -crf 20 -pix_fmt yuv420p -an $dst
        if ($LASTEXITCODE -ne 0) { throw "ffmpeg failed on $($ch.File)" }
        $staged += $dst
        $concatLines += "file '$($dst.Replace('\','/'))'"
    }
    [IO.File]::WriteAllLines($concatList, $concatLines)
    & $ffmpeg -y -v error -f concat -safe 0 -i $concatList -c copy -movflags +faststart $finalOut
    if ($LASTEXITCODE -ne 0) { throw 'ffmpeg concat failed' }

    # Generate a 5-frame review strip (1 frame per chapter) to inspect before cleanup
    $reviewImg = Join-Path $repo 'work\montage-review-strip.jpg'
    $inputs = @(); foreach ($s in $staged) { $inputs += @('-sseof', '-3', '-i', $s) }
    & $ffmpeg -y -v error @inputs -filter_complex "hstack=inputs=5,scale=2400:-1" -frames:v 1 $reviewImg
    Write-Host "MONTAGE READY: $finalOut ($([Math]::Round((Get-Item $finalOut).Length / 1MB, 2)) MB)"
} finally {
    if ($game -and !$game.HasExited) { try { $game.Kill(); $game.WaitForExit(5000) | Out-Null } catch {} }
    Get-Process FalloutNV, ModOrganizer -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Milliseconds 900
    foreach ($j in $junctions) { if (Test-Path -LiteralPath $j) { cmd /c rmdir "$j" 2>$null } }
    foreach ($d in $profile, $qaMod, $session, $clips) { if (Test-Path -LiteralPath $d) { Remove-Item -Recurse -Force -LiteralPath $d -ErrorAction SilentlyContinue } }
    if (Test-Path -LiteralPath $inbox) { Remove-Item -Force -LiteralPath $inbox -ErrorAction SilentlyContinue }
    foreach ($kv in $saved.GetEnumerator()) {
        try {
            if ($null -ne $kv.Value) { [IO.File]::WriteAllBytes($kv.Key, $kv.Value) }
            elseif (Test-Path -LiteralPath $kv.Key) { Remove-Item -Force -LiteralPath $kv.Key -ErrorAction SilentlyContinue }
        } catch {}
    }
}
