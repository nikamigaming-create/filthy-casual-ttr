. "$PSScriptRoot\pool-equipment-helpers.ps1"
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
Save-Eyes 'pool-equipped-sunny-invite'|Out-Host
Send-XR @('btn a press 200')
$limit=[DateTime]::UtcNow.AddSeconds(15)
do{Start-Sleep -Milliseconds 150;$active=Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"'}while(!$active -and [DateTime]::UtcNow -lt $limit)
Assert-Equal $active 1 'Native Sunny dialogue starts this match'
Send-Game @('player.MoveTo 00107D7B 150 0 -24')|Out-Null
Send-XR @('hand l to grip -.25 .10 -.10 0 30 0 800','hand r to grip .25 .10 -.10 0 30 0 800');Start-Sleep -Milliseconds 1000
$e=Get-PoolEquipment;Pool-Look $e.items[8].tracking 900
$limit=[DateTime]::UtcNow.AddSeconds(50)
do {Start-Sleep -Milliseconds 250;$m=Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json} while (($m.shots -lt 1 -or $m.moving -or $m.turn -ne 0) -and [DateTime]::UtcNow -lt $limit)
Assert-Equal $m.mode 2 'Sunny opponent mode is active'
Assert-Equal ($m.shots -ge 1) $true 'Sunny plays an actual shot'
Assert-Equal $m.turn 0 'Sunny match returns the turn to the player'
Save-Eyes 'pool-sunny-turn'|Out-Host
Send-XR 'btn b press 250';Start-Sleep -Seconds 1
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 'Sunny match exits normally'
Park-Hands
Send-Game @('player.SetWeaponOut 0','player.SetPos X 208','player.SetPos Y -310','player.SetPos Z 3457','player.SetAngle Z 0')|Out-Null
Send-Game 'save FC_Ready_Pool'|Out-Null;Start-Sleep -Seconds 2
Send-Game 'load FC_Ready_Pool'|Out-Null;Start-Sleep -Seconds 6
Assert-Equal ((Get-Native 'player.GetItemCount 00004346') -gt 0) $true 'Ready save has an inventory cue'
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 'Ready save starts outside a match'
Assert-Equal ((Get-Native 'player.GetAV InventoryWeight') -lt (Get-Native 'player.GetAV CarryWeight')) $true 'Pool test character is not overencumbered'
Save-Eyes 'ready-pool'|Out-Host
