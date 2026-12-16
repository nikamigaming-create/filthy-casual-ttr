. "$PSScriptRoot\runtime-helpers.ps1"
$outpost='FC_New_Goodsprings_Outpost'
Send-XR @('capture off','pace free 60','input clear')
Send-Game "load $outpost" | Out-Null
Start-Sleep -Seconds 6
if((Get-Native 'MenuMode') -ne 0){Send-Game 'CloseAllMenus'|Out-Null;Start-Sleep -Milliseconds 650}
function Udf([string]$name){'(CompileScript "FilthyCasual/City/'+$name+'.txt")'}
function Invoke-City([string]$name,[string]$argsText=''){Get-Native ('Call '+(Udf $name)+' '+$argsText)}
foreach($name in 'FreeMode','FreeCatalog','FreePlace','FreeFortPiece','FreeCaption'){
    Assert-Equal ((Get-Native (Udf $name)) -ne 0) $true "$name compiles in the installed game"
}
Assert-Equal (Invoke-City 'FreeMode' '0') 0 'Free building defaults off on an existing save'
Assert-Equal (Invoke-City 'FreeCatalog' '0') 0 'Disabled free building leaves the native catalog in control'
Assert-Equal (Invoke-City 'FreeMode' '1') 1 'Free building can be enabled'
$resources='Call aaaWFBenchCountFN SpareParts'
$available=[int](Get-Native $resources)
$owned=[int](Get-Native 'player.GetItemCount FCCityPlan139FC6')
if($available -gt 0){Send-Game "Call aaaWFBenchTakeFN SpareParts $available"|Out-Null}
if($owned -gt 0){Send-Game "player.RemoveItem FCCityPlan139FC6 $owned 1"|Out-Null}
$before=Get-Native $resources
$plans=Get-Native 'player.GetItemCount FCCityPlan139FC6'
Assert-Equal $before 0 'Disposable test starts with zero carried and banked scrap'
Assert-Equal $plans 0 'Disposable test starts with no footlocker plan'
$hardcore=Get-Native 'aaaHardCore'
$weapon='player.GetEquippedObject 5'
if((Get-Native 'player.GetItemCount Weap10mmPistol') -eq 0){Send-Game 'player.AddItem Weap10mmPistol 1 1'|Out-Null}
Send-Game @('player.EquipItem Weap10mmPistol 0 1','player.SetWeaponOut 0')|Out-Null
Start-Sleep -Milliseconds 750
Assert-Equal (Get-Native $weapon) 0x434F 'Test starts with the 10mm equipped and holstered'
Assert-Equal (Get-Native 'Call (CompileScript "FilthyCasual/Forts/OpenCatalog.txt")') 1 'The normal Workshop entry opens the free fort equipment palette'
Assert-Equal (Invoke-City 'FreeMode' '1') 1 'Changing modes during active placement is ignored'
Start-Sleep -Milliseconds 750
Send-XR @('hand r to grip .21 .97 -.40 -18 43 4 500','grip r 0','trigger l 1')
Start-Sleep -Milliseconds 200
Send-XR 'btn x press 170'
Start-Sleep -Milliseconds 450
Send-XR 'trigger l 0'
Start-Sleep -Milliseconds 400
Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.FormList') (Get-Native 'FCCityFreeStorage') 'Free storage catalog available'
$index=Get-Native 'ListGetFormIndex FCCityFreeStorage FCCityPiece139FC6'
Assert-Equal ($index -ge 0) $true 'Physical footlocker is in the creative catalog'
Assert-Equal (Invoke-City 'FreeCatalog' "3 $index") 1 'Select the footlocker through the normal free catalog'
Start-Sleep -Seconds 2
Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.ActivemarkerTemp') (Get-Native 'FCCityPiece139FC6') 'Native ghost is the requested footlocker'
$countExpr='Call (CompileScript "FCQACountPiece.txt") FCCityPiece139FC6'
$beforeRefs=Get-Native $countExpr
Send-XR @('head to 0 1.10 0 0 -28 0 700','hand l to grip -.22 .83 -.30 -8 50 -8 650','hand r to grip .25 .89 -.34 -8 45 4 850','grip r 1')
Start-Sleep -Milliseconds 1100
function Find-GreenGround {
    foreach($yaw in -8,25,-40,55,-65){
        foreach($pitch in 45,60,25,5){
            Send-XR "hand r to grip .25 .89 -.34 $yaw $pitch 4 300"
            Start-Sleep -Milliseconds 650
            $probe=Get-Content "$script:Session\enclave-state.json" -Raw|ConvertFrom-Json
            if($probe.held -and $probe.valid){return $probe}
        }
    }
    return $probe
}
$probe=Find-GreenGround
Write-Output "Footlocker support $($probe.supportReason), mesh bottom $($probe.footMin), position $($probe.markerPosition)"
Write-Output ("Native preview red flag: "+(Get-Native 'aaaObjectPlaceingQuest.sDoonce'))
Assert-Equal ([bool]$probe.valid) $true 'Physical barrel ray finds supported ground'
Send-XR 'grip r 0'
Start-Sleep -Milliseconds 450
$press={Send-XR 'btn a press 170';Start-Sleep -Milliseconds 750}
&$press
Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.Stage') 5 'First physical press reviews the free placement'
$pose='Call (CompileScript "FCQAPlacementPose.txt")'
function FootlockerPose([int]$mode,[double]$x=0,[double]$y=0,[double]$z=0){
    Get-Native ("$pose $mode FCCityPiece139FC6 ({0:R}) ({1:R}) ({2:R})" -f $x,$y,$z)
}
function Check-Preview([bool]$expected){
    $until=[datetime]::UtcNow.AddSeconds(4)
    do{
        Start-Sleep -Milliseconds 200
        $s=Get-Content "$script:Session\enclave-state.json" -Raw | ConvertFrom-Json
    }while(($s.stage -ne 5 -or [bool]$s.valid -ne $expected) -and [datetime]::UtcNow -lt $until)
    Assert-Equal ([bool]($s.stage -eq 5 -and [bool]$s.valid -eq $expected)) $true "Review indicator valid=$expected"
}
Check-Preview $true
$px=FootlockerPose 4
$py=FootlockerPose 5
$pz=FootlockerPose 3
Assert-Equal (FootlockerPose 1 0 0 ($pz+80)) 1 'Lift the disposable preview clear of its support'
Check-Preview $false
Save-Eyes 'workshop-review-airborne'
&$press
Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.Stage') 5 'Red floating preview refuses confirmation'
Assert-Equal (Get-Native $countExpr) $beforeRefs 'Red placement creates zero physical pieces'
Assert-Equal (FootlockerPose 1 0 0 $pz) 1 'Restore preview to the original footing'
Assert-Equal (FootlockerPose 2 35) 1 'Tilt the disposable preview in review'
Check-Preview $false
&$press
Assert-Equal (Get-Native $countExpr) $beforeRefs 'Red tilted preview creates zero pieces'
Assert-Equal (FootlockerPose 2 0) 1 'Restore upright preview'
Check-Preview $true
Save-Eyes 'workshop-review-grounded'
Start-Sleep -Seconds 2
Assert-Equal (Get-Native $countExpr) $beforeRefs 'Rejected input never places later when green'
&$press
Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.Stage') 2 'Second physical press completes placement'
$end=[datetime]::UtcNow.AddSeconds(4)
do{
    Start-Sleep -Milliseconds 250
    $after=Get-Native $countExpr
}while($after -eq $beforeRefs -and [datetime]::UtcNow -lt $end)
Assert-Equal $after ($beforeRefs+1) 'Exactly one new physical footlocker exists beside the existing storage'
$builtId=FootlockerPose 0 $px $py $pz
Assert-Equal ($builtId -ne 0) $true 'Placed upright reference matches the supported preview position'
Assert-Equal (Get-Native $resources) $before 'Combined carried and fort scrap unchanged'
Assert-Equal (Get-Native 'player.GetItemCount FCCityPlan139FC6') $plans 'Blueprint count unchanged'
Assert-Equal (Get-Native 'aaaHardCore') $hardcore 'Forts difficulty preserved'
function Tap-PlacementTrigger([string]$side){
    Send-XR "trigger $side 1"
    Start-Sleep -Milliseconds 230
    Send-XR "trigger $side 0"
    Start-Sleep -Milliseconds 550
}
$itemIndex='aaaObjectPlaceingQuest.FormListIndex'
$startIndex=Get-Native $itemIndex
$storageCount=Get-Native 'ListGetCount FCCityFreeStorage'
$nextIndex=($startIndex+1)%$storageCount
$nextBase="(ListGetNthForm FCCityFreeStorage $nextIndex)"
$nextCount="Call (CompileScript `"FCQACountPiece.txt`") $nextBase"
Assert-Equal ((Get-Native $nextBase) -ne (Get-Native 'FCCityPiece139FC6')) $true 'Next selection is a different building piece'
Send-XR 'trigger l 1'
Start-Sleep -Milliseconds 1200
Assert-Equal (Get-Native $itemIndex) $nextIndex 'Holding left trigger advances exactly one building piece'
Send-XR 'trigger l 0'
Start-Sleep -Milliseconds 250
Send-XR 'grip l 1'
Start-Sleep -Milliseconds 350
Assert-Equal (Get-Native $itemIndex) $nextIndex 'Left grip alone keeps the preview'
Tap-PlacementTrigger l
Assert-Equal (Get-Native $itemIndex) $startIndex 'Left grip plus left trigger selects the previous building piece'
Send-XR 'grip l 0'
Start-Sleep -Milliseconds 250
Tap-PlacementTrigger l
Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.ActiveMarkerTemp') (Get-Native $nextBase) 'Forward restores the matching physical preview'
$nextBefore=Get-Native $nextCount
Send-XR @('grip r 1','hand r to grip .30 .88 -.38 32 48 4 600')
Start-Sleep -Milliseconds 1000
$secondProbe=Get-Content "$script:Session\enclave-state.json" -Raw|ConvertFrom-Json
if(!$secondProbe.valid){$secondProbe=Find-GreenGround}
Write-Output "Second piece support $($secondProbe.supportReason), mesh bottom $($secondProbe.footMin), position $($secondProbe.markerPosition), target $($secondProbe.point)"
$secondSupported=[bool]$secondProbe.valid
Send-XR 'grip r 0'
if($secondSupported){
Start-Sleep -Milliseconds 450
Tap-PlacementTrigger r
Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.Stage') 5 'Right trigger reviews second piece'
Tap-PlacementTrigger r
$end=[datetime]::UtcNow.AddSeconds(5)
do{Start-Sleep -Milliseconds 250;$placed=Get-Native $nextCount}while($placed -eq $nextBefore -and [datetime]::UtcNow -lt $end)
Assert-Equal $placed ($nextBefore+1) 'A second trigger press places exactly one of the new piece'
Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.Stage') 2 'Builder remains active for further placements'
}
Assert-Equal (Get-Native $weapon) 0x434F 'Holding the field tool preserves the equipped weapon slot'
Send-XR 'btn b press 180'
Start-Sleep -Seconds 2
Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.Stage') 0 'Native back exits free building'
Assert-Equal (Get-Native $weapon) 0x434F 'Exiting the field tool preserves the equipped weapon slot'
$save='FC_QA_FreeBuild_'+[datetime]::UtcNow.ToString('yyyyMMdd_HHmmss')
Send-Game ('save "'+$save+'"')|Out-Null
$dir=if($env:FC_QA_PROFILE_SAVES){$env:FC_QA_PROFILE_SAVES}else{'D:\TTWVR\MO2\profiles\FC QA City construction\saves'}
$end=[datetime]::UtcNow.AddSeconds(10)
while([datetime]::UtcNow -lt $end -and !(Test-Path "$dir\$save.nvse")){Start-Sleep -Milliseconds 300}
Assert-Equal ((Test-Path "$dir\$save.fos") -and (Test-Path "$dir\$save.nvse")) $true 'Disposable creative save and co-save written'
Assert-Equal (Invoke-City 'FreeMode' '1') 0 'Free building can be disabled'
Assert-Equal (Invoke-City 'FreePlace') 0 'Disabled creative placement returns input to Forts'
Send-Game ('load "'+$save+'"')|Out-Null
Start-Sleep -Seconds 6
Assert-Equal (Invoke-City 'FreeMode' '0') 1 'Saved preference restored after loading'
Assert-Equal (Get-Native $countExpr) ($beforeRefs+1) 'Newly built container persists'
Assert-Equal (FootlockerPose 0 $px $py $pz) $builtId 'Same upright piece reloads at the checked ground position'
Assert-Equal (FootlockerPose 0 $px $py ($pz+80)) 0 'Rejected airborne location is still empty after reload'
Assert-Equal $secondSupported $true 'Second preview finds supported ground'
Assert-Equal (Get-Native $nextCount) ($nextBefore+1) 'Second distinct piece persists after reload'
