. "$PSScriptRoot/runtime-helpers.ps1"
function Button([int]$id) {
    Send-Game ('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::{0})' -f $id) | Out-Null
    Start-Sleep -Milliseconds 280
}
function Page { Get-Content "$script:Session/wrist-settings-state.json" -Raw | ConvertFrom-Json }
function Open-Filthy {
    Park-Hands
    Send-Game 'TogglePipBoy 1002' | Out-Null
    Start-Sleep -Milliseconds 800
    Send-XR 'hand r to grip .22 .80 -.28 0 -50 0 380';Start-Sleep -Milliseconds 480
    Send-XR 'trigger r .99';Start-Sleep -Milliseconds 310
    for($i=0;$i -lt 4 -and (Get-Native 'GetActiveMenuMode') -ne 1005;++$i){
        Send-XR 'grip r 1';Start-Sleep -Milliseconds 190
        Send-XR 'grip r 0';Start-Sleep -Milliseconds 350
    }
    Send-XR 'trigger r 0'
    Assert-Equal (Get-Native 'GetActiveMenuMode') 1005 'Native FILTHY owns the full Pip-Boy'
    Assert-Equal (Get-Native 'MenuMode 1023') 0 'DATA is inactive while placing from FILTHY'
}
function Load-Outpost {
    Send-Game 'load FC_New_Goodsprings_Outpost' | Out-Null
    Start-Sleep -Seconds 6
    Send-Game @('CloseAllMenus','player.SetWeaponOut 0') | Out-Null
}
Send-XR @('capture off','input clear','profile touch')
Load-Outpost
Open-Filthy
Button 7129
Assert-Equal (Page).labels[0] 'Build and place' 'Workshop placement is the first row'
Button 7120
Start-Sleep -Milliseconds 850
Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'Build action itself returns to gameplay'
Assert-Equal ((Get-Native 'aaaObjectPlaceingQuest.Stage') -ne 0) $true 'Forts actually entered placement'
Open-Filthy
Assert-Equal (Page).title 'ROBCO SETTLEMENTS' 'Deliberate FILTHY reentry restores Build'
Load-Outpost
Open-Filthy
Button 7129
Button 7121
$guard=[array]::IndexOf(@((Page).values),'Fort guard')
Assert-Equal ($guard -in (0..4)) $true 'This outpost has a recruit for the order'
Button (7120+$guard)
Assert-Equal (Page).labels[0] 'Place guard post' 'Correct resident order is available'
Button 7120
Start-Sleep -Milliseconds 650
Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'Guard posting itself returns to gameplay'
Send-XR @('head to 0 1.28 0 3 -14 0 450','hand l to grip -.22 .82 -.30 -8 44 -6 450','hand r to grip .21 .99 -.40 -18 43 4 450')
Start-Sleep -Milliseconds 550
Send-XR 'grip r 1';Start-Sleep -Milliseconds 250
Send-XR 'stick r 0 1';Start-Sleep -Milliseconds 850
Send-XR 'stick r 0 0';Start-Sleep -Milliseconds 230
Send-XR 'grip r 0';Start-Sleep -Milliseconds 330
Send-XR 'trigger r .98';Start-Sleep -Milliseconds 170
Send-XR 'trigger r 0';Start-Sleep -Milliseconds 750
$resident='(aaaSettlementMapMarker.AuxVarGetRef "_FCCompanyGuards" 0)'
Assert-Equal (Get-Native "Call (CompileScript `"FilthyCasual/Forts/GuardPost.txt`") $resident 0 0 0 0") 2 'Native guard accepted the field placement'
Open-Filthy
Assert-Equal (Page).title 'ROBCO SETTLEMENTS' 'Build reopens after guard posting'
