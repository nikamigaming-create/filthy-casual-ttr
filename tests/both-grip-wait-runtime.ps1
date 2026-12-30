Start-Sleep -Seconds 10
. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','btn a press 150')
Send-Game 'load SC_QA_fixture'|Out-Null
Start-Sleep -Seconds 6
for($i=0;$i -lt 6 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 120';Start-Sleep -Milliseconds 350}
Park-Hands
foreach($side in @('none','l','r')){
 Send-XR @('input clear','grip l 0','grip r 0')
 if($side -ne 'none'){Send-XR "grip $side 1"}
 Start-Sleep -Milliseconds 200
 $before=Get-Addon
 Send-XR 'click l press 100';Start-Sleep -Milliseconds 650
 $after=Get-Addon
 Assert-Equal $after.menu 0 "$side grip does not open native Wait"
 Assert-Equal $after.manualReload (!$before.manualReload) "$side grip preserves ordinary reload click"
}
Send-XR @('input clear','grip l 1','grip r 1');Start-Sleep -Milliseconds 200
$before=Get-Addon
Send-XR 'click l down';Start-Sleep -Milliseconds 350
$after=Get-Addon
Assert-Equal ($after.menu -ne 0) $true 'Both grips plus left-stick click opens native menu'
Assert-Equal $after.manualReload $before.manualReload 'Wait does not toggle reload'
Assert-Equal $after.heightMenu $false 'Wait does not open settings'
Save-Eyes 'both-grips-native-wait'|Out-Null
Send-XR @('click l up','grip l 0','grip r 0','btn b press 120');Start-Sleep -Milliseconds 400
Write-Output 'PASS both-grip Wait and no/left/right grip ordinary click regressions'
