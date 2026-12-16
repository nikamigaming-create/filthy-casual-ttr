$failures=[Collections.Generic.List[string]]::new()
foreach($test in 'arcade-drive-runtime.ps1','feedback-field-commit.ps1','native-worldmag-runtime.ps1'){
 try {
  Write-Output ("BEGIN "+$test)
  & (Join-Path $PSScriptRoot $test)
 } catch {
  $failures.Add($test+': '+$_.Exception.Message)
  Write-Output ('FAILED '+$failures[$failures.Count-1])
 }
}
if($failures.Count){throw ($failures -join "`n")}
Write-Output 'PASS: all combined feedback checks'
