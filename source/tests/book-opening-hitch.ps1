$ErrorActionPreference='Stop'
. "$PSScriptRoot\runtime-helpers.ps1"
Start-Sleep -Seconds 10
Send-XR @('capture off','spectator off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -20 0','btn a press 150')
Send-Game 'load SC_QA_fixture'|Out-Null;Start-Sleep -Seconds 6
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Park-Hands
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','TogglePipBoyLight 1')|Out-Null
Send-XR @('hand l grip pose -.13 .81 -.39 78.74 13.11 -130.72','hand r grip pose .25 .72 -.2 0 35 0')
$a=Get-Addon;$form='{0:X8}' -f [uint32]$a.book.form
$out=Join-Path $script:Repo 'outputs\book-opening-current'
New-Item -ItemType Directory -Force $out|Out-Null
$ready=Join-Path $out 'stereo.ready.json'
if(Test-Path -LiteralPath $ready){Remove-Item -LiteralPath $ready}
Send-XR 'video on'
$gameId=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid
$record=Start-Process -FilePath 'C:\Users\Developer\AppData\Local\Programs\Python\Python311\python.exe' -ArgumentList @("`"$PSScriptRoot\record-eyes.py`"",'--pid',$gameId,'--out',"`"$out\stereo.mp4`"",'--seconds',35,'--fps',60) -WindowStyle Hidden -PassThru
try{
 $deadline=[DateTime]::UtcNow.AddSeconds(12)
 while(!(Test-Path -LiteralPath $ready)){if($record.HasExited -or [DateTime]::UtcNow -gt $deadline){throw 'Recorder not ready'};Start-Sleep -Milliseconds 100}
 Send-Game 'sc_perf_begin'|Out-Null
 Start-Sleep -Seconds 2
 Send-Game @("player.EquipItem $form",'player.SetWeaponOut 1')|Out-Null
 Start-Sleep -Seconds 8
 Assert-Equal (Get-Addon).book.active $true 'Book opens from inventory'
 Save-Eyes 'book-opening-current'|Out-Null
 for($cycle=0;$cycle -lt 3;$cycle++){
  Send-XR @('trigger r 1');Start-Sleep -Milliseconds 600;Send-XR 'trigger r 0';Start-Sleep -Milliseconds 180
  Send-XR 'btn b press 150';Start-Sleep -Milliseconds 1200
  Assert-Equal (Get-Addon).book.active $false 'B holsters book'
  Send-Game 'sc_weapons'|Out-Null;Send-Game "sc_pick $form"|Out-Null;Start-Sleep -Seconds 1
  Assert-Equal (Get-Addon).book.active $true 'Book reopens'
 }
 Send-Game 'sc_perf_end'|Out-Null
 if(!$record.WaitForExit(30000)){throw 'Recorder timed out'}
 if($record.ExitCode -ne 0){throw 'Recorder failed'}
}finally{if(!$record.HasExited){$null=$record.WaitForExit(40000)};Send-XR 'video off';if(!$record.HasExited){Stop-Process -Id $record.Id -Force}}
$a=Get-Addon
Assert-Equal $a.lightingPrograms.worldCompiles 4 'Book does not rebuild shadow shaders'
Assert-Equal $a.lightingPrograms.lampCompiles 1 'Book does not rebuild light shader'
Get-Content "$script:Session\core-perf.json"|Write-Output
