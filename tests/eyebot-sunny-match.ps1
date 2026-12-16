. "$PSScriptRoot\pool-equipment-helpers.ps1"
Load-PoolEquipment

$recorder = '(player.AuxVarGetRef "*_RobCoEyebotQA")'
Send-Game 'player.AuxVarSetRef "*_RobCoEyebotQA" (player.PlaceAtMe (GetFormFromMod "RobCo Eyebot.esp" "000800") 1 0 0)' | Out-Null
Start-Sleep -Milliseconds 850
Send-Game @(
    "Call ({ref robotRef} => robotRef.SetPos X 345) $recorder",
    "Call ({ref robotRef} => robotRef.SetPos Y -169) $recorder",
    "Call ({ref robotRef} => robotRef.SetPos Z 3515) $recorder",
    "Call ({ref robotRef} => robotRef.SetAngle Z 90) $recorder"
) | Out-Null
Start-Sleep -Milliseconds 1100

function Camera-Action([string]$action) {
    Send-Game ('Call ({{ref robotRef}} => DispatchEvent "RobCo:Eyebot{0}" (ar_Map "device"::robotRef)) {1}' -f $action,$recorder) | Out-Null
}

Camera-Action Place
Camera-Action Stay
Camera-Action Snap
Start-Sleep -Milliseconds 300
$snap = Get-Content -LiteralPath (Join-Path $script:Session 'eyebot-native-snapshot.json') -Raw | ConvertFrom-Json
Assert-Equal ($snap.savedProof -and $snap.cameraForward[0] -lt -.95 -and [Math]::Abs($snap.cameraPosition[1]+169) -lt 20) $true 'Eyebot is parked at the open end of the pool table'
Send-Game 'Call ({ref cueForm} => player.AddItem cueForm 1) (GetFormFromMod "Filthy Casual Pool Equipment.esp" "000800")' | Out-Null
Start-Sleep -Milliseconds 650
Send-Game @('player.MoveTo 00104E85 0 100 0','player.SetWeaponOut 0') | Out-Null
Start-Sleep -Seconds 2
Send-Game 'expr SunnyRef.Activate player' | Out-Null
Start-Sleep -Seconds 5
$addon = Get-Addon
Pool-Look $addon.speakerTracking 700
Send-XR 'btn a press 200'
$limit = [DateTime]::UtcNow.AddSeconds(15)
do {
    Start-Sleep -Milliseconds 150
    $active = Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"'
} while (!$active -and [DateTime]::UtcNow -lt $limit)
Assert-Equal $active 1 'Sunny accepts a normal pool match'
Camera-Action Record
Send-Game @('player.MoveTo 00107D7B 150 -20 -24') | Out-Null

$stateFile = Join-Path $script:Session 'pool-match-state.json'
$limit = [DateTime]::UtcNow.AddSeconds(34)
do {
    Start-Sleep -Milliseconds 250
    try { $match = Get-Content -LiteralPath $stateFile -Raw | ConvertFrom-Json } catch {}
} while ((!$match -or $match.shots -lt 1 -or $match.moving -or $match.turn -ne 0) -and [DateTime]::UtcNow -lt $limit)
Assert-Equal ($match.shots -ge 1) $true 'Sunny takes a real shot while the Eyebot is recording'
Assert-Equal $match.turn 0 'The match hands the next turn to the player'
Camera-Action Recall

$result = Join-Path $script:Session 'eyebot-export-status.json'
$movie = Join-Path $script:Session 'eyebot-native-export.mp4'
foreach ($file in $result,$movie) {
    if (Test-Path -LiteralPath $file) { Remove-Item -LiteralPath $file }
}
Camera-Action Save
$limit = [DateTime]::UtcNow.AddSeconds(38)
do { Start-Sleep -Milliseconds 275 } while (!(Test-Path -LiteralPath $result) -and [DateTime]::UtcNow -lt $limit)
$status = Get-Content -LiteralPath $result -Raw | ConvertFrom-Json
Assert-Equal $status.status 0 'Real Sunny match exports as a color MP4'
Assert-Equal $status.restoredFrames $status.frames 'Every camera pass preserved the live match'
Assert-Equal ($status.frames -gt 15) $true 'The export contains more than a single still'
Assert-Equal (Test-Path -LiteralPath $movie) $true 'Saved Eyebot match video is on disk'
Send-XR 'btn b press 160'
Start-Sleep -Milliseconds 650
