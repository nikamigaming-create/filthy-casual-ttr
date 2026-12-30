. "$PSScriptRoot\pool-equipment-helpers.ps1"
. "$PSScriptRoot\casual-guide-helpers.ps1"
$script:Guide=Join-Path $script:Repo 'work\eyebot-wrist-film'
New-Item -ItemType Directory -Path $script:Guide -Force|Out-Null
$script:CaptureNativePath='D:\TTWVR\MO2\mods\TTWVR 1.1.7 - Compatibility Test\NVSE\Plugins\TTWVR.dll'
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\Filthy Casual Combined QA\NVSE\Plugins\RobCoEyebot.dll'
Load-PoolEquipment
Send-Game @('player.SetPos X 225','player.SetPos Y -275','player.SetPos Z 3457','player.SetAngle Z 0') | Out-Null
Send-XR @('head pose 0 1.11 0 8 -29 0','hand l to grip -.07 .97 -.45 -12 47 152 1050','hand r to grip .26 .82 -.31 5 36 9 1050')
Start-Sleep -Milliseconds 1200
$branch='InventoryMenu/GLOW_BRANCH/RobCoEyebotWrist'
$lib=Join-Path $script:Session 'eyebot-library'
function Confirm-Wrist([int]$steps=0) {
    for ($i=0; $i -lt $steps; ++$i) {
        Send-XR 'click r press 100'
        Start-Sleep -Milliseconds 230
    }
    Send-XR 'btn a press 155'
    Start-Sleep -Milliseconds 420
}
$armState=Join-Path $script:Session 'eyebot-arm-state.json'
function Page {
    Send-XR @('head to 0 1.11 0 8 -29 0 550','hand l to grip -.07 .97 -.45 -12 47 152 550')
    Start-Sleep -Milliseconds 800
    Save-Eyes 'eyebot-arm-native'|Out-Host
    $old=if(Test-Path -LiteralPath $armState){(Get-Item -LiteralPath $armState).LastWriteTimeUtc.Ticks}else{0}
    Send-XR 'click r press 170'
    Start-Sleep -Milliseconds 650
    Assert-Equal (Get-Native 'MenuMode') 0 'The Wrist-Boy stays live in the game world'
    Assert-Equal ((Test-Path -LiteralPath $armState) -and (Get-Item -LiteralPath $armState).LastWriteTimeUtc.Ticks -gt $old) $true 'Right stick click opens the Eyebot on the arm'
}
function Leave-Wrist {
    Send-XR 'btn b press 150'
    Start-Sleep -Milliseconds 400
    Send-XR @('head to 0 1.11 0 -9 -12 0 650','hand l to grip -.22 .67 -.20 -8 34 8 650')
    Start-Sleep -Milliseconds 850
    Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'The world stays active after closing the wrist page'
}
function Native-Device([string]$expression) {
    Get-Native ('Call ({{ref robotRef}} => robotRef.{0}) (GetFormFromMod "RobCo Eyebot.esp" "000802")' -f $expression)
}
function Speak {
    Send-Game 'Call ({ref robotRef} => robotRef.Activate player 1) (GetFormFromMod "RobCo Eyebot.esp" "000802")'|Out-Null
    Start-Sleep -Milliseconds 900
    Assert-Equal (Get-Native 'MenuMode 1001') 1 'Activating the Eyebot opens its native command menu'
}
$script:events.Clear()
Start-Take 'eyebot-wrist' 85
try {
    Mark 'Open the wrist-mounted Pip-Boy'
    Page
    Start-Sleep -Milliseconds 1500
    Mark 'Deploy'
    Send-XR 'btn a press 170'
    Start-Sleep -Milliseconds 850
    $x=Native-Device 'GetPos X'
    $y=Native-Device 'GetPos Y'
    Mark 'Steer with both sticks'
    Send-XR 'stick l -.64 -.18'
    Start-Sleep -Milliseconds 1200
    Send-XR 'stick l center'
    Assert-Equal (([Math]::Abs((Native-Device 'GetPos X')-$x)+[Math]::Abs((Native-Device 'GetPos Y')-$y)) -gt 8) $true 'Controller moves the Eyebot'
    $a=Native-Device 'GetAngle Z'
    Send-XR 'stick r .36 -.08'
    Start-Sleep -Milliseconds 900
    Send-XR 'stick r center'
    Assert-Equal ([Math]::Abs((Native-Device 'GetAngle Z')-$a) -gt 8) $true 'Controller turns the lens'
    Mark 'Park and take a snapshot'
    Send-XR 'btn a press 170'
    Start-Sleep -Milliseconds 450
    Send-XR 'btn x press 170'
    Start-Sleep -Milliseconds 800
    Assert-Equal ((Get-Content "$script:Session\eyebot-native-snapshot.json" -Raw|ConvertFrom-Json).savedProof) $true 'The Pip-Boy requests an actual frame from the Eyebot lens'
    Save-Eyes 'eyebot-wrist-preview'|Out-Host
    Leave-Wrist
    Mark 'Talk to the Eyebot'
    Speak
    Save-Eyes 'eyebot-film-conversation'|Out-Host
    Start-Sleep -Milliseconds 1400
    Send-Game 'CloseAllMenus'|Out-Null
    Start-Sleep -Milliseconds 400
    Mark 'Start recording'
    Page
    Confirm-Wrist 3
    Leave-Wrist
    Send-XR 'head to 0 1.1 0 8 -17 0 900'
    Start-Sleep -Milliseconds 1850
    Send-XR 'head to 0 1.1 0 -8 -13 0 850'
    Start-Sleep -Milliseconds 2100
    Mark 'Recall and save in color'
    Page
    Confirm-Wrist
    Confirm-Wrist 4
    $before=@(Get-ChildItem $lib -Filter '*.mp4' -ErrorAction SilentlyContinue).Count
    $limit=[DateTime]::UtcNow.AddSeconds(20)
    do {
        Start-Sleep -Milliseconds 400
        $saved=Get-ChildItem $lib -Filter '*.mp4' -File -ErrorAction SilentlyContinue|Where-Object Name -match '^Eyebot-\d{8}-\d{6}-\d{3}\.mp4$'|Sort-Object LastWriteTimeUtc -Descending|Select-Object -First 1
    }while((!$saved -or $saved.LastWriteTimeUtc -lt [DateTime]::UtcNow.AddSeconds(-25)) -and [DateTime]::UtcNow -lt $limit)
    Assert-Equal ($null -ne $saved) $true 'The Wrist-Boy saves a full-color video'
    Copy-Item -LiteralPath $saved.FullName -Destination "$script:Guide\Eyebot-live-replay.mp4" -Force
    Mark 'Browse the saved clip'
    Confirm-Wrist 1
    Start-Sleep -Milliseconds 550
    Save-Eyes 'eyebot-wrist-library'|Out-Host
    Mark 'Move the clip to trash'
    Confirm-Wrist 1
    Start-Sleep -Milliseconds 600
    Confirm-Wrist
    Assert-Equal (Test-Path $saved.FullName) $false 'Confirmed trash removes the selected clip from the library'
    $trashed=Join-Path $lib (Join-Path '.eyebot-trash' $saved.Name)
    $limit=[DateTime]::UtcNow.AddSeconds(4)
    do { Start-Sleep -Milliseconds 170 } while (!(Test-Path -LiteralPath $trashed) -and [DateTime]::UtcNow -lt $limit)
    Assert-Equal (Test-Path -LiteralPath $trashed) $true 'The selected clip can be recovered from trash'
    Mark 'Start a second take'
    Send-XR 'btn b press 155'
    Start-Sleep -Milliseconds 420
    Confirm-Wrist 3
    Assert-Equal ((Get-Content -LiteralPath $armState -Raw|ConvertFrom-Json).state) 3 'A new take records after moving the prior clip to trash'
    Start-Sleep -Milliseconds 700
    Finish-Take
}finally{Stop-Take}
