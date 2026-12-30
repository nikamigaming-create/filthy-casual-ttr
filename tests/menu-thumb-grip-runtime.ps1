. "$PSScriptRoot\runtime-helpers.ps1"
function Controls {Send-Game @('sc_controls_state')|Out-Null;Get-Content "$script:Session\controls-state.json" -Raw|ConvertFrom-Json}
function Back {Send-XR @('input clear','btn b press 100');Start-Sleep -Milliseconds 350}
Send-XR @('capture off','pace free 60','input clear','head height 1.2','btn a press 180')
Send-Game @('load SC_QA_fixture')|Out-Null
Start-Sleep -Seconds 5
if((Get-Addon).menu){Send-XR @('btn a press 120');Start-Sleep -Milliseconds 500}
Park-Hands
Send-XR @('input clear','thumbrest l on','thumbrest r on')
Start-Sleep -Milliseconds 1300
Assert-Equal (Get-Addon).heightMenu $false 'Both resting thumbs alone do not open settings'
foreach($h in @('l','r')){
 Send-XR @('input clear','thumbrest l on','thumbrest r on');Start-Sleep -Milliseconds 150
 Send-XR @("grip $h 1");Start-Sleep -Milliseconds 200
 $c=Controls;$hand=if($h -eq 'l'){0}else{1};$q=@($c.queried|Where-Object {$_.name -eq 'squeeze' -and $_.hand -eq $hand})
 Assert-Equal ($q.Count -gt 0) $true "$h native grip queried"
 Assert-Equal $q[-1].value 0 "$h menu squeeze suppressed before native grab"
 Start-Sleep -Milliseconds 1100
 $a=Get-Addon
 Assert-Equal $a.heightMenu $true "$h held grip opens settings"
 Assert-Equal $a.openHand -1 'Menu gesture does not also open a wheel'
 Assert-Equal $a.menu 0 'No native Wait/Favorites/Console/Pause from menu chord'
 if($h -eq 'r'){Save-Eyes 'menu-thumb-grip-settings'|Out-Host}
 Back
 $before=(Get-Addon).manualReload
 Send-XR @('thumbrest l on','thumbrest r on');Start-Sleep -Milliseconds 100
 Send-XR @("grip $h 1");Start-Sleep -Milliseconds 130;Send-XR @("grip $h 0");Start-Sleep -Milliseconds 650
 Assert-Equal (Get-Addon).manualReload (!$before) "$h single squeeze changes reload mode once"
 # Cancel by lifting a thumb during squeeze, then release. No queued reload.
 $before=(Get-Addon).manualReload
 Send-XR @("grip $h 1");Start-Sleep -Milliseconds 120;Send-XR @('thumbrest r off');Start-Sleep -Milliseconds 120;Send-XR @("grip $h 0");Start-Sleep -Milliseconds 650
 Assert-Equal (Get-Addon).manualReload $before "$h cancelled squeeze does not toggle reload"
 Send-XR @('input clear');Start-Sleep -Milliseconds 150
 # An already-held grip stays native when the thumbs later arrive.
 Send-XR @("grip $h 1");Start-Sleep -Milliseconds 150;Send-XR @('thumbrest l on','thumbrest r on');Start-Sleep -Milliseconds 1200
 $c=Controls;$q=@($c.queried|Where-Object {$_.name -eq 'squeeze' -and $_.hand -eq $hand})
 Assert-Equal $q[-1].value 1 "$h already-held grip stays native"
 Assert-Equal (Get-Addon).heightMenu $false 'Resting thumbs do not steal an existing grip'
 Send-XR @('input clear');Start-Sleep -Milliseconds 200
}
$before=(Get-Addon).tutorial.enabled
Send-XR @('thumbrest l on','thumbrest r on');Start-Sleep -Milliseconds 150
foreach($n in 1..3){Send-XR @('grip r 1');Start-Sleep -Milliseconds 100;Send-XR @('grip r 0');Start-Sleep -Milliseconds 100}
Start-Sleep -Milliseconds 600
Assert-Equal (Get-Addon).tutorial.enabled (!$before) 'Triple squeeze toggles tutorial'
# Existing wheel double taps, without squeezing, remain available.
foreach($h in @('l','r')){
 Send-XR @('input clear');Start-Sleep -Milliseconds 160
 $other=if($h -eq 'l'){'r'}else{'l'}
 Send-XR @("thumbrest $other on");Start-Sleep -Milliseconds 100
 foreach($n in 1..2){Send-XR @("thumbrest $h on");Start-Sleep -Milliseconds 100;Send-XR @("thumbrest $h off");Start-Sleep -Milliseconds 100}
 Start-Sleep -Milliseconds 250
 Assert-Equal (Get-Addon).openHand $(if($h -eq 'l'){0}else{1}) "$h wheel double-tap still works"
 Back
}
# Open control remapping through the replacement menu.
Send-XR @('thumbrest l on','thumbrest r on','grip r 1');Start-Sleep -Milliseconds 1200
Send-XR @('grip r 0','thumbrest l off','thumbrest r off','click l press 100');Start-Sleep -Milliseconds 450
Assert-Equal (Controls).visible $true 'Settings left-stick click opens remapping without the reserved Menu button'
Save-Eyes 'menu-thumb-grip-remapping'|Out-Host
Back
Send-XR @('btn y press 100');Start-Sleep -Milliseconds 350
Assert-Equal ((Get-Addon).menu -ne 0) $true 'Native Pause still works'
Back
Write-Output 'PASS: replacement Menu on either grip, native-grip ownership, reload, tutorial, settings/remapping, wheel coexistence'
