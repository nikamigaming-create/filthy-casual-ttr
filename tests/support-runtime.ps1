. "$PSScriptRoot\runtime-helpers.ps1"
$support='D:\SteamLibrary\steamapps\common\Fallout New Vegas\FilthyCasuals-Support.log'
Send-XR @('capture off','pace free 60','input clear','profile touch','head pose 0 1.65 0 0 0 0')
Send-Game 'load SC_QA_fixture' | Out-Null
Start-Sleep -Seconds 6
Send-Game 'sc_state' | Out-Null
Start-Sleep -Seconds 3
if($env:FC_SUPPORT_QA_ENABLED -eq '0'){
 $a=Get-Addon
 Assert-Equal ($a.pid -gt 0) $true 'Core remains responsive with diagnostics disabled'
 return
}
if(!(Test-Path -LiteralPath $support)){throw 'Support log missing'}
$text=Get-Content -LiteralPath $support -Raw
foreach($token in 'Filthy Casuals support capture self-check','XR_LOADER_DEBUG=all','SeatedControls.log','[nvse.log]','[nvse_loader.log]','[nvse_steam_loader.log]','SeatedInput.dll','GESTURE XR layer instance=','XR / process stdout+stderr'){
 Assert-Equal ($text.Contains($token)) $true ("Single support log includes: $token")
}
Assert-Equal ($text -match 'Loaded module: .*FilthyCasual(Vehicles|Pool|Settlements|Enclave)\.dll') $false 'Optional addon DLLs absent from test'
Assert-Equal ($text -match 'RuntimeInterface::LoadRuntime|xrCreateInstance|LoaderInstance|ManifestFile') $true 'Real OpenXR loader diagnostics captured'
$a=Get-Addon
Assert-Equal ($a.pid -gt 0) $true 'Core remains responsive with diagnostics enabled'
Copy-Item -LiteralPath $support -Destination "$script:Repo\evidence\support-current.log" -Force
Write-Output ('Support log size: '+(Get-Item -LiteralPath $support).Length)
