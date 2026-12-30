. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -15 0')
Send-Game 'load SC_QA_fixture'|Out-Null;Start-Sleep -Seconds 6
for($i=0;$i -lt 4 -and (Get-Native 'MenuMode') -ne 0;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 500}
Send-Game @('tgm','tcai','player.SetWeaponOut 0','player.AddItem 0000434F 1')|Out-Null
Park-Hands
$a=Get-Addon;Assert-Equal $a.comfort.grip 1 'Custom grip path enabled';Assert-Equal $a.comfort.smoothing 1 'New smoothing path enabled'
Send-Game 'sc_weapons'|Out-Null;Start-Sleep -Milliseconds 600
$a=Get-Addon;$slot=2
Touch-Slot $slot 1|Out-Null;Start-Sleep -Seconds 1
Assert-Equal (Get-Addon).weaponHand 1 'Wheel equips into convenience hold'
Send-XR 'grip r .45';Start-Sleep -Milliseconds 700
Assert-Equal (Get-Addon).weaponHand 1 'Custom native engagement does not fake a deliberate squeeze'
Send-XR 'grip r .3';Start-Sleep -Milliseconds 500
Assert-Equal (Get-Addon).weaponHand 1 'Hysteresis retains weapon without a mode takeover'
Send-Game 'sc_settings'|Out-Null;Start-Sleep -Milliseconds 500
Send-XR 'btn b press 160';Start-Sleep -Milliseconds 500
Assert-Equal (Get-Addon).weaponHand 1 'Settings transition with light grip preserves selected weapon'
foreach($roll in -65,0,65,0){Send-XR "hand r to grip .22 .91 -.34 0 15 $roll 400";Start-Sleep -Milliseconds 550;Assert-Equal (Get-Addon).weaponHand 1 'Wrist rotation retains held weapon'}
Save-Eyes 'comfort-grab-held'
Send-XR 'grip r 0';Start-Sleep -Milliseconds 300
Send-XR 'grip r .9';Start-Sleep -Milliseconds 500
Assert-Equal (Get-Addon).weaponHand -1 'Deliberate physical squeeze still returns native ownership'
Assert-Equal (Get-Native 'player.IsWeaponOut') 1 'Native grip holds the drawn weapon'
Send-XR 'grip r .3';Start-Sleep -Milliseconds 600
Assert-Equal (Get-Native 'player.IsWeaponOut') 1 'Native hold survives lighter grip above release threshold'
Send-XR 'grip r 0';Start-Sleep -Milliseconds 600
Send-Game 'player.SetWeaponOut 0'|Out-Null
& "$PSScriptRoot\wheel-fingers.ps1"
