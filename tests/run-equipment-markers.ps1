param([switch]$VoicePages)
# Run from a closed Fallout session. The QA simulator preserves TTR calibration.
$ErrorActionPreference='Stop'
$busy=Get-Process FalloutNV,mgsvtpp,MgsGroundZeroes -ErrorAction SilentlyContinue
if($busy){throw 'An active game owns the runtime'}
$repo=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$state=Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games/FalloutNV/TTWVR.state'
$sessionDir=Join-Path $repo 'sim-session'
$fixtureFiles=@((Join-Path $sessionDir 'physical-holster-layouts.dat'),(Join-Path $sessionDir 'EquipmentKits.ini'))
$original=@{}
$stateBytes=[IO.File]::ReadAllBytes($state)
$content=[IO.File]::ReadAllText($state)
$pattern='(?m)(^\[SavedSlotsOn\]\r?\n)1=on(?: [01]){8}\r?\n2=show [01]'
if([regex]::Matches($content,$pattern).Count -ne 1){throw 'Unrecognized TTR numbered holster settings'}
foreach($path in $fixtureFiles){if([IO.File]::Exists($path)){$original[$path]=[IO.File]::ReadAllBytes($path)}}
try {
    # Cover active and deliberately disabled slots, with the player's editor off.
    $controlled=[regex]::Replace($content,$pattern,('${1}1=on 1 0 1 0 0 1 0 1'+"`r`n2=show 0"))
    if($controlled -notmatch '(?m)^1=on 1 0 1 0 0 1 0 1\s*$'){throw 'Could not set the isolated slot fixture'}
    [IO.File]::WriteAllText($state,$controlled,[Text.UTF8Encoding]::new($false))
    foreach($path in $fixtureFiles){if([IO.File]::Exists($path)){[IO.File]::Delete($path)}}
    $testName=if($VoicePages){'equipment-markers-with-voice.ps1'}else{'equipment-marker-visibility.ps1'}
    & "$PSScriptRoot/run-qa-city.tmp.ps1" -Test "$PSScriptRoot/$testName" -DesktopLaunch -MaxSeconds 190
}finally{
    [IO.File]::WriteAllBytes($state,$stateBytes)
    foreach($path in $fixtureFiles){
        if($original.ContainsKey($path)){[IO.File]::WriteAllBytes($path,[byte[]]$original[$path])}
        elseif([IO.File]::Exists($path)){[IO.File]::Delete($path)}
    }
    if([Convert]::ToBase64String([IO.File]::ReadAllBytes($state)) -ne [Convert]::ToBase64String($stateBytes)){throw 'TTR state restoration failed'}
    Write-Output 'Restored TTR state and both QA equipment profiles.'
}
