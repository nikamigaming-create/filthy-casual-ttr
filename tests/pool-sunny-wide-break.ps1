. "$PSScriptRoot\pool-equipment-helpers.ps1"
. "$PSScriptRoot\casual-guide-helpers.ps1"
$script:Guide=Join-Path $script:Repo 'work\pool-sunny-wide-break'
New-Item -ItemType Directory -Force $script:Guide|Out-Null
$script:CaptureNativePath='D:\TTWVR\MO2\mods\TTWVR 1.1.7 - Compatibility Test\NVSE\Plugins\TTWVR.dll'
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\Filthy Casual Combined QA\NVSE\Plugins\FilthyCasualPool.dll'
$check=Get-Content "$PSScriptRoot\pool-equip-check.ps1" -Raw
$functions=$check.Substring(0,$check.IndexOf('Load-PoolEquipment')).Replace('$PSScriptRoot',$PSScriptRoot)
Invoke-Expression $functions
Load-PoolEquipment
Send-Game @('Call ({ref cue} => player.AddItem cue 1) (GetFormFromMod "Filthy Casual Pool Equipment.esp" "800")')|Out-Null
Start-Sleep -Seconds 1
Assert-Equal (Get-Native 'player.GetEquippedObject 5') 17222 'Rack cue is a selected native weapon'
Send-Game @('player.MoveTo 00104E85 0 100 0','player.SetWeaponOut 0')|Out-Null
Start-Sleep -Seconds 2
Send-Game @('expr SunnyRef.Activate player')|Out-Null
Start-Sleep -Seconds 6
$a=Get-Addon;Pool-Look $a.speakerTracking 700
$script:events.Clear();Start-Take 'sunny-invite' 15
Mark 'Ask Sunny for a game'
$health=Get-Native 'player.GetAV Health';$sunnyHealth=Get-Native 'SunnyRef.GetAV Health'
Send-XR @('btn a press 200')
$limit=[DateTime]::UtcNow.AddSeconds(15)
do{Start-Sleep -Milliseconds 150;$active=Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"'}while(!$active -and [DateTime]::UtcNow -lt $limit)
Assert-Equal $active 1 'Native Sunny dialogue starts this match'
try{Finish-Take}finally{Stop-Take}
Send-Game @('player.MoveTo 00107D7B 150 -20 -24')|Out-Null
Assert-Equal ((Get-Native 'player.GetPos Z') -lt 3470) $true 'Player starts on saloon floor'
Send-XR @('hand l to grip -.23 .68 -.02 0 28 -5 800','hand r to grip .23 .69 -.02 0 30 5 800');Start-Sleep -Milliseconds 1000
$e=Get-PoolEquipment;$op=Get-Content "$script:Session\pool-opponent.json" -Raw|ConvertFrom-Json
$t=@(0.,0.,0.);for($i=0;$i -lt 3;$i++){$t[$i]=.57*$op.look[$i]+.43*$e.items[8].tracking[$i]}
Pool-Look $t 900
function Match-State {
 for($j=0;$j -lt 8;$j++){try{return Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json}catch{Start-Sleep -Milliseconds 35}}
 throw 'No live pool state'
}
function Start-TableView([string]$Wall) {
 Send-Game @('sc_recording_camera_on','sc_rig_snapshot')|Out-Null
 $cmd=& python "$PSScriptRoot\pool-sunny-staging.py" $Wall
 if($LASTEXITCODE){throw 'Unable to frame both players'}
 Send-XR $cmd
 Start-Sleep -Milliseconds 450
 Assert-Equal (Get-Addon).headVisibility.killVisible 1 'Head restored for outside camera'
}
function End-TableView {
 Send-XR 'spectator off';Send-Game 'sc_recording_camera_off'|Out-Null
}
Start-TableView 'wide'
$script:events.Clear();Start-Take 'sunny-wide' 30
try{
 Mark 'Sunny takes the opening shot'
 $limit=[DateTime]::UtcNow.AddSeconds(45)
 do{Start-Sleep -Milliseconds 250;$m=Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json}while(($m.shots -lt 1 -or $m.moving -or $m.turn -ne 0) -and [DateTime]::UtcNow -lt $limit)
 Assert-Equal ($m.shots -ge 1) $true 'Sunny takes a real shot'
 Assert-Equal $m.turn 0 'This match advances to the player'
 $m|ConvertTo-Json -Depth 8|Set-Content "$script:Guide\sunny-result.json"
 Save-Eyes 'pool-equipped-sunny-result'|Out-Host
 Mark 'Your turn';Start-Sleep -Seconds 2;Finish-Take
}finally{Stop-Take;End-TableView}

Send-XR 'btn b press 180'
Start-Sleep -Milliseconds 800
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 'Wide take returns to native play'
