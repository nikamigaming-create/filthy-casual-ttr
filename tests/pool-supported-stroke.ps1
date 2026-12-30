$failures=@()
try {& "$PSScriptRoot\pool-equipped-shot.ps1" -Record} catch {$failures+=$_.Exception.Message;Write-Warning $_}
try {& "$PSScriptRoot\pool-equipped-shot.ps1" -Easy} catch {$failures+=$_.Exception.Message;Write-Warning $_}
if($failures){throw ($failures -join [Environment]::NewLine)}
