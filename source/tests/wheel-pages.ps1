# Other cases can change the inventory before this case in a shared run.
. "$PSScriptRoot/runtime-helpers.ps1"
if(!$privateQA){throw 'Private fixture required'}
if($env:FC_QA_INITIAL_SAVE -ne 'FC_Stocked'){
    Send-Game 'load FC_Stocked'|Out-Null
    Start-Sleep -Seconds 7
}
Send-Game 'CloseAllMenus'|Out-Null
Send-XR @('input clear','head pose 0 1.1 0 0 0 0')
Park-Hands
function Read-WheelPage([int]$expected){
    $state=Get-Addon
    Assert-Equal $state.openHand $hand 'Wheel remains open'
    Assert-Equal $state.wheelPage $expected 'Correct page index'
    $visible=@($state.previews|Where-Object slot -ne 6|Sort-Object slot)
    Assert-Equal $visible.Count ([Math]::Min(6,[int]$state.wheelCount-6*$expected)) 'Expected item count'
    Assert-Equal (@($state.previews|Where-Object slot -eq 6).Count) 1 'One center cap'
    $script:forms=($visible.form -join ',')
}
function Press-Page([string]$button){
    Send-XR "btn $button press 170"
    Start-Sleep -Milliseconds 500
}
foreach($hand in 0,1){
    $tap=if($hand){'r'}else{'l'}
    $hold=if($hand){'l'}else{'r'}
    Send-XR "thumbrest $hold on"
    Start-Sleep -Milliseconds 180
    foreach($i in 1..2){
        Send-XR "thumbrest $tap on"
        Start-Sleep -Milliseconds 85
        Send-XR "thumbrest $tap off"
        Start-Sleep -Milliseconds 95
    }
    Send-XR "thumbrest $hold off"
    Start-Sleep -Milliseconds 450
    Read-WheelPage 0
    $start=$forms
    $pages=(Get-Addon).wheelPages
    Write-Output "Hand $hand has $pages pages"
    Assert-Equal ($pages -gt 1) $true 'Overflow present'
    Press-Page a
    Read-WheelPage 1
    Assert-Equal ($forms -ne $start) $true 'Different models on second page'
    if($env:FC_QA_STEREO -eq '1'){
        Send-XR 'head to .035 1.11 .015 5 -8 0 1000'
        Start-Sleep -Milliseconds 1150
        Send-XR 'head to 0 1.1 0 0 0 0 1000'
        Start-Sleep -Milliseconds 1150
        Read-WheelPage 1
    }
    Press-Page x
    Read-WheelPage 0
    Assert-Equal $forms $start 'Original models restored'
    Press-Page x
    Read-WheelPage ($pages-1)
    Press-Page a
    Read-WheelPage 0
    Assert-Equal $forms $start 'Forward wrap restores models'
    Press-Page b
    Assert-Equal (Get-Addon).openHand -1 'Back closes wheel'
}
