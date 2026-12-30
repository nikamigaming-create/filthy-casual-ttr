$check=Get-Content "$PSScriptRoot\pool-equip-check.ps1" -Raw
$end=$check.IndexOf("Send-XR @('hand r to grip .08")
if($end -lt 0){throw 'Reviewed cue setup boundary changed'}
$setup=$check.Substring(0,$end).Replace('$PSScriptRoot',$PSScriptRoot)
Invoke-Expression $setup
Send-Game @('player.SetPos X 208','player.SetPos Y -325','player.SetPos Z 3457')|Out-Null
Send-XR @('input clear','head to 0 .65 -.20 0 -25 0 900','hand r to grip .08 .30 -.10 0 0 0 900','hand l to grip -.20 .30 -.25 0 0 0 900')
Start-Sleep -Seconds 3
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 1 'Pool remains active with the cue drawn at the table'
Send-Game @('CloseAllMenus')|Out-Null
Start-Sleep -Milliseconds 2000
Ensure-PoolGameplay
Start-Sleep -Milliseconds 500
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 1 'Pool survives a native dialogue interruption'
Face-PoolItem 8

$e=Get-PoolEquipment;Pool-Look $e.items[8].tracking 700
$records=@()
foreach($pitch in @(0,-15,-30,-45,-60)){
 Send-XR @("hand r to grip .08 .30 -.10 0 $pitch 0 600")
 Start-Sleep -Milliseconds 1400
 $w=Get-Content "$script:Session\pool-weapon.json" -Raw|ConvertFrom-Json
 $s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
 $e=Get-PoolEquipment
 $records+=,[ordered]@{pitch=$pitch;state=$s;cue=$w;equipment=$e}
 if($pitch -eq -30){Save-Eyes 'pool-pose-boundary'|Out-Host}
}
$records|ConvertTo-Json -Depth 20|Set-Content "$script:Repo\work\pool-equipment\pose-boundary.json"
Write-Output 'Captured raw grip, corrected grip, and final wrist from the same native passes.'
