. "$PSScriptRoot/runtime-helpers.ps1"
$gameId=(Get-Content "$script:Session/state.json" -Raw|ConvertFrom-Json).pid
$ttr=((Get-Process -Id $gameId).Modules|Where-Object ModuleName -eq 'TTWVR.dll').BaseAddress.ToInt64().ToString('X')
function Page {
    try {
        $view=Get-Content "$script:Session/wrist-settings-state.json" -Raw|ConvertFrom-Json
        if($view.pid -eq $gameId){return $view}
    } catch {}
}
function Grip([string]$hand){
    Send-XR "grip $hand 1"; Start-Sleep -Milliseconds 190
    Send-XR "grip $hand 0"; Start-Sleep -Milliseconds 370
}
function Push([int]$x,[int]$y){
    Send-XR "stick r $x $y"; Start-Sleep -Milliseconds 160
    Send-XR 'stick r center'; Start-Sleep -Milliseconds 260
}
function Button([string]$button){
    Send-XR "btn $button press 170"; Start-Sleep -Milliseconds 450
}
function Category {
    Send-XR 'trigger r .99';Start-Sleep -Milliseconds 280
    Grip r
    Send-XR 'trigger r 0';Start-Sleep -Milliseconds 450
}
Send-XR @('capture off','input clear','profile touch','head valid on')
Start-Sleep -Seconds 8
Send-Game 'load FC_Arcade_Goodsprings'|Out-Null
Start-Sleep -Seconds 7
Send-Game @('CloseAllMenus','player.SetWeaponOut 0')|Out-Null
Send-XR @('head to 0 1.11 0 8 -29 0 560','hand l to grip -.07 .97 -.45 -12 47 152 650','hand r to grip -.045 .96 -.28 0 -15 0 650')
Start-Sleep -Milliseconds 950
Send-XR 'trigger r .99';Start-Sleep -Milliseconds 350
for($i=0;$i -lt 6;$i++){Grip r;if((Page).onArm -and (Page).title -eq 'GENERAL SETTINGS'){break}}
Send-XR 'trigger r 0';Start-Sleep -Milliseconds 350
function Focus { $line=Get-Content "$script:Session/filthy-focus.csv" -Tail 1; $cols=$line.Split(','); if([int]$cols[0] -ne $gameId){throw 'Stale wrist sample'}; return [int]$cols[7] }
function NativeWrist { (& python -B "$PSScriptRoot/native-wrist-state.py" $gameId $ttr) -split ' ' }
Assert-Equal ([int](NativeWrist)[0]) 3 'Native fourth wrist category'
Write-Output ("At entry, focused {0}, native {1}" -f (Focus),((NativeWrist) -join ' '))
Assert-Equal (Page).title 'GENERAL SETTINGS' 'Wrist settings visible'
Save-Eyes 'wrist-native-handoff' | Out-Host
$at=[int](Page).selected
Push 0 -1
Write-Output ("Before select, focused {0}, native {1}" -f (Focus),((NativeWrist) -join ' '))
if([int](Page).selected -eq $at){
    Send-XR 'trigger r .99';Start-Sleep -Milliseconds 480
    Push 0 -1
}
Assert-Equal (Page).selected ($at+1) 'Focused native hand navigates General'
Button a
Write-Output ("Opened {0}" -f (Page).title)
Assert-Equal ((Page).title -ne 'GENERAL SETTINGS') $true 'Native selection opens a submenu'
Button b
Assert-Equal (Page).title 'GENERAL SETTINGS' 'Back from a submenu stays in FILTHY'
Button b
$filthyBack=[int](NativeWrist)[5]
Send-XR 'trigger r 0'
Send-XR @('hand l to grip -.42 .42 .04 0 0 0 350','hand r to grip .4 .47 .04 0 0 0 350','head to 0 1.35 .06 0 12 0 350')
Start-Sleep -Milliseconds 850
Write-Output ("After lowering, focused {0}, native {1}" -f (Focus),((NativeWrist) -join ' '))
Assert-Equal (Focus) 0 'Lowering the wrist releases the field input provider'
$before=Get-Native 'player.GetAngle Z'
Send-XR 'stick r .98 0';Start-Sleep -Milliseconds 590;Send-XR 'stick r center';Start-Sleep -Milliseconds 300
$after=Get-Native 'player.GetAngle Z'
Write-Output "Gameplay right stick before $before after $after"
Assert-Equal ([math]::Abs([double]$before-[double]$after) -gt 1) $true 'Same right stick turns the player in the world'
function Target([string]$Ref){Send-Game @("sc_target $Ref")|Out-Null;return Get-Content "$script:Session\target-probe.json" -Raw|ConvertFrom-Json}
function Grab-Bottle([string]$Ref){
 Send-XR @('grip r 0');Start-Sleep -Milliseconds 150
 for($i=0;$i -lt 5;$i++){
  $a=Get-Addon;if($a.nativeGrabRef -eq [Convert]::ToUInt32($Ref,16)){return}
  $t=Target $Ref;if(!$t.ok){throw 'Bottle target missing'}
  $s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
  $p=@();for($j=0;$j -lt 3;$j++){$p+=($s.handR.pos[$j]+$t.tracking[$j]-$a.nativeGripTracking[1][$j])};$p[1]+=.025
  Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} 0 55 4 900" -f $p[0],$p[1],$p[2]));Start-Sleep -Milliseconds 1050
  Send-XR @('grip r 1');Start-Sleep -Milliseconds 250
  if((Get-Addon).nativeGrabRef -eq [Convert]::ToUInt32($Ref,16)){return};Send-XR @('grip r 0')
 }
 throw "Native pickup failed $Ref"
}
$number=Get-Native 'player.PlaceAtMe 00004328 1 30 0'
$id='{0:X8}' -f [int]$number
Start-Sleep -Milliseconds 850
Grab-Bottle $id
Assert-Equal (Get-Addon).nativeGrabHand 1 'TTR right hand owns the world object after leaving FILTHY'
Assert-Equal (Get-Addon).nativeGrabRef ([Convert]::ToUInt32($id,16)) 'TTR picked up the exact newly placed item'
Send-XR 'grip r 0'
Start-Sleep -Milliseconds 550
Assert-Equal (Get-Addon).nativeGrabRef 0 'Native release clears the hand'
Send-XR @('head to 0 1.11 0 8 -29 0 560','hand l to grip -.07 .97 -.45 -12 47 152 650','hand r to grip -.045 .96 -.28 0 -15 0 650')
Start-Sleep -Milliseconds 850
Assert-Equal ([int](NativeWrist)[0]) 3 'Reopening the wrist remembers FILTHY'
Category
Assert-Equal ([int](NativeWrist)[0]) 1 'TTR category gesture selects stock Stats'
Button b
$stockBack=[int](NativeWrist)[5]
Write-Output "TTR navigation after raised-wrist Back on FILTHY = $filthyBack, on Stats = $stockBack"
Assert-Equal $filthyBack $stockBack 'Root Back leaves native wrist navigation in the same state as Stats'