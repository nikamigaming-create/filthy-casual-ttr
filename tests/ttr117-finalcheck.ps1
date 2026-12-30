$ErrorActionPreference='Stop'
. "$PSScriptRoot\runtime-helpers.ps1"
Start-Sleep -Seconds 10
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\Filthy Casual Combined QA\NVSE\Plugins\SeatedControls.dll'
$script:CaptureNativePath='D:\TTWVR\MO2\mods\TTWVR 1.1.7 - Compatibility Test\NVSE\Plugins\TTWVR.dll'
Send-XR @('capture off','spectator off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -12 0','btn a press 150')
Send-Game 'load SC_QA_scope_autosave'|Out-Null
Start-Sleep -Seconds 8
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Park-Hands
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','set gamehour to 12','TogglePipBoyLight 0')|Out-Null
Start-Sleep -Seconds 2
Assert-Equal (Get-Addon).worldLighting.requested 1 'Continuous shadow test has volumes off and shadows on'
$out=Join-Path $script:Repo 'outputs\shadow-coverage-current'
New-Item -ItemType Directory -Force $out|Out-Null
Send-XR 'video on'
$gameId=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid
$ready=Join-Path $out 'stereo.ready.json'
if(Test-Path -LiteralPath $ready){Remove-Item -LiteralPath $ready}
$record=Start-Process py.exe -ArgumentList @('-3.11',"`"$script:Repo\tests\record-eyes.py`"",'--pid',$gameId,'--seconds',40,'--fps',30,'--out',"`"$out\stereo.mp4`"") -WindowStyle Hidden -PassThru
try {
 $deadline=[DateTime]::UtcNow.AddSeconds(12)
 while(!(Test-Path -LiteralPath $ready)){if($record.HasExited -or [DateTime]::UtcNow -gt $deadline){throw 'Recorder not ready'};Start-Sleep -Milliseconds 100}
 Write-Output 'STEADY SHADOW VIEW START: no setting changes for 25 seconds'
 Start-Sleep -Seconds 25
 Save-Eyes 'ttr117-steady-shadows'|Out-Null
 Send-XR 'head to .12 1.1 .03 30 -12 0 4000';Start-Sleep -Seconds 5
 Send-XR 'head to -.12 1.1 -.03 -30 -12 0 5000';Start-Sleep -Seconds 6
 if(!$record.WaitForExit(12000)){throw 'Recording did not complete'}
 if($record.ExitCode -ne 0){throw 'Recording failed'}
}finally{Send-XR 'video off';if(!$record.HasExited){Stop-Process -Id $record.Id -Force}}
$failures=[Collections.Generic.List[string]]::new()
foreach($test in 'ttr117-shortcuts.ps1','ttr117-roadster.ps1'){
 try {Write-Output ('BEGIN '+$test);& (Join-Path $PSScriptRoot $test);Write-Output ('PASSED '+$test)}
 catch{$failures.Add($test+': '+$_.Exception.Message);Write-Output ('FAILED '+$failures[$failures.Count-1])}
}
@{host='1.1.7';passed=($failures.Count -eq 0);failures=@($failures)}|ConvertTo-Json|Set-Content "$script:Repo\work\ttr117\finalcheck.json"
if($failures.Count){throw ($failures -join "`n")}
