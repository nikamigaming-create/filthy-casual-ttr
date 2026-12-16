param([switch]$FlightRecheck)
$ErrorActionPreference='Stop'
$repo='D:\code\ttwvr-seated-controls'
$launcher="$repo\launch-simulator-native-render.cmd"
$original=[IO.File]::ReadAllBytes($launcher)
$prefs="$repo\work\rc13-seat-qa.ini"
$profileFlags=$prefs+'.features.ini'
$combined="$repo\tests\run-combined-qa.ps1"
$upstream='TTWVR 1.1.7 - Compatibility Test'
$archive='Filthy-Casual-TTR-1.8.0-beta.4-rc.13.zip'
$rc=1
if(Get-Process FalloutNV -ErrorAction SilentlyContinue){throw 'Game is already running'}
Copy-Item -LiteralPath .\rc13-seat-height.ps1 -Destination "$repo\tests\rc13-seat-height.ps1"
try {
    $cfg=[IO.File]::ReadAllText("$repo\SeatedControls.ini")
    $cfg=[regex]::Replace($cfg,'(?m)^(HeightOffsetCm|CarSeatOffsetCm|FlightSeatOffsetCm)=.*(?:\r?\n|$)','')
    $ground,$car,$flight=if($FlightRecheck){55,1,-2}else{0,0,0}
    $cfg=$cfg.Replace('[Seated]',"[Seated]`r`nHeightOffsetCm=$ground`r`nCarSeatOffsetCm=$car`r`nFlightSeatOffsetCm=$flight")
    [IO.File]::WriteAllText($prefs,$cfg)
    [IO.File]::WriteAllText($profileFlags,"[Setup]`r`nVersion=1`r`n[Features]`r`nSeatedHeight=1`r`nDriving=1`r`nFlight=1`r`n")
    $launch=[IO.File]::ReadAllText($launcher).Replace('setlocal',('setlocal' + "`r`n" + 'set "FC_TEST_CONFIG=' + $prefs + '"'))
    [IO.File]::WriteAllText($launcher,$launch)
    if($FlightRecheck){
        $env:RC13_TEST_FLIGHT='1'
        $env:RC13_FLIGHT_ONLY='1'
    }else{
        $env:RC13_SEAT_RELOAD='0'
        powershell -NoProfile -File $combined -Test 'rc13-seat-height.ps1' -MaxSeconds 150 -NativeRender -UpstreamMod $upstream -Archive $archive
        if($LASTEXITCODE){exit $LASTEXITCODE}
    }
    $env:RC13_SEAT_RELOAD='1'
    powershell -NoProfile -File $combined -Test 'rc13-seat-height.ps1' -MaxSeconds 125 -NativeRender -UpstreamMod $upstream -Archive $archive
    $rc=$LASTEXITCODE
    Get-Content -LiteralPath $prefs | Select-String -Pattern '^(HeightOffsetCm|CarSeatOffsetCm|FlightSeatOffsetCm)='
} finally {
    [IO.File]::WriteAllBytes($launcher,$original)
    Remove-Item -LiteralPath $prefs,$profileFlags -ErrorAction SilentlyContinue
}
exit $rc
