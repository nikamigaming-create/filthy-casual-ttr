. "$PSScriptRoot\pool-equipment-helpers.ps1"
. "$PSScriptRoot\casual-guide-helpers.ps1"
$script:CaptureNativePath='D:\TTWVR\MO2\mods\TTWVR Latest - Compatibility Test\NVSE\Plugins\TTWVR.dll'
$script:Guide=Join-Path $script:Repo 'outputs\pool-equipment'
New-Item -ItemType Directory -Force $script:Guide|Out-Null
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\TTWVR Latest - Compatibility Test\NVSE\Plugins\FilthyCasualPool.dll'
Load-PoolEquipment
Send-Game @('player.MoveTo 00104E85 0 100 0','player.SetWeaponOut 0')|Out-Null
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
$script:events.Clear();Start-Take 'sunny-match-complete' 65
try {
 Mark 'Sunny lines up her shot'
 $limit=[DateTime]::UtcNow.AddSeconds(45)
 $matchPid=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid
 do {if(!(Get-Process -Id $matchPid -ErrorAction SilentlyContinue)){throw 'Owned match process exited during capture'};Start-Sleep -Milliseconds 250;try{$m=Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json}catch{continue}}while(($m.shots -lt 1 -or $m.moving -or $m.turn -ne 0) -and [DateTime]::UtcNow -lt $limit)
 Assert-Equal ($m.shots -ge 1) $true 'Sunny physically strikes the ball in the recorded match'
 Assert-Equal $m.turn 0 'The same match advances to the player'
 Mark 'Your turn';Start-Sleep -Seconds 2;Finish-Take
}finally{Stop-Take}
# Clear any reopened conversation before enabling the player's normal grip path.
Send-Game @('player.SetPos X 440','player.SetPos Y -580','player.SetPos Z 3457','CloseAllMenus')|Out-Null
Start-Sleep -Milliseconds 800
Assert-Equal (Get-Native 'MenuMode') 0 'Gameplay is active before cue pickup'
& "$PSScriptRoot\pool-cue-hand-transfer.ps1"
& "$PSScriptRoot\pool-match-player-film.ps1"
