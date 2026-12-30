. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('spectator off','capture off','pace free 60','input clear','head pose 0 1.1 0 0 0 0','btn a press 150')
Send-Game 'load FC_Base_Grounded_Fleet'|Out-Null
Start-Sleep -Seconds 8
for($i=0;$i -lt 6 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 140';Start-Sleep -Milliseconds 350}
Park-Hands
$z=Get-Native 'GetTerrainHeight -53350 -80900'
Send-Game @('set GameHour to 22','player.SetGhost 0','player.SetWeaponOut 0','player.SetPos X -53350','player.SetPos Y -80900',('player.SetPos Z '+($z+10)),'player.SetAngle Z 325')|Out-Null
Start-Sleep -Seconds 3
Assert-Equal (Get-Native 'player.GetDead') 0 'Night player alive'
$w=Get-Native 'player.GetAV InventoryWeight';$c=Get-Native 'player.GetAV CarryWeight'
Assert-Equal ($w -lt $c) $true "Night player unencumbered: $w/$c"
Assert-Equal ((Get-Native 'PVHGeneralQuest.VertibirdHealth') -ge 749) $true 'Night Vertibird repaired'
foreach($v in @('fECP','f5mm','f127mm','f25mm','fMissiles','fMiniNukes')){Assert-Equal ((Get-Native ('PVHAmmoCrateREF.'+$v)) -ge 10000) $true ('Night aircraft stock: '+$v)}
$m=Get-Content "$script:Repo\work\base-grounded-fleet.json" -Raw|ConvertFrom-Json
foreach($car in $m.vehicles){
 Assert-Equal ((Get-Native ('Call (CompileScript "FCReadyRead.txt") (StringToRef "'+$car.ref+'") 4 Player')) -gt 0) $true ('Night vehicle alive: '+$car.name)
 Assert-Equal ((Get-Native ('Call (CompileScript "FCReadyRead.txt") (StringToRef "'+$car.ref+'") 0 (GetFormFromMod "UmDrivingVIIIb.esp" "000AE0")')) -gt 0) $true ('Night vehicle fuel: '+$car.name)
}
Send-Game 'save FC_Night_Fleet_Test_20261114'|Out-Null
Start-Sleep -Seconds 3
Send-Game 'load FC_Night_Fleet_Test_20261114'|Out-Null
Start-Sleep -Seconds 7
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 140';Start-Sleep -Milliseconds 350}
Assert-Equal ((Get-Native 'GameHour') -ge 22) $true 'Night time survives reload'
Assert-Equal (Get-Native 'player.GetDead') 0 'Night save reloads alive'
Save-Eyes 'night-fleet-ready'|Out-Host
Write-Output 'PASS night fleet save saved and reloaded; original saves retained.'
