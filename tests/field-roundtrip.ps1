. "$PSScriptRoot/filthy-feature-ui-helpers.ps1"
if(!$privateQA -or $env:FC_QA_INITIAL_SAVE -ne 'SC_QA_fixture'){throw 'Use the private field runner'}
function Measure-Field([string]$phase) {
    $target=Join-Path $script:Session 'core-perf.json'
    if(Test-Path -LiteralPath $target){Remove-Item -LiteralPath $target}
    Send-Game 'sc_perf_begin'|Out-Null
    Start-Sleep -Seconds 6
    Send-Game 'sc_perf_end'|Out-Null
    $sample=Get-Content -LiteralPath $target -Raw|ConvertFrom-Json
    Assert-Equal ($sample.samples -gt 100 -and $sample.meanMs -gt 0) $true "$phase samples"
    Write-Output "Timing $phase $($sample|ConvertTo-Json -Compress)"
}
function Read-Value([string]$label) {
    $p=Page
    $i=[array]::IndexOf(@($p.labels),$label)
    if($i -lt 0){throw "Missing $label on $($p.title)"}
    $p.values[$i]
}
function Confirm-Quick([string]$mode,[string]$guide) {
    $native=Get-Addon
    Assert-Equal $native.manualReloadKnown $true 'Game mode is readable'
    Assert-Equal (Read-Value 'Reload mode') $mode 'Quick displays the expected mode'
    Assert-Equal $native.manualReload ($mode -eq 'MANUAL') 'Game has the displayed mode'
    Assert-Equal (Read-Value 'Weapon tutorials') $guide 'Quick displays the expected guide setting'
    Assert-Equal $native.tutorial.enabled ($guide -eq 'ON') 'Guide and Quick agree'
}
Send-XR @('input clear','profile touch','pace free 60')
Park-Hands
Measure-Field 'idle'
Open-General
try {
    $initialMode=Read-Value 'Reload mode'
    $initialGuide=Read-Value 'Weapon tutorials'
    Confirm-Quick $initialMode $initialGuide
    if($initialMode -eq 'MANUAL'){Row 'Reload mode'}
    Confirm-Quick 'AUTOMATIC' 'OFF'
    Row 'Weapon tutorials'
    Confirm-Quick 'MANUAL' 'ON'
    Row 'Weapon tutorials'
    Confirm-Quick 'MANUAL' 'OFF'
    Row 'Weapon tutorials'
    Row 'Reload mode'
    Confirm-Quick 'AUTOMATIC' 'OFF'
    if($initialGuide -eq 'ON'){Row 'Weapon tutorials'}
    elseif($initialMode -eq 'MANUAL'){Row 'Reload mode'}
    Confirm-Quick $initialMode $initialGuide
    Button 7153
    Assert-Equal (Read-Value 'Load layout') 'PRESET' 'New private slot'
    Assert-Equal (Read-Value 'Holster layout') '1 Infinity' 'Named preset before saving'
    $preview=Read-Value 'Hover previews'
    Row 'Save current'
    Assert-Equal (Page).note 'Holster profile saved.' 'Save confirmation'
    Assert-Equal (Read-Value 'Load layout') 'SAVED' 'Slot marked saved'
    $slot=Read-Value 'Holster layout'
    Assert-Equal $slot '1 Saved' 'Saved slot replaces preset label'
    Assert-Equal (Test-Path "$script:Session/physical-holster-layouts.dat") $true 'Private layout written'
    Row 'Holster layout'
    Assert-Equal ((Read-Value 'Holster layout') -ne $slot) $true 'Next slot selected'
    Row 'Hover previews'
    Assert-Equal ((Read-Value 'Hover previews') -ne $preview) $true 'Preview setting changes'
    Row 'Holster layout'
    Row 'Holster layout'
    Assert-Equal (Read-Value 'Holster layout') $slot 'Slot selection wraps'
    Row 'Load layout'
    Assert-Equal (Page).note 'Holster profile loaded.' 'Saved layout applies'
    Assert-Equal (Read-Value 'Hover previews') $preview 'Preview setting restored from slot'
    Measure-Field 'gear'
    $gamePid=(Get-SimulatorState).pid
    $clip="$script:Session/gear.mp4"
    Send-XR @('video on','head to .035 1.12 .02 6 -12 0 2600')
    try {
        & python "$PSScriptRoot/record-eyes.py" --pid $gamePid --eye stereo --fps 4 --seconds 2 --out $clip
        if($LASTEXITCODE){throw 'Missing final stereo feed'}
        $meta=Get-Content "$script:Session/gear.json" -Raw | ConvertFrom-Json
        Assert-Equal $meta.encodedFrames 8 'All stereo samples recorded'
        Assert-Equal $meta.repeatedFrames 0 'Frames advance during head motion'
        Assert-Equal @($meta.frames | Where-Object projectionViews -ne 2).Count 0 'Both projections submitted'
        & ffmpeg -loglevel error -y -i $clip -vf 'scale=720:-2,tile=2x4' -frames:v 1 "$script:Session/gear.jpg"
        if($LASTEXITCODE){throw 'Stereo sheet failed'}
    } finally {Send-XR 'video off'}
    Button 7152
    foreach($label in 'Grip engages at','Grip releases at','Stick deadzone','Run starts at','Walking pace'){
        $original=Read-Value $label
        $index=[array]::IndexOf(@((Page).labels),$label)
        $pageIndex=[Math]::Floor($index/7)
        if([Math]::Floor((Page).selected/7) -ne $pageIndex){Button 7118}
        Button (7170+($index%7))
        Assert-Equal ((Read-Value $label) -ne $original) $true "$label increases"
        Button (7160+($index%7))
        Assert-Equal (Read-Value $label) $original "$label restored"
    }
} finally {Send-Game 'CloseAllMenus'|Out-Null}
