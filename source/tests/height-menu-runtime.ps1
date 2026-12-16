. "$PSScriptRoot/filthy-feature-ui-helpers.ps1"
Send-XR @('input clear','profile touch','head valid on','head pose 0 1.1 0 0 0 0')
if(!$privateQA -or $env:FC_QA_INITIAL_SAVE -ne 'FC_RC18_Clean_Goodsprings'){
    Send-Game 'load FC_RC18_Clean_Goodsprings'|Out-Null
    Start-Sleep -Seconds 6
}
Send-Game @('CloseAllMenus','player.SetWeaponOut 0')|Out-Null
Park-Hands
if($privateQA){
 # In 1.2 this control is an immediate centimetre adjustment under Comfort.
 Open-General
 Button 7152
 $page=Page
 $enabled=$page.values[0]
 $before=$page.values[1]
 Assert-Equal $page.labels[0] 'Seated height' 'Seated mode available'
 Assert-Equal $page.labels[1] 'Height offset' 'Centimetre adjustment available'
 try {
    Row 'Seated height'
    Assert-Equal ((Page).values[0] -ne $enabled) $true 'Seated mode toggles'
    Row 'Seated height'
    $inc=if($before -eq '+120 cm'){7161}else{7171}
    Button $inc
    $changed=(Page).values[1]
    Assert-Equal ($changed -ne $before) $true 'Offset changes'
    Send-Game 'CloseAllMenus'|Out-Null
    Send-Game 'load FC_RC18_Clean_Goodsprings'|Out-Null
    Start-Sleep -Seconds 7
    Send-Game 'CloseAllMenus'|Out-Null
    Open-General
    Button 7152
    Assert-Equal (Page).values[1] $changed 'Offset survives game reload'
 }finally{
    if((Page).values[1] -ne $before){Button (14332-$inc)}
    if((Page).values[0] -ne $enabled){Row 'Seated height'}
    Assert-Equal (Page).values[1] $before 'Original offset restored'
    Send-Game 'CloseAllMenus'|Out-Null
 }
 return
}
$original=(Get-Addon).heightOffset
function Check-Calibrated {
 $a=Get-Addon
 Assert-Equal ([math]::Abs($a.physicalHeight-1.1) -lt .003) $true 'Simulator tracks the 1.10 m seated pose'
 Assert-Equal ([math]::Abs($a.heightOffset-.55) -lt .003) $true 'Calibration raises the view to 1.65 m'
}
try{
 foreach($trial in 1..2){
  Open-General;Row 'Seated height'
  Assert-Equal ((Page).title -like 'SEATED HEIGHT*') $true 'Native Pip-Boy opens seated height'
  Row 'Calibrate ground height';Check-Calibrated
  Send-Game 'CloseAllMenus'|Out-Null
  Send-Game 'load FC_RC18_Clean_Goodsprings'|Out-Null;Start-Sleep -Seconds 6
  Check-Calibrated
  Send-Game 'CloseAllMenus'|Out-Null
  Open-General;Row 'Seated height';Row 'Reset adjustment'
  Assert-Equal (Get-Addon).heightOffset 0 'Reset clears the saved adjustment'
  Send-Game 'CloseAllMenus'|Out-Null
 }
}finally{
 Send-Game 'CloseAllMenus'|Out-Null
 if([math]::Abs((Get-Addon).heightOffset-$original) -gt .005){
  Open-General;Row 'Seated height';Row 'Height adjustment'
  for($i=0;$i -lt 170;++$i){
   $delta=$original-(Get-Addon).heightOffset
   if([math]::Abs($delta) -lt .005){break}
   if($delta -gt 0){Button 7118}else{Button 7117}
  }
  Assert-Equal ([math]::Abs((Get-Addon).heightOffset-$original) -lt .005) $true 'Original offset restored'
  Send-Game 'CloseAllMenus'|Out-Null
 }
}
