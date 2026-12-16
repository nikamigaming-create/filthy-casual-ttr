. "$PSScriptRoot\runtime-helpers.ps1"
$resources='Call aaaWFBenchCountFN SpareParts'
$dir=if($env:FC_QA_PROFILE_SAVES){$env:FC_QA_PROFILE_SAVES}else{'D:\TTWVR\MO2\profiles\FC QA City construction\saves'}
$press={Send-XR 'btn a press 170';Start-Sleep -Milliseconds 750}
function Wait-ForGameplay {
    $deadline=[datetime]::UtcNow.AddSeconds(14)
    $clear=0
    do{
        $menu=Get-Native 'GetActiveMenuMode'
        if($menu -eq 0){++$clear}
        else{
            $clear=0
            if($menu -eq 1001){Send-Game 'MenuTapKey 28'|Out-Null}
            else{Send-Game 'CloseAllMenus'|Out-Null}
        }
        Start-Sleep -Milliseconds 300
    }while($clear -lt 3 -and [datetime]::UtcNow -lt $deadline)
    Assert-Equal (Get-Native 'MenuMode') 0 'Forts has gameplay input'
}
# Test the native founding service separately from the generated city containers.
Send-XR @('pace free 60','input clear','head pose 0 1.10 0 0 -28 0','hand r grip pose .25 .89 -.34 -8 45 4')
Send-Game 'load FC_RC18_Clean_Goodsprings'|Out-Null
Start-Sleep -Seconds 7
Send-Game @('CloseAllMenus','player.SetWeaponOut 0')|Out-Null
Wait-ForGameplay
Assert-Equal (Get-Native 'aaaSettlementMainLogic.SettlementStarted') 0 'Founding test begins without an existing fort'
Assert-Equal (Get-Native 'Call (CompileScript "FilthyCasual/City/FreeMode.txt") 1') 1 'Enable free construction on the fresh site'
$funds=[int](Get-Native $resources)
if($funds -gt 0){Send-Game "Call aaaWFBenchTakeFN SpareParts $funds"|Out-Null}
$plans=[int](Get-Native 'player.GetItemCount aaaSettlementWaterWellING')
if($plans -gt 0){Send-Game "player.RemoveItem aaaSettlementWaterWellING $plans 1"|Out-Null}
Assert-Equal (Get-Native 'Call (CompileScript "FilthyCasual/Forts/OpenCatalog.txt")') 1 'Open native founding equipment on the fresh site'
Start-Sleep -Milliseconds 600
Wait-ForGameplay
$aimStart=[datetime]::UtcNow
Send-XR @('hand l to grip -.22 .83 -.30 -8 50 -8 650','hand r to grip .25 .89 -.34 -8 45 4 650','grip r 1')
:aim foreach($yaw in -8,30,-40,70,-70,120,-120,175){
  foreach($pitch in 44,20,0,65){
    Send-XR @("hand r to grip .25 .89 -.34 $yaw $pitch 4 350",'grip r 1')
    Start-Sleep -Milliseconds 580
    $probe=Get-Content "$script:Session\enclave-state.json" -Raw|ConvertFrom-Json
    $freshPreview=(Get-Item -LiteralPath "$script:Session\enclave-state.json").LastWriteTimeUtc -gt $aimStart
    if($freshPreview -and $probe.stage -eq 2 -and $probe.valid){break aim}
  }
}
Write-Output "Founding footprint $($probe.supportReason), mesh bottom $($probe.footMin), position $($probe.markerPosition)"
if(!$freshPreview -or $probe.stage -ne 2 -or !$probe.valid){
    Write-Output ("Actual stage {0}, active marker {1}, active menu {2}, weapon drawn {3}, fresh telemetry {4}" -f (Get-Native 'aaaObjectPlaceingQuest.Stage'),(Get-Native 'aaaObjectPlaceingQuest.ActiveMarker'),(Get-Native 'GetActiveMenuMode'),(Get-Native 'player.IsWeaponOut'),$freshPreview)
}
Assert-Equal ([bool]($freshPreview -and $probe.stage -eq 2 -and $probe.valid)) $true 'Founding preview rests on supported ground'
Send-XR 'grip r 0'
Start-Sleep -Milliseconds 450
$limit=[datetime]::UtcNow.AddSeconds(10)
do{
    $stage=Get-Native 'aaaObjectPlaceingQuest.Stage'
    $marker=Get-Native 'aaaObjectPlaceingQuest.ActiveMarker'
    $next=Get-Native 'aaaObjectPlaceingQuest.NextObject'
    $timer=Get-Native 'aaaObjectPlaceingQuest.Timer'
    $ready=[int]($stage -eq 2 -and $marker -ne 0 -and $next -eq 0 -and $timer -le 0)
    if(!$ready){Start-Sleep -Milliseconds 350}
}until($ready -or [datetime]::UtcNow -ge $limit)
Assert-Equal $ready 1 "Water Tank ready for review (stage $stage, marker $marker, next $next, timer $timer)"
&$press
$limit=[datetime]::UtcNow.AddSeconds(10)
do{Start-Sleep -Milliseconds 150;$stage=Get-Native 'aaaObjectPlaceingQuest.Stage'}while($stage -eq 2 -and [datetime]::UtcNow -lt $limit)
Assert-Equal $stage 5 'Water Tank is ready for confirmation'
$funds=[int](Get-Native $resources)
if($funds -gt 0){Send-Game "Call aaaWFBenchTakeFN SpareParts $funds"|Out-Null}
Assert-Equal (Get-Native $resources) 0 'Founding can be confirmed with empty player and fort supplies'
$plans=[int](Get-Native 'player.GetItemCount aaaSettlementWaterWellING')
if($plans -gt 0){Send-Game "player.RemoveItem aaaSettlementWaterWellING $plans 1"|Out-Null}
Assert-Equal (Get-Native 'player.GetItemCount aaaSettlementWaterWellING') 0 'No founding blueprint is owned at confirmation'
&$press
$limit=[datetime]::UtcNow.AddSeconds(8)
do{Start-Sleep -Milliseconds 300;$started=Get-Native 'aaaSettlementMainLogic.SettlementStarted'}while(!$started -and [datetime]::UtcNow -lt $limit)
Assert-Equal $started 1 'No-cost Water Tank founds a working Forts settlement'
Assert-Equal (Get-Native 'WaterWellRef.GetDisabled') 0 'Native founding tank exists in the game'
Write-Output ("Supplies following the native fort startup: "+(Get-Native $resources))
if((Get-Native 'aaaObjectPlaceingQuest.Stage') -ne 0){Send-XR 'btn b press 1300'}
Start-Sleep -Seconds 2
# Founding can display Forts' introductory message after placement closes.
# Fallout accepts a console save command while a menu is up but skips the write.
Wait-ForGameplay
$fresh='FC_QA_Founded_'+[datetime]::UtcNow.ToString('yyyyMMdd_HHmmss')
Send-Game ('save "'+$fresh+'"')|Out-Null
$limit=[datetime]::UtcNow.AddSeconds(10)
while([datetime]::UtcNow -lt $limit -and !(Test-Path "$dir\$fresh.nvse")){Start-Sleep -Milliseconds 250}
Assert-Equal ((Test-Path "$dir\$fresh.fos") -and (Test-Path "$dir\$fresh.nvse")) $true 'Fresh fort wrote both save files'
Send-Game ('load "'+$fresh+'"')|Out-Null
Start-Sleep -Seconds 6
Assert-Equal (Get-Native 'aaaSettlementMainLogic.SettlementStarted') 1 'The free fort is still founded after reloading'
Assert-Equal (Get-Native 'WaterWellRef.GetDisabled') 0 'Founding tank is still present after reloading'
