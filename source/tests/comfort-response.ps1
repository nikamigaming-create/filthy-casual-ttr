# Read the values the comfort layer actually returns to the native XR client.
. "$PSScriptRoot/runtime-helpers.ps1"
if(!$privateQA){throw 'The private QA fixture is required'}
$trace=Join-Path $script:Session 'comfort.log'
if($env:FC_QA_INITIAL_SAVE -ne 'FC_RC18_Clean_Goodsprings'){
    Send-Game 'load FC_RC18_Clean_Goodsprings' | Out-Null
    Start-Sleep -Seconds 7
}
Send-Game @('CloseAllMenus','player.SetWeaponOut 0') | Out-Null
Send-XR @('input clear','profile touch','head valid on','head pose 0 1.1 0 0 0 0')
Park-Hands
Start-Sleep -Milliseconds 550
function Read-ComfortChanges([string]$Kind){
    Get-Content -LiteralPath $trace | Where-Object {$_ -like "$Kind * -> *"}
}
function Test-ComfortStep([string]$Axis,[string]$Raw,[string]$Expected,[string]$Note){
    $kind=if($Axis -like 'grip *'){'grip'}else{'walk'}
    $before=@(Read-ComfortChanges $kind).Count
    Send-XR "$Axis $Raw"
    Start-Sleep -Milliseconds 210
    $after=@(Read-ComfortChanges $kind)
    if($Expected -eq 'hold'){
        Assert-Equal $after.Count $before "$Axis $Note holds the previous value"
        return
    }
    Assert-Equal ($after.Count-$before) 1 "$Axis $Note gives one transition"
    if($after[-1] -notmatch ' ([0-9.-]+) -> ([0-9.-]+)$'){throw "Malformed comfort sample $($after[-1])"}
    Assert-Equal ([Math]::Abs([double]$Matches[1]-[double]$Raw) -lt .0001) $true "$Axis received $Raw"
    Assert-Equal ([Math]::Abs([double]$Matches[2]-[double]$Expected) -lt .0001) $true "$Axis $Note returns $Expected"
}
try {
    foreach($side in 'l','r'){
        Test-ComfortStep "grip $side" '0.54' hold 'below press'
        Test-ComfortStep "grip $side" '0.55' '1' 'at press'
        Test-ComfortStep "grip $side" '1' hold 'full squeeze'
        Test-ComfortStep "grip $side" '0.26' hold 'just above release'
        Test-ComfortStep "grip $side" '0.25' '0' 'at release'
        Test-ComfortStep "grip $side" '0.47' hold 'partial re-squeeze'
        Test-ComfortStep "grip $side" '0' hold 'neutral'
    }
    $move='stick l 0'
    Test-ComfortStep $move '0.15' hold 'deadzone'
    Test-ComfortStep $move '0.20' '0.218611' 'slow walk'
    Test-ComfortStep $move '0.59' '0.363778' 'fast walk'
    Test-ComfortStep $move '0.60' '0.85' 'run'
    Test-ComfortStep $move '0.58' hold 'small run correction'
    Test-ComfortStep $move '0.57' '0.356333' 'return to walking'
    Test-ComfortStep $move '0' '0' 'stop'
    Test-ComfortStep $move '-0.20' '-0.218611' 'reverse'
    Test-ComfortStep $move '-0.97' '-1' 'full travel'
    Test-ComfortStep $move '-0.15' '0' 'reverse stop'
    Test-ComfortStep $move '0' hold 'neutral'
} finally {
    Send-XR @('grip l 0','grip r 0','stick l 0 0')
}
