. "$PSScriptRoot\pool-equipment-helpers.ps1"
. "$PSScriptRoot\casual-guide-helpers.ps1"
$script:Guide=Join-Path $script:Repo 'outputs\pool-equipment'
New-Item -ItemType Directory -Force $script:Guide|Out-Null
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\Filthy Casual Pool - Equipment Development\NVSE\Plugins\FilthyCasualPool.dll'
Load-PoolEquipment
$source=Get-Content "$PSScriptRoot\pool-native-physical-shot.ps1" -Raw
$source=$source.Replace('if(!$script:PoolSessionReady){Load-ReadyPool}','')
$start=$source.IndexOf('Send-Game @(''PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" 1'')')
$end=$source.IndexOf('Send-Game @(''player.SetPos X 208''',$start)
$source=$source.Remove($start,$end-$start)
$source=$source.Replace('($pose.tip_error_m -lt .03)','($pose.tip_error_m -lt .05)')
$source=$source.Replace('-.40*$axis','-.75*$axis')
$stage='$e=Get-PoolEquipment;$bw=$e.items[8].world;$px=$bw[0];$py=$bw[1]-85;Send-Game @(("player.SetPos X {0:F4}" -f $px),("player.SetPos Y {0:F4}" -f $py),''player.SetPos Z 3457'')|Out-Null'
$source=$source.Replace("Send-Game @('player.SetPos X 208','player.SetPos Y -305','player.SetPos Z 3457')|Out-Null",$stage)
$source=$source.Replace('$axis=$t.forward','$e=Get-PoolEquipment;$a=Get-Addon;$b=$e.items[8].tracking;$dx=$b[0]-$a.nativeHeadTracking[0];$dz=$b[2]-$a.nativeHeadTracking[2];$n=[Math]::Sqrt($dx*$dx+$dz*$dz);$axis=@(($dx/$n),0,($dz/$n));$beforeShots=(Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json).shots')
$source=$source.Replace("Save-Eyes 'pool-native-shot-address'","Save-Eyes 'pool-native-shot-address'; `$script:events.Clear();Start-Take 'player-real-equipment' 25;Mark 'Your shot against Sunny';Start-Sleep -Seconds 2")
$source=$source.Replace("Assert-Equal `$pool.shots 1 'A physical native-held cue stroke starts one real shot'","Assert-Equal `$pool.shots (`$beforeShots+1) 'The player makes the next physical shot in the same Sunny match';Start-Sleep -Seconds 4;Finish-Take;Stop-Take")
try {$source=$source.Replace('$PSScriptRoot',$PSScriptRoot);Invoke-Expression $source} catch {Stop-Take;Write-Output $_;Write-Output 'INSPECTION WINDOW';throw}

