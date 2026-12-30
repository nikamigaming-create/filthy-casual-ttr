. "$PSScriptRoot\runtime-helpers.ps1"
function Pose([double]$HeadYaw,[double]$HeadPitch,[double]$HandYaw,[double]$HandPitch){
    Send-XR @("head to 0 1.11 0 $HeadYaw $HeadPitch 0 520","hand l to grip -.15 1.04 -.45 $HandYaw $HandPitch 0 580","hand r to grip .24 .72 -.18 0 0 0 580")
    Start-Sleep -Milliseconds 780
}
function Capture([string]$Name){
    Save-Eyes "rc18-surfaces-$Name" | Out-Host
    $state=Get-Addon
    $light=$state.wristLight
    Write-Output "$Name origin=[$($light.origin -join ',')] aim=[$($light.direction -join ',')] hit=$($light.hit) at=[$($light.target -join ',')] draws=$($light.projectedDraws) bad=$($light.projectedFailures) maps=$($state.lampShadow.maps) nativeMeshDetached=$($light.stockBeamDetached)"
}
function Lamp([int]$Enabled) {
    Send-Game "TogglePipBoyLight $Enabled" | Out-Null
    Start-Sleep -Milliseconds 650
}
Send-XR @('spectator off','capture off','input clear','profile touch','head valid on','head pose 0 1.11 0 0 -6 0')
Send-Game 'load FC_RC18_Clean_Goodsprings' | Out-Null
Start-Sleep -Seconds 8
for($i=0;$i -lt 10 -and (Get-Native 'GetActiveMenuMode') -eq 1001;++$i){Send-Game 'MenuTapKey 28'|Out-Null; Start-Sleep -Milliseconds 450}
Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'The clean save loads for the exterior test'
Send-Game @('player.SetWeaponOut 0','cow WastelandNV 6 -23') | Out-Null
Start-Sleep -Seconds 7
Assert-Equal (Get-Native 'player.GetParentWorldspace') 0x000DA726 'Loaded the Mojave worldspace'
Send-Game @('player.SetPosEx 26665 -93710 7510','player.SetAngle Z 0','set GameHour to 23') | Out-Null
Start-Sleep -Milliseconds 1000
Write-Output ('Bridge player location: ' + (Get-Native 'player.GetPos X') + ',' + (Get-Native 'player.GetPos Y') + ',' + (Get-Native 'player.GetPos Z'))
Assert-Equal ((Get-Native 'player.GetPos X') -gt 26000) $true 'Standing on the original broken highway bridge north of Camp Searchlight'
Pose -3 -3 -34 46
Lamp 0
Capture 'cross-braced-dark'
Lamp 1
Capture 'cross-braced-lit'
Pose -20 -4 -34 46
Capture 'cross-braced-turn'
Pose 15 -7 -40 43
Capture 'cross-braced-sweep'
$lit=Get-Addon
Assert-Equal $lit.wristLight.stockBeamDetached $true 'The stock beam mesh is out of the cross-braced railing pass'
Assert-Equal $lit.wristLight.projectedFailures 0 'No projected-pass failures on the cross-braced railing'
Assert-Equal $lit.wristLight.fillActive 0 'The cross-braced railing uses the shader alone'
Assert-Equal ($lit.lampShadow.maps -gt 0) $true 'Native-world lamp shadow maps are active'
Lamp 0
