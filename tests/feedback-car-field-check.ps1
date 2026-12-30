$failures=[Collections.Generic.List[string]]::new()
foreach($test in 'arcade-drive-runtime.ps1','feedback-field-commit.ps1'){
 try { & (Join-Path $PSScriptRoot $test) } catch { $failures.Add($test+': '+$_.Exception.Message);Write-Output $failures[$failures.Count-1] }
}
if($failures.Count){throw ($failures -join "`n")}
