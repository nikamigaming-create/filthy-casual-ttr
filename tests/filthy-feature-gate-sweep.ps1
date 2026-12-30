. "$PSScriptRoot/filthy-feature-ui-helpers.ps1"
$labels=[regex]::Matches([IO.File]::ReadAllText("$script:Repo/feature_setup.hpp"),'(?m)^ \{"[^"]+","([^"]+)"')|ForEach-Object {$_.Groups[1].Value}
if($labels.Count -eq 0){throw 'Empty feature catalog'}
function Edit-Selection([int]$wanted){
    Open-Features
    $seen=0
    $total=[int](((Page).title -split '/')[-1])
    for($i=1;$i -le $total;$i++){
        $current=Page
        foreach($name in @($current.labels)){
            $id=[array]::IndexOf($labels,$name)
            if($id -lt 0){continue}
            $bit=1 -shl $id
            if($seen -band $bit){throw "Duplicate gate $name"}
            $seen=$seen -bor $bit
            $row=[array]::IndexOf(@($current.labels),$name)
            $want=if($wanted -band $bit){'ON'}else{'OFF'}
            if((Page).values[$row] -ne $want){Row $name}
            Assert-Equal (Page).values[$row] $want "$name UI gate"
        }
        if($i -lt $total){Row 'Next page'}
    }
    Row 'Apply changes'
    Assert-Equal (((Get-Addon).featureMask -band $seen)) ($wanted -band $seen) 'Applied state matches every available feature'
    Write-Output "Feature gates exercised: $seen"
    for($id=0;$id -lt $labels.Count;$id++){if(!($seen -band (1 -shl $id))){Write-Output "UNAVAILABLE feature / $($labels[$id])"}}
    Send-Game 'CloseAllMenus'|Out-Null
    Start-Sleep -Milliseconds 600
}
Send-XR @('capture off','input clear','profile touch')
Send-Game 'load FC_RC18_Clean_Goodsprings'|Out-Null;Start-Sleep -Seconds 6
Send-Game 'CloseAllMenus'|Out-Null
Park-Hands
$original=[int](Get-Addon).featureMask
if($privateQA){
 # Field 1.2 has immediate switches. The legacy opt-in page is absent.
 Open-General
 try{
  foreach($group in @(
   @{tab=7152;names=@('Grip pressure','Walking response','Articulated fingers')},
   @{tab=7153;names=@('Auto mouth use','Weapon wheel','Aid wheel','Controls book')},
   @{tab=7150;names=@('HUD & dialogue','Wrist flashlight','Seated height')}
  )){
   Button $group.tab
   foreach($name in $group.names){
    $idx=[array]::IndexOf(@((Page).labels),$name)
    if($idx -lt 0){throw "Missing switch $name"}
    $before=(Page).values[$idx]
    try{
     Row $name
     Assert-Equal ((Page).values[$idx] -ne $before) $true "$name changes"
    }finally{
     if((Page).values[$idx] -ne $before){Row $name}
     Assert-Equal (Page).values[$idx] $before "$name restored"
    }
   }
  }
 }finally{Send-Game 'CloseAllMenus'|Out-Null}
 Assert-Equal ([int](Get-Addon).featureMask) $original 'Installed switches restored'
 return
}
try {
 Edit-Selection 0
 Send-Game 'load FC_RC18_Clean_Goodsprings'|Out-Null;Start-Sleep -Seconds 6
 Assert-Equal ([int](Get-Addon).featureMask) 0 'Features off survive game reload'
 Send-Game 'CloseAllMenus'|Out-Null
 Park-Hands
 Send-XR 'stick l 0 1';Start-Sleep -Milliseconds 750
 Assert-Equal (Get-Addon).sprint.active $false 'Full stick does not activate optional sprint while off'
 Send-XR 'stick l center'
 foreach($side in 'l','r'){
  Send-XR "thumbrest $side on";Start-Sleep -Milliseconds 90
  Send-XR "thumbrest $side off";Start-Sleep -Milliseconds 110
  Send-XR "thumbrest $side on";Start-Sleep -Milliseconds 190
  Assert-Equal (Get-Addon).openHand -1 "Disabled wheel ignores $side double tap"
  Send-XR "thumbrest $side off"
 }
 $draws=(Get-Addon).wristLight.projectedDraws
 Send-Game 'TogglePipBoyLight 1'|Out-Null;Start-Sleep -Milliseconds 600
 Assert-Equal (Get-Addon).wristLight.projectedDraws $draws 'Stock light produces no Filthy projector draws with the feature off'
 Send-Game 'TogglePipBoyLight 0'|Out-Null
 Send-Game 'TogglePipBoy 1002'|Out-Null;Start-Sleep -Milliseconds 700
 Assert-Equal (Get-Native 'GetActiveMenuMode') 1002 'Stock Items is open before tabbing to DATA'
 Send-XR 'trigger r .98';Start-Sleep -Milliseconds 260
 Send-XR 'grip r 1';Start-Sleep -Milliseconds 220
 Send-XR 'grip r 0';Start-Sleep -Milliseconds 300
 Send-XR 'trigger r 0';Start-Sleep -Milliseconds 400
 Assert-Equal (Get-Native 'GetActiveMenuMode') 1023 'Stock DATA remains usable with optional features off'
 Send-Game 'CloseAllMenus'|Out-Null;Start-Sleep -Milliseconds 700
 Edit-Selection ([int]::MaxValue)
} finally {
 Send-Game 'CloseAllMenus'|Out-Null
 Start-Sleep -Milliseconds 650
 Edit-Selection $original
}
Assert-Equal ([int](Get-Addon).featureMask) $original 'Private profile original gates restored'
