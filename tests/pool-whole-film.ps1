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
$script:events.Clear();Start-Take 'sunny-real-equipment-final' 65
try {
 Mark 'Sunny lines up her shot'
 $limit=[DateTime]::UtcNow.AddSeconds(45)
 do {Start-Sleep -Milliseconds 250;try{$m=Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json}catch{continue}}while(($m.shots -lt 1 -or $m.moving -or $m.turn -ne 0) -and [DateTime]::UtcNow -lt $limit)
 Assert-Equal ($m.shots -ge 1) $true 'Sunny physically strikes the ball in the recorded match'
 Assert-Equal $m.turn 0 'The same match advances to the player'
 Mark 'Your turn';Start-Sleep -Seconds 2;Finish-Take
}finally{Stop-Take}
try {
 $source=Get-Content "$PSScriptRoot\pool-native-physical-shot.ps1" -Raw
 $source=$source.Substring(0,$source.IndexOf('Send-Game @(''PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" 1'')'))
 $source=$source.Replace('if(!$script:PoolSessionReady){Load-ReadyPool}','').Replace('$PSScriptRoot',$PSScriptRoot)
 $source=$source.Replace("Send-XR @('grip r 1')","`$script:events.Clear();Start-Take 'cue-pickup' 20;Mark 'Choose a real cue';Start-Sleep -Seconds 1;Send-XR @('grip r 1')")
 Invoke-Expression $source
 Start-Sleep -Seconds 2;Finish-Take;Stop-Take
 & "$PSScriptRoot\pool-recover-player.ps1"
 Send-XR @('grip r 0','btn b press 180');Start-Sleep -Seconds 1
 Write-Output 'GEAR INSPECTION READY'
 for($w=0;$w -lt 10;$w++){Start-Sleep -Seconds 30}
} catch {Stop-Take;Write-Output $_;Write-Output 'INSPECTION WINDOW';for($i=0;$i -lt 10;$i++){Start-Sleep -Seconds 30};throw}