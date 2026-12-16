. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -10 0','btn a press 180')
Send-Game 'load SC_QA_fixture'|Out-Null;Start-Sleep -Seconds 6
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 180';Start-Sleep -Milliseconds 500}
Park-Hands
Send-Game @('player.SetWeaponOut 0','set GameHour to 12','player.MoveTo ProspectorSaloonDoor -350 0 0','player.SetAngle Z 0')|Out-Null
Start-Sleep -Seconds 6
Assert-Equal (Get-Native 'player.GetDead') 0 'Good test starts alive outside the saloon'
Assert-Equal ((Get-Native 'player.GetAV InventoryWeight') -lt (Get-Native 'player.GetAV CarryWeight')) $true 'Test character is not overencumbered'
$n=Get-Native 'player.PlaceAtMe VCrFarmBigHorner 1';$id=('{0:X8}' -f ([long]$n -band 4294967295))
Send-Game @("$id.MoveTo player 105 80 0","$id.SetAngle Z 0")|Out-Null
foreach($local in '800','804'){
 Send-Game ('Call ({ref gear} => player.AddItem gear 1) (GetFormFromMod "Filthy Casual Bighorner Tack.esp" "'+$local+'")')|Out-Null
}
Start-Sleep -Seconds 2
Send-Game @("player.MoveTo $id 85 0 0",'player.SetAngle Z 270')|Out-Null
Start-Sleep -Seconds 1
function Ride-State {Get-Content "$script:Session\bighorner-state.json" -Raw|ConvertFrom-Json}
for($attempt=0;$attempt -lt 4 -and !(Ride-State).active;$attempt++){
 $r=Ride-State;$a=Get-Addon;$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
 $p=$r.back;$yaw=[Math]::Atan2(-$p[0],-$p[2])*180/[Math]::PI
 foreach($h in 0,1){$hand=if($h){'r'}else{'l'};$p=if($h){$s.handR.pos}else{$s.handL.pos};$target=@($r.back);$distance=[Math]::Sqrt($target[0]*$target[0]+$target[2]*$target[2]);$target[0]-=.48*$target[0]/$distance;$target[2]-=.48*$target[2]/$distance;$q=@();for($j=0;$j -lt 3;$j++){$q+=($p[$j]+$target[$j]-$a.nativeGripTracking[$h][$j])};$q[0]+=if($h){.09}else{-.09};$q[1]+=.12
 Send-XR (("hand {0} to grip {1:F5} {2:F5} {3:F5} {4:F4} 35 0 900" -f $hand,$q[0],$q[1],$q[2],$yaw))
 }
 Start-Sleep -Milliseconds 1100;Send-XR @('grip l 1','grip r 1');Start-Sleep -Milliseconds 1000
}
Assert-Equal (Ride-State).active $true 'Actual two-grip mounting works on the staged animal'
Assert-Equal (Ride-State).controlled $true 'Saddle gives riding control'
Send-XR @('grip l 0','grip r 0');Start-Sleep -Milliseconds 400
Send-XR 'btn b press 300';Start-Sleep -Seconds 1
if((Ride-State).active){
 $a=Get-Addon
 @{ride=(Ride-State);addon=$a;menu=(Get-Native 'MenuMode');xr=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json)}|ConvertTo-Json -Depth 10|Set-Content "$script:Repo\work\ride-exit-failure.json"
}
Assert-Equal (Ride-State).active $false 'B dismounts the staged animal'
Park-Hands
Send-Game @("player.MoveTo $id 100 0 0",'player.SetAngle Z 270')|Out-Null
foreach($local in '801','802','803'){
 Send-Game ('Call ({ref gear} => player.AddItem gear 1) (GetFormFromMod "Filthy Casual Bighorner Tack.esp" "'+$local+'")')|Out-Null
}
Assert-Equal ((Get-Native 'player.GetAV InventoryWeight') -lt (Get-Native 'player.GetAV CarryWeight')) $true 'Armor options do not encumber the character'
Send-Game 'save FC_Ready_Bighorner'|Out-Null;Start-Sleep -Seconds 2
Send-Game 'load FC_Ready_Bighorner'|Out-Null;Start-Sleep -Seconds 6
for($i=0;$i -lt 3 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 180';Start-Sleep -Milliseconds 400}
$r=Ride-State
Assert-Equal ([long]$r.ref -eq ([long]$n -band 4294967295)) $true 'Same nearby animal survives reloading the ready save'
Assert-Equal (Get-Native 'player.GetDead') 0 'Ready save reloads alive'
$back=$r.back;$yaw=[Math]::Atan2(-$back[0],-$back[2])*180/[Math]::PI
Send-XR ("head to 0 1.1 0 {0:F3} -12 0 600" -f $yaw);Start-Sleep -Seconds 1
Save-Eyes 'ready-bighorner'|Out-Host
@{save='FC_Ready_Bighorner';animal=$id;ride=$r}|ConvertTo-Json -Depth 6|Set-Content "$script:Repo\work\bighorner-ready.json"
