$failures=@()
foreach($case in 'sprint-runtime','ttr117-road-runtime'){
    try { & (Join-Path $PSScriptRoot ($case+'.ps1')) }
    catch { $failures+=$case; Write-Output ("FAILED {0}: {1}" -f $case,$_.Exception.Message) }
}
if($failures){throw ("Failed outdoor checks: "+($failures -join ', '))}
