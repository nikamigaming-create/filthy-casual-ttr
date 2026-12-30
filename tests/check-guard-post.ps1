. "$PSScriptRoot\casual-guide-helpers.ps1"
$ErrorActionPreference='Stop'
$script:Guide=Join-Path $script:Repo 'evidence/guard-posts'
New-Item -ItemType Directory -Force $script:Guide|Out-Null
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\FC QA City construction\NVSE\Plugins\FilthyCasualEnclave.dll'
$stateFile=Join-Path $script:Session 'wrist-settings-state.json'
function Page{Get-Content -LiteralPath $stateFile -Raw|ConvertFrom-Json}
function Button([int]$b){Send-Game ('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::{0})' -f $b)|Out-Null;Start-Sleep -Milliseconds 250}
function Row([string]$label){
 $p=Page
 $i=[array]::IndexOf(@($p.labels),$label)
 if($i -lt 0 -or $i -gt 4){throw "Missing row $label on $($p.title): $($p.labels -join ', ')"}
 Button (7120+$i)
}
function RefAt($hex,$expr){Get-Native ('({0}).{1}' -f $hex,$expr)}
Send-XR @('capture off','pace free 60','input clear')
Send-Game 'load FC_New_Goodsprings_Outpost'|Out-Null
Start-Sleep -Seconds 6
Send-Game @('CloseAllMenus','player.SetWeaponOut 0')|Out-Null
Assert-Equal ((Get-Native '(CompileScript "FilthyCasual/Forts/GuardPost.txt")') -ne 0) $true 'Guard post script compiled in game'
$actor=Get-Native 'aaaSettlementMapMarker.AuxVarGetRef "_FCCompanyGuards" 0'
$r='0x{0:X8}' -f ([long]$actor -band 4294967295)
$a=('(aaaSettlementMapMarker.AuxVarGetRef "_FCCompanyGuards" 0)')
$fn='(CompileScript "FilthyCasual/Forts/GuardPost.txt")'
Assert-Equal (Get-Native "Call $fn $a 0 0 0 0") 1 'Existing recruit recognized before any post'
Park-Hands
Send-Game 'TogglePipBoy 1002'|Out-Null
Start-Sleep -Milliseconds 850
Button 7101
Button 7129
Row 'Settlers and jobs'
$guardRow=[array]::IndexOf(@((Page).values),'Fort guard')
Assert-Equal ($guardRow -in (0..4)) $true 'New fort roster exposes existing recruits'
Button (7120+$guardRow)
Start-Take 'assign-guard-posts' 65
try {
Mark 'Select the guard post order in the Pip-Boy'
Row 'Place guard post'
Send-Game 'CloseAllMenus'|Out-Null
Send-XR @('head to 0 1.28 0 3 -14 0 600','hand l to grip -.22 .82 -.30 -8 44 -6 700','hand r to grip .21 .99 -.40 -18 43 4 700')
Start-Sleep -Milliseconds 350
Send-XR 'grip r 1'
Start-Sleep -Milliseconds 250
Send-XR 'stick r 0 1'
Start-Sleep -Milliseconds 850
Send-XR 'stick r 0 0'
Start-Sleep -Milliseconds 230
Send-XR 'grip r 0'
Start-Sleep -Milliseconds 330
Send-XR 'trigger r .98'
Start-Sleep -Milliseconds 170
Send-XR 'trigger r 0'
Start-Sleep -Milliseconds 600
Assert-Equal (Get-Native "Call $fn $a 0 0 0 0") 2 'Releasing the ray and squeezing the right trigger assigned the resident'
$probe='(CompileScript "FCQAPostRead.txt")'
$post=Get-Native "Call $probe $a 0"
Assert-Equal ($post -ne 0) $true 'Actor points to its own saved post'
Assert-Equal (Get-Native "Call $probe $a 1") $post 'Linked reference equals the post'
$package=Get-Native 'FCCompanyGuardPostPackage'
Assert-Equal (Get-Native "Call $probe $a 2") $package 'Guard is using the native post package'
$b='(aaaSettlementMapMarker.AuxVarGetRef "_FCCompanyGuards" 1)'
function Trigger([string]$hand){
    Send-XR "trigger $hand .99";Start-Sleep -Milliseconds 260
    Send-XR "trigger $hand 0";Start-Sleep -Milliseconds 290
}
function PlacePose([string]$motion){
    Send-XR 'grip r 1';Start-Sleep -Milliseconds 250
    Send-XR $motion;Start-Sleep -Milliseconds 850
    Send-XR 'grip r 0';Start-Sleep -Milliseconds 300
    Trigger r
}
$firstX=Get-Native "Call $probe $a 4"
$firstY=Get-Native "Call $probe $a 5"
Mark 'Left trigger selects the next recruit. Left grip and trigger selects previous.'
Trigger l
Send-XR 'grip l .99';Start-Sleep -Milliseconds 200;Trigger l
Send-XR 'grip l 0';Start-Sleep -Milliseconds 280
Assert-Equal (Get-Native "Call $fn $b 0 0 0 0") 1 'Cycling off the second guard leaves it unassigned'
Mark 'Reposition the first recruit. The existing marker is reused.'
PlacePose 'hand r to grip .17 .95 -.44 38 40 -12 750'
Assert-Equal (Get-Native "Call $probe $a 0") $post 'Repositioning reuses the same first marker'
$x=Get-Native "Call $probe $a 4";$y=Get-Native "Call $probe $a 5"
Assert-Equal (([math]::Abs($x-$firstX)+[math]::Abs($y-$firstY)) -gt 8) $true 'Reverse selected the first guard and independently moved its marker'
Trigger l
Mark 'Move the second recruit to a separate post'
PlacePose 'hand r to grip .25 1.03 -.40 -31 45 11 750'
Assert-Equal (Get-Native "Call $fn $b 0 0 0 0") 2 'Next selected the second recruit and trigger posted it'
$postB=Get-Native "Call $probe $b 0"
Assert-Equal ($postB -ne 0 -and $postB -ne $post) $true 'Each guard owns a different post'
Assert-Equal (Get-Native "Call $probe $a 4") $x 'First guard kept its X while placing the second'
Assert-Equal (Get-Native "Call $probe $a 5") $y 'First guard kept its Y while placing the second'
Trigger r
Assert-Equal (Get-Native "Call $probe $b 0") $postB 'Pressing trigger without a fresh grip leaves second post in place'
Send-XR 'btn b press 175';Start-Sleep -Milliseconds 500
Mark 'Both guards on native fort duty'
Write-Output 'Sampling actual distance now'
$startDistance=Get-Native "Call $probe $a 3"
$endDistance=$startDistance
for($i=0;$i -lt 16 -and ($endDistance -gt 65);$i++){Start-Sleep -Seconds 1;$endDistance=Get-Native "Call $probe $a 3"}
Write-Output "Walk to post: $startDistance -> $endDistance units"
Assert-Equal ($endDistance -lt $startDistance-8 -or $endDistance -le 65) $true 'Resident approached its post under native AI'
Save-Eyes 'fort-guard-post'|Out-Host
Finish-Take
} finally { Stop-Take }
$save='FC_QA_Two_Guard_Posts'
$after=[DateTime]::UtcNow
Send-Game "save $save"|Out-Null
$dir='D:\TTWVR\MO2\profiles\FC QA City construction\saves'
for($i=0;$i -lt 20;$i++){
 $both=@('fos','nvse'|%{Get-Item -LiteralPath "$dir\$save.$_" -ErrorAction SilentlyContinue}|?{$_.Length -gt 0 -and $_.LastWriteTimeUtc -ge $after})
 if($both.Count -eq 2){break};Start-Sleep -Milliseconds 400
}
Assert-Equal $both.Count 2 'Private save and co-save were written'
Send-Game "load $save"|Out-Null
Start-Sleep -Seconds 5
Assert-Equal (Get-Native "Call $probe $a 0") $post 'Returning to the save restores the same guard post'
Assert-Equal (Get-Native "Call $probe $a 1") $post 'Native linked marker survived reload'
Assert-Equal (Get-Native "Call $probe $a 2") $package 'Posted package survived reload'
Assert-Equal (Get-Native "Call $probe $b 0") $postB 'Second post persisted independently'
Assert-Equal (Get-Native "Call $probe $b 1") $postB 'Second guard still links to second marker'
Assert-Equal (Get-Native "Call $probe $b 2") $package 'Second guard resumed its native post package'
Assert-Equal (Get-Native "Call $fn $a 2 0 0 0") 1 'Resume fort duty releases the assigned post'
Assert-Equal (Get-Native "Call $fn $a 0 0 0 0") 1 'Guard returned to normal fort duty'
