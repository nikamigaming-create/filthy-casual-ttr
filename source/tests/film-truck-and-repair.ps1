. "$PSScriptRoot/runtime-helpers.ps1"
& "$PSScriptRoot/film-current-features.ps1" -Chapters @('truck')
try {
    & "$PSScriptRoot/workshop-qa.ps1" | Tee-Object -FilePath 'C:/Users/Developer/Documents/Codex/2026-11-07/ho/current-showcase/repair-and-craft.log' | Out-Host
} finally {
    Send-XR @('video off','input clear','spectator off')
}
