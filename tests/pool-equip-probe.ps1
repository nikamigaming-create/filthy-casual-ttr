. "$PSScriptRoot\pool-equipment-helpers.ps1"
Load-PoolEquipment
Send-Game @('player.AddItem 00004346 1','player.EquipItem 00004346','player.SetWeaponOut 1')|Out-Null
Send-XR @('input clear','head to 0 1.1 0 0 -25 0 500','hand r to grip .20 .85 -.35 0 0 0 500','hand l to grip -.20 .85 -.45 0 0 0 500')
Start-Sleep -Seconds 2
Get-Addon|Out-Null
Get-Content "$script:Session\pool-weapon.json"|Out-Host
Copy-Item "$script:Session\pool-weapon.json" "$script:Repo\work\pool-equipment\equipped-cue-probe.json" -Force
Save-Eyes 'pool-equipped-native-probe'|Out-Host
Send-Game @('player.SetWeaponOut 0','PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" 1')|Out-Null
Start-Sleep -Seconds 3
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 1 'Pool mode starts'|Out-Host
foreach($h in @('r','l')){
 Send-XR @('input clear');Park-Hands
 $other=if($h -eq 'l'){'r'}else{'l'};$expected=if($h -eq 'l'){0}else{1}
 Send-XR @("thumbrest $other on");Start-Sleep -Milliseconds 180
 Send-XR @("thumbrest $h on");Start-Sleep -Milliseconds 90
 Send-XR @("thumbrest $h off");Start-Sleep -Milliseconds 110
 Send-XR @("thumbrest $h on");Start-Sleep -Milliseconds 150
 Assert-Equal (Get-Addon).openHand $expected "Wheel $h works while pool is active"|Out-Host
 Save-Eyes "pool-active-wheel-$h"|Out-Host
 Send-XR @('input clear','btn b press 180');Start-Sleep -Milliseconds 500
 Assert-Equal (Get-Addon).openHand -1 'B closes the wheel'|Out-Host
 Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 1 'Closing the wheel does not exit pool'|Out-Host
}
Send-XR @('input clear','btn b press 180');Start-Sleep -Milliseconds 500
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 'B outside a wheel leaves pool'|Out-Host
