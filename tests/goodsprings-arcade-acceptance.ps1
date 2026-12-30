. "$PSScriptRoot/runtime-helpers.ps1"
$failures=@()
# Create a dedicated player save before spawning any course fixtures.
Send-XR @('input clear','profile touch','head pose 0 1.1 0 0 0 0')
Start-Sleep -Seconds 10
Send-Game 'load FC_TTR_Cars_Goodsprings'|Out-Null
Start-Sleep -Seconds 7
Send-Game 'CloseAllMenus'|Out-Null
Start-Sleep -Seconds 1
Assert-Equal (Get-Native 'GetNumLoadedMods') 23 'Vehicle save uses only TTR, Filthy and cars'
Assert-Equal (Get-Native 'IsModLoaded "EnclaveCommanderNV.esm"') 0 'Enclave Commander absent during save creation'
Assert-Equal (Get-Native 'player.IsInInterior') 0 'Start is outdoors'
Assert-Equal ((Get-Native 'player.GetAV InventoryWeight') -lt (Get-Native 'player.GetAV CarryWeight')) $true 'Start is below carry capacity'
$car=Get-Native 'player.PlaceAtMe (GetFormFromMod "UmDrivingVIIIb.esp" "00E6BC") 1 450 0'
$id='{0:X8}' -f [int]$car
Start-Sleep -Seconds 2
Get-Native ('Call (CompileScript "FCVehicleTest.txt") "'+$id+'" 3')|Out-Null
Send-Game 'save FC_Arcade_Goodsprings'|Out-Null
Start-Sleep -Seconds 3
Send-Game 'load FC_Arcade_Goodsprings'|Out-Null
Start-Sleep -Seconds 6
Send-Game 'CloseAllMenus'|Out-Null
Assert-Equal (Get-Native ('IsFormValid (StringToRef "'+$id+'")')) 1 'Parked Roadster survived a reload'
foreach($case in 'roadster-ramp-and-impact','sprint-runtime'){
 try { & (Join-Path $PSScriptRoot ($case+'.ps1')) }
 catch { $failures+=$case; Write-Output ("FAILED {0}: {1}" -f $case,$_.Exception.Message) }
}
if($failures){throw ("Failed outdoor checks: "+($failures -join ', '))}
