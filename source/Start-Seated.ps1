$ErrorActionPreference = 'Stop'
try {
    $root = $PSScriptRoot
    $runtime = Join-Path $root 'Seated-game.cmd'
    if (!(Test-Path -LiteralPath $runtime)) { throw "Missing game startup file: $runtime" }
    if (Get-Process FalloutNV,ModOrganizer -ErrorAction SilentlyContinue) {
        Write-Host 'The game or MO2 is already running. Close it normally before starting another session.'
        exit 0
    }
    $steamExe = 'C:\Program Files (x86)\Steam\steam.exe'
    if (!(Get-Process steam -ErrorAction SilentlyContinue)) {
        Start-Process -FilePath $steamExe -ArgumentList '-silent' -WindowStyle Hidden | Out-Null
    }
    $steamDeadline = (Get-Date).AddSeconds(30)
    do {
        $client = Get-ItemProperty 'HKCU:\Software\Valve\Steam\ActiveProcess' -ErrorAction SilentlyContinue
        $steamReady = $client -and $client.pid -and (Get-Process -Id $client.pid -ErrorAction SilentlyContinue | Where-Object ProcessName -eq 'steam')
        if ($steamReady) { break }
        Start-Sleep -Milliseconds 500
    } while ((Get-Date) -lt $steamDeadline)
    if (!$steamReady) { throw 'Steam is not registered for desktop games. Exit Steam and reopen it from the Start menu, then try again.' }
    $started = Get-Date
    # Match the verified startup exactly: independent hidden cmd, /d, explicit cwd.
    # No Codex installation, inherited test runtime, admin elevation or service.
    $child = Start-Process -FilePath "$env:SystemRoot\System32\cmd.exe" -ArgumentList ('/d /c ""' + $runtime + '""') -WorkingDirectory $root -WindowStyle Hidden -PassThru
    $deadline = $started.AddSeconds(45)
    $log = 'D:\SteamLibrary\steamapps\common\Fallout New Vegas\SeatedControls.log'
    do {
        Start-Sleep -Milliseconds 500
        $newLog = Get-Item -LiteralPath $log -ErrorAction SilentlyContinue
        if ($newLog -and $newLog.LastWriteTime -ge $started -and (Get-Process FalloutNV -ErrorAction SilentlyContinue)) { exit 0 }
        if (Get-Process FalloutNVLauncher -ErrorAction SilentlyContinue) { throw 'Steam redirected startup to its stock launcher. The modded game did not start.' }
        $child.Refresh()
        if ($child.HasExited) { throw "Game startup exited before loading the addon. Check Seated-launch.log." }
    } while ((Get-Date) -lt $deadline)
    throw 'The addon did not start within 45 seconds. Check Seated-launch.log.'
} catch {
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
}
