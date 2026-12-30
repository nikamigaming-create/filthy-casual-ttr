param([switch]$KeepReview)
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot -Parent
$mo='D:\TTWVR\Filthy Flashlight'
$profile=Join-Path $mo 'profiles\TTWVR - Addon QA'
$qaMod=Join-Path $mo 'mods\Filthy Field QA'
$session=Join-Path $repo 'work\rt-head-sim'
$output=Join-Path $repo 'work\rt-head-review'
$native=Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games\FalloutNV'
$inbox=Join-Path $native 'NVVR-cmd.txt'
$addonLog='D:\SteamLibrary\steamapps\common\Fallout New Vegas\SeatedControls.log'
$gameExe=Join-Path (Split-Path $addonLog) 'FalloutNV.exe'

if(Get-Process FalloutNV,ModOrganizer -ErrorAction SilentlyContinue){throw 'Play session is open'}
foreach($slot in $profile,$qaMod,$session,$inbox){if(Test-Path -LiteralPath $slot){throw "Occupied: $slot"}}

$saved=@{}
foreach($file in @((Join-Path $mo 'ModOrganizer.ini'),(Join-Path $native 'TTWVR.state'),(Join-Path $native 'TTWVR.log'),(Join-Path $native 'TTWVR-prev.log'),$addonLog)){
 $saved[$file]=if(Test-Path -LiteralPath $file){[IO.File]::ReadAllBytes($file)}
}
function XR([string[]]$lines){& "$repo\xrsim\xrsim-cmd.ps1" -Dir $session -Lines $lines -Quiet | Out-Null}
function TTR([string]$line){
 if($game.HasExited){throw 'QA game exited'}
 $tmp="$inbox.head-qa"
 [IO.File]::WriteAllText($tmp,"console $line");[IO.File]::Move($tmp,$inbox)
 $until=[datetime]::UtcNow.AddSeconds(7)
 while(Test-Path -LiteralPath $inbox){if([datetime]::UtcNow -gt $until){throw "Unconsumed command $line"};Start-Sleep -Milliseconds 100}
}
function CoreCmd([string]$command){
 $inputFile=Join-Path $session 'game-command.txt';$tmp="$inputFile.tmp"
 [IO.File]::WriteAllText($tmp,$command);[IO.File]::Move($tmp,$inputFile)
 $deadline=(Get-Date).AddSeconds(5)
 while(Test-Path -LiteralPath $inputFile){if((Get-Date) -gt $deadline){throw "Core did not acknowledge $command"};Start-Sleep -Milliseconds 40}
}
function Shot([string]$name){
 $s=& "$repo\xrsim\xrsim-shot.ps1" -Dir $session -Tag $name -Quiet
 if($s.ProjViews -ne 2 -or $s.NonBlackPctL -lt 1 -or $s.NonBlackPctR -lt 1){throw 'Missing stereo world'}
 Copy-Item -LiteralPath $s.Sbs -Destination (Join-Path $output "$name.png") -Force
 Write-Host "$name frame $($s.Frame)"
}

$game=$null;$started=Get-Date
try{
 foreach($d in $session,$profile,$qaMod,$output){[void][IO.Directory]::CreateDirectory($d)}
 Get-ChildItem -LiteralPath (Join-Path $mo 'profiles\TTWVR 1.2 - Filthy Flashlight') -File | Copy-Item -Destination $profile
 $save=[IO.Directory]::CreateDirectory((Join-Path $profile 'saves'))
 foreach($ext in 'fos','nvse'){Copy-Item -LiteralPath "D:\TTW\Retired VR data\Previous profiles and mods\profiles\TTWVR - Addon QA\saves\SC_QA_fixture.$ext" -Destination $save.FullName}

 $dllDest=Join-Path $qaMod 'NVSE\Plugins\SeatedControls.dll'
 [void][IO.Directory]::CreateDirectory((Split-Path $dllDest))
 Copy-Item -LiteralPath (Join-Path $repo 'build\SeatedControls.dll') -Destination $dllDest -Force

 $list=Join-Path $profile 'modlist.txt'
 $old=[IO.File]::ReadAllText($list)
 [IO.File]::WriteAllText($list,"+Filthy Field QA`r`n"+$old)

 $launch=Join-Path $session 'launch.cmd'
 @("@echo off","set XR_RUNTIME_JSON=$repo\xrsim\runtime.json","set BVR_XRSIM_DIR=$session","set SEATED_TEST_DIR=$session","set SC_TEST_PRESENTATION=1","set SC_TEST_ISOLATE_BODY=1","set XR_API_LAYER_PATH=","set XR_ENABLE_API_LAYERS=",'set "PATH=C:\Program Files (x86)\Steam;%PATH%"',('cd /d "'+$mo+'"'),'"ModOrganizer.exe" -p "TTWVR - Addon QA" "Tale of Two Wastelands"') | Set-Content -LiteralPath $launch -Encoding ASCII
 Start-Process explorer.exe -ArgumentList ('"'+$launch+'"') -WindowStyle Hidden

 $until=(Get-Date).AddSeconds(75)
 do{Start-Sleep -Milliseconds 300
  $game=Get-Process FalloutNV -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq $gameExe -and $_.StartTime -ge $started} | Select-Object -First 1
  try{$s=Get-Content -Raw "$session\state.json" -ErrorAction Stop | ConvertFrom-Json}catch{$s=$null}
 }until(($game -and $s.sessionRunning -and $s.pid -eq $game.Id) -or (Get-Date) -gt $until)
 if(!$s.sessionRunning -or !$game -or $s.pid -ne $game.Id){throw 'Isolated XR session did not start'}

 XR @('spectator off','capture off','capture layers off','input clear','head pose 0 1.11 0 0 0 0')
 Start-Sleep -Seconds 3
 XR 'btn a press 150';TTR 'load SC_QA_fixture';Start-Sleep -Seconds 8
 XR 'btn a press 150';TTR 'cow WastelandNV -16 -3';Start-Sleep -Seconds 5
 # Stand on open sunlit dirt in Goodsprings in afternoon sun facing our shadow directly
 TTR 'player.SetPosEx -64200 -11660 7320'
 TTR 'set GameHour to 15.8'
 TTR 'TogglePipBoyLight 0'
 TTR 'player.SetAngle Z 140'
 XR @('head pose 0 1.11 0 0 -52 0','hand l grip pose -.32 .85 -.22 0 0 0','hand r grip pose .32 .85 -.22 0 0 0')
 Start-Sleep -Seconds 2

 CoreCmd 'sc_rt_head_on'; Start-Sleep -Milliseconds 1200; Shot 'shadow-on'
 CoreCmd 'sc_rt_head_off'; Start-Sleep -Milliseconds 1200; Shot 'shadow-off'
 CoreCmd 'sc_rt_head_on'; Start-Sleep -Milliseconds 1200; Shot 'shadow-on-again'

 # Also check looking level ahead to verify zero face/head clipping in VR eyes
 XR @('head pose 0 1.11 0 0 0 0')
 Start-Sleep -Milliseconds 800; Shot 'level-on'
 CoreCmd 'sc_rt_head_off'; Start-Sleep -Milliseconds 800; Shot 'level-off'

 Select-String -LiteralPath $addonLog -Pattern 'RT head shadow|composite recent' | ForEach-Object { Write-Host $_.Line }
}finally{
 if($game -and !$game.HasExited){try{TTR 'qqq'}catch{};if(!$game.WaitForExit(6000)){$game.Kill();[void]$game.WaitForExit(5000)}}
 foreach($proc in @(Get-Process ModOrganizer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$mo\ModOrganizer.exe" -and $_.StartTime -ge $started})){if(!$proc.WaitForExit(6000)){$null=$proc.CloseMainWindow();if(!$proc.WaitForExit(4000)){throw 'QA organizer still open'}}}
 foreach($file in $saved.Keys){if($null -ne $saved[$file]){[IO.File]::WriteAllBytes($file,$saved[$file])}else{[IO.File]::Delete($file)}}
 foreach($d in $profile,$qaMod,$session){if(Test-Path -LiteralPath $d){if((Resolve-Path -LiteralPath $d).Path -ne $d){throw 'Unexpected cleanup path'};Remove-Item -LiteralPath $d -Recurse -Force}}
 if(!$KeepReview -and (Test-Path -LiteralPath $output)){Remove-Item -LiteralPath $output -Recurse -Force}
 [IO.File]::Delete($inbox);[IO.File]::Delete("$inbox.head-qa")
}
