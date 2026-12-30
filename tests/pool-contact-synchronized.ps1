. "$PSScriptRoot\pool-equipment-helpers.ps1"
. "$PSScriptRoot\casual-guide-helpers.ps1"
$script:Guide=Join-Path $script:Repo 'outputs\pool-equipment';$script:CaptureAddonPath='D:\TTWVR\MO2\mods\Filthy Casual Pool - Equipment Development\NVSE\Plugins\FilthyCasualPool.dll'
$trace=Start-Process python.exe -ArgumentList @("D:\code\ttwvr-seated-controls\tests\pool-render-contact-trace.py","--seconds","20","--hz","60","--out","D:\code\ttwvr-seated-controls\evidence\pool-contact-synchronized.json") -WindowStyle Hidden -PassThru
Start-Sleep -Milliseconds 500
$script:events.Clear();Start-Take 'player-contact-synchronized' 20
try{
 Mark 'Address the cue ball'
 Get-PoolEquipment|ConvertTo-Json -Depth 15|Set-Content "$script:Repo\work\pool-equipment\sync-before.json"
 Get-Addon|ConvertTo-Json -Depth 20|Set-Content "$script:Repo\work\pool-equipment\sync-addon.json"
 Copy-Item "$script:Session\state.json" "$script:Repo\work\pool-equipment\sync-state.json"
 Save-Eyes 'pool-synchronized-address'
 Get-PoolEquipment|ConvertTo-Json -Depth 15|Set-Content "$script:Repo\work\pool-equipment\sync-after.json"
 Start-Sleep -Seconds 2
 $before=(Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json).shots
 $e=Get-PoolEquipment;$axis=$e.items[0].axis;$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json;$p=$s.handR.pos;$r=$s.handR.ypr
 Mark 'Controlled forward stroke'
 Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 500" -f ($p[0]+.18*$axis[0]),($p[1]+.18*$axis[1]),($p[2]+.18*$axis[2]),$r[0],$r[1],$r[2]))
 Start-Sleep -Seconds 4
 $m=Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json
 $m|ConvertTo-Json -Depth 12|Set-Content "$script:Repo\work\pool-equipment\sync-result.json"
 Write-Output "Shot before $before after $($m.shots)"
 Finish-Take
}finally{Stop-Take}
if(!$trace.WaitForExit(10000)){throw 'Bounded contact trace did not exit'}

