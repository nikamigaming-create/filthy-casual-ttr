$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot -Parent
$mo='D:\TTWVR\Filthy Flashlight'
$profile=Join-Path $mo 'profiles\TTWVR - Addon QA'
$qaMod=Join-Path $mo 'mods\Filthy Field QA'
$session=Join-Path $repo 'work\vbt-demo-sim'
$native=Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games\FalloutNV'
$inbox=Join-Path $native 'NVVR-cmd.txt'
$addonLog='D:\SteamLibrary\steamapps\common\Fallout New Vegas\SeatedControls.log'
$gameExe=Join-Path (Split-Path $addonLog) 'FalloutNV.exe'
$zip=Join-Path $repo 'outputs\Filthy-Casuals-TTR-1.2-Gameplay-QA.zip'
$outMp4=Join-Path $repo 'outputs\Filthy-Casuals-Vertibird-Base-Troops-Demo.mp4'
$stopFile=Join-Path $session 'demo.stop'

$links=@(
 @((Join-Path $mo 'mods\Filthy QA Vertibird'),'D:\TTW\Retired VR data\Previous profiles and mods\mods\Vertibird Player Home 4.18'),
 @((Join-Path $mo 'mods\Filthy QA PilotInside'),'D:\TTW\Retired VR data\Previous profiles and mods\mods\Vertibird Player Home - Pilot Inside'),
 @((Join-Path $mo 'mods\Filthy QA Forts'),'D:\TTW\Retired VR data\Previous profiles and mods\mods\Wasteland Forts'),
 @((Join-Path $mo 'mods\Filthy QA Enclave'),'D:\TTW\Retired VR data\Previous profiles and mods\mods\Enclave Commander - Optional Original')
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
 $tmp="$inbox.vbt"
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

$game=$null;$rec=$null;$started=Get-Date
try{
 foreach($d in $session,$profile,$qaMod){[void][IO.Directory]::CreateDirectory($d)}
 Get-ChildItem -LiteralPath (Join-Path $mo 'profiles\TTWVR 1.2 - Filthy Flashlight') -File | Copy-Item -Destination $profile
 $save=[IO.Directory]::CreateDirectory((Join-Path $profile 'saves'))
 foreach($ext in 'fos','nvse'){Copy-Item -LiteralPath "D:\TTW\Retired VR data\Previous profiles and mods\profiles\TTWVR - Addon QA\saves\SC_QA_fixture.$ext" -Destination $save.FullName}

 Add-Type -AssemblyName System.IO.Compression.FileSystem
 $arc=[IO.Compression.ZipFile]::OpenRead($zip)
 try{
  $want=@('Flashlight','Grip','Height','Walking','FieldRuntime','GameCore','GameInput','FilthyMenu','FingerGestures','WorldPanels','HolsterLayer','ReloadMode','ControllerRemapping','VehicleRuntime','VertibirdFlight','Settlements','TroopCommand','FieldControllerArt')
  foreach($entry in $arc.Entries){
   if($entry.FullName -notmatch '^([^/]+)/(.+)$'){continue}
   $folder=$Matches[1];$rel=$Matches[2]
   if($folder -notin $want){continue}
   $dest=[IO.Path]::GetFullPath((Join-Path $qaMod $rel))
   [void][IO.Directory]::CreateDirectory((Split-Path $dest))
   [IO.Compression.ZipFileExtensions]::ExtractToFile($entry,$dest,$false)
  }
 }finally{$arc.Dispose()}

 $udf=Join-Path $qaMod 'NVSE/user_defined_functions'
 [void][IO.Directory]::CreateDirectory($udf)
 Copy-Item -LiteralPath 'D:\TTW\Retired VR data\Previous profiles and mods\mods\TTWVR - Vertibird Development\NVSE\user_defined_functions\FCVertibirdTest.txt' -Destination $udf

 foreach($pair in $links){
  if(Test-Path -LiteralPath $pair[0]){throw "Link occupied: $($pair[0])"}
  New-Item -ItemType Junction -Path $pair[0] -Target $pair[1] | Out-Null
  $createdLinks+=$pair[0]
 }
 foreach($f in 'plugins.txt','loadorder.txt'){
  $path=Join-Path $profile $f
  $lines=@([IO.File]::ReadAllLines($path)|Where-Object {$_ -notin 'UmDrivingVIIIb.esp','Filthy Casual Controls Book.esp','RobCo Eyebot.esp','Filthy Saloon Supplies.esp','Player Vertibird.esm','Vertibird Player Home - pilot inside.esp','Wasteland Forts.esm','EnclaveCommanderNV.esm'})
  $lines+='Player Vertibird.esm','Vertibird Player Home - pilot inside.esp','Wasteland Forts.esm','EnclaveCommanderNV.esm'
  [IO.File]::WriteAllLines($path,$lines)
 }
 $list=Join-Path $profile 'modlist.txt'
 $old=[IO.File]::ReadAllText($list) -replace '(?m)^\+(Filthy[^\r\n]*)','-$1'
 $prefix="+Filthy Field QA`r`n+Filthy QA Enclave`r`n+Filthy QA Forts`r`n+Filthy QA PilotInside`r`n+Filthy QA Vertibird`r`n"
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

 # Natural relaxed human VR stance (no crossed arms!)
 XR @('spectator off','capture off','capture layers off','input clear','head pose 0 1.11 0 0 -8 0','hand l grip pose -.25 .78 -.28 0 15 0','hand r grip pose .25 .78 -.28 0 -15 0')
 Start-Sleep -Seconds 3
 XR 'btn a press 150';TTR 'load SC_QA_fixture';Start-Sleep -Seconds 8
 XR 'btn a press 150';TTR 'cow WastelandNV -14 -20';Start-Sleep -Seconds 5
 TTR 'player.SetPosEx -54000 -78900 5400';TTR 'player.SetAngle Z 0';TTR 'set GameHour to 10';TTR 'player.SetWeaponOut 0';TTR 'player.SetGhost 1'
 TTR 'player.AddItem aaaWFPlanJunkWall1 1';TTR 'player.AddItem aaaSettlementGuardTowerING 1';TTR 'player.AddItem SpareParts 800';TTR 'player.AddItem TMMiscWood 800';TTR 'player.AddItem ScrapMetal 800';TTR 'player.AddItem aaaWFStone 800'
 TTR 'set aaaWFBuildGround to 1';TTR 'set aaaWFBuildCat to 6';TTR 'set J3XVertibirdAIQuest.iActiveSquad to 1'
 Start-Sleep -Seconds 1

 $enclaveLog='D:\SteamLibrary\steamapps\common\Fallout New Vegas\FilthyCasualEnclave.log'
 if(Test-Path -LiteralPath $enclaveLog){Write-Host "ENCLAVE LOG: $((Get-Content -Raw $enclaveLog).Trim())"}
 # Start composed right-eye recording
 XR 'video on'
 $rec=Start-Process python -ArgumentList @("$repo\tests\record-eyes.py",'--pid',"$($game.Id)",'--eye','right','--fps','30','--seconds','60','--out',"$outMp4",'--stop-file',"$stopFile") -PassThru -NoNewWindow
 $readyWait=(Get-Date).AddSeconds(12)
 while(!(Test-Path ($outMp4 -replace '\.mp4$','.ready.json')) -and (Get-Date) -lt $readyWait){Start-Sleep -Milliseconds 150}

 # === ACT 1: BASE BUILDING WITH SHRUNK ALIEN BLASTER & REAL VR PLACEMENT RAY ===
 XR @('head to 0 1.11 0 -4 -10 0 700','hand l to grip -.20 .86 -.34 -8 45 -8 700','hand r to grip .20 .86 -.36 -12 48 5 700');Start-Sleep -Milliseconds 850
 $null=EvalGame 'Call aaaWFBuildCatFN 0'
 Start-Sleep -Milliseconds 1100
 $target=EvalGame 'ListGetFormIndex aaaWFFortPlanItems aaaWFPlanJunkWall1'
 for($i=0;$i -lt 25;$i++){
  if((EvalGame 'aaaObjectPlaceingQuest.FormListIndex') -eq $target){break}
  XR 'stick r 0 -1';Start-Sleep -Milliseconds 130;XR 'stick r 0 0';Start-Sleep -Milliseconds 300
 }
 Write-Host "PLAN SELECT: target=$target actual=$(EvalGame 'aaaObjectPlaceingQuest.FormListIndex') disabled=$(EvalGame 'aaaObjectPlaceingQuest.Activemarker.GetDisabled') loaded3d=$(EvalGame 'aaaObjectPlaceingQuest.Activemarker.Is3DLoaded')"
 # Smoothly sweep the VR placement ray across the ground while holding right grip, then place wall!
 XR @('head to 0 1.11 0 0 -12 0 600','hand r to grip .20 .86 -.36 -12 48 5 600');Start-Sleep -Milliseconds 700
 XR @('grip r 1','hand r to grip .20 .86 -.36 12 48 5 1600');Start-Sleep -Milliseconds 1750
 XR 'grip r 0';Start-Sleep -Milliseconds 1100
 if(Test-Path "$session/enclave-state.json"){Write-Host "BUILD STATE: $((Get-Content -Raw "$session/enclave-state.json").Trim())"}
 Write-Host "BUILD STAGE BEFORE A: $(EvalGame 'aaaObjectPlaceingQuest.Stage')"
 XR 'btn a press 180';Start-Sleep -Milliseconds 1400
 Write-Host "BUILD STAGE AFTER A1: $(EvalGame 'aaaObjectPlaceingQuest.Stage')"
 XR 'btn a press 180';Start-Sleep -Milliseconds 1600
 Write-Host "POST-BUILD STAGE: $(EvalGame 'aaaObjectPlaceingQuest.Stage')"
 # Exit build mode cleanly (hold B)
 XR 'btn b press 1600';Start-Sleep -Milliseconds 1800

 # === ACT 2: REAL TROOPS & ENCLAVE FIELD KIT COMMAND ===
 for($i=0;$i -lt 3;$i++){
  $null=EvalGame 'player.PlaceAtMe (GetFormFromMod "EnclaveCommanderNV.esm" "034EBA") 1 180 0'
  Start-Sleep -Milliseconds 250
 }
 TTR 'set J3XAlphaSquadGlobalCommand to 1'
 TTR 'ResetQuest J3XRadioMenu';TTR 'StartQuest J3XRadioMenu'
 Start-Sleep -Milliseconds 900
 # Aim Alien Blaster toward troops & newly built wall, glance around cleanly!
 XR @('hand l to grip -.20 .88 -.34 -8 42 -6 850','hand r to grip .22 .86 -.32 4 42 4 850','head to 0 1.11 0 -10 -10 0 850');Start-Sleep -Milliseconds 1400
 XR @('head to 0 1.11 0 10 -8 0 1000');Start-Sleep -Milliseconds 1200
 XR 'btn b press 180';Start-Sleep -Milliseconds 700
 if((EvalGame 'MenuMode') -gt 0){TTR 'CloseAllMenus';Start-Sleep -Milliseconds 800}
 Start-Sleep -Milliseconds 800
 if(Test-Path "$session/enclave-state.json"){Write-Host "ACT2 STATE: $((Get-Content -Raw "$session/enclave-state.json").Trim())"}

 # === ACT 3: VERTIBIRD COCKPIT + LIVE GREEN BELLY-CAM MFD + TWO-HAND PHYSICAL FLIGHT ===
 $null=EvalGame 'Call (CompileScript "FCVertibirdTest.txt") 2';Start-Sleep -Milliseconds 1800
 $null=EvalGame 'Call (CompileScript "FCVertibirdTest.txt") 0';Start-Sleep -Milliseconds 1800
 $null=EvalGame 'Call (CompileScript "FCVertibirdTest.txt") 1';Start-Sleep -Milliseconds 900;XR 'btn a press 160'
 $limit=(Get-Date).AddSeconds(12)
 while(!(Test-Path "$session/flight-control.json") -and (Get-Date) -lt $limit){Start-Sleep -Milliseconds 200}
 Start-Sleep -Milliseconds 900
 if(Test-Path "$session/flight-control.json"){
  $fc=Get-Content -Raw "$session/flight-control.json" | ConvertFrom-Json
  $ls=$fc.sockets[0];$rs=$fc.sockets[1]
  # Smoothly place both VR hands directly on the Collective & Cyclic sockets, grip, and fly while viewing the embedded forward nose monitor!
  XR @('head to 0 1.11 0 4 -12 0 700',"hand l to grip $($ls[0]) $($ls[1]) $($ls[2]) 0 0 0 700","hand r to grip $($rs[0]) $($rs[1]) $($rs[2]) 0 0 0 700")
  Start-Sleep -Milliseconds 850
  XR @('grip l 1','grip r 1');Start-Sleep -Milliseconds 450
  # Fly with physical Collective (lift) + Cyclic (forward/right), plus smooth thumbstick turn
  XR @("hand l to grip $($ls[0]) $($ls[1]+0.08) $($ls[2]) 0 0 0 1100","hand r to grip $($rs[0]+0.05) $($rs[1]) $($rs[2]-0.07) 0 0 0 1100",'stick l 0.35 0.5','stick r 0.25 0.45')
  Start-Sleep -Seconds 2
  Write-Host "VERTIBIRD FLIGHT: $((Get-Content -Raw "$session/flight-control.json").Trim())"
  if(Test-Path "$session/flight-state.json"){Write-Host "VERTIBIRD STATE: $((Get-Content -Raw "$session/flight-state.json").Trim())"}
  XR @('stick l 0 0','stick r 0 0',"hand r to grip $($rs[0]-0.04) $($rs[1]) $($rs[2]-0.06) 0 0 0 1100",'head to 0 1.11 0 0 -10 0 1100');Start-Sleep -Milliseconds 1500
  XR @('grip l 0','grip r 0')
 }

 [IO.File]::WriteAllText($stopFile,'stop')
 if($rec -and !$rec.WaitForExit(15000)){$rec.Kill()}
 XR 'video off'
 if(!(Test-Path -LiteralPath $outMp4)){throw 'Demo MP4 was not written'}
 Write-Host "VBT DEMO READY: $outMp4 ($((Get-Item -LiteralPath $outMp4).Length) bytes)"
}finally{
 if($rec -and !$rec.HasExited){try{[IO.File]::WriteAllText($stopFile,'stop')}catch{};if(!$rec.WaitForExit(5000)){$rec.Kill()}}
 if($game -and !$game.HasExited){try{TTR 'qqq'}catch{};if(!$game.WaitForExit(6000)){$game.Kill();[void]$game.WaitForExit(5000)}}
 foreach($proc in @(Get-Process ModOrganizer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$mo\ModOrganizer.exe" -and $_.StartTime -ge $started})){if(!$proc.WaitForExit(6000)){$null=$proc.CloseMainWindow();[void]$proc.WaitForExit(4000)}}
 foreach($file in $saved.Keys){if($null -ne $saved[$file]){[IO.File]::WriteAllBytes($file,$saved[$file])}else{[IO.File]::Delete($file)}}
 foreach($lnk in $createdLinks){if(Test-Path -LiteralPath $lnk){[IO.Directory]::Delete($lnk,$false)}}
 foreach($d in $profile,$qaMod,$session){if(Test-Path -LiteralPath $d){Remove-Item -LiteralPath $d -Recurse -Force}}
 [IO.File]::Delete($inbox);[IO.File]::Delete("$inbox.vbt")
}
