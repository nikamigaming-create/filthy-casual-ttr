$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot -Parent
$mo='D:\TTWVR\Filthy Flashlight'
$profile=Join-Path $mo 'profiles\TTWVR - Addon QA'
$qaMod=Join-Path $mo 'mods\Filthy Field QA'
$session=Join-Path $repo 'work\veh-creatures-sim'
$native=Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games\FalloutNV'
$inbox=Join-Path $native 'NVVR-cmd.txt'
$addonLog='D:\SteamLibrary\steamapps\common\Fallout New Vegas\SeatedControls.log'
$vehLog='D:\SteamLibrary\steamapps\common\Fallout New Vegas\FilthyCasualVehicles.log'
$gameExe=Join-Path (Split-Path $addonLog) 'FalloutNV.exe'
$zip=Join-Path $repo 'outputs\Filthy-Casuals-TTR-1.2-Gameplay-QA.zip'
$outMp4=Join-Path $repo 'outputs\Filthy-Casuals-Vehicles-Creatures-Demo.mp4'
$stopFile=Join-Path $session 'demo.stop'

$links=@(
 ,@((Join-Path $mo 'mods\Filthy QA Uhmatt'),'D:\TTW\Retired VR data\Previous profiles and mods\mods\Uhmatt Drivable Cars 8b')
)
$createdLinks=@()

if(Get-Process FalloutNV,ModOrganizer -ErrorAction SilentlyContinue){throw 'Play session is open'}
foreach($slot in $profile,$qaMod,$session,$inbox){if(Test-Path -LiteralPath $slot){Remove-Item -LiteralPath $slot -Recurse -Force}}

$saved=@{}
foreach($file in @((Join-Path $mo 'ModOrganizer.ini'),(Join-Path $native 'TTWVR.state'),(Join-Path $native 'TTWVR.log'),(Join-Path $native 'TTWVR-prev.log'),$addonLog,$vehLog)){
 $saved[$file]=if(Test-Path -LiteralPath $file){[IO.File]::ReadAllBytes($file)}
}
function XR([string[]]$lines){& "$repo\xrsim\xrsim-cmd.ps1" -Dir $session -Lines $lines -Quiet | Out-Null}
function TTR([string]$line){
 if($game.HasExited){throw 'QA game exited'}
 $tmp="$inbox.vc"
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
 $deadline=(Get-Date).AddSeconds(4)
 do{
  $result=Get-Content -LiteralPath $addonLog | Select-Object -Skip $firstLine | Select-String -SimpleMatch "TEST EXPR $expression =>" | Select-Object -Last 1
  if(!$result){Start-Sleep -Milliseconds 50}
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
  $want=@('Flashlight','Grip','Height','Walking','FieldRuntime','GameCore','GameInput','FilthyMenu','FingerGestures','WorldPanels','HolsterLayer','ReloadMode','ControllerRemapping','VehicleRuntime','GroundVehicles','CreatureRiding','FieldControllerArt')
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
 foreach($listFile in @('plugins.txt','loadorder.txt')){
  $p=Join-Path $profile $listFile
  $lines=@([IO.File]::ReadAllLines($p) | Where-Object {$_ -notin 'UmDrivingVIIIb.esp','Filthy Casual Controls Book.esp','RobCo Eyebot.esp','Filthy Saloon Supplies.esp'})
  $lines+='UmDrivingVIIIb.esp'
  [IO.File]::WriteAllLines($p,$lines)
 }
 $modlist=Join-Path $profile 'modlist.txt'
 $old=[IO.File]::ReadAllText($modlist) -replace '(?m)^\+(Filthy[^\r\n]*)','-$1'
 [IO.File]::WriteAllText($modlist,"+Filthy Field QA`r`n+Filthy QA Uhmatt`r`n"+$old)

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

 XR @('spectator off','capture off','capture layers off','input clear','head pose 0 1.11 0 0 -8 0','hand l grip pose -.25 .78 -.28 0 15 0','hand r grip pose .25 .78 -.28 0 -15 0')
 Start-Sleep -Seconds 3
 XR 'btn a press 150';TTR 'load SC_QA_fixture';Start-Sleep -Seconds 8
 XR 'btn a press 150';TTR 'cow WastelandNV -14 -20';Start-Sleep -Seconds 5
 TTR 'player.SetPosEx -54000 -78900 5400';TTR 'player.SetAngle Z 0';TTR 'set GameHour to 10';TTR 'player.SetWeaponOut 0';TTR 'player.SetGhost 1'
 Start-Sleep -Seconds 2

 # Spawn Uhmatt Jeep (008966 — real 2-seat open-top cab + rear doggo deck!) in front of player
 $carId=EvalGame 'player.PlaceAtMe (GetFormFromMod "UmDrivingVIIIb.esp" "008966") 1 220 0'
 Write-Host "SPAWNED JEEP: $carId"
 Start-Sleep -Seconds 1
 # Bring Sunny Smiles (human teammate) + Rex (FNV doggo teammate!) right next to the Jeep!
 TTR "SunnyRef.MoveTo $carId 90 0 0"
 TTR 'SunnyRef.SetPlayerTeammate 1'
 TTR "RexRef.MoveTo $carId -90 0 0"
 TTR 'RexRef.SetPlayerTeammate 1'
 Start-Sleep -Seconds 1

 # Start composed right-eye recording
 XR 'video on'
 $rec=Start-Process python -ArgumentList @("$repo\tests\record-eyes.py",'--pid',"$($game.Id)",'--eye','right','--fps','30','--seconds','36','--out',"$outMp4",'--stop-file',"$stopFile") -PassThru -NoNewWindow
 $readyWait=(Get-Date).AddSeconds(12)
 while(!(Test-Path ($outMp4 -replace '\.mp4$','.ready.json')) -and (Get-Date) -lt $readyWait){Start-Sleep -Milliseconds 150}
 Start-Sleep -Milliseconds 500

 # Enter car via Activate
 TTR "$carId.Activate player 1"
 Start-Sleep -Seconds 3
 # Glance right at seated eye height (1.28m) to show human companion + doggo seated inside the vehicle, then look forward and drive!
 XR @('head to 0 1.28 0 -42 -10 0 700')
 Start-Sleep -Seconds 2
 if(Test-Path "$session\companion-seating.json"){Write-Host "COMPANION SEATING: $((Get-Content -Raw "$session\companion-seating.json").Trim())"}
 XR @('head to 0 1.28 0 0 -6 0 600')
 Start-Sleep -Milliseconds 800
 # Drive forward with Right Trigger!
 XR @('trigger r .85')
 Start-Sleep -Seconds 3
 XR @('trigger r 0')
 Start-Sleep -Milliseconds 800
 # Exit car with B button
 XR @('btn b press 220')
 Start-Sleep -Seconds 2
 if(Test-Path "$session\companion-seating.json"){Write-Host "AFTER DISMOUNT: $((Get-Content -Raw "$session\companion-seating.json").Trim())"}

 # PART 2: FO3 + FNV Two-Headed Brahmin Riding!
 $brahminId=EvalGame 'player.PlaceAtMe CrBrahmin 1 110 0'
 Write-Host "SPAWNED BRAHMIN: $brahminId"
 Start-Sleep -Milliseconds 400
 TTR "player.MoveTo $brahminId 58 0 0"
 TTR 'player.SetAngle Z 270'
 Start-Sleep -Milliseconds 700
 # Reach both hands onto Brahmin's back and squeeze both grips to mount!
 $waitCand=(Get-Date).AddSeconds(5)
 while(!(Test-Path "$session\bighorner-state.json") -and (Get-Date) -lt $waitCand){Start-Sleep -Milliseconds 200}
 if(Test-Path "$session\bighorner-state.json"){
  $bs=Get-Content -Raw "$session\bighorner-state.json" | ConvertFrom-Json
  Write-Host "BRAHMIN CANDIDATE: ref=$($bs.ref) active=$($bs.active)"
  $p=$bs.back;$q=$bs.front
  XR @(
   ("hand l to grip {0:F3} {1:F3} {2:F3} 0 0 0 400" -f $p[0],($p[1]+0.05),$p[2]),
   ("hand r to grip {0:F3} {1:F3} {2:F3} 0 0 0 400" -f $q[0],($q[1]+0.05),$q[2])
  )
  Start-Sleep -Milliseconds 500
  XR @('grip l .95','grip r .95')
  Start-Sleep -Seconds 3
  if(Test-Path "$session\bighorner-state.json"){Write-Host "BRAHMIN MOUNTED: $((Get-Content -Raw "$session\bighorner-state.json").Trim())"}
  # Steer forward on the Two-Headed Brahmin!
  XR @('stick l 0 .85')
  Start-Sleep -Seconds 3
  XR @('stick l 0 0','grip l 0','grip r 0','btn b press 220')
  Start-Sleep -Seconds 2
 }else{
  Write-Host "WARN: bighorner-state.json not written for Brahmin"
 }

 if(Test-Path -LiteralPath $vehLog){Write-Host "VEHICLE LOG:`n$((Get-Content -Raw $vehLog).Trim())"}
 [IO.File]::WriteAllText($stopFile,'stop')
 if($rec -and !$rec.WaitForExit(15000)){$rec.Kill()}
 XR 'video off'
 if(Test-Path -LiteralPath $outMp4){Write-Host "VEHICLES+CREATURES DEMO READY: $outMp4 ($((Get-Item -LiteralPath $outMp4).Length) bytes)"}
}finally{
 if($rec -and !$rec.HasExited){try{[IO.File]::WriteAllText($stopFile,'stop')}catch{};if(!$rec.WaitForExit(5000)){$rec.Kill()}}
 if($game -and !$game.HasExited){try{TTR 'qqq'}catch{};if(!$game.WaitForExit(6000)){$game.Kill();[void]$game.WaitForExit(5000)}}
 foreach($proc in @(Get-Process ModOrganizer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$mo\ModOrganizer.exe" -and $_.StartTime -ge $started})){if(!$proc.WaitForExit(6000)){$null=$proc.CloseMainWindow();[void]$proc.WaitForExit(4000)}}
 foreach($file in $saved.Keys){if($null -ne $saved[$file]){[IO.File]::WriteAllBytes($file,$saved[$file])}else{[IO.File]::Delete($file)}}
 foreach($lnk in $createdLinks){if(Test-Path -LiteralPath $lnk){[IO.Directory]::Delete($lnk,$false)}}
 foreach($d in $profile,$qaMod,$session){if(Test-Path -LiteralPath $d){Remove-Item -LiteralPath $d -Recurse -Force}}
 [IO.File]::Delete($inbox);[IO.File]::Delete("$inbox.vc")
}
