# One process, the play profile and the same temporal renderer used by Virtual Desktop.
param([switch]$Temporal)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/runtime-helpers.ps1"
& "$PSScriptRoot/goodsprings-wrist-projection.ps1"
& "$PSScriptRoot/flashlight-reach.ps1"
& "$PSScriptRoot/flashlight-materials.ps1" -Temporal:$Temporal
Write-Output 'PASS integrated flashlight checks'
