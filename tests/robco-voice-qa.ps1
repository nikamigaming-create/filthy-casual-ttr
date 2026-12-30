. "$PSScriptRoot\runtime-helpers.ps1"

$gameId=(Get-Content "$script:Session/state.json" -Raw|ConvertFrom-Json).pid
$fixtureModule=(Get-Process -Id $gameId).Modules|Where-Object ModuleName -eq 'RobCoEyebotVoiceQA.dll'
if(!$fixtureModule){
 Write-Output 'UNAVAILABLE microphone recognition / production plugin uses a physical microphone; simulated WAV input requires the separate voice QA build'
 return
}
$deviceState = Join-Path $script:Session 'wrist-settings-state.json'
$clip = Join-Path $script:Session 'robco-voice-test.wav'
Remove-Item -LiteralPath $deviceState,$clip -ErrorAction SilentlyContinue
Add-Type -AssemblyName System.Speech
function Output-Phrase([string]$Phrase) {
    $voice = [System.Speech.Synthesis.SpeechSynthesizer]::new()
    try {
        $format = [System.Speech.AudioFormat.SpeechAudioFormatInfo]::new(16000, 'Sixteen', 'Mono')
        $voice.SetOutputToWaveFile($clip, $format)
        $voice.Speak($Phrase)
    } finally { $voice.Dispose() }
}
function Device { Get-Content -LiteralPath $deviceState -Raw | ConvertFrom-Json }
function MenuButton([int]$Id) {
    Send-Game ('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::{0})' -f $Id) | Out-Null
    Start-Sleep -Milliseconds 480
}
function Tap([string]$Button){ Send-XR "btn $Button press 160"; Start-Sleep -Milliseconds 430 }
function Ask([string]$Phrase, [switch]$OnArm) {
    Output-Phrase $Phrase
    if ($OnArm) { Tap 'a' } else { MenuButton 7120 }
    for ($i=0; $i -lt 32; ++$i) {
        try { $result = Device; if ($result.firstValue -notin 'STOP','WAIT') { return $result } } catch {}
        Start-Sleep -Milliseconds 240
    }
    throw 'RobCo voice did not return within the helper deadline'
}

Send-XR @('pace free 60','input clear','profile touch','head pose 0 1.10 0 0 -12 0','btn a press 180')
Send-Game 'load FC_Vehicles_Stocked' | Out-Null
Start-Sleep -Seconds 6
for($i=0;$i -lt 3 -and (Get-Addon).menu;++$i){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 400}
Park-Hands
Send-Game @('tgm','tcai','player.AddItem Stimpak 3','player.AddItem WeapNV9mmPistol 1','player.SetWeaponOut 0') | Out-Null
$owned = Get-Native 'player.GetItemCount Stimpak'
Assert-Equal ($owned -ge 3) $true 'The inventory fixture contains Stimpaks'
try {
    Send-XR @('head to 0 1.11 0 8 -29 0 620','hand l to grip -.07 .97 -.45 -12 47 152 850','hand r to grip -.045 .96 -.28 0 -15 0 750')
    Start-Sleep -Milliseconds 1080
    Send-XR 'trigger r .99';Start-Sleep -Milliseconds 350
    for($i=0;$i -lt 5;++$i){
        Send-XR 'grip r 1';Start-Sleep -Milliseconds 210
        Send-XR 'grip r 0';Start-Sleep -Milliseconds 440
        if((Test-Path $deviceState) -and (Device).onArm -and (Device).title -eq 'GENERAL SETTINGS'){break}
    }
    Send-XR 'trigger r 0';Start-Sleep -Milliseconds 350
    Assert-Equal (Device).onArm 1 'Filthy Casuals is active on the worn Wrist-Boy'
    Send-XR @('head to 0 1.11 0 6 -32 0 850','hand l to grip .1695 1.0466 -.1768 -137.95 19.6 -167.1 1050')
    Start-Sleep -Milliseconds 1330
    for($i=0;$i -lt 6 -and (Device).page -ne 12;++$i){
        Send-XR 'grip r 1';Start-Sleep -Milliseconds 210
        Send-XR 'grip r 0';Start-Sleep -Milliseconds 440
    }
    Assert-Equal (Device).page 12 'The on-arm native tab opens the voice page'
    Assert-Equal (Device).firstValue 'TALK' 'On-arm voice is idle until selected'
    $aid = Ask 'Pip boy, how many stimpaks do I have?' -OnArm
    Assert-Equal $aid.note "Stimpak: $owned" 'The same voice command works on the worn Wrist-Boy'
    $lamp = Ask 'Turn on the flashlight.' -OnArm
    Assert-Equal $lamp.note 'Flashlight on' 'Voice enables the native Pip-Boy light'
    Assert-Equal (Get-Native 'TogglePipBoyLight') 1 'The engine reports the light on'
    $lamp = Ask 'Turn off the flashlight.' -OnArm
    Assert-Equal $lamp.note 'Flashlight off' "Voice turns the native Pip-Boy light off again ($(Get-Native 'TogglePipBoyLight'))"
    $confirm = Ask 'Equip the nine millimeter pistol.' -OnArm
    Assert-Equal $confirm.firstValue 'EQUIP' 'The voice equip prompt can be cancelled'
    Save-Eyes 'robco-voice-wrist' | Out-Host
    Tap 'b'
    Assert-Equal (Get-Native 'player.GetEquipped WeapNV9mmPistol') 0 'Back cancels equip with no inventory mutation'
    Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'On-arm voice kept the world live'
    Park-Hands
} finally {
    Remove-Item -LiteralPath $clip -ErrorAction SilentlyContinue
}
Send-Game 'TogglePipBoy 1002' | Out-Null
Start-Sleep -Milliseconds 900
Assert-Equal (Get-Native 'GetActiveMenuMode') 1002 'Native full-size Pip-Boy is active'
MenuButton 7101
for ($i=0; $i -lt 3 -and (Device).page -ne 12; ++$i){ MenuButton 7119 }
Assert-Equal (Device).page 12 'The RobCo Voice Terminal is on the Filthy Casuals tab'
Assert-Equal (Device).firstValue 'TALK' 'The voice page opens idle'
try {
    $health = Ask 'What is my health?'
    Assert-Equal ($health.note -match '^Health: [0-9]+$') $true "Voice reports live health ($($health.note))"
    $aid = Ask 'Pip boy, how many stimpaks do I have?'
    Assert-Equal $aid.note "Stimpak: $owned" 'Voice reports the exact owned Stimpak count'
    $equip = Ask 'Equip the 9 millimeter pistol.'
    Assert-Equal $equip.firstValue 'EQUIP' "A specific owned weapon requires confirmation ($($equip.note))"
    MenuButton 7120
    Assert-Equal ((Device).note -match '^Equipped 9mm Pistol') $true "Native equip succeeded ($((Device).note))"
    Assert-Equal (Get-Native 'player.GetEquipped WeapNV9mmPistol') 1 'The weapon is equipped through the native inventory'
    Save-Eyes 'robco-voice-pipboy' | Out-Host
    MenuButton 7116
    Assert-Equal (Get-Native 'GetActiveMenuMode') 1005 'Back stays within native FILTHY'
} finally {
    Remove-Item -LiteralPath $clip -ErrorAction SilentlyContinue
}
