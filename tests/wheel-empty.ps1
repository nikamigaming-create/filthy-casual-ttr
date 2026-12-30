# Focused 1.2 checks. The runner loads only the isolated fixture and closes it.
. "$PSScriptRoot\runtime-helpers.ps1"
if(!$privateQA){throw "Requires the disposable private fixture"}
Send-XR @('capture off','pace free 60','head height 1.1','btn a press 180')
Send-Game @('load SC_QA_fixture') | Out-Null
Start-Sleep -Seconds 4
if((Get-Addon).menu){Send-XR @('btn a press 180');Start-Sleep -Milliseconds 300}
Park-Hands
$script:useTrackingSlots=$privateQA
function Open-CapWheel([string]$side){
 if(!$privateQA){Send-XR "click $side press 180";return}
 Send-WheelGesture $side
}
Open-CapWheel l
Start-Sleep -Milliseconds 350
$a=Get-Addon
Assert-Equal ($a.previews.Count -gt 1) $true 'Loaded a populated wheel'
$dx=$a.previews[1].center[0]-$a.previews[0].center[0]
$dy=$a.previews[1].center[1]-$a.previews[0].center[1]
$length=[Math]::Sqrt($dx*$dx+$dy*$dy)
$right=@(($dx/$length),($dy/$length))
Send-XR 'btn b press 180'
Start-Sleep -Milliseconds 350
Assert-Equal (Get-Addon).openHand -1 'Wheel closed before clearing fixture'
. "$PSScriptRoot/empty-layout-check.ps1"
