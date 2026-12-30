$ErrorActionPreference='Stop'
$failures=@()
foreach($check in 'settlement-company.ps1','settlement-directory-screens.ps1'){
    try { & (Join-Path $PSScriptRoot $check) }
    catch { $failures+=("$check "+$_.Exception.Message); Write-Warning $failures[-1] }
}
if($failures){throw ($failures -join [Environment]::NewLine)}
