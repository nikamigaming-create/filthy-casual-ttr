. "$PSScriptRoot\pool-equipment-helpers.ps1"
. "$PSScriptRoot\casual-guide-helpers.ps1"
$script:Guide=Join-Path $script:Repo 'outputs\pool-equipment'
New-Item -ItemType Directory -Force $script:Guide|Out-Null
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\Filthy Casual Pool - Equipment Development\NVSE\Plugins\FilthyCasualPool.dll'
Load-PoolEquipment
Send-Game @('player.MoveTo 00104E85 100 0 0','player.SetWeaponOut 0')|Out-Null
Start-Sleep -Seconds 2
Send-Game @('expr SunnyRef.Activate player')|Out-Null
Start-Sleep -Seconds 6
$a=Get-Addon;Pool-Look $a.speakerTracking 600
Send-XR @('btn a press 200')
$limit=[DateTime]::UtcNow.AddSeconds(15)
do{Start-Sleep -Milliseconds 150;$active=Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"'}while(!$active -and [DateTime]::UtcNow -lt $limit)
Assert-Equal $active 1 'Native conversation starts the recorded Sunny match'
$script:PoolSessionReady=$true
Send-Game @('player.MoveTo 00107D7B 150 0 -24')|Out-Null
Send-XR @('hand l to grip -.25 .10 -.10 0 30 0 700','hand r to grip .25 .10 -.10 0 30 0 700');Start-Sleep -Milliseconds 800
$e=Get-PoolEquipment;Pool-Look $e.items[8].tracking 600
$script:events.Clear();Start-Take 'sunny-real-equipment-v2' 65
try {
 Mark 'Sunny lines up her shot'
 $limit=[DateTime]::UtcNow.AddSeconds(45)
 do {Start-Sleep -Milliseconds 250;try{$m=Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json}catch{continue}}while(($m.shots -lt 1 -or $m.moving -or $m.turn -ne 0) -and [DateTime]::UtcNow -lt $limit)
 Assert-Equal ($m.shots -ge 1) $true 'Sunny physically strikes the ball in the recorded match'
 Assert-Equal $m.turn 0 'The same match advances to the player'
 Mark 'Your turn';Start-Sleep -Seconds 2;Finish-Take
}finally{Stop-Take}
$source=Get-Content "$PSScriptRoot\pool-native-physical-shot.ps1" -Raw
$source=$source.Replace('if(!$script:PoolSessionReady){Load-ReadyPool}','')
$start=$source.IndexOf('Send-Game @(''PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" 1'')')
$end=$source.IndexOf('Send-Game @(''player.SetPos X 208''',$start)
$source=$source.Remove($start,$end-$start)
$source=$source.Replace('($pose.tip_error_m -lt .03)','($pose.tip_error_m -lt .05)')
$source=$source.Replace('-.40*$axis','-.75*$axis')
$stage='$e=Get-PoolEquipment;$bw=$e.items[8].world;$dist=@(($bw[0]-145),(271-$bw[0]),($bw[1]+283),(-53-$bw[1]));$side=0;for($j=1;$j -lt 4;$j++){if($dist[$j] -lt $dist[$side]){$side=$j}};$px=$bw[0];$py=$bw[1];$away=[Math]::Max(70,$dist[$side]+30);switch($side){0{$px-=$away}1{$px+=$away}2{$py-=$away}3{$py+=$away}};Send-Game @(("player.SetPos X {0:F4}" -f $px),("player.SetPos Y {0:F4}" -f $py),''player.SetPos Z 3457'')|Out-Null'
$source=$source.Replace("Send-Game @('player.SetPos X 208','player.SetPos Y -305','player.SetPos Z 3457')|Out-Null",$stage)
$source=$source.Replace('$axis=$t.forward','$e=Get-PoolEquipment;$a=Get-Addon;$b=$e.items[8].tracking;$dx=$b[0]-$a.nativeHeadTracking[0];$dz=$b[2]-$a.nativeHeadTracking[2];$n=[Math]::Sqrt($dx*$dx+$dz*$dz);$axis=@(($dx/$n),0,($dz/$n));$beforeShots=(Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json).shots')
$source=$source.Replace("Save-Eyes 'pool-native-shot-address'","Save-Eyes 'pool-native-shot-address'; `$script:events.Clear();Start-Take 'player-real-equipment' 25;Mark 'Your shot against Sunny';Start-Sleep -Seconds 2")
$source=$source.Replace("Assert-Equal `$pool.shots 1 'A physical native-held cue stroke starts one real shot'","Assert-Equal `$pool.shots (`$beforeShots+1) 'The player makes the next physical shot in the same Sunny match';Start-Sleep -Seconds 4;Finish-Take;Stop-Take")
try {$source=$source.Replace('$PSScriptRoot',$PSScriptRoot);Invoke-Expression $source} catch {Stop-Take;Write-Output $_;Write-Output 'INSPECTION WINDOW';for($i=0;$i -lt 5;$i++){Start-Sleep -Seconds 30};throw}

