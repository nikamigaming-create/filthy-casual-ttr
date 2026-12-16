. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -15 0','btn a press 180')
Send-Game 'load FC_QA_Tack_Equipped'|Out-Null;Start-Sleep -Seconds 7
Park-Hands
$animal='(player.AuxVarGetRef "_FC_TackAnimals_v1" 0)';$item='(GetFormFromMod "Filthy Casual Bighorner Tack.esp" "000800")'
function Q([int]$mode){Get-Native ('Call (CompileScript "FCTackQuery.txt") '+$animal+' '+$item+' '+$mode)}
Assert-Equal (Q 1) 1 'Disabling Riding preserves purchased saddle ownership'
Assert-Equal (Q 7) 0 'Disabling Riding removes only the armor bonus we added'
$t=Get-Content "$script:Session\tack-state.json" -Raw|ConvertFrom-Json
Assert-Equal $t.pid ((Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid) 'Cleanup snapshot belongs to this process'
Assert-Equal $t.restrained $false 'Disabling Riding releases our parked-animal restraint'
Assert-Equal ($t.models -join ',') 'False,False,False,False,False' 'Disabling Riding removes attached tack geometry'
Write-Output 'PASS optional Riding cleanup without removing owned gear'
