. "$PSScriptRoot\settlement-smoke.ps1"
Send-Game @('player.AddItem 00031944 1000','player.AddItem aaaDialog06Flag 1')|Out-Null
Start-Sleep -Seconds 2
Save-Eyes 'settlement-menu-open'
Send-XR @('stick l 0 -1')
Start-Sleep -Milliseconds 200
Send-XR @('stick l 0 0')
Start-Sleep -Milliseconds 200
Send-XR @('btn a press 180')
Start-Sleep -Seconds 4
Save-Eyes 'settlement-builder-open'
Write-Output ('Stage: '+(Get-Native 'aaaObjectPlaceingQuest.Stage'))
Write-Output ('PadOn: '+(Get-Native 'aaaWFPadOn'))
foreach($v in @('Place','Back','TabPrev','TabNext','ItemPrev','ItemNext','RotL','RotR','Zoom','TiltX','TiltY','Scale','Reset','Snap','Ground','Modify','Delete','Help','DelBP','Move')){Write-Output ("$v = "+(Get-Native ('aaaWFBtn'+$v)))}
