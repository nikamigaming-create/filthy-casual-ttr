. "$PSScriptRoot/casual-guide-helpers.ps1"
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\FC QA City construction\NVSE\Plugins\FilthyCasualEnclave.dll'
Send-XR @('capture off','pace free 60','input clear')
Send-Game 'load FC_New_Goodsprings_Outpost' | Out-Null
Start-Sleep -Seconds 7
Send-Game @('CloseAllMenus','player.AddItem FCCityPlan139FC6 1','set aaaWFBuildCat to 6') | Out-Null
Get-Native 'Call (CompileScript "FilthyCasual/City/Inventory.txt") 1008' | Out-Null
Assert-Equal (Get-Native 'Call aaaWFBuildCatFN 0') 1 'Stock builder opens Fort Plans'
Send-XR @('head to 0 1.28 0 3 -14 0 600','hand l to grip -.22 .82 -.30 -8 44 -6 700','hand r to grip .21 .99 -.40 -18 43 4 700','grip r 1')
Start-Sleep -Seconds 2
try {
    Start-Take 'field-emitter' 22
    Start-Sleep -Seconds 2
    foreach($angle in '26 54 8','-24 38 2','8 42 8'){
        Send-XR "hand r to grip .23 .99 -.40 $angle 1100"
        Start-Sleep -Seconds 2
        $rig=Get-Content "$script:Session/enclave-state.json" -Raw | ConvertFrom-Json
        Assert-Equal ($null -ne $rig.muzzleGap -and $rig.muzzleGap -lt .15) $true "Beam origin follows muzzle at $angle"
    }
    Send-XR @('grip r 0','hand r to grip .24 .99 -.37 26 54 8 850')
    Start-Sleep -Seconds 2
    Finish-Take
} finally {Stop-Take}
