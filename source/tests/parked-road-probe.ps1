. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('spectator off','input clear','btn a press 150')
Send-Game 'load FC_Base_Grounded_Fleet'|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 6 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 140';Start-Sleep -Milliseconds 350}
Park-Hands
$manifest=Get-Content "$script:Repo\work\base-grounded-fleet.json" -Raw|ConvertFrom-Json
$results=@()
foreach($id in '00EC79','00E6BC','00D80D'){
 $v=$manifest.vehicles|Where-Object id -eq $id;$target='(StringToRef "'+$v.ref+'")'
 $node=if($id -eq '00E6BC'){'Bip01 HandLeft'}else{'FCRoadWheel0'}
 $radius=if($id -eq '00E6BC'){27.11194}else{0}
 $row=@{id=$id;stages=@()}
 foreach($stage in 'before','sync','lower'){
  if($stage -ne 'before'){
   $z=$v.z;if($stage -eq 'lower'){$z-=25}
   Get-Native ('Call (CompileScript "FCVehicleZ.txt") '+$target+' '+$z)|Out-Null;Start-Sleep -Seconds 1
  }
  $p=@();for($j=0;$j -lt 3;$j++){$p+=Get-Native ('Call (CompileScript "FCVehicleNode.txt") '+$target+' "'+$node+'" '+$j)}
  if($radius -eq 0){$r=@();for($j=0;$j -lt 3;$j++){$r+=Get-Native ('Call (CompileScript "FCVehicleNode.txt") '+$target+' "FCRoadRadius0" '+$j)};$radius=[Math]::Sqrt([Math]::Pow($p[0]-$r[0],2)+[Math]::Pow($p[1]-$r[1],2)+[Math]::Pow($p[2]-$r[2],2))}
  $bottom=$p[2]-$radius;$floor=$bottom-300;$cast=Get-Native ("GetP2PRayCastRange {0} {1} {2} {0} {1} {3} 6" -f $p[0],$p[1],($bottom-2),$floor)
  $row.stages+=@{stage=$stage;wheel=$p;radius=$radius;bottom=$bottom;road=($floor+$cast);gap=(300-$cast);refZ=(Get-Native ('Call (CompileScript "FCSettlementValue.txt") '+$target+' 2'));terrain=(Get-Native ("GetTerrainHeight {0} {1}" -f $v.x,$v.y))}
 }
 $results+=$row
}
$results|ConvertTo-Json -Depth 8|Set-Content "$script:Repo\work\parked-road-probe.json"
$results|ConvertTo-Json -Depth 8
