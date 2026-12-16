$ErrorActionPreference='Stop'
. "$PSScriptRoot\runtime-helpers.ps1"
Start-Sleep -Seconds 12
$script:CaptureNativePath='D:\TTWVR\MO2\mods\TTWVR 1.1.7 - Compatibility Test\NVSE\Plugins\TTWVR.dll'
$failures=[Collections.Generic.List[string]]::new()
foreach($test in 'ttr117-shortcuts.ps1','recovered-manual-chamber.ps1','ttr117-roadster.ps1','ttr117-flight.ps1'){
 try {Write-Output ("BEGIN "+$test); & (Join-Path $PSScriptRoot $test);Write-Output ("PASSED "+$test)}
 catch{$failures.Add($test+': '+$_.Exception.Message);Write-Output ('FAILED '+$failures[$failures.Count-1])}
}
@{failures=@($failures);passed=($failures.Count -eq 0);host='1.1.7'}|ConvertTo-Json|Set-Content "$script:Repo\work\ttr117\vehicle-result.json"
if($failures.Count){throw ($failures -join "`n")}
