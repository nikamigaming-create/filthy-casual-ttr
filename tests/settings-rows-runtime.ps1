. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 0 0','btn a press 180')
Send-Game 'load SC_QA_fixture'|Out-Null;Start-Sleep -Seconds 6
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Park-Hands
function Stick([double]$X,[double]$Y){Send-XR "stick r $X $Y";Start-Sleep -Milliseconds 140;Send-XR 'stick r 0 0';Start-Sleep -Milliseconds 160}
function Click([string]$Button='a'){Send-XR "btn $Button press 140";Start-Sleep -Milliseconds 280}
function Aim-At([int]$X,[int]$Y,[string]$Hand='r'){
 $px=($X-700)/1000.0;$py=1.06+(.5-$Y/1000.0)
 Send-XR (("hand {0} grip pose {1:F4} {2:F4} -0.45 0 40 0" -f $Hand,$px,$py));Start-Sleep -Milliseconds 350
}
function Pointer-Click {Send-XR 'trigger r 0.9';Start-Sleep -Milliseconds 160;Send-XR 'trigger r 0';Start-Sleep -Milliseconds 280}
Send-Game 'sc_settings'|Out-Null;Start-Sleep -Milliseconds 500
Assert-Equal (Get-Addon).settingsPage 0 'Settings opens category list'
Save-Eyes 'settings-rows-home'|Out-Null
Stick 0 -1;Click
Assert-Equal (Get-Addon).settingsPage 2 'Stick and A open Sprint'
$initial=Get-Addon
Stick 0 -1;Stick 1 0
Assert-Equal ([Math]::Abs((Get-Addon).sprintSpeed-$initial.sprintSpeed-.1) -lt .01) $true 'Stick adjusts selected sprint speed only'
Assert-Equal (Get-Addon).sprint.apPerSecond $initial.sprint.apPerSecond 'Speed adjustment leaves AP drain alone'
Stick -1 0
Aim-At 1260 390
Assert-Equal ((Get-Addon).settingsHover -band 65535) 8 'Pointer hits AP increase button'
Pointer-Click
Assert-Equal (Get-Addon).sprint.apPerSecond ($initial.sprint.apPerSecond+1) 'Pointer increases AP drain'
Save-Eyes 'settings-rows-sprint'|Out-Null
# The other hand trigger cannot activate the pointing hand target.
Send-XR @('hand l grip pose -0.4 .5 -.15 160 0 0','trigger l .9');Start-Sleep -Milliseconds 220;Send-XR 'trigger l 0'
Assert-Equal (Get-Addon).sprint.apPerSecond ($initial.sprint.apPerSecond+1) 'Other trigger cannot click the active pointer'
Aim-At 1140 390;Pointer-Click
Assert-Equal (Get-Addon).sprint.apPerSecond $initial.sprint.apPerSecond 'Pointer decreases AP drain'
Aim-At 1150 535;Pointer-Click
Assert-Equal (Get-Addon).sprint.showNotification (!$initial.sprint.showNotification) 'Pointer toggles sprint notification'
Pointer-Click
Send-XR 'hand r grip pose .4 .5 -.15 160 0 0';Start-Sleep -Milliseconds 200;Pointer-Click
Assert-Equal (Get-Addon).sprint.showNotification $initial.sprint.showNotification 'Trigger outside panel does not alter settings'
Click b
Stick 0 -1;Stick 0 -1;Click
Assert-Equal (Get-Addon).settingsPage 3 'Same stick navigation opens flashlight'
Save-Eyes 'settings-rows-light'|Out-Null
Aim-At 500 610;Pointer-Click
Assert-Equal (Get-Addon).settingsPage 4 'Pointer opens lamp placement'
Save-Eyes 'settings-rows-lamp-position'|Out-Null
# Up from first row selects Back, A goes back. No stick-click shortcut.
Stick 0 1;Click
Assert-Equal (Get-Addon).settingsPage 3 'Stick can select visible Back button'
Click b;Click
Assert-Equal (Get-Addon).settingsPage 1 'Height uses same category selection'
Save-Eyes 'settings-rows-height'|Out-Null
$height=(Get-Addon).heightOffset
Stick 1 0
Assert-Equal ([Math]::Abs((Get-Addon).heightOffset-$height-.01) -lt .001) $true 'Height row increases by one cm'
Stick -1 0
Aim-At 1160 815;Pointer-Click
Assert-Equal (Get-Addon).settingsPage 0 'Pointer Back returns to Settings'
Pointer-Click
Assert-Equal (Get-Addon).heightMenu $false 'Pointer Save and Close restores gameplay'
# Reopening does not restore a stale selection or change values.
Send-Game 'sc_settings'|Out-Null;Start-Sleep -Milliseconds 300
Assert-Equal (Get-Addon).settingsRow 0 'Reopening starts at first category'
Assert-Equal (Get-Addon).sprint.apPerSecond $initial.sprint.apPerSecond 'AP adjustment remains restored after reopen'
Click b
Assert-Equal (Get-Addon).heightMenu $false 'B closes root settings'
Assert-Equal (Get-Native 'player.GetDead') 0 'Player remains alive throughout settings checks'
Write-Output 'PASS settings: stick, pointer, separate targets, Back and reopening'
# Either-hand pointer and head movement use the same anchored settings panel.
Send-Game 'sc_settings'|Out-Null;Start-Sleep -Milliseconds 350
Send-XR 'hand r grip pose .4 .5 -.15 160 0 0'
Aim-At 1050 320 'l'
Assert-Equal ((Get-Addon).settingsHover -band 65535) 3 'Left controller points at Sprint category'
Send-XR 'trigger l .9';Start-Sleep -Milliseconds 180;Send-XR 'trigger l 0';Start-Sleep -Milliseconds 300
Assert-Equal (Get-Addon).settingsPage 2 'Left controller trigger opens its pointed category'
Send-XR 'head to .06 1.12 .02 12 -4 0 800';Start-Sleep -Milliseconds 1000
Save-Eyes 'settings-rows-motion'|Out-Null
Send-XR 'head to 0 1.1 0 0 0 0 600';Start-Sleep -Milliseconds 800
Click b;Click b
Send-Game 'sc_features'|Out-Null;Start-Sleep -Milliseconds 400
foreach($page in 0..2){Save-Eyes "feature-spacious-page-$page"|Out-Null;Stick 1 0}
Click b
Assert-Equal (Get-Addon).featureMenu $false 'Feature selector closes without changing saved choices'
