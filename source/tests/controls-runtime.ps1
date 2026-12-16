. "$PSScriptRoot\runtime-helpers.ps1"
. "$PSScriptRoot/filthy-feature-ui-helpers.ps1"
function Open-Editor {
    Send-Game 'CloseAllMenus'|Out-Null
    Start-Sleep -Milliseconds 450
    Open-General
    if($privateQA){
        Button 7154
        Assert-Equal (Page).title 'FILTHY / CONTROLS' 'Controls tab opens'
        Row 'Controller bindings'
    }else{Row 'Controller mapping'}
    Assert-Equal ((Page).title -like 'CONTROLS / SLOT *') $true 'Native FILTHY shows the controller editor'
}
function Controls {Send-Game @('sc_controls_state')|Out-Null;Get-Content "$script:Session\controls-state.json" -Raw|ConvertFrom-Json}
function Press-Control([string]$name){Send-XR @("btn $name press 100");Start-Sleep -Milliseconds 280}
function Select-Control([int]$target){
    for($n=0;$n -lt 40;$n++){
        $c=Controls
        if($c.selected -eq $target){return}
        $direction=if($target -gt $c.selected){-1}else{1}
        Send-XR "stick r 0 $direction"
        Start-Sleep -Milliseconds 130
        Send-XR 'stick r 0 0'
        Start-Sleep -Milliseconds 150
    }
    throw "Could not select row $target"
}
Send-XR @('capture off','pace free 60','input clear','head height 1.2','btn a press 180')
Send-Game @('load SC_QA_fixture')|Out-Null
Start-Sleep -Seconds 5
if((Get-Addon).menu){Press-Control a}
Park-Hands
Send-XR @('head to 0 1.2 0 0 0 0 300','hand l to grip -.28 .9 -.4 0 0 0 300','hand r to grip .28 .9 -.4 0 0 0 300')
Start-Sleep -Milliseconds 600
Press-Control y
Assert-Equal ((Get-Addon).menu -ne 0) $true 'Native Y still opens Pause'
Press-Control b
Assert-Equal (Get-Addon).menu 0 'Native B still closes Pause'
Open-Editor
Button 7120
Assert-Equal (Controls).phase 2 'Native row selection begins capture'
Press-Control y;Assert-Equal (Controls).phase 3 'Face button reaches confirmation'
Press-Control b;Assert-Equal (Controls).bindings[0][0] 0 'Cancel preserves the original binding'
Select-Control 5
Press-Control a
Assert-Equal (Controls).phase 2 'Editor waits for a new physical input'
Press-Control x
Assert-Equal (Controls).phase 3 'X captured for right trigger with confirmation'
Save-Eyes 'controls-binding-confirm'|Out-Host
Press-Control a
Assert-Equal (Controls).bindings[5][0] 2 'Right trigger remapped to X'
# Save/load through real editor controls; isolated simulator profiles only.
$bindingCount=(Controls).bindings.Count
Select-Control $bindingCount
Press-Control a
Assert-Equal (Test-Path "$script:Session\controls-profiles\profile-1.fcp") $true 'Profile saved from in-game panel'
Select-Control ($bindingCount+2)
Press-Control a
Assert-Equal (Controls).bindings[5][0] 5 'Restore all returns right trigger to native source'
Select-Control ($bindingCount+1)
Press-Control a
Assert-Equal (Controls).bindings[5][0] 2 'Saved profile restores X binding'
Press-Control b
Assert-Equal (Controls).visible $false 'B exits editor'
Send-Game 'CloseAllMenus'|Out-Null;Start-Sleep -Milliseconds 550
Send-XR @('btn x down');Start-Sleep -Milliseconds 220
$c=Controls;$q=@($c.queried|Where-Object {$_.name -eq 'trigger' -and $_.hand -eq 1})[0]
Assert-Equal $q.value 1 'Real native right trigger query receives remapped X'
Send-XR @('btn x up');Start-Sleep -Milliseconds 220
$c=Controls;$q=@($c.queried|Where-Object {$_.name -eq 'trigger' -and $_.hand -eq 1})[0]
Assert-Equal $q.value 0 'Remapped trigger releases correctly'
Open-Editor
Assert-Equal (Controls).visible $true 'Native settings reopen independently of the remapped right trigger'
Select-Control 5
Save-Eyes 'controls-remapped-right-trigger'|Out-Host
# Test remapping in gameplay. The bindings panel owns inputs while editing.
Press-Control b
Send-Game 'CloseAllMenus'|Out-Null
Start-Sleep -Milliseconds 550
Park-Hands
Assert-Equal (Get-Addon).menu 0 'Hands free in gameplay for physical trigger test'
Send-XR @('grip r 1','trigger r 1','thumbrest r on','touch r index on');Start-Sleep -Milliseconds 700
$a=Get-Addon
Write-Host 'Physical index' $a.fingerGestures[1].index 'active' $a.fingerGestures[1].active
$q=@((Controls).queried|Where-Object {$_.name -eq 'trigger' -and $_.hand -eq 1})[0]
Assert-Equal $q.value 0 'Physical trigger stays suppressed while remapped'
Assert-Equal ($a.fingerGestures[1].index -gt .95) $true 'Physical fingers still curl while virtual trigger is suppressed'
Save-Eyes 'controls-physical-fingers'|Out-Host
Send-XR @('input clear');Start-Sleep -Milliseconds 350
Open-Editor
Select-Control ($bindingCount+2)
Press-Control a
Select-Control $bindingCount
Press-Control a
Press-Control b
Send-Game 'CloseAllMenus'|Out-Null;Start-Sleep -Milliseconds 550
Send-XR @('state visible');Start-Sleep -Milliseconds 300;Send-XR @('state focused');Start-Sleep -Milliseconds 400
Press-Control y
Assert-Equal ((Get-Addon).menu -ne 0) $true 'Restored profile preserves Pause after focus cycle'
Press-Control b
Assert-Equal (Get-Addon).menu 0 'Restored profile preserves Back after focus cycle'
Write-Output 'PASS: live editor, Quest panel, remapping, save/load, defaults, recovery, physical fingers, native controls'
