. "$PSScriptRoot\runtime-helpers.ps1"
. "$PSScriptRoot\casual-guide-helpers.ps1"
. "$PSScriptRoot\showcase-navigation.ps1"
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\Filthy Casual Settlements - QA\NVSE\Plugins\SeatedControls.dll'
$manifest=Get-Content "$script:Repo\work\base-native-verified.json" -Raw|ConvertFrom-Json
function Take($name){$script:events=[Collections.Generic.List[object]]::new();Start-Take $name 180}
function Position($x,$y){$z=Get-Native "GetTerrainHeight $x $y";Send-Game @("player.SetPos X $x","player.SetPos Y $y","player.SetPos Z $($z+12)",'player.SetAngle Z 0')|Out-Null;Send-XR 'head pose 0 1.1 0 0 -5 0';Park-Hands;Start-Sleep -Seconds 2}
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 0 0','btn a press 150')
Send-Game 'load FC_Base_Native_Verified'|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 6 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 140';Start-Sleep -Milliseconds 350}
Send-Game @('set GameHour to 11','player.SetWeaponOut 0')|Out-Null;Park-Hands
$well=Get-Native 'Call (CompileScript "FCSettlementFind.txt") aaaSettlementWaterWell'
if(!$well){throw 'Native water supply reference missing'}
$wellHex='{0:X8}' -f [int]$well
$z=Get-Native 'GetTerrainHeight -53700 -76900'
Get-Native ('Call (CompileScript "FCReadyPlaceStatic.txt") (StringToRef "'+$wellHex+'") (-53700) (-76900) ('+$z+') (180)')|Out-Null
Send-Game 'save FC_Base_Clear_Access'|Out-Null;Start-Sleep -Seconds 2
$manifest.save='FC_Base_Clear_Access'
$manifest.buildings+=@{base='aaaSettlementWaterWell';ref=$wellHex;x=-53700;y=-76900;z=$z;yaw=180}
$manifest|ConvertTo-Json -Depth 12|Set-Content "$script:Repo\work\base-clear-access.json"
Assert-Equal ((Get-Native 'player.GetAV InventoryWeight') -lt (Get-Native 'player.GetAV CarryWeight')) $true 'Showcase save leaves room in the player inventory'
Position -55150 -78250
Face -55800 -77900 5550 1600|Out-Null;Start-Sleep -Seconds 2
Take 'current-base-courtyard'
try {
 Mark 'Headquarters and real doorway';Start-Sleep -Seconds 3
 Walk -55150 -77900 -55800 -77900 5500 12;Start-Sleep -Seconds 2
 Face -56000 -76600 5400 2500|Out-Null;Start-Sleep -Seconds 4;Mark 'Barracks and guard post'
 Walk -55000 -77550 -54700 -76500 5500 14;Start-Sleep -Seconds 3
 Face -53900 -77000 5400 2200|Out-Null;Start-Sleep -Seconds 3;Mark 'Native supplies and separate storage lockers'
 Walk -54400 -77550 -54000 -77550 5375 15;Start-Sleep -Seconds 3
 Face -54000 -78100 5400 1800|Out-Null;Start-Sleep -Seconds 4
 Face -54900 -79000 5420 2400|Out-Null;Start-Sleep -Seconds 4;Mark 'Market and workshop courtyard'
 Save-Eyes 'current-base-courtyard'|Out-Null;Finish-Take
}finally{Stop-Take}
# Establish each row before recording. Every visible movement within a take is
# native locomotion; no teleports or time compression are presented as driving.
$rowIndex=0
foreach($rowY in -80000,-79050,-78100,-77150){
 $cars=@($manifest.vehicles|Where-Object {$_.y -eq $rowY}|Sort-Object x)
 Position ($cars[0].x-300) ($rowY-430)
 Face $cars[0].x $rowY ($cars[0].z+110) 1200|Out-Null;Start-Sleep -Seconds 2
 Take ("current-fleet-row-$rowIndex")
 try {
  foreach($v in $cars){
   Mark ($v.name+' '+$v.id)
   Walk ($v.x-180) ($rowY-430) $v.x $rowY ($v.z+110) 16
   Start-Sleep -Milliseconds 1800
   Save-Eyes ('current-exterior-'+$v.id)|Out-Null
  }
  Finish-Take
 }finally{Stop-Take}
 $rowIndex++
}
# Roadster is parked beside the courtyard, outside the four fleet rows.
Position -54870 -78400
Face -54500 -78200 5490 1500|Out-Null;Start-Sleep -Seconds 2
Take 'current-roadster-exterior'
try {Mark 'Roadster beside the base';Walk -54830 -78200 -54500 -78200 5490 12;Start-Sleep -Seconds 3;Face -53200 -75200 5550 3000|Out-Null;Start-Sleep -Seconds 4;Finish-Take}finally{Stop-Take}
