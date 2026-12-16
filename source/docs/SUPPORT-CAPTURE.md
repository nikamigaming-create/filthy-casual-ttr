# Capture a launch failure

Use the same MO2 profile and enabled mods that reproduce the problem. This tool
collects selected logs, mod settings, DLL hashes and OpenXR runtime selection.
It does not change the runtime, registry, saves or installed files. It does not
upload anything.

1. Extract the support ZIP to a folder of your choice.
2. In MO2, add an executable with binary
   `C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe`.
3. Set arguments to the following, replacing both paths with your own:

   `-NoProfile -ExecutionPolicy Bypass -File "C:\path\Collect-FilthyCasuals-Support.ps1" -GamePath "D:\SteamLibrary\steamapps\common\Fallout New Vegas" -TraceLaunch`

4. Close the game normally if it is open, then run that executable from MO2.
   It launches `nvse_loader.exe` once, with OpenXR loader tracing enabled only
   for this launch. Reproduce the problem, quit normally, then press Enter in
   the collector window.
5. Review the `FilthyCasuals-Support-*.zip` on your Desktop and attach it to the
   support conversation. It contains paths, settings and logs, not saves or
   game binaries. The execution-policy option applies only to this process.

For collecting an existing failed run without launching, omit `-TraceLaunch`.
If possible, make one capture with Filthy Casuals enabled and one disabled,
using the same launcher, runtime, profile and save. Label the two ZIPs.

Empty loader output is possible with some game loaders; the environment and
file report plus NVSE and SeatedControls logs are still useful. A successful
NVSE plugin load does not prove the separate OpenXR input layer loaded.
