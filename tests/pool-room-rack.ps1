. "$PSScriptRoot\pool-equipment-helpers.ps1"
$report=[ordered]@{pass=$false;pid=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid;samples=@();error=$null}
try {
 Load-PoolEquipment
 foreach($name in @('RoomDecor','EquipmentInit','EquipmentPlace0','EquipmentPlace1','EquipmentPlace2','EquipmentPlace3','EquipmentPlace4','ClearTable')){
  Assert-Equal ((Get-Native ('CompileScript "FilthyCasualPool/'+$name+'.txt"')) -ne 0) $true "$name compiles"|Out-Host
 }
 Start-Sleep -Seconds 2
 $storage=[ordered]@{}
 foreach($expr in @('GetDisabled','GetPos X','GetPos Y','GetPos Z','GetScale','GetCollProp (sv_Construct "%e") 8')){
  $storage[$expr]=Get-Native ('Call ({ref item} => item.'+$expr+') (GetFormFromMod "Filthy Casual Pool Equipment.esp" "916")')
 }
 Assert-Equal ($storage['GetDisabled'] -eq 0 -and [Math]::Abs($storage['GetPos X']-485) -lt .1 -and [Math]::Abs($storage['GetPos Y']+100) -lt .1 -and [Math]::Abs($storage['GetPos Z']-3460) -lt .1) $true 'Fixed rack exists at its authored saloon position'|Out-Host
 $storage|ConvertTo-Json|Set-Content "$script:Repo\work\pool-equipment\storage-reference.json"
 $e=Get-PoolEquipment
 Assert-Equal @($e.items|Where-Object valid).Count 24 'All physical pool equipment loads in the saloon'|Out-Host
 foreach($ref in @('00107D75','00107D76','00107D77','00107D78','00107D79','00107D7A')){
  Assert-Equal (Get-Native ('Call ({ref item} => item.GetDisabled) (StringToRef "'+$ref+'")')) 1 "Authored duplicate $ref replaced before match start"|Out-Host
 }
 Send-Game @('player.SetPos X 380','player.SetPos Y -100','player.SetPos Z 3457','CloseAllMenus','player.SetWeaponOut 0')|Out-Null
 Start-Sleep -Seconds 1
 Face-PoolItem 0
 $e=Get-PoolEquipment;$center=@($e.items[1].tracking[0],($e.items[1].tracking[1]-.65),$e.items[1].tracking[2])
 Pool-Look $center 700|Out-Null
 Save-Eyes 'pool-wall-rack-startup'|Out-Host
 $first=Get-PoolEquipment
 for($n=0;$n -lt 30;$n++){
  Start-Sleep -Milliseconds 200;$e=Get-PoolEquipment;$report.samples+=,$e
  foreach($item in $e.items){if(!$item.valid -or $item.world[2] -lt 3450 -or $item.world[2] -gt 3700){throw 'Equipment left the playable room at startup'}}
 }
 $maxDrift=0.
 for($i=0;$i -lt 4;$i++){
  $v=$e.items[$i];$d=0.;for($j=0;$j -lt 3;$j++){$d+=[Math]::Pow($v.world[$j]-$first.items[$i].world[$j],2)}
  $maxDrift=[Math]::Max($maxDrift,[Math]::Sqrt($d))
  Assert-Equal ($v.world[0] -gt 475 -and $v.world[0] -lt 497 -and $v.world[1] -gt -124 -and $v.world[1] -lt -76) $true "Cue $i remains in its wall rack"|Out-Host
 }
 $report.maxRestCueDrift=$maxDrift
 Assert-Equal ($maxDrift -lt 3) $true 'Stored cues settle without flying or falling out'|Out-Host
 for($run=0;$run -lt 2;$run++){
  Send-Game @('player.SetPos X 315','player.SetPos Y -170','player.SetPos Z 3457','PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" 1')|Out-Null
  Start-Sleep -Seconds 3
  Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 1 "Practice start $run uses the single playable set"|Out-Host
  $e=Get-PoolEquipment
  Assert-Equal @($e.items[8..23]|Where-Object {$_.world[2] -ge 3500 -and $_.world[2] -le 3530}).Count 16 'All sixteen playable balls stay on the table'|Out-Host
  Pool-Look $e.items[8].tracking 600|Out-Null
  Save-Eyes "pool-single-ball-set-$run"|Out-Host
  Send-XR @('btn b press 200');Start-Sleep -Seconds 1
  Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 'Native pool cancel finishes normally'|Out-Host
 }
 Send-Game @('player.SetPos X 380','player.SetPos Y -100','player.SetPos Z 3457')|Out-Null
 Start-Sleep -Seconds 1
 Send-XR @('grip r 0','hand r to grip .2 .65 -.35 0 35 0 500');Start-Sleep -Milliseconds 650
 Face-PoolItem 0
 $e=Get-PoolEquipment;Pool-Look $e.items[0].tracking 600|Out-Null
 for($n=0;$n -lt 6;$n++){
  Get-Addon|Out-Null
  $p=(& python "$PSScriptRoot\pool-equipment-pose.py" aim --item 0 --hand R --local-point -52 0 2.8 --max-angle 45)|ConvertFrom-Json
  if($LASTEXITCODE -ne 0){throw 'Native rack cue aim failed'}
  $angles=$p.target_ypr
  Send-XR @(("hand r to grip .2 .65 -.35 {0:F4} {1:F4} {2:F4} 450" -f $angles[0],$angles[1],$angles[2]))
  Start-Sleep -Milliseconds 550
 }
 Send-XR @('grip r 1');Start-Sleep -Milliseconds 450
 $a=Get-Addon;$e=Get-PoolEquipment;$wanted=@($e.items[0..3]|ForEach-Object {[uint32]$_.ref})
 Assert-Equal ($wanted -contains [uint32]$e.gloves[1].candidate) $true 'Native gravity glove selects a stored cue'|Out-Host
 $s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json;$f=$e.gloves[1].forward
 Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 70" -f ($s.handR.pos[0]-.10*$f[0]),($s.handR.pos[1]-.10*$f[1]),($s.handR.pos[2]-.10*$f[2]),$angles[0],$angles[1],$angles[2]))
 for($n=0;$n -lt 35;$n++){Start-Sleep -Milliseconds 150;$e=Get-PoolEquipment;$caught=@($e.items[0..3]|Where-Object {($_.held -band 2) -ne 0});if($caught.Count){break}}
 Assert-Equal $caught.Count 1 'Stored cue reaches the hand through normal gravity pickup'|Out-Host
 $report.heldCue=$caught[0].ref
 Save-Eyes 'pool-wall-rack-cue-held'|Out-Host
 Send-XR @('grip r 0');Start-Sleep -Seconds 2
 Assert-Equal @((Get-PoolEquipment).items[0..3]|Where-Object held).Count 0 'Cue releases normally outside the rack'|Out-Host
 $report.pass=$true
} catch {$report.error=$_.Exception.Message;throw}
finally {$report|ConvertTo-Json -Depth 14|Set-Content "$script:Repo\work\pool-equipment\room-rack-acceptance.json"}
