. "$PSScriptRoot/runtime-helpers.ps1"
foreach ($save in 'FC_New_Goodsprings_Outpost','FC_RC18_Clean_Goodsprings') {
    Send-XR @('input clear','profile touch','head valid on')
    Send-Game "load $save" | Out-Null
    Start-Sleep -Seconds 7
    Send-Game 'CloseAllMenus' | Out-Null
    Assert-Equal (Get-Native 'player.GetDead') 0 "$save player is alive"
    $weight=Get-Native 'player.GetAV InventoryWeight'
    $capacity=Get-Native 'player.GetAV CarryWeight'
    Assert-Equal ($capacity -gt 0 -and $weight -ge 0 -and $weight -lt $capacity) $true "$save carried $weight of $capacity"
    if ($save -eq 'FC_New_Goodsprings_Outpost') {
        $first=Get-Native 'aaaSettlementMapMarker.AuxVarGetRef "_FCCompanyGuards" 0'
        $second=Get-Native 'aaaSettlementMapMarker.AuxVarGetRef "_FCCompanyGuards" 1'
        Assert-Equal ($first -ne 0 -and $second -ne 0 -and $first -ne $second) $true 'Both distinct saved guard references resolved'
    } else {
        Assert-Equal (Get-Native 'IsFormValid (StringToRef "FF002D90")') 1 'Saved truck resolved'
    }
}
