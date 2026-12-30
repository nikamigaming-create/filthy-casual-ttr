. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -15 0','btn a press 180')
Send-Game 'load FC_QA_Tack_Equipped'|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 180';Start-Sleep -Milliseconds 500}
Assert-Equal (Get-Addon).menu 0 'Native gameplay resumed after loading'
Park-Hands
$animal='(player.AuxVarGetRef "_FC_TackAnimals_v1" 0)';$item='(GetFormFromMod "Filthy Casual Bighorner Tack.esp" "000800")'
function Q([int]$mode){Get-Native ('Call (CompileScript "FCTackQuery.txt") '+$animal+' '+$item+' '+$mode)}
Assert-Equal (Q 1) 1 'Saddle ownership survives a full game restart'
Assert-Equal (Q 2) 3 'Heavy set survives a full game restart'
Assert-Equal (Q 7) 10 'Armor contribution is not duplicated on restart'
Start-Sleep -Seconds 1
$t=Get-Content "$script:Session\tack-state.json" -Raw|ConvertFrom-Json
Assert-Equal $t.pid ((Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid) 'Snapshot belongs to this process'
Assert-Equal $t.restrained $true 'Saddled animal stays parked after restarting'
Assert-Equal ($t.models -join ',') 'True,False,False,True,False' 'Separate saddle and complete selected armor attach after restarting'
Write-Output 'PASS persistent Chet equipment across process restart'
