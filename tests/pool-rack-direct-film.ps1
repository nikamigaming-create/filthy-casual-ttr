. "$PSScriptRoot\pool-equipment-helpers.ps1"
. "$PSScriptRoot\casual-guide-helpers.ps1"
$script:Guide=Join-Path $script:Repo 'outputs\pool-equipment'
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\Filthy Casual Pool - Equipment Development\NVSE\Plugins\FilthyCasualPool.dll'
Send-XR @('grip l 0','grip r 0','trigger l 0','trigger r 0');if((Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') -eq 1){Send-XR @('btn b press 180')};Start-Sleep -Milliseconds 500;Ensure-PoolGameplay
Start-Sleep -Milliseconds 600
Send-Game @('player.SetPos X 382','player.SetPos Y -420','player.SetPos Z 3457')|Out-Null
Send-XR @('head to 0 .9 -.10 0 -30 0 700','hand r to grip .18 .4 -.20 0 40 0 700','hand l to grip -.20 .25 -.10 0 35 0 700')
Start-Sleep -Milliseconds 1000
Face-PoolItem 4
$e=Get-PoolEquipment;Pool-Look $e.items[4].tracking 800
Get-Addon|Out-Null
$aim=(& python "$PSScriptRoot\pool-equipment-pose.py" aim --item 4 --hand R --local-point -11 0 2 --max-angle 35)|ConvertFrom-Json
$target=$aim.target_tracking
$script:events.Clear();Start-Take 'rack-direct-pickup' 35
try {
 Mark 'Pick up the rack'
 for($i=0;$i -lt 12;$i++){
  $e=Get-PoolEquipment;$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
  $d=@(0.,0.,0.);$n=0.
  for($j=0;$j -lt 3;$j++){$d[$j]=$target[$j]-$e.palms[1][$j];$n+=$d[$j]*$d[$j]}
  $n=[Math]::Sqrt($n);Write-Output "Rack palm gap $n";if($n -lt .025){break}
  $gain=[Math]::Min(.8,.09/[Math]::Max($n,.0001));$p=$s.handR.pos
  Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} 0 65 0 450" -f ($p[0]+$gain*$d[0]),($p[1]+$gain*$d[1]),($p[2]+$gain*$d[2])));Start-Sleep -Milliseconds 560
 }
 Save-Eyes 'pool-rack-bar-before-grip'
 Assert-Equal ($n -lt .04) $true 'Native hand reaches the solid rack bar'
 Send-XR @('grip r 1');Start-Sleep -Milliseconds 700
 $e=Get-PoolEquipment;Get-Addon|ConvertTo-Json -Depth 15|Set-Content "$script:Repo\work\pool-equipment\rack-direct-addon.json"
 Assert-Equal $e.items[4].held 2 'Normal direct grip picks up the rack by its solid bar'
 Mark 'A real held rack'
 $s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json;$p=$s.handR.pos
 Send-XR @(("hand r curve grip {0:F5} {1:F5} {2:F5} 0 60 8 1000 .02 .02 0" -f $p[0],($p[1]+.15),($p[2]+.08)));Start-Sleep -Seconds 3
 Mark 'Release it back into the room'
 Send-XR @('grip r 0');Start-Sleep -Seconds 3
 Assert-Equal (Get-PoolEquipment).items[4].held 0 'Normal release drops the same rack'
 Finish-Take
}finally{Stop-Take}

