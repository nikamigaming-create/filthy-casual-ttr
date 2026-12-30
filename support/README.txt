Filthy Casuals Support Logger installer 0.1.1 (logger DLL 0.1.0)

This is a separate diagnostic MO2 mod, not a gameplay fix. Install it when
diagnosing a problem. The MO2 checkbox is its only on/off switch. No INI edits.

1. Install Filthy-Casuals-Support-Logger.zip in MO2. Its installer name is
   Filthy Casuals Support Logger. Keep that name, separate from the main mod.
   Never replace or merge into the main Filthy Casuals entry.
   If updating an existing Support Logger entry, replace ONLY that logger.
2. Tick it in MO2 alongside TTR and Filthy Casuals.
3. Launch normally and reproduce the issue once.
4. Quit. Find FilthyCasuals-Support.log in the Fallout New Vegas game
   folder, beside FalloutNV.exe, and send that ONE file back to us.
5. Untick the Support Logger mod in MO2 afterward.

Copy the log before launching again. Each launch replaces the previous log.
If the game crashes, send the log that was written before the crash.
If no log appears, tell us; the diagnostic DLL may not have loaded, or the game
folder may not be writable. Check MO2's Overwrite folder too if your setup
redirects output there.

What it records:
- OpenXR loader messages, including runtime/layer startup and errors.
- Process OpenXR settings and Windows' 32-bit/64-bit runtime registrations.
- Loaded NVSE/VR module paths and SHA-256 fingerprints.
- Filthy Casuals settings and input-layer manifest when present.
- Current-launch NVSE and Filthy Casuals log contents, combined in one file.

What it changes:
- Enables XR_LOADER_DEBUG=all only inside this game process.
- Captures this process's stdout/stderr for diagnostic output.
- Writes FilthyCasuals-Support.log, capped at about 16 MiB.

It does not select another runtime, alter controls or saves, add an OpenXR API
layer, install game hooks, edit permanent settings, or upload anything.
The log can contain local paths, character/save names and mod settings.
Review it before sharing. No save files or game binaries are included.

When unticked in MO2, the diagnostic DLL is not loaded on the next launch.
Logging and hashing add overhead when enabled; untick it after capturing.
It cannot recover messages produced before the plugin loads, and it is not a
crash-dump generator. It flushes output regularly, but an abrupt crash may omit
the final second of copied game logs. Exact loader output depends on the loader
version used by TTR.

Requires the normal x86 Fallout New Vegas 1.4.0.525 / xNVSE setup.
Source: support/support.cpp in the Filthy Casuals source repository.
