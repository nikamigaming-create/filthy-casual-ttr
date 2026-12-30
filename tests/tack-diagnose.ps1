. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -15 0','btn a press 180')
Send-Game 'load FC_Vehicles_Stocked'|Out-Null;Start-Sleep -Seconds 7
Park-Hands
foreach($e in @('StringToRef "00104C7A"','GetFormFromMod "Filthy Casual Bighorner Tack.esp" "000800"','StringToRef "19000800"')){Write-Output "$e : $(Get-Native $e)"}
foreach($mode in 0,3,4,5){Write-Output "Query $mode : $(Get-Native ('Call (CompileScript "FCTackQuery.txt") (StringToRef "00104C7A") (GetFormFromMod "Filthy Casual Bighorner Tack.esp" "000800") '+$mode))"}
Send-Game 'coc GSGeneralStore'|Out-Null;Start-Sleep -Seconds 4
foreach($mode in 0,5){Write-Output "In shop $mode : $(Get-Native ('Call (CompileScript "FCTackQuery.txt") (StringToRef "00104C7A") (GetFormFromMod "Filthy Casual Bighorner Tack.esp" "000800") '+$mode))"}
Send-Game @('00104C7A.showinventory','GSChetRef.ShowBarterMenu')|Out-Host;Start-Sleep -Seconds 2
Save-Eyes 'tack-barter'|Out-Host
