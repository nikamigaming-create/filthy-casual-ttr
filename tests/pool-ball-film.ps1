. "$PSScriptRoot\pool-equipment-helpers.ps1"
. "$PSScriptRoot\casual-guide-helpers.ps1"
$defs=Get-Content "$PSScriptRoot\pool-props-acceptance.ps1" -Raw;$defs=($defs -split '(?m)^try \{',2)[0];$defs=$defs.Replace('$PSScriptRoot',$PSScriptRoot);Invoke-Expression $defs
$script:Guide=Join-Path $script:Repo 'outputs\pool-equipment';$script:CaptureAddonPath='D:\TTWVR\MO2\mods\Filthy Casual Pool - Equipment Development\NVSE\Plugins\FilthyCasualPool.dll'
Send-Game @('player.SetPos X 208','player.SetPos Y -305','player.SetPos Z 3457','PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" 1')|Out-Null
Send-XR @('head to 0 1.1 0 0 -30 0 700');Park-Hands;Start-Sleep -Seconds 2
Face-PoolItem 8
$before=Get-PoolEquipment
$script:events.Clear();Start-Take 'ball-pickup-placement' 45
try{
 Mark 'Handle the cue ball'
 $ball=Catch-Prop 8 @(8) 'Cue ball'
 Assert-Equal (Read-PropMotion $before.items[8].ref) 2 'Native held ball has dynamic physics'
 Start-Sleep -Seconds 2
 $e=Get-PoolEquipment;Pool-Look $e.items[8].tracking 700
 Mark 'Place it back on the cloth'
 # The near, open cloth is within reach; use the same world/tracking rigid fit as the equipment.
 $e=Get-PoolEquipment;$w=$e.items[8].world;$targetWorld=@(208.,-253.,3518.)
 # Derive desired tracking point from native world-axis basis fitted by the established helper.
 $map=(& python "$PSScriptRoot\pool-equipment-pose.py" aim --item 8 --hand R --max-angle 30)|ConvertFrom-Json
 $dest=$before.items[8].tracking.Clone()
 $t=Get-Content "$script:Session\pool-tracking.json" -Raw|ConvertFrom-Json;$axis=$t.forward
 for($j=0;$j -lt 3;$j++){$dest[$j]-=.44*$axis[$j]};$dest[1]+=.06
 for($n=0;$n -lt 12;$n++){
  $e=Get-PoolEquipment;$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
  $d=@(0.,0.,0.);$len=0.;for($j=0;$j -lt 3;$j++){$d[$j]=$dest[$j]-$e.items[8].tracking[$j];$len+=$d[$j]*$d[$j]};$len=[Math]::Sqrt($len)
  if($len -lt .025){break};$g=[Math]::Min(.7,.1/[Math]::Max($len,.0001));$p=$s.handR.pos;$r=$s.handR.ypr
  Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 450" -f ($p[0]+$d[0]*$g),($p[1]+$d[1]*$g),($p[2]+$d[2]*$g),$r[0],$r[1],$r[2]));Start-Sleep -Milliseconds 550
 }
 Assert-Equal ($len -lt .04) $true 'The held ball reaches the near cloth'
 Drop-Prop 8 'Cue ball';Start-Sleep -Seconds 3
 $after=Get-PoolEquipment
 Assert-Equal ($after.placements -gt $before.placements) $true 'Rules accept the physically placed ball'
 Finish-Take
}finally{Stop-Take}

