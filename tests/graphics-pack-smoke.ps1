. "$PSScriptRoot\runtime-helpers.ps1"
$ErrorActionPreference='Stop'
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -10 0','btn a press 180')
Send-Game @('load SC_QA_scope_autosave')|Out-Null
Start-Sleep -Seconds 8
$stable=0;$capturedNotice=$false
for($i=0;$i -lt 40 -and $stable -lt 5;$i++){
 $a=Get-Addon
 if($a.nativeTopMenu -eq 1001){
  if(!$capturedNotice){Save-Eyes 'graphics-pack-startup-notice'|Out-Host;$capturedNotice=$true}
  Send-XR @('btn a press 180');$stable=0
 }elseif(!$a.menu){$stable++}else{$stable=0}
 Start-Sleep -Milliseconds 800
}
Assert-Equal ($stable -ge 5) $true 'Graphics fixture reached stable gameplay after startup notices'
foreach($mod in @('DNWeathers.esp','Weapon Retexture Project.esp','WRP - TTW.esp')){
 Assert-Equal ((Get-Native ('GetModIndex "'+$mod+'"')) -lt 255) $true ('Loaded '+$mod)
}
Send-Game @('tgm','player.SetGhost 1','set GameHour to 12','player.SetPos X -72500','player.SetPos Y 2000','player.SetAngle z 180')|Out-Null
Park-Hands
Start-Sleep -Seconds 4
function Shot([string]$name){
 $s=& "$script:Repo\xrsim\xrsim-shot.ps1" -Dir $script:Session -Out "$script:Repo\evidence\graphics-pack-$name" -Quiet
 Assert-Equal ($s.NonBlackPctL -gt 25 -and $s.NonBlackPctR -gt 25) $true ('Both eyes contain rendered output: '+$name)
 $s|Select-Object Frame,MeanLumaL,MeanLumaR,NonBlackPctL,NonBlackPctR|Format-List
}
Shot 'day'
Send-XR @('head to .08 1.1 .02 35 -10 0 1200')
Start-Sleep -Milliseconds 1600
Shot 'day-turn'
foreach($gun in @('0000434F','00004333','0007EA25')){
 Send-Game @("player.AddItem $gun 1",'sc_weapons')|Out-Null
 Start-Sleep -Milliseconds 300
 Send-Game @("sc_pick $gun")|Out-Null
 Send-XR @('head to 0 1.1 0 0 -18 0 600','hand r to grip .20 .96 -.43 0 55 0 700','hand l to grip -.25 .78 -.25 0 55 0 700')
 Start-Sleep -Seconds 2
 Shot ('weapon-'+$gun)
}
Send-Game @('set GameHour to 19')|Out-Null
Park-Hands
Start-Sleep -Seconds 4
Shot 'dusk'
Send-Game @('coc GSProspectorSaloonInterior')|Out-Null
Start-Sleep -Seconds 7
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 160');Start-Sleep -Milliseconds 600}
Assert-Equal ((Get-Addon).menu) $false 'Saloon transition reached gameplay'
Assert-Equal (Get-Native 'player.GetInCell GSProspectorSaloonInterior') 1 'Actually inside Prospector Saloon'
Shot 'saloon'
$before=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).frameIndex
Send-XR @('head to -.06 1.1 .02 -30 -8 0 1200')
Start-Sleep -Seconds 3
Shot 'saloon-turn'
$state=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
Assert-Equal ($state.sessionRunning) $true 'XR session remains live after combined graphics checks'
Write-Output 'PASS: combined graphics runtime smoke; images require visual review; physical VD performance remains unproven.'
& "$PSScriptRoot\native-worldmag-runtime.ps1" -Weapon 0x434F -MaxSeconds 150
