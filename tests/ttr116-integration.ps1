$ErrorActionPreference='Stop'
. "$PSScriptRoot\runtime-helpers.ps1"
$script:CaptureNativePath='D:\TTWVR\MO2\mods\TTWVR 1.1.6 - Compatibility Test\NVSE\Plugins\TTWVR.dll'
Start-Sleep -Seconds 12
$failures=[Collections.Generic.List[string]]::new()
foreach($test in 'recovered-manual-chamber.ps1','food-glass-probe.ps1','feedback-field-commit.ps1'){
 try {Write-Output ("BEGIN "+$test); & (Join-Path $PSScriptRoot $test);Write-Output ("PASSED "+$test)}
 catch{$failures.Add($test+': '+$_.Exception.Message);Write-Output ('FAILED '+$failures[$failures.Count-1])}
}
@{failures=@($failures);passed=($failures.Count -eq 0);host='1.1.6'}|ConvertTo-Json|Set-Content "$script:Repo\work\ttr116\integration-result.json"
if($failures.Count){throw ($failures -join "`n")}
Write-Output 'PASS TTR1.1.6 native recovered magazines/chamber/pouch, food/drink/glass, field placement'
