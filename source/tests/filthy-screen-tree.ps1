. "$PSScriptRoot/runtime-helpers.ps1"
$gameId=(Get-Content "$script:Session/state.json" -Raw|ConvertFrom-Json).pid
$ttr=((Get-Process -Id $gameId).Modules | Where-Object ModuleName -eq 'TTWVR.dll').BaseAddress.ToInt64().ToString('X')
function Page {
 for($i=0;$i -lt 12;$i++){
  try{$p=Get-Content "$script:Session/wrist-settings-state.json" -Raw|ConvertFrom-Json;if($p.pid -eq $gameId){return $p}}catch{}
  Start-Sleep -Milliseconds 50
 }
 throw 'No current device page'
}
function Click([int]$id){Send-Game ('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::{0})' -f $id)|Out-Null;Start-Sleep -Milliseconds 250}
function Press([string]$b){Send-XR "btn $b press 150";Start-Sleep -Milliseconds 320}
function Grip{Send-XR 'grip r 1';Start-Sleep -Milliseconds 200;Send-XR 'grip r 0';Start-Sleep -Milliseconds 360}
function Controls {Send-Game 'sc_controls_state'|Out-Null;Get-Content "$script:Session/controls-state.json" -Raw|ConvertFrom-Json}
function Owner([string]$name){
 if($arm){$raw=& python "$PSScriptRoot/native-wrist-state.py" $gameId $ttr;Assert-Equal ([int](($raw -split ' ')[0])) 3 "$name wrist owner"}
 else{$stack=& python "$PSScriptRoot/native-full-stack.py" $gameId $ttr;Assert-Equal ($stack -match 'TTR owner 1005 pending 0 stack \[1005, (0, ){8}0\]') $true "$name full owner and exclusive stack"}
}
function State([string]$name){$v=Page;Assert-Equal ($v.title -like $name) $true "$device shows $name";Owner $v.title}
function Row([string]$label){
 $v=Page;$n=[array]::IndexOf(@($v.labels),$label);if($n -lt 0){throw "$device / $($v.title) missing $label"}
 for($i=0;$i -le $v.count;$i++){
  $v=Page
  if($arm){
   if($v.selected -eq $n){Press a;return}
   Send-XR 'click r press 140';Start-Sleep -Milliseconds 230
  }else{
   $first=[math]::Clamp([int]$v.selected-2,0,[math]::Max(0,[int]$v.count-5))
   if($n -ge $first -and $n -lt $first+5){Click (7120+$n-$first);return}
   if($n -lt $first){Click 7117}else{Click 7118}
  }
 }
 throw "$device could not navigate to $label"
}
function Back {if($arm){Press b}else{Click 7116}}
function Visit([string]$label,[string]$expected){Row $label;State $expected;Back}
function Binding {
 Row 'Controller mapping';State 'CONTROLS / SLOT *'
 $before=(Controls).bindings[0][0];Assert-Equal $before 0 "$device isolated default source"
 if($arm){Press a}else{Click 7120}
 Assert-Equal (Controls).phase 2 "$device capturing a binding"
 Press x;Assert-Equal (Controls).phase 3 "$device confirmation opened"
 Press a;Assert-Equal (Controls).bindings[0][0] 2 "$device applied new physical source"
 Press b;Start-Sleep -Milliseconds 320;State 'GENERAL SETTINGS'
 Row 'Controller mapping';State 'CONTROLS / SLOT *'
 Assert-Equal (Controls).bindings[0][0] 2 "$device binding survived closing and reopening"
 Press y;Assert-Equal (Controls).bindings[0][0] $before "$device restored original source"
 Press b;State 'GENERAL SETTINGS'
}
Send-XR @('input clear','profile touch','head valid on','head pose 0 1.11 0 8 -29 0')
if($env:FC_TEST_POOL -eq '1'){
 . "$PSScriptRoot/pool-equipment-helpers.ps1"
 Load-ReadyPool
 Send-Game @('CloseAllMenus','Call (CompileScript "FilthyCasualPool/ChooseMode.txt") 0')|Out-Null
 Start-Sleep -Seconds 2
 Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 1 'Practice rack is active in the saloon'
}else{
 Send-Game 'load FC_RC18_Clean_Goodsprings'|Out-Null;Start-Sleep -Seconds 6
}
Send-Game @('CloseAllMenus','player.SetWeaponOut 0')|Out-Null
$arm=($env:FC_TEST_WRIST -eq '1')
$device=if($arm){'wrist'}else{'projection'}
if($arm){
 Send-XR @('head to 0 1.11 0 8 -29 0 520','hand l to grip -.07 .97 -.45 -12 47 152 520','hand r to grip -.045 .96 -.28 0 -15 0 520')
 Start-Sleep -Milliseconds 730;Send-XR 'trigger r .99';Start-Sleep -Milliseconds 300
 for($i=0;$i -lt 6;$i++){Grip;$raw=& python "$PSScriptRoot/native-wrist-state.py" $gameId $ttr;if((($raw -split ' ')[0]) -eq '3'){break}}
 Send-XR 'trigger r 0';Start-Sleep -Milliseconds 350
}else{Send-Game 'TogglePipBoy 1002'|Out-Null;Start-Sleep -Milliseconds 750;Click 7101}
State 'GENERAL SETTINGS'
$available=[int](Page).availablePages
Write-Output "$device available tab mask $available"
if($env:FC_TEST_POOL -eq '1'){
 Assert-Equal (($available -band 16) -ne 0) $true "$device Pool tab appears during a rack"
 if($arm){for($i=0;$i -lt 6 -and (Page).title -ne 'POOL';$i++){Grip}}else{Click 7128}
 State 'POOL'
 $settings=Page
 $mode=@($settings.labels|Where-Object {$_ -match 'Shot mode|Shot style|Stroke mode'})[0]
 if(!$mode){throw "Missing shot mode in $($settings.labels -join ', ')"}
 $n=[array]::IndexOf(@($settings.labels),$mode)
 Row $mode;Assert-Equal ((Page).values[$n] -ne $settings.values[$n]) $true "$device shot mode changed"
 Row $mode;Assert-Equal (Page).values[$n] $settings.values[$n] "$device shot mode restored"
 Row 'End match';Assert-Equal ((Page).values -contains 'Confirm') $true "$device end-match confirmation"
 Owner 'Pool confirmation';return
}
Binding
Visit 'Seated height' 'SEATED HEIGHT*'
Visit 'Sprint' 'SPRINT'
Row 'Wrist flashlight';State 'WRIST FLASHLIGHT';Visit 'Lamp position' 'WRIST FLASHLIGHT / POSITION';Back
Row 'Hands and movement';State 'HANDS AND MOVEMENT';Visit 'Hands' 'HANDS';Visit 'Movement zones' 'MOVEMENT ZONES';Back
Row 'Features';State 'FEATURES 1 / *'
$total=[int](((Page).title -split '/')[-1])
for($i=2;$i -le $total;$i++){Row 'Next page';State "FEATURES $i / *"}
Back
State 'GENERAL SETTINGS'
$names=@('General','Eyebot','Voice','Pool','Workshop','Equipment')
for($j=1;$j -lt $names.Count;$j++){
 $name=$names[$j]
 if(!($available -band (1 -shl ($j+1)))){
  if($name -eq 'Pool'){
   Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 "$device hides Pool outside a match"
  }else{Write-Output "UNAVAILABLE $device / $name"}
  continue
 }
 if($arm){Grip}else{Click (7125+$j)}
 Owner $name
 switch($name){
  'Eyebot' {
   Click 7107
   Assert-Equal (Get-Content "$script:Session/eyebot-arm-state.json" -Raw|ConvertFrom-Json).library 1 "$device opens Eyebot clips"
   Owner 'Eyebot clips';Click 7110
   Assert-Equal (Get-Content "$script:Session/eyebot-arm-state.json" -Raw|ConvertFrom-Json).library 0 "$device exits Eyebot clips"
   Owner 'Eyebot return'
  }
  'Voice' {State 'ROBCO VOICE TERMINAL'}
  'Pool' {State '*POOL*'}
  'Workshop' {
   State 'ROBCO SETTLEMENTS'
   if((Page).labels -contains "Who's Who"){
    Row "Who's Who";State "WHO'S WHO";Row 'Mojave groups'
    for($i=0;$i -lt 8 -and (Page).title -eq "WHO'S WHO";$i++){Row ((Page).labels[0])}
    Assert-Equal ((Page).labels -contains 'Representative') $true "$device opens an individual faction"
    $faction=(Page).title;Owner $faction
    Row 'Compare factions';State 'COMPARE WITH'
    for($i=0;$i -lt 8 -and (Page).title -eq 'COMPARE WITH';$i++){Row ((Page).labels[0])}
    State 'FACTION RELATIONS';Back;State $faction
    for($i=0;$i -lt 10 -and (Page).title -ne 'ROBCO SETTLEMENTS';$i++){Back}
    State 'ROBCO SETTLEMENTS'
   }
   if((Page).labels -contains 'Browse pieces'){Row 'Browse pieces';State 'BUILD CATALOG';Back}
   if((Page).labels -contains 'Settlers and jobs'){Row 'Settlers and jobs';State 'SETTLERS';Back}
  }
  'Equipment' {
   State 'EQUIPMENT';$homes=@((Page).labels)
   if('Holsters' -in $homes){Visit 'Holsters' 'HOLSTER PROFILES'}
   if('Wheels' -in $homes){Row 'Wheels';State 'EQUIPMENT WHEELS';$wheels=@((Page).labels);foreach($wheel in $wheels){Row $wheel;State $wheel;Row ((Page).labels[1]);Assert-Equal ((Page).labels -contains 'Save profile') $true "$device $wheel opens editable slots";Owner 'Wheel slots';Row 'Slot 1';State 'Select item for slot 1';Back;Back;Back};Back}
   if('Kits' -in $homes){Visit 'Kits' 'EQUIPMENT KITS'}
  }
 }
}
if($arm){Grip}else{Click 7125}
State 'GENERAL SETTINGS'
