. "$PSScriptRoot\runtime-helpers.ps1"
Start-Sleep -Seconds 12
Send-Game @('scof "FC-pool-compile.txt"')|Out-Null
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -25 0')
Send-Game @('load SC_QA_fixture')|Out-Null
Start-Sleep -Seconds 5
for($i=0;$i -lt 3 -and (Get-Addon).nativeTopMenu -eq 1001;$i++){Send-XR @('btn a press 180');Start-Sleep -Milliseconds 600}
Park-Hands
Send-Game @('coc GSProspectorSaloonInterior')|Out-Null
Start-Sleep -Seconds 5
Send-Game @('player.MoveTo 00107D7B 0 -130 -24','player.SetWeaponOut 0')|Out-Null
Start-Sleep -Seconds 2
Send-Game @('CloseAllMenus')|Out-Null
Start-Sleep -Milliseconds 700
Assert-Equal (Get-Native 'MenuMode') 0 'Fixture has no dialogue or menu owning input'
Assert-Equal (Get-Native 'GetTFC') 0 'Native tracked camera before pool'
$script:PoolEntryState=Get-Addon
Send-Game @('Call ({ref rTableTest} => rTableTest.Activate player) (StringToRef "00107D7B")')|Out-Null
Start-Sleep -Seconds 3
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 1 'Pool starts without desktop camera'
Assert-Equal (Get-Native 'GetTFC') 0 'Pool preserves tracked camera'
Send-XR @('hand l grip pose -.2 .4 -.3 0 40 0','hand r grip pose .2 .4 -.3 0 40 0','grip l 1','grip r 1')
Start-Sleep -Seconds 1
Save-Eyes 'latest-legacy-pool-entry'
Send-XR @('btn b press 180','grip l 0','grip r 0')
Start-Sleep -Milliseconds 500
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 'Legacy pool exits normally'
Assert-Equal (Get-Native 'GetTFC') 0 'Native camera remains active after pool'
Write-Output 'PASS latest production pool enters and exits with released controls'
