. "$PSScriptRoot/runtime-helpers.ps1"
$results = @()
function Record-FeatureTest([string]$name) {
    try {
        & (Join-Path $PSScriptRoot $name) | Out-Host
        return @{test=$name; error=''}
    } catch {
        Write-Warning "$name - $($_.Exception.Message)"
        return @{test=$name; error=$_.Exception.Message}
    } finally {
        Send-XR @('video off','spectator off','input clear')
    }
}
& "$PSScriptRoot/film-current-features.ps1" -Chapters @('book','street','nativeSettings','road','flight','magazines','reload','bottles','captions')
foreach ($name in 'workshop-qa.ps1','robco-voice-showcase.ps1','vehicle-glass-bat.ps1') {
    $results += Record-FeatureTest $name
    $results | ConvertTo-Json | Set-Content -LiteralPath 'C:/Users/Developer/Documents/Codex/2026-11-07/ho/current-showcase/pickup-results.json'
}
