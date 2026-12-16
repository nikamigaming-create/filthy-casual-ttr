param([Parameter(Mandatory)][string]$Test, [int]$MaxSeconds=180, [switch]$DesktopLaunch, [switch]$NativeRender, [switch]$NativeUpscaler, [switch]$HeadsetFlashlightProfile)
$ErrorActionPreference='Stop'
. "$PSScriptRoot\runtime-helpers.ps1"
if(Get-Process mgsvtpp,MgsGroundZeroes -ErrorAction SilentlyContinue){throw "Shared VR runtime busy"}
if(Get-Process FalloutNV -ErrorAction SilentlyContinue | Where-Object {!$_.HasExited}){throw 'A game is already running; refusing to start another'}
$env:FC_QA_PROFILE_SAVES='D:\TTWVR\MO2\profiles\FC Full Feature QA\saves'
if ([IO.Path]::GetFileName($Test) -eq 'vehicle-radio-check.ps1') { $Test=Join-Path $PSScriptRoot 'radio-from-cab.tmp.ps1' }
if ([IO.Path]::GetFileName($Test) -eq 'feature-setup-runtime.ps1') { $Test=Join-Path $PSScriptRoot 'opt-in-native-recheck.tmp.ps1' }
$action=(Resolve-Path -LiteralPath $Test).Path
if(!$action.StartsWith($PSScriptRoot+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Test must be inside this repository tests directory'}
$parseTokens=$null;$parseErrors=$null
[System.Management.Automation.Language.Parser]::ParseFile($action,[ref]$parseTokens,[ref]$parseErrors)|Out-Null
if($parseErrors){throw ($parseErrors|Out-String)}
$physicalFolder='C:/Users/Developer/Documents/Codex/2026-11-07/ho/current-showcase/quest-driver-qa'
$physicalFlag=Join-Path $physicalFolder 'physical-next.txt'
if(Test-Path -LiteralPath $physicalFlag){
    throw 'Physical capture is queued. This simulator runner cannot take the headset session.'
}
$started=[DateTime]::UtcNow
$qaId=0
$launcher=if($NativeUpscaler){"tests\launch-showcase-upscaler.tmp.cmd"}elseif($NativeRender){"launch-simulator-native-render.cmd"}else{"launch-full-feature-qa.tmp.cmd"}
$integratedLamp = [IO.Path]::GetFileName($Test) -eq 'flashlight-integrated.ps1'
if ($integratedLamp -and !$NativeUpscaler) { $launcher = 'launch-showcase-sim.tmp.cmd' }
if ([IO.Path]::GetFileName($Test) -in 'wrist-native-handoff.ps1','cheyenne-shadow.ps1','flashlight-material-profile.ps1') { $launcher = 'tests\launch-flashlight-profile.cmd' }
if ($HeadsetFlashlightProfile) { if (!$integratedLamp -or $NativeUpscaler) { throw 'The headset profile check requires the integrated native flashlight test' }; $launcher = 'tests\launch-flashlight-profile.cmd' }
if([IO.Path]::GetFileName($Test) -eq 'flashlight-native-upscaler.tmp.ps1') { $launcher='launch-full-feature-upscaler.tmp.cmd' }
if([IO.Path]::GetFileName($Test) -in 'ttr117-road-runtime.ps1','outdoor-driving-and-sprint.ps1','roadster-ramp-and-impact.ps1','goodsprings-arcade-acceptance.ps1','goodsprings-road-course.ps1','roadside-crashes.ps1') { $launcher='launch-private-arcade.tmp.cmd' }
$moIni='D:\TTWVR\MO2\ModOrganizer.ini'
$privateWristTest=[IO.Path]::GetFileName($action) -in 'filthy-controller-navigation.ps1','goodsprings-wrist-projection.ps1','equipment-layout-devices.ps1','equipment-field-use.ps1'
if ($privateWristTest) { $launcher=if ($NativeUpscaler){'tests\launch-private-arcade-upscaler.tmp.cmd'}else{'launch-private-arcade.tmp.cmd'} }
$originalProfile=[regex]::Match([IO.File]::ReadAllText($moIni),'(?m)^selected_profile=.*$').Value
. "$PSScriptRoot\shared-ttr-state.ps1"
$nativeState=Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games\FalloutNV\TTWVR.state'
$nativeLog=Join-Path (Split-Path $nativeState) 'TTWVR.log'
if(Test-Path -LiteralPath $nativeLog){
    $runtime=Select-String -LiteralPath $nativeLog -SimpleMatch 'OpenXR: runtime ' | Select-Object -First 1
    if($runtime -and $runtime.Line -notmatch 'bvr-xrsim'){
        $trackingDir=Join-Path $script:Repo 'work\tracking'
        New-Item -ItemType Directory -Force -Path $trackingDir | Out-Null
        Copy-Item -LiteralPath $nativeLog -Destination (Join-Path $trackingDir 'TTWVR-headset.log') -Force
    }
}
$nativeSnapshot=Backup-TtrSharedState $nativeState (Join-Path $script:Repo 'work\qa-shared-state')
try {
    if ($privateWristTest -and $nativeSnapshot.Present) {
        # Start in the wearable device, even if the last play session saved the HUD.
        # The finally block restores the original bytes after the private game closes.
        $stateText=[IO.File]::ReadAllText($nativeState)
        $worn=[regex]::Replace($stateText,'(?m)(^\[SavedWristBoy\]\r?\n1=)hud(?=\r?$)','${1}pipboy')
        if ($worn -ne $stateText) { [IO.File]::WriteAllText($nativeState,$worn) }
    }
    if([IO.Path]::GetFileName($action) -eq 'equipment-field-use.ps1'){
        if(!$nativeSnapshot.Present){throw 'Missing calibration for the equipment fixture'}
        $fixture=[IO.File]::ReadAllText($nativeState)
        foreach($section in 'SavedSlots','SavedSlotsOn'){
            if($fixture -notmatch "(?m)^\[$section\]\r?$"){throw "Missing $section"}
        }
        $fixture=[regex]::Replace($fixture,'(?m)(^\[SavedSlotsOn\]\r?\n)1=on(?: [01]){8}',('${1}1=on 1 1 0 0 0 0 0 0'))
        $fixture=[regex]::Replace($fixture,'(?m)^\d+=bone 1 [^\r\n]+','9=bone 1 left_forearm 0 0 0')
        $fixture=[regex]::Replace($fixture,'(?m)^\d+=bone 2 [^\r\n]+','10=bone 2 left_thigh 0.11 0.06 0.08')
        if($env:FC_FOREARM_CLOSEUP -ne '1'){
            $fixture=[regex]::Replace($fixture,'(?m)^([12]=[12] [-.0-9]+ [-.0-9]+ [-.0-9]+) 0\.0480(?=\r?$)','${1} 0.1200')
        }
        [IO.File]::WriteAllText($nativeState,$fixture)
    }
    $pending=Join-Path $script:Session 'game-command.txt'
    if(Test-Path -LiteralPath $pending){Remove-Item -LiteralPath $pending}
    if($DesktopLaunch){
        # Steam registered in the ordinary desktop session is invisible to the
        # packaged automation registry view. Let the existing desktop shell
        # start this fixed local file; do not restart Steam inside automation.
        Start-Process -FilePath 'explorer.exe' -ArgumentList ('"'+$script:Repo+'\'+$launcher+'"') | Out-Null
    }else{
        Start-Process -FilePath 'cmd.exe' -ArgumentList ('/d /c ""'+$script:Repo+'\'+$launcher+'""') -WindowStyle Hidden | Out-Null
    }
    $deadline=[DateTime]::UtcNow.AddSeconds(65)
    do {
        Start-Sleep -Milliseconds 250
        if(!$qaId){
            $game=Get-Process FalloutNV -ErrorAction SilentlyContinue | Where-Object {$_.StartTime.ToUniversalTime() -ge $started -and $_.Path -eq 'D:\SteamLibrary\steamapps\common\Fallout New Vegas\FalloutNV.exe'} | Select-Object -First 1
            if($game){
                $qaId=$game.Id
                # Arm at process creation, including the startup/readiness wait.
                Start-Process -FilePath 'powershell.exe' -ArgumentList @('-NoProfile','-File',("`"$PSScriptRoot\watch-qa.ps1`""),'-GameId',$qaId,'-StartTicks',$game.StartTime.ToUniversalTime().Ticks,'-Seconds',$MaxSeconds) -WindowStyle Hidden | Out-Null
            }
        }
        try {
            $state=Get-Content "$script:Session\state.json" -Raw | ConvertFrom-Json
            if($qaId -and $state.pid -eq $qaId -and $state.sessionRunning){break}
        } catch {}
    } while([DateTime]::UtcNow -lt $deadline)
    if(!$qaId -or !$state.sessionRunning -or $state.pid -ne $qaId){throw 'Isolated game did not become ready within 65 seconds'}
    if(!(Select-String -LiteralPath (Join-Path $script:Session "xrsim.log") -SimpleMatch "Body isolation APPLIED:" -Quiet)){throw "Simulator body-feed isolation was not confirmed; refusing mixed-tracking evidence"}
    if ($integratedLamp) { & $action -Temporal:$NativeUpscaler } else { & $action }
} finally {
    if(!$qaId){
        $candidate=Get-Process FalloutNV -ErrorAction SilentlyContinue | Where-Object {$_.StartTime.ToUniversalTime() -ge $started -and $_.Path -eq 'D:\SteamLibrary\steamapps\common\Fallout New Vegas\FalloutNV.exe'} | Select-Object -First 1
        if($candidate){$qaId=$candidate.Id}
    }
    if($qaId){
        try {Send-Game @('qqq') | Out-Null} catch {Write-Warning $_}
        $game=Get-Process -Id $qaId -ErrorAction SilentlyContinue
        if($game -and !$game.WaitForExit(3000)){
            if($game.Path -eq 'D:\SteamLibrary\steamapps\common\Fallout New Vegas\FalloutNV.exe' -and $game.StartTime.ToUniversalTime() -ge $started){Stop-Process -Id $qaId -Force}
        }
        Write-Output "QA session closed (PID $qaId)"
    }
    # Stop-Process can return before the OS removes the process. Wait only for
    # this run's already-closed PID before deciding whether restoration is safe.
    if($qaId){$exiting=Get-Process -Id $qaId -ErrorAction SilentlyContinue;if($exiting){[void]$exiting.WaitForExit(5000)}}
    if(!(Get-Process FalloutNV -ErrorAction SilentlyContinue | Where-Object {!$_.HasExited})){
        Restore-TtrSharedState $nativeSnapshot
        Write-Output 'Shared TTR calibration restored byte-for-byte'
    } else { Write-Warning 'A game is still running; shared calibration snapshot retained, not overwritten' }
    # The CLI-selected QA profile must not become the user's next play profile.
    for($wait=0;$wait -lt 30 -and (Get-Process ModOrganizer -ErrorAction SilentlyContinue | Where-Object {!$_.HasExited});$wait++){Start-Sleep -Milliseconds 100}
    if($originalProfile -and !(Get-Process ModOrganizer -ErrorAction SilentlyContinue | Where-Object {!$_.HasExited})){
        $moText=[IO.File]::ReadAllText($moIni)
        [IO.File]::WriteAllText($moIni,[regex]::Replace($moText,'(?m)^selected_profile=.*$',$originalProfile))
    }
}
