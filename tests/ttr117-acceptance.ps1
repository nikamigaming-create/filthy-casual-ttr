$ErrorActionPreference='Stop'
$failures=[Collections.Generic.List[string]]::new()
foreach($test in 'ttr117-core.ps1','ttr117-vehicles.ps1','scene-lighting-regression.ps1'){
 try { Write-Output ('BEGIN '+$test); & (Join-Path $PSScriptRoot $test); Write-Output ('PASSED '+$test) }
 catch { $failures.Add($test+': '+$_.Exception.Message); Write-Output ('FAILED '+$failures[$failures.Count-1]) }
}
@{host='1.1.7';passed=($failures.Count -eq 0);failures=@($failures)}|ConvertTo-Json|Set-Content (Join-Path $PSScriptRoot '..\work\ttr117\acceptance.json')
if($failures.Count){throw ($failures -join "`n")}
