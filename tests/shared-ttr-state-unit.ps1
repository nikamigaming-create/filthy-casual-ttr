$ErrorActionPreference='Stop'
. "$PSScriptRoot\shared-ttr-state.ps1"
$folder=Join-Path $env:TEMP ('fc-state-'+[guid]::NewGuid().ToString('N'))
[IO.Directory]::CreateDirectory($folder)|Out-Null
$path=Join-Path $folder 'TTWVR.state'
$expected=[byte[]](91,83,93,13,10,0,255)
[IO.File]::WriteAllBytes($path,$expected)
$s=Backup-TtrSharedState $path $folder
[IO.File]::WriteAllText($path,'changed by test')
Restore-TtrSharedState $s
if([Convert]::ToBase64String([IO.File]::ReadAllBytes($path)) -ne [Convert]::ToBase64String($expected)){throw 'Present file changed'}
[IO.File]::Delete($path)
$s=Backup-TtrSharedState $path $folder
[IO.File]::WriteAllText($path,'new test state')
Restore-TtrSharedState $s
if([IO.File]::Exists($path)){throw 'New QA state leaked'}
if([IO.File]::ReadAllText((Join-Path $folder 'after-qa.state')) -ne 'new test state'){throw 'QA evidence lost'}
Write-Output 'PASS: existing binary calibration restored exactly; absent original stays absent; QA state preserved'
