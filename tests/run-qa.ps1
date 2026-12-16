param([Parameter(Mandatory)][string]$Test, [int]$MaxSeconds=180, [switch]$DesktopLaunch, [switch]$NativeRender, [switch]$NativeUpscaler, [switch]$WornWrist)
$ErrorActionPreference='Stop'
. "$PSScriptRoot\runtime-helpers.ps1"
if(Get-Process FalloutNV -ErrorAction SilentlyContinue | Where-Object {!$_.HasExited}){throw 'A game is already running; refusing to start another'}
$action=(Resolve-Path -LiteralPath $Test).Path
if(!$action.StartsWith($PSScriptRoot+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Test must be inside this repository tests directory'}
$parseTokens=$null;$parseErrors=$null
[System.Management.Automation.Language.Parser]::ParseFile($action,[ref]$parseTokens,[ref]$parseErrors)|Out-Null
if($parseErrors){throw ($parseErrors|Out-String)}
$started=[DateTime]::UtcNow
$qaId=0
$launcher=if($NativeUpscaler){"launch-simulator-upscaler.cmd"}elseif($NativeRender){"launch-simulator-native-render.cmd"}else{"launch-simulator.cmd"}
$moIni='D:\TTWVR\MO2\ModOrganizer.ini'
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
    if ($WornWrist -and $nativeSnapshot.Present) {
        $stateText = [IO.File]::ReadAllText($nativeState)
        $wristState = [regex]::Replace($stateText, '(?m)(^\[SavedWristBoy\]\r?\n1=)hud(?=\r?$)', '${1}pipboy')
        if ($wristState -ne $stateText) { [IO.File]::WriteAllText($nativeState, $wristState) }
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
    & $action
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
