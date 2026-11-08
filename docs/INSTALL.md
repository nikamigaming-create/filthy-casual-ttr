# Install TTWVR Seated Controls

[Back to the controls and overview](../README.md)

Revision 1.2.1 is a final headset test candidate. The existing guide demonstrates 1.1;
the center cap and popup toggle are documented here and in the README.

## Before installing

Use a working Tale of Two Wastelands VR setup in Mod Organizer 2. Verify that your
usual MO2 executable already launches TTWVR in VR. The base setup must include
its required xNVSE and JIP LN NVSE dependencies.

The addon accepts only the following **TTWVR.dll SHA-256**:

```text
C9D047D4199C0458281D341AC9DC438A7C928999E19CDAD6F327F8A439A7F9EB
```

The associated PE timestamp is `6AF014A8`. The DLL hash is the compatibility
check; matching a filename or archive label is insufficient. Integration with
other TTWVR builds is refused.

To check your DLL, locate the `TTWVR.dll` supplied by the enabled base TTWVR mod
in MO2. In PowerShell, replace the example path with that file's actual path:

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath 'C:\path\to\your\TTWVR.dll'
```

Keep your current working base installation. This addon does not include TTWVR,
xNVSE, JIP LN NVSE, or game content.

## Install the ZIP

1. Close the game. Open the MO2 instance and profile you normally use for TTWVR.
2. Choose **Install a new mod from an archive** and select
   `TTWVR-Seated-Controls-1.2.1.zip`.
3. Name the new mod **TTWVR - Seated Controls** and complete installation. The
   archive's data root contains `NVSE`; no enclosing mod folder needs to be selected.
4. Enable the new mod in MO2's left pane. Place it below the enabled base TTWVR
   mod so the addon has higher file priority. This is left-pane mod priority,
   not an ESP/ESM load-order change.
5. Start your headset/runtime as you normally would. Launch the same TTWVR
   executable entry through MO2 that worked before installing the addon.

The addon loads its companion OpenXR layer for this game process. Use your
existing working OpenXR runtime. No new launcher, environment-variable setup,
or system-wide OpenXR registration is part of installation.

The runtime files installed under the mod's data root are:

```text
NVSE/
  Plugins/
    SeatedControls.dll
    SeatedControls.ini
    SeatedControls/
      SeatedInput.dll
      SeatedInput.json
```

Documentation, original SVG artwork, license notices, and a package manifest are
also included. The test runtime and machine-specific development launchers are
excluded.

DLSS, anti-aliasing, render resolution, and reprojection are separate local
graphics preferences. This archive contains no TTWVR graphics INI, FalloutPrefs,
or SteamVR settings, and does not change those settings during normal play.

## First session

Click and release the right stick to open weapons, or the left stick to open
aid. Touch a preview with either hand; the native item goes to the right hand.
Touch the large center bottle cap to clear your hand without consuming anything.
Press B to dismiss the selector without changing your selection.

For seated height, sit in your normal position, hold both stick buttons for
0.6 seconds, then release. A calibrates to a default target of 165 cm; right stick
up/down adjusts by 5 cm; X resets the offset; B saves and closes. A fresh package
starts with a zero height offset.

Selector popups default off. Inside the height panel, press Y to toggle them.
All height messages stay visible regardless of this setting.

See [the full control reference](../README.md#reach-touch-equip) for Stimpak use,
other aid, page changes, holstering, and stowing.

## Update or remove

Before updating, back up your existing `NVSE/Plugins/SeatedControls.ini` if you
want to preserve its settings. Close the game, install the new archive in MO2,
and replace the previous addon mod. Keep only one copy enabled. Compare your
saved settings with the new defaults before restoring them.

If MO2 has placed a generated `SeatedControls.ini` in **Overwrite** or a separate
profile output mod, that copy may take priority over the packaged defaults.
Check those locations when a reset or update appears not to take effect.

If starting directly from MO2 chooses a different runtime than your working
launcher, set `[OpenXR] RuntimeJson` in `SeatedControls.ini` to that runtime's
absolute JSON path. This applies only to the game process; it does not change
Windows' registered runtime. An explicit launcher's `XR_RUNTIME_JSON` wins.

To disable the addon, close the game and untick **TTWVR - Seated Controls** in
MO2. Keep the base TTWVR mod enabled. If you reset a previous runtime height
offset when installing, restore your preferred adjustment separately.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| TTWVR does not launch without the addon | Restore the working base setup first; this package depends on it. |
| Addon controls do not appear | Confirm the addon is enabled in the active MO2 profile, all four runtime files are present, and you launched through that MO2 instance. |
| Compatibility is refused | Hash the active base `TTWVR.dll` and compare it with the supported SHA-256 above. |
| Touch does nothing immediately after opening | Move your hand away from the preview, then touch it again. Resting overlaps are deliberately ignored. |
| Touching with the left hand equips the right | This is expected: either hand selects; native item handoff always targets the right hand. |
| Ordinary aid does not consume on trigger | This is expected. Use the normal inventory controls; only Stimpaks use the native live-Stimpak action. |
| Seated height is too high | Check for a second height adjustment in your runtime, then use X in the addon height panel to reset and recalibrate. |

If reporting a problem, include the addon version, your TTWVR DLL hash, runtime,
and the action that triggered it. Describe whether you observed it in a simulator
or a physical headset.
