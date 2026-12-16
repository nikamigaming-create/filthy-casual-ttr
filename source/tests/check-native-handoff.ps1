. "$PSScriptRoot\runtime-helpers.ps1"
$ErrorActionPreference='Stop'
$stateFile=Join-Path $script:Session 'wrist-settings-state.json'
function Page{Get-Content -LiteralPath $stateFile -Raw|ConvertFrom-Json}
function Button([int]$b){Send-Game ('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::{0})' -f $b)|Out-Null;Start-Sleep -Milliseconds 240}
function Prepare-Gun {
 if((Get-Native 'player.GetItemCount Weap10mmPistol') -eq 0){Send-Game 'player.AddItem Weap10mmPistol 1 1'|Out-Null}
 Send-Game @('player.EquipItem Weap10mmPistol 0 1','player.SetWeaponOut 0')|Out-Null
 Start-Sleep -Milliseconds 550
 Park-Hands
}
function Draw-At-Shoulder([string]$where){
 foreach($h in @(.95,1.10,1.25,1.45)){
  Send-XR @('grip r 0',("hand r grip pose .20 {0:F2} .15 0 0 0" -f $h));Start-Sleep -Milliseconds 300
  Send-XR 'grip r 1';Start-Sleep -Milliseconds 680
  if((Get-Native 'player.IsWeaponOut') -eq 1){break}
 }
 Assert-Equal (Get-Native 'player.IsWeaponOut') 1 "$where accepts the native shoulder draw"
 Send-XR 'hand r grip pose .13 .81 -.39 -78.74 13.11 130.72'
 Start-Sleep -Milliseconds 550
 Assert-Equal (Get-Addon).nativeWeaponHand 1 "$where gives the right hand to TTR"
 Assert-Equal (Get-Native 'player.GetEquippedObject 5') 0x434F "$where keeps the 10mm selected"
}
function Stow([string]$where){
 Send-XR 'grip r 0';Start-Sleep -Seconds 2
 if((Get-Native 'player.IsWeaponOut') -ne 0){
  Send-XR 'btn b press 180';Start-Sleep -Seconds 2
 }
 Assert-Equal (Get-Native 'player.IsWeaponOut') 0 "$where preserves native reholstering"
}
function Cycle([string]$hand){Send-XR "trigger $hand .98";Start-Sleep -Milliseconds 230;Send-XR "trigger $hand 0";Start-Sleep -Milliseconds 320}
Send-XR @('input clear','pace free 60','profile touch','head pose 0 1.1 0 0 -25 0')
Send-Game 'load FC_QA_Two_Guard_Posts'|Out-Null;Start-Sleep -Seconds 7
Send-Game 'CloseAllMenus'|Out-Null
Prepare-Gun
$fn='(CompileScript "FCQAPostRead.txt")'
$a='(aaaSettlementMapMarker.AuxVarGetRef "_FCCompanyGuards" 0)'
$b='(aaaSettlementMapMarker.AuxVarGetRef "_FCCompanyGuards" 1)'
$oldA=Get-Native "Call $fn $a 0";$oldB=Get-Native "Call $fn $b 0"
$oldX=Get-Native "Call $fn $a 4";$oldY=Get-Native "Call $fn $a 5"
$oldXB=Get-Native "Call $fn $b 4";$oldYB=Get-Native "Call $fn $b 5"
Send-Game 'TogglePipBoy 1002'|Out-Null;Start-Sleep -Milliseconds 850;Button 7101;Button 7129
Button 7121
$guardRow=[array]::IndexOf(@((Page).values),'On guard post')
Assert-Equal ($guardRow -in (0..4)) $true 'Both existing posts loaded in the settlement roster'
Button (7120+$guardRow);Button 7120
Send-Game 'CloseAllMenus'|Out-Null
Send-XR @('hand r to grip .22 .96 -.40 -18 43 5 500','grip r 1');Start-Sleep -Milliseconds 500
Send-XR 'grip r 0';Start-Sleep -Milliseconds 350
Draw-At-Shoulder 'Guard post'
Stow 'Guard post'
Send-XR @('hand r to grip .24 .96 -.4 -30 42 0 450','grip r 1');Start-Sleep -Milliseconds 540
Send-XR 'grip r 0';Cycle r
Assert-Equal (Get-Native "Call $fn $a 0") $oldA 'Interrupted guard order left its existing marker intact'
Assert-Equal (Get-Native "Call $fn $a 4") $oldX 'Same X after reholster and subsequent trigger'
Assert-Equal (Get-Native "Call $fn $a 5") $oldY 'Same Y after reholster and subsequent trigger'
Assert-Equal (Get-Native "Call $fn $b 0") $oldB 'The other guard kept its independent post'
Assert-Equal (Get-Native "Call $fn $b 4") $oldXB 'Second guard X unchanged'
Assert-Equal (Get-Native "Call $fn $b 5") $oldYB 'Second guard Y unchanged'
$free='(CompileScript "FilthyCasual/City/FreeMode.txt")'
if((Get-Native "Call $free 0") -eq 0){Get-Native "Call $free 1"|Out-Null}
Assert-Equal (Get-Native 'Call (CompileScript "FilthyCasual/Forts/OpenCatalog.txt")') 1 'Workshop opened through the normal catalog'
Start-Sleep -Seconds 1
$stage='aaaObjectPlaceingQuest.Stage'
$idx='aaaObjectPlaceingQuest.FormListIndex'
$initial=Get-Native $idx
Cycle l
$next=Get-Native $idx
Assert-Equal ($next -ne $initial) $true 'Left trigger cycles the build preview'
Send-XR 'grip l 1';Start-Sleep -Milliseconds 300
Assert-Equal (Get-Native $idx) $next 'Left grip alone keeps the current blueprint'
Cycle l
Assert-Equal (Get-Native $idx) $initial 'Left grip plus trigger still cycles backward with native passthrough'
Send-XR 'grip l 0';Start-Sleep -Milliseconds 310
$built=Get-Content "$script:Repo/evidence/city-camp/placed.json" -Raw|ConvertFrom-Json
$existing=@{}
foreach($object in $built|Where-Object id -ne 'WaterWellRef'){
    $existing[$object.name]=Get-Native ('Call (CompileScript "FCSettlementFind.txt") '+$object.stage)
    Assert-Equal ('{0:X8}' -f ([long]$existing[$object.name] -band 4294967295)) $object.id "Existing $($object.name) identified before the draw"
}
Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.FormList') (Get-Native 'aaaWFAllPreviews') 'Native preview collection identified'
$piece="(ListGetNthForm aaaWFAllPreviews $initial)"
Assert-Equal (Get-Native $piece) (Get-Native 'aaaObjectPlaceingQuest.ActiveMarkerTemp') 'Stable catalog FormID matches the current preview'
$count='Call (CompileScript "FCQACountPiece.txt") '+$piece
$preCount=Get-Native $count
$preview=Get-Native 'aaaObjectPlaceingQuest.ActiveMarker'
Assert-Equal ($preview -ne 0) $true 'Unconfirmed Forts preview exists before drawing'
Draw-At-Shoulder 'Workshop'
for($i=0;$i -lt 14 -and ((Get-Native $stage) -ne 0);$i++){Start-Sleep -Milliseconds 250}
Assert-Equal (Get-Native $stage) 0 'Native Forts back path exited after the shoulder draw'
Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.ActiveMarker') 0 'Unconfirmed preview removed'
Stow 'Workshop'
Cycle r
Assert-Equal (Get-Native $stage) 0 'Reholster and trigger do not reopen or place a building'

Assert-Equal (Get-Native $count) $preCount 'Stock cancellation does not add or remove any committed instance of this FormID'
foreach($object in $built|Where-Object id -ne 'WaterWellRef'){
    Assert-Equal (Get-Native ('Call (CompileScript "FCSettlementFind.txt") '+$object.stage)) $existing[$object.name] "Same $($object.name) instance after withdrawing the preview"
}
Assert-Equal (Get-Native 'WaterWellRef.GetDisabled') 0 'Existing founding station remains available'
