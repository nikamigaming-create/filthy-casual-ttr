. "$PSScriptRoot\runtime-helpers.ps1"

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
function Cue([string]$Label) {
    $now=[Diagnostics.Stopwatch]::GetTimestamp()/[double][Diagnostics.Stopwatch]::Frequency
    $marks.Add([ordered]@{seconds=$now-$first;name=$Label})
    $marks|ConvertTo-Json|Set-Content -LiteralPath "$output/timeline.json" -Encoding utf8
}
function Ask([string]$Phrase, [switch]$OnArm) {
    Cue $Phrase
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

$output=Join-Path $script:Repo 'work/robco-voice-showcase'
New-Item -ItemType Directory -Force $output|Out-Null
$ready=Join-Path $output 'voice-right.ready.json'
$stop=Join-Path $output 'stop.txt'
Remove-Item -LiteralPath $ready,$stop -ErrorAction SilentlyContinue
$state=Get-Content -LiteralPath "$script:Session/state.json" -Raw|ConvertFrom-Json
$marks=[Collections.Generic.List[object]]::new()
Send-XR 'video on'
$recordArgs=@("`"$PSScriptRoot\record-eyes.py`"",'--pid',$state.pid,'--out',"`"$output\voice-right.mp4`"",'--seconds',110,'--fps',30,'--eye','right','--audio','--stop-file',"`"$stop`"")
$record=Start-Process python.exe -ArgumentList $recordArgs -WindowStyle Hidden -PassThru
try{
    for($i=0;$i -lt 50 -and !(Test-Path -LiteralPath $ready);++$i){
        if($record.HasExited){throw 'No composed eye frames'}
        Start-Sleep -Milliseconds 200
    }
    $first=(Get-Content -LiteralPath $ready -Raw|ConvertFrom-Json).startQpcSeconds
    Cue 'Wrist-Boy'
try {
    Send-XR @('head to 0 1.11 0 8 -29 0 620','hand l to grip -.07 .97 -.45 -12 47 152 850','hand r to grip -.045 .96 -.28 0 -15 0 750')
    Start-Sleep -Milliseconds 1080
    Send-XR 'hand r to grip .26 .82 -.31 5 36 9 560'; Start-Sleep -Milliseconds 860
    Send-XR 'click r press 170'; Start-Sleep -Milliseconds 710
    if (!(Test-Path -LiteralPath $deviceState)) {
        Send-XR 'hand r to grip -.045 .96 -.28 0 -15 0 430'; Start-Sleep -Milliseconds 580
        Send-XR 'trigger r .96'; Start-Sleep -Milliseconds 160; Send-XR 'trigger r 0'
        Start-Sleep -Milliseconds 590
        Send-XR 'hand r to grip .26 .82 -.31 5 36 9 540'; Start-Sleep -Milliseconds 680
        Send-XR 'click r press 170'; Start-Sleep -Milliseconds 710
    }
    Assert-Equal (Device).onArm 1 'Filthy Casuals is active on the worn Wrist-Boy'
    Send-XR @('head to 0 1.11 0 6 -32 0 850','hand l to grip .1695 1.0466 -.1768 -137.95 19.6 -167.1 1050')
    Start-Sleep -Milliseconds 1330
    for ($i=0; $i -lt 3 -and (Device).page -ne 12; ++$i){ Tap 'x' }
    Assert-Equal (Device).page 12 'The on-arm native tab opens the voice page'
    Assert-Equal (Device).firstValue 'TALK' 'On-arm voice is idle until selected'
    $aid = Ask 'Pip boy, how many stimpaks do I have?' -OnArm
    Assert-Equal $aid.note "Stimpak: $owned" 'The same voice command works on the worn Wrist-Boy'
    Start-Sleep -Milliseconds 2100
    $lamp = Ask 'Turn on the flashlight.' -OnArm
    Assert-Equal $lamp.note 'Flashlight on' 'Voice enables the native Pip-Boy light'
    Assert-Equal (Get-Native 'TogglePipBoyLight') 1 'The engine reports the light on'
    Start-Sleep -Milliseconds 1800
    $lamp = Ask 'Turn off the flashlight.' -OnArm
    Assert-Equal $lamp.note 'Flashlight off' "Voice turns the native Pip-Boy light off again ($(Get-Native 'TogglePipBoyLight'))"
    $confirm = Ask 'Equip the nine millimeter pistol.' -OnArm
    Assert-Equal $confirm.firstValue 'EQUIP' 'The voice equip prompt can be cancelled'
    Save-Eyes 'robco-voice-wrist' | Out-Host
    Start-Sleep -Milliseconds 1750
    Cue 'Cancel the request'
    Tap 'b'
    Assert-Equal (Get-Native 'player.GetEquipped WeapNV9mmPistol') 0 'Back cancels equip with no inventory mutation'
    Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'On-arm voice kept the world live'
    Park-Hands
} finally {
    Remove-Item -LiteralPath $clip -ErrorAction SilentlyContinue
}
Cue 'Full-size Pip-Boy'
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
    Start-Sleep -Milliseconds 1600
    $ap = Ask 'How many action points do I have?'
    Assert-Equal ($ap.note -match '^Action points: [0-9]+$') $true 'Voice reads the live AP value'
    Start-Sleep -Milliseconds 1600
    $equip = Ask 'Equip the 9 millimeter pistol.'
    Assert-Equal $equip.firstValue 'EQUIP' "A specific owned weapon requires confirmation ($($equip.note))"
    Start-Sleep -Milliseconds 1650
    Cue 'Confirm equip'
    MenuButton 7120
    Assert-Equal ((Device).note -match '^Equipped 9mm Pistol') $true "Native equip succeeded ($((Device).note))"
    Assert-Equal (Get-Native 'player.GetEquipped WeapNV9mmPistol') 1 'The weapon is equipped through the native inventory'
    Start-Sleep -Milliseconds 1600
    $equipped = Ask 'What do I have equipped?'
    Assert-Equal ($equipped.note -match '^9mm Pistol') $true 'Voice reads back the equipped weapon'
    Save-Eyes 'robco-voice-pipboy' | Out-Host
    Start-Sleep -Milliseconds 2200
    MenuButton 7116
    Assert-Equal (Get-Native 'GetUIFloat "InventoryMenu/GLOW_BRANCH/RobCoEyebotWrist/Settings/visible"') 0 'Back restores the stock Pip-Boy'
} finally {
    Remove-Item -LiteralPath $clip -ErrorAction SilentlyContinue
}

}finally{
    Set-Content -LiteralPath $stop -Value 'stop' -Encoding ascii
    [void]$record.WaitForExit(10000)
    try{Send-XR 'video off'}catch{}
}
if(!$record.HasExited -or $record.ExitCode -ne 0){throw 'Right-eye recorder did not finish cleanly'}
