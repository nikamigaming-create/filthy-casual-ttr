# First-person showcase recorder. The simulator owns the composition of the eye.
function Record-ShowcaseEye {
 param([string]$Path,[int]$Seconds,[scriptblock]$Motion,[int]$Fps=24)
 $source=Join-Path $script:Repo 'tests/record-eyes.py'
 $gamePid=(Get-Content "$script:Session/state.json" -Raw | ConvertFrom-Json).pid
 $ready=[IO.Path]::ChangeExtension($Path,'ready.json')
 if(Test-Path -LiteralPath $ready){Remove-Item -LiteralPath $ready}
 $process=$null
 try {
  Send-XR 'video on'
  $process=Start-Process python.exe -ArgumentList @('"-B"',('"{0}"' -f $source),'--pid',$gamePid,'--seconds',$Seconds,'--fps',$Fps,'--eye','right','--out',('"{0}"' -f $Path)) -WindowStyle Hidden -PassThru -RedirectStandardError ([IO.Path]::ChangeExtension($Path,'recorder.log'))
  $deadline=[DateTime]::UtcNow.AddSeconds(15)
  while(!(Test-Path -LiteralPath $ready)){
   if($process.HasExited -or [DateTime]::UtcNow -gt $deadline){throw "Final-eye recorder failed to start for $Path"}
   Start-Sleep -Milliseconds 65
  }
  & $Motion
  if(!$process.WaitForExit(1000*($Seconds+15)) -or $process.ExitCode -ne 0){throw "Incomplete showcase recording: $Path"}
  $info=Get-Content ([IO.Path]::ChangeExtension($Path,'json')) -Raw | ConvertFrom-Json
  if($info.pid -ne $gamePid -or $info.eye -ne 'right' -or $info.transportVersion -ne 2 -or $info.encodedFrames -ne $Seconds*$Fps -or $info.ffmpegExit -ne 0){throw "Invalid showcase capture: $Path"}
 }finally{
  if($process -and !$process.HasExited){Stop-Process -Id $process.Id}
  Send-XR 'video off'
 }
}
