# Standalone support logger, current 15 November 2026

The user's final design supersedes the INI-gated candidate below: this is a
SEPARATE MO2 mod. Tick it to collect; untick it afterward. No INI or launcher.
Removed logger entries from the main gameplay package. Normal build still
compiles it; `support/package.ps1` creates the separate diagnostic archive.

Current ZIP: `outputs/Filthy-Casuals-Support-Logger.zip`, 23,759 bytes.
Packaged DLL SHA256:
`129C23A2952EF98DC2AA17C6A86B03181E7260E64FE4F6AB18082BA4A470A659`.
ZIP inspection confirms exact tested DLL, README, license, no config or script.

Final MO2-off run PID30368 left the log unchanged. MO2-on run PID18780 worked
with NO support INI present and produced a checked 121,368-byte combined log,
including real XR loader output and all three NVSE logs plus the core log.
Both used TTR + Filthy Casuals + required dependencies, no optional addons or
graphics mods. Both games closed; profile and calibration restored. The runner's
Enabled parameter now changes the MO2 checkbox. No public release published.

## Superseded INI-gated candidate

Built and packaged `outputs/Filthy-Casuals-Support-Logger.zip` (24,973 bytes).
The normal build and package recipes now include the logger and its default-off
INI. No PowerShell collector or special launcher is included in the mod package.
Enable `Diagnostics/Enabled=1` in `NVSE/Plugins/FilthyCasualsSupport.ini`, reproduce
through the normal launch entry, then send `FilthyCasuals-Support.log` from the
game directory. Disable afterward. The ZIP is not published to a public release.

Final isolated game checks used TTR + Filthy Casuals + the diagnostic plugin,
with required TTW/script dependencies. Optional addons and local graphics mods
were disabled. Default-off run PID28556 left the support log unchanged and core
responsive. Enabled run PID9036 captured actual OpenXR loader startup, successful
SeatedInput layer creation, NVSE/loader/steam-loader/core logs, settings and module
hashes in one 121,330-byte log. This verifies collection, not resolution of the
reporting user's failure or Virtual Desktop headset acceptance. Both runs closed
and restored the profile and shared calibration. No game is left running.

Packaged DLL SHA256:
`3D2B98ADECD5C79B4C0414E49F6F4AC24FD824A63A84E1C933A0A08D278B2BAB`.
ZIP content checks confirmed the tested DLL matches and `Enabled=0` is shipped.
Source: `support/`; checks: `tests/run-support-qa.ps1 -Enabled 0` and `-Enabled 1`.

Logs are capped at about 16 MiB and flushed incrementally. Disabled diagnostics
does not register callbacks, start threads, redirect output or set environment
variables. The small DLL itself is loaded by NVSE. Current-process OpenXR tracing
cannot recover earlier loader messages and is not a crash-dump generator.
Every enabled launch replaces the previous support log. Users should copy it
before another diagnostic launch and review local paths/settings before sharing.
