. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -15 0','btn a press 180')
Send-Game 'load FC_Vehicles_Stocked'|Out-Null;Start-Sleep -Seconds 6
for($i=0;$i -lt 3 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 180';Start-Sleep -Milliseconds 400}
Park-Hands
function Tack-Query([string]$Target,[string]$Item,[int]$Mode=0){
 $targetExpr=if($Target -eq '00000014'){'player'}else{'(StringToRef "'+$Target+'")'}
 $itemExpr='(GetFormFromMod "Filthy Casual Bighorner Tack.esp" "'+$Item.Substring($Item.Length-6)+'")'
 Get-Native ('Call (CompileScript "FCTackQuery.txt") '+$targetExpr+' '+$itemExpr+' '+$Mode)
}
Send-Game 'coc GSGeneralStore'|Out-Null;Start-Sleep -Seconds 4
$forms=@();foreach($local in '000800','000801','000802','000803','000804'){$forms+=('{0:X8}' -f [int32](Get-Native ('GetFormFromMod "Filthy Casual Bighorner Tack.esp" "'+$local+'"')))}
for($wait=0;$wait -lt 12 -and (Tack-Query '00104C7A' $forms[0]) -ne 1;$wait++){Start-Sleep -Seconds 1}
foreach($form in $forms){Assert-Equal ($form -ne '00000000') $true 'Original tack form resolves';Assert-Equal (Tack-Query "00104C7A" $form) 1 'Chet has one of each item'}
Send-Game 'coc GSGeneralStore'|Out-Null;Start-Sleep -Seconds 4
Send-Game 'player.MoveTo GSChetRef 70 0 0'|Out-Null
Save-Eyes 'tack-chet'|Out-Host
Send-Game 'save FC_QA_Tack_Stock'|Out-Null;Start-Sleep -Seconds 2
Send-Game 'load FC_QA_Tack_Stock'|Out-Null;Start-Sleep -Seconds 6
foreach($form in $forms){Assert-Equal (Tack-Query "00104C7A" $form) 1 'Reload does not duplicate vendor stock'}
# Transfer a vendor inventory item using the engine, then test actual XR mounting.
# The price UI stays vanilla; this fixture bypasses the purchase UI only.
foreach($local in '000800','000803'){Assert-Equal (Get-Native ('Call (CompileScript "FCTackTransfer.txt") (GetFormFromMod "Filthy Casual Bighorner Tack.esp" "'+$local+'")')) 1 'Native inventory transfer gives the player one item'}
Send-Game @('tgm','player.SetWeaponOut 0','player.SetPosEx -56000 -79000 6000','cow WastelandNV -14 -20')|Out-Null
Start-Sleep -Seconds 5
$n=Get-Native 'player.PlaceAtMe VCrFarmBigHorner 1';$id=('{0:X8}' -f [int32]$n)
Send-Game @("$id.SetAngle Z 0","$id.SetRestrained 1","player.MoveTo $id 85 0 0",'player.SetAngle Z 270')|Out-Null;Start-Sleep -Seconds 2
function Ride-State {Get-Content "$script:Session\bighorner-state.json" -Raw|ConvertFrom-Json}
$r=Ride-State;$p=$r.back;$yaw=[Math]::Atan2(-$p[0],-$p[2])*180/[Math]::PI
for($attempt=0;$attempt -lt 4 -and !(Ride-State).active;$attempt++){
 $r=Ride-State;$a=Get-Addon;$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
 foreach($h in 0,1){$hand=if($h){'r'}else{'l'};$p=if($h){$s.handR.pos}else{$s.handL.pos};$target=@($r.back);$distance=[Math]::Sqrt($target[0]*$target[0]+$target[2]*$target[2]);$target[0]-=.48*$target[0]/$distance;$target[2]-=.48*$target[2]/$distance;$q=@();for($j=0;$j -lt 3;$j++){$q+=($p[$j]+$target[$j]-$a.nativeGripTracking[$h][$j])};$q[0]+=if($h){.09}else{-.09};$q[1]+=.12
  Send-XR (("hand {0} to grip {1:F5} {2:F5} {3:F5} {4:F4} 35 0 1000" -f $hand,$q[0],$q[1],$q[2],$yaw))
 }
 Start-Sleep -Milliseconds 1100;Send-Game "$id.SetRestrained 0"|Out-Null;Send-XR @('grip l 1','grip r 1');Start-Sleep -Milliseconds 1100
}
Assert-Equal (Ride-State).active $true 'Both native grips mount with purchased saddle'
Assert-Equal (Tack-Query "00000014" $forms[0]) 0 'Fitting transfers saddle to animal'
Assert-Equal (Ride-State).controlled $true 'Saddle bypasses the unsaddled bucking challenge'
Assert-Equal (Tack-Query $id $forms[0] 1) 1 'Saddle ownership is stored on this animal'
Assert-Equal (Tack-Query $id $forms[0] 2) 3 'Highest purchased armor fitted'
Assert-Equal (Tack-Query "00000014" $forms[0]) 0 'One saddle transferred, not duplicated'
Assert-Equal (Tack-Query $id $forms[0] 7) 10 'Heavy armor applies ten DT without stacking'
Send-XR @('grip l 0','grip r 0');Start-Sleep -Milliseconds 400
Send-XR 'btn b press 300';Start-Sleep -Seconds 1
Assert-Equal (Ride-State).active $false 'B dismounts normally with a saddle'

Park-Hands
Send-Game @("player.MoveTo $id 150 -100 0",'player.SetAngle Z 320')|Out-Null;Start-Sleep -Seconds 1
$r=Ride-State;$p=$r.back;$viewYaw=[Math]::Atan2(-$p[0],-$p[2])*180/[Math]::PI
Send-XR ("head pose 0 1.1 0 {0:F4} -15 0" -f $viewYaw);Save-Eyes 'tack-equipped'|Out-Host
Send-Game 'save FC_QA_Tack_Equipped'|Out-Null;Start-Sleep -Seconds 1
Send-Game 'load FC_QA_Tack_Equipped'|Out-Null;Start-Sleep -Seconds 6
Assert-Equal (Tack-Query $id $forms[0] 1) 1 'Saddle survives save/reload'
Assert-Equal (Tack-Query $id $forms[0] 2) 3 'Armor survives save/reload'
Assert-Equal (Tack-Query $id $forms[0] 7) 10 'Reload retains exactly one armor bonus'
$r=Ride-State;$p=$r.back;$viewYaw=[Math]::Atan2(-$p[0],-$p[2])*180/[Math]::PI
Send-XR ("head pose 0 1.1 0 {0:F4} -15 0" -f $viewYaw);Start-Sleep -Milliseconds 500
Save-Eyes 'tack-reloaded'|Out-Host
Write-Output 'PASS Chet stock, duplicate protection, native mounting, inventory transfer and ownership save/reload. Visual fit requires image inspection.'
