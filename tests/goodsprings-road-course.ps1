$failures=@()
foreach($impact in $false,$true){
 try { & "$PSScriptRoot/roadster-ramp-and-impact.ps1" -Impact:$impact }
 catch { $failures+=$_.Exception.Message; Write-Output ("Course failure: "+$_.Exception.Message) }
}
if($failures){throw ($failures -join ', ')}
