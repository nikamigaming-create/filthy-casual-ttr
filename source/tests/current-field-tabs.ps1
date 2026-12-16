# Test the current seven-row UI, separate from the older calibration menu.
. "$PSScriptRoot/filthy-feature-ui-helpers.ps1"
if(!$privateQA){throw 'Requires isolated private profile'}
Send-XR @('input clear','head pose 0 1.1 0 0 -10 0')
Send-Game 'load FC_RC18_Clean_Goodsprings'|Out-Null
Start-Sleep -Seconds 7
Send-Game @('CloseAllMenus','player.SetWeaponOut 0')|Out-Null
Park-Hands
Open-General
try {
    $tabs='QUICK','FLASHLIGHT','COMFORT','GEAR','CONTROLS','WORLD'
    foreach($index in 0,1,2,3,4,5,4,3,2,1,0){
        Button (7150+$index)
        $p=Page
        Assert-Equal $p.title ('FILTHY / '+$tabs[$index]) 'Tab title'
        Assert-Equal ($p.count -gt 0 -and $p.count -eq $p.labels.Count) $true 'Tab row count'
        Assert-Equal (@($p.labels|Where-Object {[string]::IsNullOrWhiteSpace($_)}).Count) 0 'No blank entries'
        if($p.count -gt 7){
            Button 7118
            Assert-Equal (Page).selected 7 'Next page advances seven rows'
            Button 7117
            Assert-Equal (Page).selected 0 'Previous page returns to first row'
        }
    }
    Button 7152
    $before=(Page).values[1]
    Assert-Equal (Page).labels[1] 'Height offset' 'Height adjustment available'
    Button 7171
    Assert-Equal ((Page).values[1] -ne $before) $true 'Height increases'
    Button 7161
    Assert-Equal (Page).values[1] $before 'Height restored'
    Button 7155
    Row 'Settlement builder'
    Assert-Equal (Page).title 'ROBCO SETTLEMENTS' 'World enters workshop'
    Button 7116
    Assert-Equal (Page).title 'FILTHY / WORLD' 'Back returns to World'
} finally {Send-Game 'CloseAllMenus'|Out-Null}
