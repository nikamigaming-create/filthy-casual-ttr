$ErrorActionPreference='Stop'
Start-Sleep -Seconds 10
. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('spectator off','capture off','pace free 60','input clear','head pose 0 1.1 0 0 -8 0','btn a press 150')
Send-Game 'load SC_QA_fixture'|Out-Null
Start-Sleep -Seconds 6
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 120';Start-Sleep -Milliseconds 400}
Park-Hands
Send-Game @('coc SLGoodspringsCaveINT','player.SetWeaponOut 0')|Out-Null
Start-Sleep -Seconds 9
Send-Game @('player.SetPosEx 384 7056 384.1','player.SetAngle Z 0','player.SetGhost 1','sc_projected_on','TogglePipBoyLight 0')|Out-Null
Send-XR 'hand l to grip -0.22 0.95 -0.46 0 50 0 1200'
Start-Sleep -Seconds 2
$out=Join-Path $script:Repo 'outputs\flashlight-current'
New-Item -ItemType Directory -Force $out|Out-Null
$record=$null
try {
 Send-XR 'video on'
 $gameId=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid
 $ready=Join-Path $out 'stereo.ready.json'
 if(Test-Path -LiteralPath $ready){Remove-Item -LiteralPath $ready}
 $record=Start-Process py.exe -ArgumentList @('-3.11',"`"$script:Repo\tests\record-eyes.py`"",'--pid',$gameId,'--seconds',34,'--out',"`"$out\stereo.mp4`"") -WindowStyle Hidden -PassThru
 $deadline=[DateTime]::UtcNow.AddSeconds(12)
 while(!(Test-Path -LiteralPath $ready)){
  if($record.HasExited -or [DateTime]::UtcNow -gt $deadline){throw 'Recorder did not become ready'}
  Start-Sleep -Milliseconds 100
 }
 Start-Sleep -Seconds 2
 Send-Game 'TogglePipBoyLight 1'|Out-Null
 Start-Sleep -Seconds 3
 Save-Eyes 'lamp-showcase-current'|Out-Null
 Send-XR @('hand l to grip -0.22 0.95 -0.46 -28 42 0 4000','head to 0.025 1.1 0 -8 -8 0 4000')
 Start-Sleep -Seconds 5
 Send-XR @('hand l to grip -0.22 0.95 -0.46 26 50 0 5000','head to -0.025 1.1 0 8 -10 0 5000')
 Start-Sleep -Seconds 6
 Send-XR @('hand l to grip -0.22 0.95 -0.46 0 50 0 3500','head to 0 1.1 0 0 -8 0 3500')
 Start-Sleep -Seconds 4
 Send-XR 'spectator pose 2.0 1.35 1.0 25 -5 0'
 Start-Sleep -Seconds 2
 Save-Eyes 'lamp-showcase-side'|Out-Null
 Send-XR 'hand l to grip -0.22 0.95 -0.46 12 45 0 4000'
 Start-Sleep -Seconds 5
 Send-XR 'spectator off'
 if(!$record.WaitForExit(15000)){throw 'Recorder did not finish'}
 if($record.ExitCode -ne 0){throw "Recorder failed: $($record.ExitCode)"}
 $a=Get-Addon
 Assert-Equal ($a.wristLight.projectedDraws -gt 0) $true 'Current projected flashlight rendered'
 $a.wristLight|ConvertTo-Json -Depth 6|Set-Content "$out\light-state.json"
} finally {
 if($record -and !$record.HasExited){Stop-Process -Id $record.Id}
 Send-XR @('video off','spectator off')
}
Write-Output 'PASS current flashlight capture; no save writes; no shadow-casting claim'
