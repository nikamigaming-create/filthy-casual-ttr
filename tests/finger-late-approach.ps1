. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -18 0','btn a press 180')
Send-Game 'load FC_Book_Ready'|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Park-Hands
Send-Game @('tcai','set GameHour to 12','player.AddItem 0000434F 1','sc_weapons','sc_pick 0000434F')|Out-Null
Start-Sleep -Seconds 1
Send-XR @('hand r grip pose .12 .90 -.45 0 55 0','hand l grip pose -.35 .90 -.45 0 35 0','thumbrest l off','touch l index on','trigger l 1','grip l 1')
Start-Sleep -Milliseconds 650
$rows=@();$sawApproach=$false;$sawContact=$false
foreach($x in @(-.30,-.25,-.20,-.15,-.10,-.05,0,.04,.08,.10,.12)){
 Send-XR ("hand l to grip {0:F3} .90 -.45 0 35 0 300" -f $x);Start-Sleep -Milliseconds 500
 $a=Get-Addon
 $rows+=@{x=$x;native=$a.nativeApproachWeight;free=$a.freePoseWeight;gestures=$a.fingerGestures;grab=$a.nativeGrabRef}
 if($a.nativeApproachWeight[0] -gt .15625 -and $a.nativeApproachWeight[0] -lt .95 -and !$sawApproach){
  Assert-Equal ($a.freePoseWeight[0] -gt .999) $true 'Nearby free hand retains full gesture instead of broad native approach fade'
  Assert-Equal ($a.fingerGestures[0].lift -gt .8) $true 'Lifted thumb remains active near the pistol'
  Save-Eyes 'finger-near-gun-thumbs-up'|Out-Null;$sawApproach=$true
 }
 if($a.nativeApproachWeight[0] -le .15625 -and !$sawContact){Save-Eyes 'finger-gun-contact-blend'|Out-Null;$sawContact=$true}
}
Send-XR 'hand l to grip -.30 .90 -.45 0 35 0 500';Start-Sleep -Milliseconds 700
Save-Eyes 'finger-away-gun-thumbs-up'|Out-Null
$a=Get-Addon
$rows|ConvertTo-Json -Depth 12|Set-Content "$script:Repo\evidence\finger-late-approach.json"
if($a.freePoseWeight[0] -le .001){
 # The sweep intentionally reaches native two-hand support while squeezing.
 # Native support remains latched until release; do not override that ownership.
 Send-XR @('grip l 0','trigger l 0');Start-Sleep -Milliseconds 500
 Send-XR @('grip l 1','trigger l 1');Start-Sleep -Milliseconds 600
 $a=Get-Addon
 Save-Eyes 'finger-away-gun-thumbs-up'|Out-Null
}
Assert-Equal ($a.freePoseWeight[0] -gt .999) $true 'Retreat restores free gesture'
Assert-Equal $sawApproach $true 'Sweep actually sampled the native approach zone'
Assert-Equal $sawContact $true 'Sweep actually reached native contact blend'
Send-Game 'tcai'|Out-Null
Write-Output 'PASS: late approach gesture checks; inspect final-eye captures for hand pose'
