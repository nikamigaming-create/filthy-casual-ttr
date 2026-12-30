$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot -Parent
$mo='D:\TTWVR\Filthy Flashlight'
$profile=Join-Path $mo 'profiles\TTWVR - Addon QA'
$qaMod=Join-Path $mo 'mods\Filthy Field QA'
$session=Join-Path $repo 'work\eyebot-demo-sim'
$native=Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games\FalloutNV'
$inbox=Join-Path $native 'NVVR-cmd.txt'
$addonLog='D:\SteamLibrary\steamapps\common\Fallout New Vegas\SeatedControls.log'
$gameExe=Join-Path (Split-Path $addonLog) 'FalloutNV.exe'
$zip=Join-Path $repo 'outputs\Filthy-Casuals-TTR-1.2-Gameplay-QA.zip'
$rawEye=Join-Path $session 'eyebot-pov.mp4'
$outMp4=Join-Path $repo 'outputs\Filthy-Casuals-Eyebot-Demo.mp4'
$stopFile=Join-Path $session 'demo.stop'

if(Get-Process FalloutNV,ModOrganizer -ErrorAction SilentlyContinue){throw 'Play session is open'}
foreach($slot in $profile,$qaMod,$session,$inbox){if(Test-Path -LiteralPath $slot){Remove-Item -LiteralPath $slot -Recurse -Force}}

$saved=@{}
foreach($file in @((Join-Path $mo 'ModOrganizer.ini'),(Join-Path $native 'TTWVR.state'),(Join-Path $native 'TTWVR.log'),(Join-Path $native 'TTWVR-prev.log'),$addonLog)){
 $saved[$file]=if(Test-Path -LiteralPath $file){[IO.File]::ReadAllBytes($file)}
}
function XR([string[]]$lines){& "$repo\xrsim\xrsim-cmd.ps1" -Dir $session -Lines $lines -Quiet | Out-Null}
function TTR([string]$line){
 if($game.HasExited){throw 'QA game exited'}
 $tmp="$inbox.demo"
 [IO.File]::WriteAllText($tmp,"console $line");[IO.File]::Move($tmp,$inbox)
 $until=[datetime]::UtcNow.AddSeconds(8)
 while($true){
  try{if(!(Test-Path -LiteralPath $inbox)){break}}catch{}
  if([datetime]::UtcNow -gt $until){throw "Unconsumed command $line"}
  Start-Sleep -Milliseconds 90
 }
}
function CycleFilthy([bool]$worn) {
 XR 'trigger r .99';Start-Sleep -Milliseconds 260
 for($i=0;$i -lt 6;$i++){
  XR 'grip r 1';Start-Sleep -Milliseconds 180;XR 'grip r 0';Start-Sleep -Milliseconds 420
  $pf=Join-Path $session 'wrist-settings-state.json'
  if(Test-Path $pf){
   try{$p=Get-Content -Raw $pf|ConvertFrom-Json}catch{continue}
   if([bool]$p.onArm -eq $worn -and $p.title -eq 'FILTHY / QUICK'){XR 'trigger r 0';return}
  }
 }
 XR 'trigger r 0';throw "Did not reach FILTHY worn=$worn"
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
  $want=@('Flashlight','Grip','Height','Walking','FieldRuntime','GameCore','GameInput','FilthyMenu','EyebotRecorder','FingerGestures','WorldPanels','HolsterLayer','ReloadMode','ControllerRemapping')
  foreach($entry in $arc.Entries){
   if($entry.FullName -notmatch '^([^/]+)/(.+)$'){continue}
   $folder=$Matches[1];$rel=$Matches[2]
   if($folder -notin $want){continue}
   $dest=[IO.Path]::GetFullPath((Join-Path $qaMod $rel))
   [void][IO.Directory]::CreateDirectory((Split-Path $dest))
   [IO.Compression.ZipFileExtensions]::ExtractToFile($entry,$dest,$false)
  }
 }finally{$arc.Dispose()}

 foreach($f in 'plugins.txt','loadorder.txt'){
  $path=Join-Path $profile $f
  $lines=@([IO.File]::ReadAllLines($path)|Where-Object {$_ -ne 'UmDrivingVIIIb.esp' -and $_ -ne 'Filthy Casual Controls Book.esp' -and $_ -ne 'RobCo Eyebot.esp' -and $_ -ne 'Filthy Saloon Supplies.esp'})
  $lines+='RobCo Eyebot.esp'
  [IO.File]::WriteAllLines($path,$lines)
 }
 $list=Join-Path $profile 'modlist.txt'
 $old=[IO.File]::ReadAllText($list) -replace '(?m)^\+(Filthy[^\r\n]*)','-$1'
 [IO.File]::WriteAllText($list,"+Filthy Field QA`r`n"+$old)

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

 XR @('spectator off','capture off','capture layers off','input clear','head pose 0 1.11 0 0 0 0','hand l grip pose -.26 .82 -.26 0 15 0','hand r grip pose .26 .82 -.26 0 -15 0')
 Start-Sleep -Seconds 3
 XR 'btn a press 150';TTR 'load SC_QA_fixture';Start-Sleep -Seconds 8
 XR 'btn a press 150';TTR 'cow WastelandNV -16 -3';Start-Sleep -Seconds 5
 TTR 'player.SetPosEx -64200 -11660 7320';TTR 'player.SetAngle Z 285';TTR 'set GameHour to 16'
 TTR 'player.AddItem Weap10mmPistol 1 1';TTR 'player.AddItem Ammo10mm 24 1';TTR 'player.SetWeaponOut 0'
 Start-Sleep -Seconds 1

 # Start composed right-eye recording
 XR 'video on'
 $rec=Start-Process python -ArgumentList @("$repo\tests\record-eyes.py",'--pid',"$($game.Id)",'--eye','right','--fps','30','--seconds','55','--out',"$rawEye",'--stop-file',"$stopFile") -PassThru -NoNewWindow
 $readyWait=(Get-Date).AddSeconds(12)
 while(!(Test-Path ($rawEye -replace '\.mp4$','.ready.json')) -and (Get-Date) -lt $readyWait){Start-Sleep -Milliseconds 150}

 # 1. Raise left wrist (live Wrist-Boy!) -> FILTHY -> switch to Eyebot -> Launch Eyebot LIVE!
 XR @('head to 0 1.11 0 8 -26 0 650','hand l to grip -.07 .97 -.45 -12 47 152 650','hand r to grip -.045 .96 -.28 0 -15 0 650')
 Start-Sleep -Milliseconds 850
 CycleFilthy $true
 Start-Sleep -Milliseconds 600
 # Open Eyebot directly on the worn Wrist-Boy (button 7126 = EyebotSubtab) and Launch (7102)!
 TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7126)';Start-Sleep -Milliseconds 900
 TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7102)';Start-Sleep -Milliseconds 1400

 # 2. LIVE PILOTING! Fly the Eyebot out, up, sideways, and pan the lens while watching it AND the green wrist camera!
 XR @('head to 0 1.11 0 4 -18 0 600','hand r to grip .28 .76 -.22 0 -10 0 600');Start-Sleep -Milliseconds 700
 # Fly forward & rise (left stick forward + left trigger rise)
 XR @('stick l 0 .75','trigger l .85');Start-Sleep -Milliseconds 1500
 XR @('stick l .75 .25','trigger l 0','stick r -.55 0');Start-Sleep -Milliseconds 1500
 # Descend slightly and orbit back to frame the player cleanly
 XR @('stick l -.35 -.25','trigger r .55','stick r .45 0');Start-Sleep -Milliseconds 1400
 XR @('stick l center','stick r center','trigger r 0');Start-Sleep -Milliseconds 900

 # 3. Park camera (7103), Snap photo (7104), Start Recording (7105), lower wrist!
 TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7103)';Start-Sleep -Milliseconds 900
 TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7104)';Start-Sleep -Milliseconds 800
 TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7105)';Start-Sleep -Milliseconds 650

 # 4. ACTION! Lower wrist, draw 10mm Pistol, aim and fire live in front of the parked Eyebot!
 XR @('head to 0 1.11 0 -2 -6 0 650','hand l to grip -.28 .80 -.26 0 12 0 650','hand r to grip .24 .96 -.38 4 -8 0 650')
 TTR 'player.EquipItem Weap10mmPistol 0 1';TTR 'player.SetWeaponOut 1'
 Start-Sleep -Milliseconds 1100
 XR @('hand r to grip .20 1.02 -.46 6 -4 0 500','head to 0 1.11 0 2 -6 0 500');Start-Sleep -Milliseconds 600
 XR 'trigger r 1';Start-Sleep -Milliseconds 140;XR 'trigger r 0';Start-Sleep -Milliseconds 420
 XR @('hand r to grip .26 1.04 -.46 4 6 0 400');Start-Sleep -Milliseconds 450
 XR 'trigger r 1';Start-Sleep -Milliseconds 140;XR 'trigger r 0';Start-Sleep -Milliseconds 500
 TTR 'player.SetWeaponOut 0';Start-Sleep -Milliseconds 700

 # 5. Open full Pip-Boy Eyebot Console -> Stop Recording -> Save Color MP4 -> Browse Clip Library!
 TTR 'TogglePipBoy 1002';Start-Sleep -Milliseconds 800
 CycleFilthy $false
 TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7155)';Start-Sleep -Milliseconds 400
 TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7120)';Start-Sleep -Milliseconds 650
 TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7102)';Start-Sleep -Milliseconds 800
 TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7106)';Start-Sleep -Milliseconds 500
 # Close Pip-Boy via wrist tap so H.264 color MP4 exports live
 XR @('hand l to grip -.07 .97 -.45 -12 47 152 350','hand r to grip -.045 .96 -.28 0 -15 0 350')
 Start-Sleep -Milliseconds 420;XR 'trigger l 1';Start-Sleep -Milliseconds 120;XR 'trigger l 0'
 XR @('head to 0 1.11 0 2 -10 0 600','hand l to grip -.26 .82 -.26 0 10 0 600','hand r to grip .26 .82 -.26 0 -10 0 600')
 $expLimit=(Get-Date).AddSeconds(18)
 while(!(Test-Path "$session/eyebot-export-status.json") -and (Get-Date) -lt $expLimit){Start-Sleep -Milliseconds 250}
 Start-Sleep -Milliseconds 600

 # Open Clip Library on Pip-Boy so viewer sees clip management UI!
 TTR 'TogglePipBoy 1002';Start-Sleep -Milliseconds 800
 CycleFilthy $false
 TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7155)';Start-Sleep -Milliseconds 350
 TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7120)';Start-Sleep -Milliseconds 450
 TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7107)';Start-Sleep -Milliseconds 1800

 [IO.File]::WriteAllText($stopFile,'stop')
 if($rec -and !$rec.WaitForExit(15000)){$rec.Kill()}
 XR 'video off'

 $eyebotClip=Get-ChildItem -Path $session -Recurse -Filter '*.mp4' | Where-Object {$_.Name -ne 'eyebot-pov.mp4' -and $_.Length -gt 1024} | Select-Object -First 1
 if(!$eyebotClip){throw 'Eyebot did not export a recorded color MP4'}
 Write-Host "Recorded Eyebot clip: $($eyebotClip.FullName) ($($eyebotClip.Length) bytes)"

 # Stitch: [1] First-person VR right-eye demo + [2] Clearly labeled Eyebot Recorded Color Clip
 $ffmpeg=(Get-Command ffmpeg -ErrorAction Stop).Source
 $clipStaged=Join-Path $session 'eyebot-clip-padded.mp4'
 $prevEap=$ErrorActionPreference; $ErrorActionPreference='Continue'
 & $ffmpeg -y -i $eyebotClip.FullName -vf "scale=1032:1032:flags=lanczos,pad=1032:1104:0:72:color=0x0a140c,drawtext=text='EYEBOT RECORDED CLIP (COLOR H.264)':fontcolor=0x55ff77:fontsize=34:x=(w-text_w)/2:y=20" -r 30 -c:v libx264 -pix_fmt yuv420p -an $clipStaged 2>&1 | Out-Null
 if($LASTEXITCODE -ne 0){
  & $ffmpeg -y -i $eyebotClip.FullName -vf "scale=1032:1032:flags=lanczos,pad=1032:1104:0:72:color=0x0a140c" -r 30 -c:v libx264 -pix_fmt yuv420p -an $clipStaged 2>&1 | Out-Null
 }
 $concatFile=Join-Path $session 'concat.txt'
 @("file '$($rawEye.Replace('\','/'))'","file '$($clipStaged.Replace('\','/'))'") | Set-Content -LiteralPath $concatFile -Encoding ASCII
 & $ffmpeg -y -f concat -safe 0 -i $concatFile -c:v libx264 -pix_fmt yuv420p -movflags +faststart -an $outMp4 2>&1 | Out-Null
 $ffExit=$LASTEXITCODE; $ErrorActionPreference=$prevEap
 if($ffExit -ne 0 -or !(Test-Path -LiteralPath $outMp4)){throw 'Failed to assemble final Eyebot demo MP4'}
 $len=(Get-Item -LiteralPath $outMp4).Length
 Write-Host "FULL EYEBOT DEMO + RECORDED CLIP READY: $outMp4 ($len bytes)"
}finally{
 if($rec -and !$rec.HasExited){try{[IO.File]::WriteAllText($stopFile,'stop')}catch{};if(!$rec.WaitForExit(5000)){$rec.Kill()}}
 if($game -and !$game.HasExited){try{TTR 'qqq'}catch{};if(!$game.WaitForExit(6000)){$game.Kill();[void]$game.WaitForExit(5000)}}
 foreach($proc in @(Get-Process ModOrganizer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$mo\ModOrganizer.exe" -and $_.StartTime -ge $started})){if(!$proc.WaitForExit(6000)){$null=$proc.CloseMainWindow();[void]$proc.WaitForExit(4000)}}
 foreach($file in $saved.Keys){if($null -ne $saved[$file]){[IO.File]::WriteAllBytes($file,$saved[$file])}else{[IO.File]::Delete($file)}}
 foreach($d in $profile,$qaMod,$session){if(Test-Path -LiteralPath $d){Remove-Item -LiteralPath $d -Recurse -Force}}
 [IO.File]::Delete($inbox);[IO.File]::Delete("$inbox.demo")
}
