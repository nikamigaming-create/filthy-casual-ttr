. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -20 0','btn a press 180')
Send-Game 'load FC_Book_Ready'|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Park-Hands
Send-Game @('tcai','set GameHour to 12','TogglePipBoyLight 0')|Out-Null
Assert-Equal (Get-Native 'player.IsInInterior') 0 'Book test is outdoors'
Assert-Equal (Get-Addon).featureMask 6553599 'All twenty available features enabled; three unfinished features remain locked'
Send-XR @('hand l grip pose -0.13 0.81 -0.39 78.74 13.11 -130.72','hand r grip pose 0.24 0.82 -0.38 0 35 0')
Start-Sleep -Seconds 3
Assert-Equal (Get-Addon).book.active $true 'Book is ready in the daylight save'
Save-Eyes 'book-outdoor-front'|Out-Null
Send-XR 'hand l to grip -0.13 .81 -.39 78.74 13.11 -100.72 700';Start-Sleep -Milliseconds 900
Save-Eyes 'book-outdoor-tilted'|Out-Null
Send-XR 'trigger r .9';Start-Sleep -Milliseconds 250
Save-Eyes 'book-outdoor-turning'|Out-Null
Send-XR 'trigger r 0';Start-Sleep -Milliseconds 650
Save-Eyes 'book-outdoor-spread'|Out-Null
Send-XR 'hand l to grip -0.13 .81 -.39 78.74 13.11 49.28 800';Start-Sleep -Milliseconds 1000
Save-Eyes 'book-outdoor-covers'|Out-Null
Send-XR 'btn b press 150';Start-Sleep -Milliseconds 450
Send-XR @('hand l grip pose -.18 .90 -.30 0 30 0','hand r grip pose .18 .90 -.30 0 30 0','touch l index off','touch r index off','thumbrest l off','thumbrest r off','grip l 0','grip r 0','trigger l 0','trigger r 0')
Start-Sleep -Milliseconds 600
$a=Get-Addon
Assert-Equal $a.gestureGameplayAllowed $true 'Finger gestures active outside menus'
Send-XR @('grip r .9','trigger r .9','thumbrest r on');Start-Sleep -Milliseconds 650
$a=Get-Addon
Assert-Equal ($a.fingerGestures[1].index -gt .8) $true 'Enabled free-hand fingers curl'
Send-XR @('grip r 0','trigger r 0','thumbrest r off');Start-Sleep -Milliseconds 500
Assert-Equal ((Get-Addon).fingerGestures[1].index -lt .2) $true 'Free-hand fingers extend again'
Send-Game 'TogglePipBoyLight 1'|Out-Null
Send-XR @('head to 0 1.1 0 0 -30 0 600','hand l to grip -.08 .86 -.30 0 30 75 600');Start-Sleep -Milliseconds 900
Save-Eyes 'lamp-knuckle-no-ring'|Out-Null
$a=Get-Addon
Assert-Equal $a.wristLight.lampBound $true 'Knuckle lamp remains attached'
Assert-Equal $a.wristLight.fixedSocket $true 'Pip-Boy power socket remains attached'
Assert-Equal $a.wristLight.cordNodes 64 'Coiled cord retained'
Assert-Equal $a.sprint.enabled $true 'Sprint preference enabled'
Assert-Equal (Get-Native 'player.GetDead') 0 'Player survives isolated visual check'
Send-Game 'tcai'|Out-Null
Write-Output 'PASS outdoor book and complete feature preset'
