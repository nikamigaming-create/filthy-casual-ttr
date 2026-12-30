. "$PSScriptRoot\runtime-helpers.ps1"

function Load-Fixture([string]$Name) {
    Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -12 0','btn a press 180')
    Send-Game "load $Name" | Out-Null
    Start-Sleep -Seconds 5
    for ($i=0; $i -lt 4 -and (Get-Addon).nativeTopMenu -eq 1001; ++$i) {
        Send-XR 'btn a press 170'
        Start-Sleep -Milliseconds 460
    }
    Assert-Equal (Get-Native 'GetActiveMenuMode') 0 "$Name enters live gameplay"
}

Load-Fixture 'FC_Base_Grounded_Fleet'
Assert-Equal (Get-Addon).featureMask 0x67FFFF 'All 21 supported feature flags are active'
foreach ($name in 'Filthy Casual Controls Book.esp','RobCo Eyebot.esp','Filthy Casual Bighorner Tack.esp',
                  'Pool Table Minigame.esp','Filthy Casual Pool.esp','Filthy Casual Pool Equipment.esp') {
    $active = Get-Native ('GetModIndex "' + $name + '"')
    Assert-Equal ($active -ge 0 -and $active -lt 255) $true "$name is active in the exact test profile"
}

Load-Fixture 'FC_QA_PoolEquipmentReady'
Send-Game 'coc GSProspectorSaloonInterior' | Out-Null
Start-Sleep -Seconds 4
$board = Get-Native '(GetFormFromMod "Filthy Casual Pool Equipment.esp" "000917")'
Assert-Equal ($board -gt 0) $true 'The saloon chalkboard is available'
$eq = Get-Content "$script:Session\pool-equipment.json" -Raw | ConvertFrom-Json
Assert-Equal $eq.available $true 'The Pool native equipment adapter initialized'
Assert-Equal @($eq.items | Where-Object valid).Count 24 'All 24 Pool objects resolved'
Send-Game 'Call (CompileScript "FilthyCasualPool/Start.txt") 0' | Out-Null
Start-Sleep -Seconds 2
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 1 'Pool starts in practice'
Send-XR 'btn b press 200'
Start-Sleep -Milliseconds 800
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 'B exits practice'
