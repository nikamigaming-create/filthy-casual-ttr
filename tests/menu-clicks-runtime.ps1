. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','btn a press 180')
Send-Game @('load SC_QA_fixture')|Out-Null
Start-Sleep -Seconds 5
if((Get-Addon).menu){Send-XR @('btn a press 120');Start-Sleep -Milliseconds 500}
Park-Hands
function Click-Menu([int]$Count){foreach($n in 1..$Count){Send-XR @('btn menu down');Start-Sleep -Milliseconds 100;Send-XR @('btn menu up');Start-Sleep -Milliseconds 100}}
$before=Get-Addon
Click-Menu 1;Start-Sleep -Milliseconds 600
$a=Get-Addon
Assert-Equal $a.manualReload (!$before.manualReload) 'Single Menu toggles reload'
Assert-Equal $a.tutorial.enabled $before.tutorial.enabled 'Single Menu does not toggle tutorial'
Assert-Equal $a.heightMenu $false 'Single Menu does not open settings'
$before=$a
Click-Menu 2;Start-Sleep -Milliseconds 600
$a=Get-Addon
Assert-Equal $a.tutorial.enabled (!$before.tutorial.enabled) 'Double Menu toggles tutorial'
Assert-Equal $a.manualReload $before.manualReload 'Double Menu does not toggle reload'
Assert-Equal $a.heightMenu $false 'Double Menu does not open settings'
$before=$a
Click-Menu 3;Start-Sleep -Milliseconds 250
$a=Get-Addon
Assert-Equal $a.heightMenu $true 'Triple Menu opens settings without grips or thumb rests'
Assert-Equal $a.manualReload $before.manualReload 'Triple Menu does not toggle reload'
Assert-Equal $a.tutorial.enabled $before.tutorial.enabled 'Triple Menu does not toggle tutorial'
Assert-Equal $a.menu 0 'Native menus remain closed'
Send-XR @('btn b press 120');Start-Sleep -Milliseconds 600
Assert-Equal (Get-Addon).heightMenu $false 'Settings close normally'
foreach($hand in @('l','r')){
 Send-XR @("grip $hand 1");Start-Sleep -Milliseconds 180
 Click-Menu 1;Start-Sleep -Milliseconds 600
 Assert-Equal (Get-Addon).heightMenu $false "Holding $hand grip does not change the Menu action"
 Send-XR @('input clear');Start-Sleep -Milliseconds 200
}
Write-Output 'PASS: single reload / double tutorial / triple settings, no prefix actions or grip modifier, native Menu suppression'
