. "$PSScriptRoot/runtime-helpers.ps1"
if(!$privateQA){throw 'Private fixture only'}
function Read-Fit([int]$step){
    $a=Get-Addon
    $fit=$a.bookFit
    Write-Output "Book $step hand $($a.bookHoldingHand) $($fit|ConvertTo-Json -Compress)"
    Assert-Equal $a.book.active $true "Book stays open $step"
    Assert-Equal $a.book.visible $true "Book mesh published $step"
    $pair=& "$script:Repo/xrsim/xrsim-shot.ps1" -Dir $script:Session -Out "$script:Session/inspect" -Quiet
    Add-Type -AssemblyName System.Drawing
    $pic=[Drawing.Image]::FromFile($pair.Sbs)
    try{$pic.Save("$script:Session/book-$step.jpg",[Drawing.Imaging.ImageFormat]::Jpeg)}
    finally{$pic.Dispose()}
}
Send-XR @('capture off','input clear','profile touch','head pose 0 1.1 0 0 -25 0')
if($env:FC_QA_INITIAL_SAVE -ne 'FC_Stocked'){
    Send-Game 'load SC_QA_fixture'|Out-Null
    Start-Sleep -Seconds 6
}
Send-Game @('CloseAllMenus','player.MoveTo 0010A47F 0 -45 0','player.SetAngle Z 0')|Out-Null
Start-Sleep -Seconds 2
Send-XR @('hand l grip pose -.28 .75 -.25 0 12 0','hand r grip pose .13 .81 -.39 -78.74 13.11 130.72')
$before=(Get-Addon).bookFit
Send-Game @('player.EquipItem (GetFormFromMod "Filthy Casual Controls Book.esp" "800")','player.SetWeaponOut 1')|Out-Null
Start-Sleep -Seconds 4
# Repeat the edge-on approach that exposed free-hand overlap, then read flat.
Send-XR 'hand l to grip -.17 .82 -.42 78.74 13.11 -130.72 900'
Start-Sleep -Milliseconds 1200
Read-Fit 0
foreach($n in 1..4){
    $btn=if($n -le 2){'r'}else{'l'}
    if($n -eq 2){Send-XR @('hand l to grip -.16 .82 -.41 78.74 13.11 -130.72 850','head to .03 1.12 .04 5 -26 0 850')}
    if($n -eq 3){Send-XR @('hand r to grip .17 .92 -.41 -65 18 105 850','head to -.03 1.10 .04 0 -20 0 850')}
    if($n -eq 4){Send-XR @('hand l to grip -.19 .83 -.43 78.74 13.11 -130.72 800','hand r to grip .13 .81 -.39 -78.74 13.11 130.72 800')}
    Start-Sleep -Milliseconds 960
    Send-XR "trigger $btn 1"
    Start-Sleep -Milliseconds 105
    Read-Fit $n
    Send-XR "trigger $btn 0"
    Start-Sleep -Milliseconds 530
    Assert-Equal (Get-Addon).book.page ([Math]::Min($n,4-$n)) "Page $n"
}
$after=(Get-Addon).bookFit
Assert-Equal (($after.frames-$before.frames) -gt 100) $true 'More than 100 publications'
Assert-Equal (($after.turns-$before.turns) -gt 20) $true 'Turning leaf sampled'
if($env:FC_QA_CORE_CANDIDATE -eq '1'){
    Assert-Equal ($after.nativeFrames-$before.nativeFrames) ($after.frames-$before.frames) 'Every page pose follows the completed native hand update'
}
Assert-Equal $after.missing $before.missing 'Both hands have all finger bones'
foreach($side in 0,1){
    Assert-Equal $after.overlap[$side] $before.overlap[$side] "Hand $side clear of pages"
}

# Keep the open-reader reload regression independently reproducible.
if($env:FC_QA_BOOK_LOAD_OPEN -eq '1'){return}
# Exercise the normal reader exit before another fixture takes the controller.
Send-XR 'btn b press 200'
Start-Sleep -Milliseconds 1150
Assert-Equal (Get-Addon).book.active $false 'B closes the reader'
Assert-Equal (Get-Native 'player.GetItemCount (GetFormFromMod "Filthy Casual Controls Book.esp" "800")') 1 'Closing preserves the reader'
if($env:FC_QA_READER_LIGHT -eq '1'){
    Assert-Equal (Get-Native 'player.IsInInterior') 1 'Reader first sampled indoors'
    Send-Game 'cow WastelandNV -16 -3'|Out-Null
    Start-Sleep -Seconds 7
    Send-Game @('player.SetPosEx -64200 -11660 7320','player.SetAngle Z 0','set GameHour to 12')|Out-Null
    Start-Sleep -Seconds 3
    Assert-Equal (Get-Native 'player.IsInInterior') 0 'Reader daylight test outdoors'
    Send-XR @('head pose 0 1.1 0 0 -25 0','hand l grip pose -.17 .82 -.42 78.74 13.11 -130.72',
              'hand r grip pose .13 .81 -.39 -78.74 13.11 130.72')
    Send-Game @('player.EquipItem (GetFormFromMod "Filthy Casual Controls Book.esp" "800")','player.SetWeaponOut 1')|Out-Null
    Start-Sleep -Seconds 5
    Read-Fit 5
    Send-XR 'trigger r 1'
    Start-Sleep -Milliseconds 560
    Send-XR 'trigger r 0'
    Start-Sleep -Milliseconds 490
    Read-Fit 6
    Send-XR 'btn b press 200'
    Start-Sleep -Milliseconds 1150
    Assert-Equal (Get-Addon).book.active $false 'Daylight reader closes'
}
