param([switch]$Showcase)
$ErrorActionPreference='Stop'
Start-Sleep -Seconds 10
. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 0 0')
$save = if ($Showcase) { 'FC_Arcade_Goodsprings' } else { 'FC_TTR_Cars_Goodsprings' }
Send-Game "load $save" | Out-Null
Start-Sleep -Seconds 5
Send-Game 'CloseAllMenus' | Out-Null
Start-Sleep -Milliseconds 700
Assert-Equal (Get-Native 'IsModLoaded "EnclaveCommanderNV.esm"') 0 'Enclave Commander is absent'
Assert-Equal (Get-Addon).menu 0 'Game accepts movement outside menus'
Park-Hands
Assert-Equal (Get-Native 'player.IsInInterior') 0 'Sprint course is outdoors'
$weight=Get-Native 'player.GetAV InventoryWeight'
Assert-Equal ($weight -lt (Get-Native 'player.GetAV CarryWeight')) $true 'Runner starts below carry capacity'
Send-Game @('player.SetWeaponOut 0','player.RestoreAV ActionPoints 500') | Out-Null
Assert-Equal (Get-Addon).sprint.installed $true 'Exact-build sprint adapter installed'
Assert-Equal (Get-Addon).sprint.enabled $true 'Sprint defaults on'
$normal=Get-Native 'player.GetAV SpeedMult'
$startPosition = if ($Showcase) {
    @('X','Y','Z' | ForEach-Object { (Get-Native "player.GetPos $_").ToString([Globalization.CultureInfo]::InvariantCulture) }) -join ' '
}

function Measure-StreetSpeed([string]$stick){
    if ($Showcase) {
        Send-Game "player.SetPosEx $startPosition" | Out-Null
        Start-Sleep -Milliseconds 500
    }
    $x=Get-Native 'player.GetPos X'
    $y=Get-Native 'player.GetPos Y'
    Send-XR "stick l 0 $stick"
    $timer=[Diagnostics.Stopwatch]::StartNew()
    try {
        Start-Sleep -Milliseconds 1250
    } finally {
        Send-XR 'stick l 0 0'
        $timer.Stop()
    }
    $dx=(Get-Native 'player.GetPos X')-$x
    $dy=(Get-Native 'player.GetPos Y')-$y
    return [Math]::Sqrt($dx*$dx+$dy*$dy)/$timer.Elapsed.TotalSeconds
}
$walk=Measure-StreetSpeed '.42'
$run=Measure-StreetSpeed '.83'
$before=Get-Addon
$fast=Measure-StreetSpeed '1'
Write-Output ("Street speeds in world units/s: walk {0:F1}, run {1:F1}, sprint {2:F1}" -f $walk,$run,$fast)
Assert-Equal ($walk -gt 10) $true 'Walking moves the player across the street'
Assert-Equal ($run -gt 1.10*$walk) $true 'Running covers ground faster than walking'
Assert-Equal ($fast -gt 1.10*$run) $true 'Sprinting covers ground faster than running'
if ($Showcase) { Send-Game "player.SetPosEx $startPosition" | Out-Null }
Send-XR 'stick l 0 1'
try {
    Start-Sleep -Milliseconds 450
    $a=Get-Addon
    Assert-Equal $a.sprint.active $true 'Full-forward tip activates sprint'
    Assert-Equal ($a.sprint.applied -gt $before.sprint.applied) $true 'Native player movement path executes'
    Assert-Equal ($a.sprint.ap -lt $before.sprint.ap) $true 'Sprint drains actual AP'
    Send-XR 'stick l 0 .80'
    Start-Sleep -Milliseconds 300
    Assert-Equal (Get-Addon).sprint.active $false 'Easing off ends sprint'
} finally { Send-XR 'stick l 0 0' }
Assert-Equal (Get-Native 'player.GetAV SpeedMult') $normal 'SpeedMult remains unchanged'
if ($Showcase) { return }
. "$PSScriptRoot/filthy-feature-ui-helpers.ps1"
Send-XR 'input clear'
Open-General
Row 'Sprint'
Assert-Equal (Page).title 'SPRINT' 'Native projected Pip-Boy opens Sprint'
$beforeCost=(Get-Addon).sprint.apPerSecond
Row 'AP drain'
Button 7118
Assert-Equal ((Get-Addon).sprint.apPerSecond -ne $beforeCost) $true 'AP cost adjusts in settings'
Button 7117
Assert-Equal (Get-Addon).sprint.apPerSecond $beforeCost 'AP cost restored'
Row 'Sprint enabled'
Assert-Equal (Get-Addon).sprint.enabled $false 'Sprint can be disabled in settings'
Row 'Sprint enabled'
Assert-Equal (Get-Addon).sprint.enabled $true 'Sprint re-enabled'
Save-Eyes 'sprint-runtime'
