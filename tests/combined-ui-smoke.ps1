. "$PSScriptRoot\feature-setup-runtime.ps1"
Send-Game 'sc_features'|Out-Null;Start-Sleep -Milliseconds 400
foreach($page in 0..2){Save-Eyes "feature-spacious-page-$page"|Out-Null;Send-Game 'sc_feature_event 27'|Out-Null;Start-Sleep -Milliseconds 350}
Send-XR 'btn b press 150';Start-Sleep -Milliseconds 300
Send-Game 'sc_settings'|Out-Null;Start-Sleep -Milliseconds 500
Save-Eyes 'settings-spacious-height'|Out-Null
Send-XR 'click r press 180';Start-Sleep -Milliseconds 400
Save-Eyes 'settings-spacious-sprint'|Out-Null
Send-XR 'click r press 180';Start-Sleep -Milliseconds 400
Save-Eyes 'settings-spacious-light'|Out-Null
Send-XR 'btn b press 150'
