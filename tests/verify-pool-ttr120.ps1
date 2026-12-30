$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot -Parent
$mo='D:\TTWVR\Filthy Flashlight'
$profile=Join-Path $mo 'profiles\TTWVR - Addon QA'
$qaMod=Join-Path $mo 'mods\Filthy Field QA'
$session=Join-Path $repo 'work\pool-ttr120-sim'
$equipDir=Join-Path $repo 'work\pool-equip-qa'
$native=Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games\FalloutNV'
$inbox=Join-Path $native 'NVVR-cmd.txt'
$addonLog='D:\SteamLibrary\steamapps\common\Fallout New Vegas\SeatedControls.log'
$poolLog='D:\SteamLibrary\steamapps\common\Fallout New Vegas\FilthyCasualPool.log'
$gameExe=Join-Path (Split-Path $addonLog) 'FalloutNV.exe'
$zip=Join-Path $repo 'outputs\Filthy-Casuals-TTR-1.2-Gameplay-QA.zip'
$outMp4=Join-Path $repo 'outputs\Filthy-Casuals-Pool-Demo.mp4'
$stopFile=Join-Path $session 'demo.stop'

if(!(Test-Path -LiteralPath (Join-Path $equipDir 'mod\Filthy Casual Pool Equipment.esp'))){
 & python "$repo\pool-vr\equipment_assets.py" --game-data "D:\SteamLibrary\steamapps\common\Fallout New Vegas\Data" --upstream "D:\TTW\Retired VR data\Previous profiles and mods\mods\Pool Tables Of The Mojave" --output "$equipDir" | Out-Null
 if($LASTEXITCODE -ne 0){throw 'Failed to build pool equipment mod'}
}

$links=@(
 @((Join-Path $mo 'mods\Filthy QA PoolTables'),'D:\TTW\Retired VR data\Previous profiles and mods\mods\Pool Tables Of The Mojave'),
 @((Join-Path $mo 'mods\Filthy QA PoolEquip'),"$equipDir\mod")
)
$createdLinks=@()

if(Get-Process FalloutNV,ModOrganizer -ErrorAction SilentlyContinue){throw 'Play session is open'}
foreach($slot in $profile,$qaMod,$session,$inbox){if(Test-Path -LiteralPath $slot){Remove-Item -LiteralPath $slot -Recurse -Force}}

$saved=@{}
foreach($file in @((Join-Path $mo 'ModOrganizer.ini'),(Join-Path $native 'TTWVR.state'),(Join-Path $native 'TTWVR.log'),(Join-Path $native 'TTWVR-prev.log'),$addonLog)){
 $saved[$file]=if(Test-Path -LiteralPath $file){[IO.File]::ReadAllBytes($file)}
}
function XR([string[]]$lines){& "$repo\xrsim\xrsim-cmd.ps1" -Dir $session -Lines $lines -Quiet | Out-Null}
function TTR([string]$line){
 if($game.HasExited){throw 'QA game exited'}
 $tmp="$inbox.pool"
 [IO.File]::WriteAllText($tmp,"console $line");[IO.File]::Move($tmp,$inbox)
 $until=[datetime]::UtcNow.AddSeconds(8)
 while($true){
  try{if(!(Test-Path -LiteralPath $inbox)){break}}catch{}
  if([datetime]::UtcNow -gt $until){throw "Unconsumed command $line"}
  Start-Sleep -Milliseconds 90
 }
}
function CoreCmd([string]$command){
 $inputFile=Join-Path $session 'game-command.txt';$tmp="$inputFile.tmp"
 [IO.File]::WriteAllText($tmp,$command);[IO.File]::Move($tmp,$inputFile)
 $deadline=(Get-Date).AddSeconds(5)
 while($true){
  try{if(!(Test-Path -LiteralPath $inputFile)){break}}catch{}
  if((Get-Date) -gt $deadline){throw "Core did not acknowledge $command"}
  Start-Sleep -Milliseconds 40
 }
}
function EvalGame([string]$expression){
 $firstLine=@(Get-Content -LiteralPath $addonLog).Count
 CoreCmd "expr $expression"
 $deadline=(Get-Date).AddSeconds(3)
 do{
  $result=Get-Content -LiteralPath $addonLog | Select-Object -Skip $firstLine | Select-String -SimpleMatch "TEST EXPR $expression =>" | Select-Object -Last 1
  if(!$result){Start-Sleep -Milliseconds 40}
 }until($result -or (Get-Date) -ge $deadline)
 if(!$result -or $result.Line -notmatch 'ok=1 type=(\d+) number=([^ ]+) form=([0-9A-F]+)'){return 0}
 if($Matches[1] -eq '2'){return $Matches[3]}
 return [double]::Parse($Matches[2],[cultureinfo]::InvariantCulture)
}
function Read-JsonRetry([string]$path){
 for($i=0;$i -lt 18;$i++){
  try{if(Test-Path -LiteralPath $path){return (Get-Content -LiteralPath $path -Raw | ConvertFrom-Json)}}catch{}
  Start-Sleep -Milliseconds 50
 }
 return $null
}
function Get-AddonState {
 CoreCmd 'sc_state'
 Start-Sleep -Milliseconds 60
 return (Read-JsonRetry "$session\addon-state.json")
}
function Get-PoolEquipmentRetry {
 for($i=0;$i -lt 25;$i++){
  $e=Read-JsonRetry "$session\pool-equipment.json"
  if($e -and $e.available -and $e.items -and $e.items.Count -ge 10){return $e}
  Start-Sleep -Milliseconds 100
 }
 throw 'pool-equipment.json incomplete'
}
function Face-PoolItem([int]$Item){
 for($turn=0;$turn -lt 14;$turn++){
  $a=Get-AddonState;$s=Read-JsonRetry "$session\state.json";$e=Get-PoolEquipmentRetry
  $head=if($a -and $a.nativeHeadTracking){$a.nativeHeadTracking}else{$s.head.pos}
  $target=$e.items[$Item].tracking
  $bearing=[Math]::Atan2(-($target[0]-$head[0]),-($target[2]-$head[2]))*180/[Math]::PI
  if([Math]::Abs($bearing) -lt 14){Write-Host ("FACED BALL {0}: bearing={1:F1} deg" -f $Item,$bearing);return}
  $dir=-[Math]::Sign($bearing)
  XR @("stick r $dir 0");Start-Sleep -Milliseconds 180
  XR @('stick r center');Start-Sleep -Milliseconds 480
 }
 Write-Host "WARN: Face-PoolItem $Item residual bearing"
}
function Pool-LookAt([double[]]$Target,[int]$Duration=550){
 $a=Get-AddonState;$s=Read-JsonRetry "$session\state.json"
 $head=if($a -and $a.nativeHeadTracking){$a.nativeHeadTracking}else{$s.head.pos}
 $dx=$Target[0]-$head[0];$dy=$Target[1]-$head[1];$dz=$Target[2]-$head[2]
 $yaw=[Math]::Atan2(-$dx,-$dz)*180/[Math]::PI
 $pitch=[Math]::Atan2($dy,[Math]::Sqrt($dx*$dx+$dz*$dz))*180/[Math]::PI
 XR @("head to {0:F3} {1:F3} {2:F3} {3:F3} {4:F3} 0 {5}" -f $s.head.pos[0],$s.head.pos[1],$s.head.pos[2],$yaw,$pitch,$Duration)
 Start-Sleep -Milliseconds ($Duration+100)
}
function Draw-PoolCueFromWheel {
 $env:SEATED_TEST_DIR=$session
 $view=Read-JsonRetry "$session\state.json"
 XR @("head to {0:F4} {1:F4} {2:F4} 0 -15 0 450" -f $view.head.pos[0],$view.head.pos[1],$view.head.pos[2])
 Start-Sleep -Milliseconds 520
 XR @('input clear','hand l to grip -.22 .82 -.26 0 15 0 350','hand r to grip .22 .82 -.26 0 -15 0 350')
 Start-Sleep -Milliseconds 420
 XR @('thumbrest l on');Start-Sleep -Milliseconds 180
 XR @('thumbrest r on');Start-Sleep -Milliseconds 90
 XR @('thumbrest r off');Start-Sleep -Milliseconds 110
 XR @('thumbrest r on');Start-Sleep -Milliseconds 250
 $chosen=$null;$a=$null
 for($page=0;$page -lt 8;$page++){
  $a=Get-AddonState
  if($a -and $a.openHand -eq 1){
   $chosen=@($a.previews | Where-Object form -eq 17222) | Select-Object -First 1
   if($chosen){break}
   XR @('btn a press 160');Start-Sleep -Milliseconds 350
  }else{
   Start-Sleep -Milliseconds 200
  }
 }
 if(!$chosen){throw "Pool Cue (17222) not found on weapon wheel (openHand=$($a.openHand))"}
 foreach($offset in @(.25,.25,.08,0,0)){
  [void](Get-AddonState)
  $poseJson=& python "$repo\tests\pool-weapon-pose.py" wheel $offset 2>&1
  if($LASTEXITCODE -ne 0){throw "Wheel pose failed: $poseJson"}
  $pose=$poseJson | ConvertFrom-Json
  XR @("hand r to grip {0:F5} {1:F5} {2:F5} 0 45 0 400" -f $pose.position[0],$pose.position[1],$pose.position[2])
  Start-Sleep -Milliseconds 480
  $a=Get-AddonState
  if($a -and $a.openHand -lt 0){break}
 }
 Start-Sleep -Milliseconds 950
 XR @('input clear')
 return ((EvalGame 'player.IsWeaponOut') -eq 1)
}
function Cue-Pose([string]$Mode,[string]$Hand){
 $env:SEATED_TEST_DIR=$session
 $poseJson=& python "$repo\tests\pool-weapon-pose.py" $Mode 2>&1
 if($LASTEXITCODE -ne 0){Write-Host "WARN cue pose $Mode : $poseJson";return $false}
 $pose=$poseJson | ConvertFrom-Json
 XR @("hand {0} to grip {1:F5} {2:F5} {3:F5} {4:F3} {5:F3} {6:F3} 480" -f $Hand,$pose.position[0],$pose.position[1],$pose.position[2],$pose.angles[0],$pose.angles[1],$pose.angles[2])
 Start-Sleep -Milliseconds 580
 return $true
}
function Move-BridgeToCue([double]$FromTip=.52){
 $w=Read-JsonRetry "$session\pool-weapon.json"
 $s=Read-JsonRetry "$session\state.json"
 $angles=$s.handL.ypr
 $target=@(0.,0.,0.)
 for($j=0;$j -lt 3;$j++){$target[$j]=$s.handL.pos[$j]+$w.tip[$j]-$FromTip*$w.axis[$j]-$w.bridgeSocket[$j]}
 XR @("hand l to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 450" -f $target[0],$target[1],$target[2],$angles[0],$angles[1],$angles[2])
 Start-Sleep -Milliseconds 580
}
function Aim-SupportedCueAtBall {
 for($attempt=0;$attempt -lt 20;$attempt++){
  $w=Read-JsonRetry "$session\pool-weapon.json"
  if(!$w -or $null -eq $w.stancePhase){Start-Sleep -Milliseconds 100;continue}
  if($w.stancePhase -ne 1){Write-Host "WARN: bridge phase=$($w.stancePhase)";return $false}
  $ball=(Get-PoolEquipmentRetry).items[8].tracking
  $toBall=@(0.,0.,0.);$distance=0.;$lever=0.;$along=0.
  for($j=0;$j -lt 3;$j++){
   $toBall[$j]=$ball[$j]-$w.rearSocket[$j];$distance+=$toBall[$j]*$toBall[$j]
   $along+=($ball[$j]-$w.tip[$j])*$w.axis[$j]
  }
  $distance=[Math]::Sqrt($distance)
  $side=0.
  for($j=0;$j -lt 3;$j++){
   $toBall[$j]/=$distance
   $lever+=($w.bridgeSocket[$j]-$w.rearSocket[$j])*$toBall[$j]
   $side+=[Math]::Pow($ball[$j]-$w.tip[$j]-$along*$w.axis[$j],2)
  }
  $side=[Math]::Sqrt($side)
  if($side -lt .008 -and $along -gt .03 -and $along -lt .18){
   Write-Host ("SIGHTED DEAD-CENTER: {0:F1} mm off ball, {1:F1} cm back" -f (1000*$side),(100*$along))
   return $true
  }
  $hand=(Read-JsonRetry "$session\state.json").handL
  $delta=@(0.,0.,0.);$length=0.
  for($j=0;$j -lt 3;$j++){
   $miss=$ball[$j]-$w.tip[$j]-$along*$w.axis[$j]
   $delta[$j]=$miss*$lever/$distance
   $length+=$delta[$j]*$delta[$j]
  }
  $step=[Math]::Min(.85,.045/[Math]::Max(.0001,[Math]::Sqrt($length)))
  $next=for($j=0;$j -lt 3;$j++){$hand.pos[$j]+$step*$delta[$j]}
  XR @('hand l to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 200' -f $next[0],$next[1],$next[2],$hand.ypr[0],$hand.ypr[1],$hand.ypr[2])
  Start-Sleep -Milliseconds 290
 }
 Write-Host "WARN: residual sight offset $([Math]::Round(1000*$side,1)) mm"
 return ($side -lt .022)
}

$game=$null;$rec=$null;$started=Get-Date
try{
 foreach($d in $session,$profile,$qaMod){[void][IO.Directory]::CreateDirectory($d)}
 Get-ChildItem -LiteralPath (Join-Path $mo 'profiles\TTWVR 1.2 - Filthy Flashlight') -File | Copy-Item -Destination $profile
 $save=[IO.Directory]::CreateDirectory((Join-Path $profile 'saves'))
 foreach($ext in 'fos','nvse'){Copy-Item -LiteralPath "D:\TTW\Retired VR data\Previous profiles and mods\profiles\TTWVR - Addon QA\saves\FC_Ready_Pool.$ext" -Destination $save.FullName}

 Add-Type -AssemblyName System.IO.Compression.FileSystem
 $arc=[IO.Compression.ZipFile]::OpenRead($zip)
 try{
  $want=@('Flashlight','Grip','Height','Walking','FieldRuntime','GameCore','GameInput','FilthyMenu','FingerGestures','WorldPanels','HolsterLayer','WeaponWheel','ReloadMode','ControllerRemapping','Pool')
  foreach($entry in $arc.Entries){
   if($entry.FullName -notmatch '^([^/]+)/(.+)$'){continue}
   $folder=$Matches[1];$rel=$Matches[2]
   if($folder -notin $want){continue}
   $dest=[IO.Path]::GetFullPath((Join-Path $qaMod $rel))
   [void][IO.Directory]::CreateDirectory((Split-Path $dest))
   [IO.Compression.ZipFileExtensions]::ExtractToFile($entry,$dest,$false)
  }
 }finally{$arc.Dispose()}

 foreach($pair in $links){
  if(Test-Path -LiteralPath $pair[0]){throw "Link occupied: $($pair[0])"}
  New-Item -ItemType Junction -Path $pair[0] -Target $pair[1] | Out-Null
  $createdLinks+=$pair[0]
 }
 foreach($f in 'plugins.txt','loadorder.txt'){
  $path=Join-Path $profile $f
  $lines=@([IO.File]::ReadAllLines($path)|Where-Object {$_ -notin 'UmDrivingVIIIb.esp','Filthy Casual Controls Book.esp','RobCo Eyebot.esp','Filthy Saloon Supplies.esp','Pool Table Minigame.esp','Filthy Casual Pool.esp','Filthy Casual Pool Equipment.esp'})
  $lines+='Pool Table Minigame.esp','Filthy Casual Pool.esp','Filthy Casual Pool Equipment.esp'
  [IO.File]::WriteAllLines($path,$lines)
 }
 $list=Join-Path $profile 'modlist.txt'
 $old=[IO.File]::ReadAllText($list) -replace '(?m)^\+(Filthy[^\r\n]*)','-$1'
 $prefix="+Filthy Field QA`r`n+Filthy QA PoolEquip`r`n+Filthy QA PoolTables`r`n"
 [IO.File]::WriteAllText($list,$prefix+$old)

 $launch=Join-Path $session 'launch.cmd'
 @("@echo off","set XR_RUNTIME_JSON=$repo\xrsim\runtime.json","set BVR_XRSIM_DIR=$session","set SEATED_TEST_DIR=$session","set SC_TEST_PRESENTATION=1","set SC_TEST_ISOLATE_BODY=1","set XR_API_LAYER_PATH=","set XR_ENABLE_API_LAYERS=",'set "PATH=C:\Program Files (x86)\Steam;%PATH%"',('cd /d "'+$mo+'"'),'"ModOrganizer.exe" -p "TTWVR - Addon QA" "Tale of Two Wastelands"') | Set-Content -LiteralPath $launch -Encoding ASCII
 Start-Process explorer.exe -ArgumentList ('"'+$launch+'"') -WindowStyle Hidden

 $until=(Get-Date).AddSeconds(75)
 do{
  Start-Sleep -Milliseconds 300
  $game=Get-Process FalloutNV -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq $gameExe -and $_.StartTime -ge $started} | Select-Object -First 1
  try{$s=Get-Content -Raw "$session\state.json" -ErrorAction Stop | ConvertFrom-Json}catch{$s=$null}
 }until(($game -and $s.sessionRunning -and $s.pid -eq $game.Id) -or (Get-Date) -gt $until)
 if(!$s.sessionRunning -or !$game){throw 'Simulator did not start'}

 XR @('spectator off','capture off','capture layers off','input clear','head pose 0 1.15 0 0 -18 0','hand l grip pose -.22 .84 -.30 0 12 0','hand r grip pose .22 .84 -.30 0 -12 0')
 Start-Sleep -Seconds 3
 XR 'btn a press 150';TTR 'load FC_Ready_Pool';Start-Sleep -Seconds 8
 for($m=0;$m -lt 5;$m++){if((EvalGame 'MenuMode') -gt 0){XR 'btn a press 150';Start-Sleep -Milliseconds 400}}

 # Stand tableside with MoveTo (135 units clear so Sunny walks freely around the table!)
 TTR 'player.AddItem 00004346 1';TTR 'player.SetWeaponOut 0';TTR 'CloseAllMenus'
 TTR 'player.MoveTo 00107D7B 135 0 -24';TTR 'player.SetAngle Z 270'
 Start-Sleep -Seconds 1
 $hpBefore=EvalGame 'player.GetAV Health';$deadBefore=EvalGame 'player.GetDead'
 Write-Host "PLAYER BEFORE MATCH: hp=$hpBefore dead=$deadBefore"

 # TURN 1: Start Play vs Sunny Smiles (mode 2) -> start recording -> watch Sunny walk up and break the 16-ball rack!
 TTR 'PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" 2'
 $limit=(Get-Date).AddSeconds(12)
 do{Start-Sleep -Milliseconds 200;$active=EvalGame 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"'}while(!$active -and (Get-Date) -lt $limit)
 Write-Host "MATCH VS SUNNY ACTIVE: $active"

 # Start composed right-eye Clip 1: Turn 1 (Sunny Smiles opening break!)
 $clip1=Join-Path $session 'clip1-sunny-break.mp4'
 $clip2=Join-Path $session 'clip2-player-and-sunny.mp4'
 $stop1=Join-Path $session 'stop1.flag'
 $stop2=Join-Path $session 'stop2.flag'
 XR 'video on'
 $rec=Start-Process python -ArgumentList @("$repo\tests\record-eyes.py",'--pid',"$($game.Id)",'--eye','right','--fps','30','--seconds','35','--out',"$clip1",'--stop-file',"$stop1") -PassThru -NoNewWindow
 $readyWait=(Get-Date).AddSeconds(12)
 while(!(Test-Path ($clip1 -replace '\.mp4$','.ready.json')) -and (Get-Date) -lt $readyWait){Start-Sleep -Milliseconds 150}

 $waitSunny1=(Get-Date).AddSeconds(35)
 $ms=$null;$sunnyOpened=$false
 while((Get-Date) -lt $waitSunny1){
  $ms=Read-JsonRetry "$session\pool-match-state.json"
  if($ms -and $ms.mode -eq 2 -and $ms.shots -ge 1 -and $ms.turn -eq 0 -and $ms.moving -eq 0){
   Write-Host "TURN 1 (SUNNY BREAK) DONE: shots=$($ms.shots) turn=$($ms.turn) cueBall=($($ms.balls[0][0]),$($ms.balls[0][1]))"
   $sunnyOpened=$true
   break
  }
  Start-Sleep -Milliseconds 250
 }
 Start-Sleep -Milliseconds 900
 [IO.File]::WriteAllText($stop1,'stop')
 if($rec -and !$rec.WaitForExit(15000)){$rec.Kill()};$rec=$null
 XR 'video off'
 if(!$sunnyOpened){throw "Sunny did not finish Turn 1 break (shots=$($ms.shots) turn=$($ms.turn) moving=$($ms.moving))"}

 # Helper: align player & hands on the EXACT ghost-ball pot line from pool-sunny-staging.py shot!
 function Stage-PlayerPotShot {
  $env:SEATED_TEST_DIR=$session
  $prevEAP=$ErrorActionPreference;$ErrorActionPreference='Continue'
  $placeJson=& python "$repo\tests\pool-sunny-staging.py" shot 2>&1
  $pyExit=$LASTEXITCODE
  $ErrorActionPreference=$prevEAP
  if($pyExit -ne 0){
   Write-Host "WARN: shot planner fallback to rail ($placeJson)"
   $placeJson=& python "$repo\tests\pool-sunny-staging.py" rail 2>&1
   if($LASTEXITCODE -ne 0){throw "Staging failed: $placeJson"}
  }
  $place=$placeJson | ConvertFrom-Json
  Write-Host ("PLAYER PLAN: kind=$($place.kind) obj=$($place.object) pocket=$($place.pocket) speed=$($place.speed)")
  TTR ("player.SetPos X {0:F2}" -f $place.address[0])
  TTR ("player.SetPos Y {0:F2}" -f $place.address[1])
  TTR 'player.SetPos Z 3457'
  XR @('head to 0 1.04 -.18 0 -22 0 450','hand r to grip .10 .82 -.05 0 -43 0 450','hand l to grip -.12 .84 -.42 0 10 0 450')
  Start-Sleep -Milliseconds 600
  Face-PoolItem 8
  $e=Get-PoolEquipmentRetry
  $ball=$e.items[8].tracking
  Pool-LookAt $ball 400
  # Re-query shot AFTER Face-PoolItem 8 so axis_tracking is in the exact current XR tracking frame!
  $place2Json=& python "$repo\tests\pool-sunny-staging.py" shot 2>&1
  if($LASTEXITCODE -eq 0){$place=$place2Json | ConvertFrom-Json}
  $fx=$place.axis_tracking[0];$fz=$place.axis_tracking[2]
  $fn=[Math]::Sqrt($fx*$fx+$fz*$fz)
  if($fn -gt 0.001){$fx/=$fn;$fz/=$fn}else{
   $s0=Read-JsonRetry "$session\state.json"
   $dx=$ball[0]-$s0.head.pos[0];$dz=$ball[2]-$s0.head.pos[2];$dn=[Math]::Sqrt($dx*$dx+$dz*$dz)
   $fx=$dx/$dn;$fz=$dz/$dn
  }
  # Right hand 1.32m behind cue ball along EXACT ghost-ball pot line; left bridge hand 0.50m behind, angled -55 deg from left.
  $lx=$ball[0]-0.50*$fx;$ly=$ball[1]+0.04;$lz=$ball[2]-0.50*$fz
  $rx=$ball[0]-1.32*$fx;$ry=$ball[1]+0.11;$rz=$ball[2]-1.32*$fz
  XR @(("hand l to grip {0:F4} {1:F4} {2:F4} -55 15 0 450" -f $lx,$ly,$lz),("hand r to grip {0:F4} {1:F4} {2:F4} 0 -43 0 450" -f $rx,$ry,$rz))
  Start-Sleep -Milliseconds 580
  [void](Cue-Pose 'bridge' 'l')
  XR @('trigger l .85');Start-Sleep -Milliseconds 480
  if(!(Aim-SupportedCueAtBall)){
   # Fallback to direct head->ball line if oblique angle exceeded bridge reach
   XR @('trigger l 0');Start-Sleep -Milliseconds 250
   $s0=Read-JsonRetry "$session\state.json"
   $dx=$ball[0]-$s0.head.pos[0];$dz=$ball[2]-$s0.head.pos[2];$dn=[Math]::Sqrt($dx*$dx+$dz*$dz)
   $fx=$dx/$dn;$fz=$dz/$dn
   $lx=$ball[0]-0.50*$fx;$ly=$ball[1]+0.04;$lz=$ball[2]-0.50*$fz
   $rx=$ball[0]-1.32*$fx;$ry=$ball[1]+0.11;$rz=$ball[2]-1.32*$fz
   XR @(("hand l to grip {0:F4} {1:F4} {2:F4} -55 15 0 400" -f $lx,$ly,$lz),("hand r to grip {0:F4} {1:F4} {2:F4} 0 -43 0 400" -f $rx,$ry,$rz))
   Start-Sleep -Milliseconds 500
   [void](Cue-Pose 'bridge' 'l')
   XR @('trigger l .85');Start-Sleep -Milliseconds 450
   [void](Aim-SupportedCueAtBall)
  }
  $w=Read-JsonRetry "$session\pool-weapon.json"
  Write-Host "HINGED STANCE: phase=$($w.stancePhase) bridgeLatched=$($w.bridgeLatched)"
  return $place
 }

 # TURN 2 SETUP: draw Pool Cue and line up real ghost-ball pot shot!
 $drawn=Draw-PoolCueFromWheel
 Write-Host "CUE DRAWN: $drawn eq=$(EvalGame 'player.GetEquippedObject 5') out=$(EvalGame 'player.IsWeaponOut')"
 [void](Stage-PlayerPotShot)

 # Start composed right-eye Clip 2: Real 6-Shot Back-and-Forth Match vs Smart Sunny AI!
 XR 'video on'
 $rec=Start-Process python -ArgumentList @("$repo\tests\record-eyes.py",'--pid',"$($game.Id)",'--eye','right','--fps','30','--seconds','78','--out',"$clip2",'--stop-file',"$stop2") -PassThru -NoNewWindow
 $readyWait=(Get-Date).AddSeconds(12)
 while(!(Test-Path ($clip2 -replace '\.mp4$','.ready.json')) -and (Get-Date) -lt $readyWait){Start-Sleep -Milliseconds 150}
 Start-Sleep -Milliseconds 400

 $msNow=Read-JsonRetry "$session\pool-match-state.json"
 for($turnIdx=2;$turnIdx -le 7;$turnIdx++){
  if(!$msNow -or $msNow.finished -ne 0){break}
  if($msNow.turn -eq 0){
   if($turnIdx -gt 2){[void](Stage-PlayerPotShot)}
   $beforeShots=$msNow.shots
   XR 'trigger r .25';Start-Sleep -Milliseconds 120
   XR 'trigger r .60';Start-Sleep -Milliseconds 120
   XR 'trigger r .98';Start-Sleep -Milliseconds 140
   XR 'trigger r 0';Start-Sleep -Milliseconds 400
   $hShot=Read-JsonRetry "$session\state.json"
   XR @("head to {0:F3} {1:F3} {2:F3} {3:F2} {4:F2} 0 450" -f $hShot.head.pos[0],($hShot.head.pos[1]+0.16),$hShot.head.pos[2],$hShot.head.ypr[0],($hShot.head.ypr[1]-4.0))
   Start-Sleep -Milliseconds 2400
   $rollWait=(Get-Date).AddSeconds(10)
   do{Start-Sleep -Milliseconds 220;$msNow=Read-JsonRetry "$session\pool-match-state.json"}while($msNow -and $msNow.moving -ne 0 -and (Get-Date) -lt $rollWait)
   $pk=0;for($bi=1;$bi -lt 16;$bi++){if($msNow.balls[$bi][4] -eq 0){$pk++}}
   Write-Host "TURN $turnIdx (PLAYER SHOT) DONE: shots=$($msNow.shots) (was $beforeShots) turn=$($msNow.turn) pocketed=$pk pGrp=$($msNow.playerGroup) oGrp=$($msNow.opponentGroup)"
   # Release bridge and step tableside facing table + wall scoreboard so we see Sunny mark any score!
   XR @('trigger l 0','hand l to grip -.22 .84 -.30 0 12 0 380','hand r to grip .22 .84 -.30 0 -12 0 380','head to 0 1.15 0 0 -18 0 380')
   Start-Sleep -Milliseconds 420
   TTR 'player.MoveTo 00107D7B 135 0 -24'
   Start-Sleep -Milliseconds 250
   Face-PoolItem 8
   $eView=Get-PoolEquipmentRetry
   Pool-LookAt $eView.items[8].tracking 350
   Start-Sleep -Milliseconds 1200
  }else{
   $beforeShots=$msNow.shots
   $waitSunny=(Get-Date).AddSeconds(24)
   while((Get-Date) -lt $waitSunny){
    $msCheck=Read-JsonRetry "$session\pool-match-state.json"
    if($msCheck -and $msCheck.shots -gt $beforeShots -and $msCheck.moving -eq 0 -and $msCheck.shotPending -eq 0){
     $msNow=$msCheck
     $pk=0;for($bi=1;$bi -lt 16;$bi++){if($msNow.balls[$bi][4] -eq 0){$pk++}}
     Write-Host "TURN $turnIdx (SMART SUNNY AI SHOT) DONE: shots=$($msNow.shots) turn=$($msNow.turn) pocketed=$pk pGrp=$($msNow.playerGroup) oGrp=$($msNow.opponentGroup)"
     break
    }
    Start-Sleep -Milliseconds 250
   }
   Start-Sleep -Milliseconds 1200
  }
  if($msNow -and $msNow.shots -ge 6){break}
 }
 Start-Sleep -Seconds 2
 if(Test-Path "$session\pool-chalkboard.json"){Write-Host "CHALKBOARD STATE: $((Get-Content -Raw "$session\pool-chalkboard.json").Trim())"}
 Start-Sleep -Seconds 2

 $hpAfter=EvalGame 'player.GetAV Health';$deadAfter=EvalGame 'player.GetDead'
 Write-Host "PLAYER AFTER MATCH: hp=$hpAfter dead=$deadAfter"
 if(Test-Path -LiteralPath $poolLog){Write-Host "POOL LOG END:`n$((Get-Content -Raw $poolLog).Trim())"}

 [IO.File]::WriteAllText($stop2,'stop')
 if($rec -and !$rec.WaitForExit(15000)){$rec.Kill()}
 XR 'video off'
 if((Test-Path -LiteralPath $clip1) -and (Test-Path -LiteralPath $clip2)){
  $listFile=Join-Path $session 'concat.txt'
  Set-Content -LiteralPath $listFile -Value @("file '$($clip1.Replace('\','/'))'","file '$($clip2.Replace('\','/'))'") -Encoding ASCII
  cmd /c "ffmpeg -y -f concat -safe 0 -i `"$listFile`" -c copy `"$outMp4`" >nul 2>&1"
 }
 if(Test-Path -LiteralPath $outMp4){Write-Host "POOL DEMO READY: $outMp4 ($((Get-Item -LiteralPath $outMp4).Length) bytes)"}
}finally{
 if($rec -and !$rec.HasExited){try{[IO.File]::WriteAllText($stopFile,'stop')}catch{};if(!$rec.WaitForExit(5000)){$rec.Kill()}}
 if($game -and !$game.HasExited){try{TTR 'qqq'}catch{};if(!$game.WaitForExit(6000)){$game.Kill();[void]$game.WaitForExit(5000)}}
 foreach($proc in @(Get-Process ModOrganizer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$mo\ModOrganizer.exe" -and $_.StartTime -ge $started})){if(!$proc.WaitForExit(6000)){$null=$proc.CloseMainWindow();[void]$proc.WaitForExit(4000)}}
 foreach($file in $saved.Keys){if($null -ne $saved[$file]){[IO.File]::WriteAllBytes($file,$saved[$file])}else{[IO.File]::Delete($file)}}
 foreach($lnk in $createdLinks){if(Test-Path -LiteralPath $lnk){[IO.Directory]::Delete($lnk,$false)}}
 foreach($d in $profile,$qaMod,$session,$equipDir){if(Test-Path -LiteralPath $d){Remove-Item -LiteralPath $d -Recurse -Force}}
 [IO.File]::Delete($inbox);[IO.File]::Delete("$inbox.pool")
}
