$ErrorActionPreference='Stop'
& "$PSScriptRoot\dialogue-name-layout.ps1"
& "$PSScriptRoot\pool-smoke.ps1"
. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('input clear','head pose 0 1.1 0 0 0 0')
Send-Game @('load SC_QA_fixture')|Out-Null;Start-Sleep -Seconds 5
if((Get-Addon).menu){Send-XR @('btn a press 180');Start-Sleep -Milliseconds 400}
Park-Hands
Send-Game @('player.AddItem 00004353 1','sc_weapons')|Out-Null;Start-Sleep -Milliseconds 350
Send-Game @('sc_pick 00004353')|Out-Null;Start-Sleep -Seconds 1
Assert-Equal (Get-Addon).weaponHand 1 'Native scoped rifle equipped on 1.1'
foreach($z in '-0.5','-0.16','-0.02'){
 Send-XR @("hand r to grip .032 .93 $z 0 55 0 600");Start-Sleep -Milliseconds 900
 Save-Eyes ("ttr11-scope-"+$z.Replace('.','p'))
}
$a=Get-Addon
Assert-Equal $a.scopeSurfaceFailures 0 'No native scope backbuffer restoration errors'
Write-Output ($a|Select-Object nativeScopeFrames,scopeSurfaceAttempts,scopeSurfaceRestored,scopeSurfaceFailures|ConvertTo-Json -Compress)
