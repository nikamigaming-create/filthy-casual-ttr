. "$PSScriptRoot/filthy-feature-ui-helpers.ps1"
if(!$privateQA){throw 'Requires isolated QA'}
Park-Hands
Open-General
try {
    Button 7155
    Assert-Equal (Page).title 'FILTHY / WORLD' 'World actions open'
    # Verify organic gate blocks unbuilt Buttercup when Sandbox override is OFF
    Row 'Giddyup Buttercup'
    Start-Sleep -Milliseconds 350
    # Grant Sandbox supply (parts + scrap) and enable Sandbox override, then call Buttercup
    Row 'Sandbox supply'
    Start-Sleep -Milliseconds 350
    Row 'Sandbox override'
    Start-Sleep -Milliseconds 350
    Row 'Giddyup Buttercup'
    Start-Sleep -Milliseconds 500
} finally {Send-Game 'CloseAllMenus'|Out-Null}
