. "$PSScriptRoot\pool-equipment-helpers.ps1"
Load-PoolEquipment
Assert-Equal ((Get-Native 'CompileScript "FilthyCasualPool/EquipmentMotion.txt"') -ne 0) $true 'Native equipment motion script compiles'
Assert-Equal (Get-Native 'Call (CompileScript "FilthyCasualPool/EquipmentMotion.txt") (GetFormFromMod "Filthy Casual Pool Equipment.esp" "920") 4') 1 'Native ball changes to confirmed table ownership'
Assert-Equal (Get-Native 'Call ({ref item} => item.GetCollProp (sv_Construct "%e") 8) (GetFormFromMod "Filthy Casual Pool Equipment.esp" "920")') 4 'Actual Havok motion is keyframed'
Assert-Equal (Get-Native 'Call (CompileScript "FilthyCasualPool/EquipmentMotion.txt") (GetFormFromMod "Filthy Casual Pool Equipment.esp" "920") 2') 1 'Native ball returns to confirmed dynamic ownership'
Send-Game @('player.MoveTo 00104E85 100 0 0','player.SetWeaponOut 0')|Out-Null
Start-Sleep -Seconds 2
Send-Game @('expr SunnyRef.Activate player')|Out-Null
Start-Sleep -Seconds 6
$a=Get-Addon
Pool-Look $a.speakerTracking 600
Save-Eyes 'pool-equipment-sunny-choice'
Send-XR @('btn a press 200')
Start-Sleep -Seconds 4
for($w=0;$w -lt 16 -and (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') -ne 1;$w++){Start-Sleep -Milliseconds 250}
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 1 'Sunny native dialogue starts the equipment match'
Assert-Equal (Get-Native 'SunnyRef.GetDialogueTarget') 0 'Sunny leaves dialogue normally'
Send-Game @('player.MoveTo 00107D7B 150 0 -24')|Out-Null
Start-Sleep -Seconds 1
$e=Get-PoolEquipment
Pool-Look $e.items[8].tracking 600
$deadline=[DateTime]::UtcNow.AddSeconds(45)
do {
 Start-Sleep -Milliseconds 250
 try{$m=Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json}catch{continue}
}while($m.shots -lt 1 -and [DateTime]::UtcNow -lt $deadline)
Assert-Equal ($m.shots -ge 1) $true 'Sunny physically strikes the real cue ball'
Save-Eyes 'pool-equipment-sunny-break'
Send-XR @('btn b press 200')
Start-Sleep -Seconds 1
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 'Sunny match releases cleanly'
Assert-Equal (Get-Native 'MenuMode') 0 'Fixture has finished the introductory dialogue'
Write-Output 'Native dialogue and opening-shot checks complete; no save created'
