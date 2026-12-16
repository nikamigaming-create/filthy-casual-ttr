. "$PSScriptRoot/runtime-helpers.ps1"
Send-XR @('input clear','profile touch','head valid on','head pose 0 1.11 0 8 -29 0')
Send-Game 'load FC_RC18_Clean_Goodsprings' | Out-Null
Start-Sleep -Seconds 6
Send-Game @('CloseAllMenus','player.SetWeaponOut 0','TogglePipBoy 1002') | Out-Null
Start-Sleep -Milliseconds 800
Assert-Equal (Get-Native 'GetActiveMenuMode') 1002 'Stock Items opens'
function Click([int]$id){Send-Game ('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::{0})' -f $id)|Out-Null;Start-Sleep -Milliseconds 400}
$gameId=(Get-Content "$script:Session/state.json" -Raw|ConvertFrom-Json).pid
$ttr=((Get-Process -Id $gameId).Modules|Where-Object ModuleName -eq 'TTWVR.dll').BaseAddress.ToInt64().ToString('X')
function Stack { & python "$PSScriptRoot/native-full-stack.py" $gameId $ttr }
Stack
Send-XR 'head to 0 1.11 0 0 -8 0 400'
Start-Sleep -Milliseconds 700
foreach($trait in 'alpha','brightness','visible','zoom','width','height','red','green','blue'){
 $v=Get-Native ('GetUIFloat "InventoryMenu/GLOW_BRANCH/IM_Background/{0}"' -f $trait)
 Write-Output "Stock background $trait = $v"
}
Save-Eyes 'full-stock-opacity' | Out-Host
Click 7101
Stack
Write-Output (Get-Content "$script:Session/filthy-native-entry.txt" -Tail 1 -ErrorAction SilentlyContinue)
Assert-Equal (Get-Native 'GetActiveMenuMode') 1005 'Full-size FILTHY is the active Bethesda menu'
foreach($stock in 1002,1003,1023){Assert-Equal (Get-Native "MenuMode $stock") 0 "Stock category $stock inactive"}
Save-Eyes 'full-filthy-opacity' | Out-Host
Click 7127
Assert-Equal ((Get-Content "$script:Session/wrist-settings-state.json" -Raw|ConvertFrom-Json).title) 'ROBCO VOICE TERMINAL' 'Voice opened inside FILTHY'
Send-XR @('head to .05 1.1 .06 32 -12 4 420','stick r 0 .75')
Start-Sleep -Milliseconds 720
Send-XR @('stick r center','btn b press 180')
Start-Sleep -Milliseconds 550
Assert-Equal (Get-Native 'GetActiveMenuMode') 1005 'Full Voice stays in FILTHY after motion and Back'
Send-XR 'head to 0 1.11 0 0 -8 0 400'
Start-Sleep -Milliseconds 800
Save-Eyes 'full-filthy-native' | Out-Host
Send-XR 'trigger r .99'
Start-Sleep -Milliseconds 260
Send-XR 'grip r 1'
Start-Sleep -Milliseconds 280
Send-XR @('grip r 0','trigger r 0')
Start-Sleep -Milliseconds 600
Stack
Assert-Equal (Get-Native 'GetActiveMenuMode') 1003 'Deliberate category change returns to Stats'
function Category([string]$side){
    Send-XR 'trigger r .98';Start-Sleep -Milliseconds 260
    Send-XR "grip $side 1";Start-Sleep -Milliseconds 220
    Send-XR "grip $side 0";Start-Sleep -Milliseconds 300
    Send-XR 'trigger r 0';Start-Sleep -Milliseconds 400
}
Category l
Assert-Equal (Get-Native 'GetActiveMenuMode') 1005 'Reverse from Stats returns to FILTHY using controllers'
Stack
Category l
Assert-Equal (Get-Native 'GetActiveMenuMode') 1023 'Reverse from FILTHY reaches Data'
Category r
Assert-Equal (Get-Native 'GetActiveMenuMode') 1005 'Forward from Data enters FILTHY using controllers'
foreach($side in 'r','l'){
    Send-XR "touch $side index on";Start-Sleep -Milliseconds 120
    Send-XR "touch $side index off"
    Send-XR "stick $side .34 -.45";Start-Sleep -Milliseconds 270
    Send-XR "stick $side center"
}
Send-XR 'head to .02 1.12 .05 -25 -15 0 320'
Start-Sleep -Milliseconds 650
Assert-Equal (Get-Native 'GetActiveMenuMode') 1005 'Touch, sticks, head movement and idle retain the full category'
Stack
