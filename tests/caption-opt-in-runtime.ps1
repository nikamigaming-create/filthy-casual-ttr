. "$PSScriptRoot\runtime-helpers.ps1"
if($privateQA){. "$PSScriptRoot/filthy-feature-ui-helpers.ps1"}else{Start-Sleep -Seconds 10}
Send-XR @('input clear','profile touch','head pose 0 1.1 0 0 -8 0','btn a press 150')
Send-Game 'load SC_QA_fixture'|Out-Null
Start-Sleep -Seconds 12
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Park-Hands
Send-Game @('player.SetGhost 1','player.MoveTo 00104C79 110 0 0','player.SetAngle z 270')|Out-Null
Start-Sleep -Seconds 2
Send-Game 'expr Call ({ref actor} => actor.Activate player) (StringToRef "00104C79")'|Out-Null
Start-Sleep -Seconds 3
function Get-ConversationMenu {
 if($privateQA){return Get-Native 'GetActiveMenuMode'}
 return (Get-Addon).nativeTopMenu
}
Assert-Equal (Get-ConversationMenu) 1009 'Caption check has a live conversation'
Assert-Equal (Get-Addon).speakerNameActive $true 'Enabled captions publish the native speaker name'
foreach($enabled in @($false,$true)){
 # Setup is intentionally unavailable during native menus. Leave dialogue,
 # change the feature through its real UI route, then talk again.
 Send-Game 'CloseAllMenus'|Out-Null;Start-Sleep -Seconds 1
 if($privateQA){
  Open-General
  $index=[array]::IndexOf(@((Page).labels),'HUD & dialogue')
  Assert-Equal ($index -ge 0 -and $index -lt 7) $true 'Dialogue setting on first Quick page'
  if($index -lt 5){Button (7120+$index)}else{Button (7145+$index-5)}
  $want=if($enabled){'ON'}else{'OFF'}
  Assert-Equal (Page).values[$index] $want 'Dialogue preference updated'
  Send-Game 'CloseAllMenus'|Out-Null
 }else{
 Send-Game 'sc_features'|Out-Null;Start-Sleep -Milliseconds 450
 Send-Game 'sc_feature_event 5'|Out-Null;Start-Sleep -Milliseconds 200
 Send-Game 'sc_feature_event 24'|Out-Null;Start-Sleep -Seconds 1
 }
 # Reset native greeting/cooldown state so each case has a real conversation.
 Send-Game 'load SC_QA_fixture'|Out-Null;Start-Sleep -Seconds 12
 for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
 Send-Game @('player.MoveTo 00104C79 110 0 0','player.SetAngle z 270')|Out-Null
 Start-Sleep -Seconds 2
 Send-Game 'expr Call ({ref actor} => actor.Activate player) (StringToRef "00104C79")'|Out-Null
 Start-Sleep -Seconds 3
 $a=Get-Addon
 Assert-Equal (Get-ConversationMenu) 1009 'Each caption case reaches native dialogue'
 if($privateQA){
  $ini=Get-Content -Raw -LiteralPath $env:FC_TEST_CONFIG
  Assert-Equal ($ini -match ('(?m)^StableWorldPanels='+[int]$enabled+'\s*$')) $true 'Dialogue preference persisted'
 }else{Assert-Equal (($a.featureMask -band 32) -ne 0) $enabled 'Caption feature switch applied'}
 Assert-Equal $a.speakerNameActive $enabled 'Speaker anchor follows caption opt-in on the next conversation'
 if(!$enabled){Assert-Equal $a.speakerSourceId 0 'Opt-out clears the previous speaker immediately';Assert-Equal $a.speakerNameCrop.ready $false 'Opt-out restores the uncut native dialogue surface'}
}
Send-Game 'CloseAllMenus'|Out-Null
Write-Output 'PASS independent lighting and live caption opt-out/re-enable'
