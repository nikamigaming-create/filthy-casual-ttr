. "$PSScriptRoot/filthy-feature-ui-helpers.ps1"
if(!$privateQA){throw 'Requires isolated QA'}
Park-Hands
Open-General
try {
    Button 7155
    Assert-Equal (Page).title 'FILTHY / WORLD' 'World actions open'
    Row 'Giddyup Buttercup'
    Start-Sleep -Milliseconds 450
} finally {Send-Game 'CloseAllMenus'|Out-Null}
