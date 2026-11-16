. "$PSScriptRoot\pool-equipment-helpers.ps1"
$check=Get-Content "$PSScriptRoot\pool-equip-check.ps1" -Raw
$end=$check.IndexOf("Send-XR @('hand r to grip .08")
Invoke-Expression ($check.Substring(0,$end).Replace('$PSScriptRoot',$PSScriptRoot))
Send-XR @('input clear','btn b press 180');Start-Sleep -Milliseconds 500
Send-Game @('PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" 3')|Out-Null
Start-Sleep -Seconds 3
$e=Get-PoolEquipment;$cue=$e.items[8].world;$rack=$e.items[9].world
$dx=$rack[0]-$cue[0];$dy=$rack[1]-$cue[1];$len=[Math]::Sqrt($dx*$dx+$dy*$dy)
Send-Game @(("player.SetPos X {0:F4}" -f ($cue[0]-$dx/$len*105)),("player.SetPos Y {0:F4}" -f ($cue[1]-$dy/$len*105)), 'player.SetAngle Z 0')|Out-Null
Send-XR @('input clear','head to 0 1.2 0 0 -18 0 700','hand r to grip .24 .62 -.26 0 -25 0 700','hand l to grip -.24 .62 -.26 0 20 0 700');Start-Sleep -Milliseconds 1000
Face-PoolItem 9
$e=Get-PoolEquipment;$mid=@(0.,0.,0.);for($j=0;$j -lt 3;$j++){$mid[$j]=($e.items[8].tracking[$j]+$e.items[9].tracking[$j])*.5}
Pool-Look $mid 900
Start-Sleep -Milliseconds 800
if((Get-Native 'MenuMode') -ne 0){Send-Game @('CloseAllMenus')|Out-Null;Start-Sleep -Milliseconds 1500}
Assert-Equal (Get-Native 'MenuMode') 0 'Frontal stance is in native gameplay'
Save-Eyes 'pool-vats-front-stance'|Out-Host
Send-XR @('trigger r 0');Start-Sleep -Milliseconds 1000
Send-XR @('trigger r .70');Start-Sleep -Seconds 2
Save-Eyes 'pool-vats-highlight'|Out-Host
Get-Content "$script:Session\pool-planner.json"|Out-Host
Send-XR @('btn x press 180');Start-Sleep -Seconds 5
Save-Eyes 'pool-vats-target'|Out-Host
Get-Content "$script:Session\pool-planner.json"|Out-Host
Start-Sleep -Seconds 10
