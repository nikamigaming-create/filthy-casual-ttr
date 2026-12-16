. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -10 0','btn a press 180')
Send-Game @('load FC_Settlement_Ready')|Out-Null
Start-Sleep -Seconds 7
for($i=0;$i -lt 12;$i++){if((Get-Addon).menu){Send-XR @('btn a press 140')};Start-Sleep -Milliseconds 500}
Park-Hands
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','set GameHour to 14','player.SetPos X -54000','player.SetPos Y -78900','player.SetAngle Z 0','player.AddItem aaaWFPlanJunkWall1 1','player.AddItem SpareParts 500','player.AddItem TMMiscWood 500','player.AddItem ScrapMetal 500','set aaaWFBuildGround to 1','set aaaWFBuildCat to 6')|Out-Null
Assert-Equal (Get-Native 'Call aaaWFBuildCatFN 0') 1 'Native construction catalog opened'
Start-Sleep -Seconds 1
$target=Get-Native 'ListGetFormIndex aaaWFFortPlanItems aaaWFPlanJunkWall1'
for($i=0;$i -lt 25;$i++){
 if((Get-Native 'aaaObjectPlaceingQuest.FormListIndex') -eq $target){break}
 Send-XR @('stick r 0 -1');Start-Sleep -Milliseconds 130;Send-XR @('stick r 0 0');Start-Sleep -Milliseconds 330
}
Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.FormListIndex') $target 'Junk wall selected using VR navigation'
Send-XR @('hand l to grip -.24 .98 -.42 0 0 0 1000','hand r to grip .24 .92 -.38 0 -25 0 1000','hand r aim pose .24 .92 -.38 0 -25 0','touch l index on','touch r index on','thumbrest l on','thumbrest r on')
Start-Sleep -Seconds 2
Send-Game @('sc_controls_state')|Out-Null
$before=Get-Native 'Call (CompileScript "FCSettlementValue.txt") (GetRefVariable "Activemarker" aaaObjectPlaceingQuest) 0'
Save-Eyes 'survey-kit-building-preview'|Out-Host
Send-XR @('video on')
$id=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid
$out="$script:Repo\work\enclave-compat\survey-kit-placement.mp4"
$record=Start-Process -FilePath 'py.exe' -ArgumentList @('-3.11',"`"$script:Repo\tests\record-eyes.py`"",'--pid',$id,'--seconds',35,'--out',"`"$out`"") -WindowStyle Hidden -PassThru
Start-Sleep -Seconds 3
Send-XR @('hand r to grip .30 .96 -.43 12 -25 0 1800','hand r aim pose .30 .96 -.43 12 -25 0')
Start-Sleep -Seconds 2
$after=Get-Native 'Call (CompileScript "FCSettlementValue.txt") (GetRefVariable "Activemarker" aaaObjectPlaceingQuest) 0'
Assert-Equal ([Math]::Abs($after-$before) -gt 10) $true 'Construction preview follows the probe'
Send-XR @('head to 0 1.1 0 8 -15 0 1400');Start-Sleep -Seconds 3
Send-XR @('trigger r 1');Start-Sleep -Milliseconds 250;Send-XR @('trigger r 0');Start-Sleep -Seconds 2
Write-Output ('After first probe click: '+(Get-Native 'aaaObjectPlaceingQuest.Stage'))
Save-Eyes 'survey-kit-building-confirm'|Out-Host
Send-XR @('trigger r 1');Start-Sleep -Milliseconds 250;Send-XR @('trigger r 0');Start-Sleep -Seconds 4
$ref=Get-Native 'Call (CompileScript "FCSettlementFind.txt") aaaWFPropJunkWall1'
Assert-Equal ($ref -ne 0) $true 'Probe confirmation placed a native wall'
Send-XR @('head to 0 1.1 0 0 -5 0 1600');Start-Sleep -Seconds 4
Save-Eyes 'survey-kit-wall-placed'|Out-Host
Send-XR @('btn b press 1600');Start-Sleep -Seconds 2
if(!$record.WaitForExit(17000)){throw 'Recorder did not finish within its bounded take'}
if($record.ExitCode -ne 0){throw 'Final-eye recording failed'}
Send-XR @('video off')
Send-Game @('save FC_SurveyKit_Trial')|Out-Null
Write-Output 'PASS: native probe placement and a fresh gameplay take captured'
