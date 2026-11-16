. "$PSScriptRoot\menu-clicks-runtime.ps1"
foreach($n in 1..2){
 Send-XR @('input clear','head height 1.1');Start-Sleep -Milliseconds 300
 Click-Menu 3;Start-Sleep -Milliseconds 200
 Assert-Equal (Get-Addon).heightMenu $true 'Triple Menu opens height calibration'
 Send-XR @('btn a press 120');Start-Sleep -Milliseconds 500
 $a=Get-Addon
 Assert-Equal ([Math]::Abs($a.physicalHeight-1.1) -lt .002) $true 'Unmodified seated height stays 1.1m'
 Assert-Equal ([Math]::Abs($a.heightOffset-.55) -lt .002) $true 'Calibration targets 1.65m'
 Send-XR @('btn x press 120');Start-Sleep -Milliseconds 250
 Assert-Equal (Get-Addon).heightOffset 0 'Reset does not accumulate height'
 Send-XR @('btn b press 120');Start-Sleep -Milliseconds 250
}
