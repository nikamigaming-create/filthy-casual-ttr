# TTWVR Seated Controls

An independent TTWVR addon providing floating inventory selectors, retained weapon
grip, automatic reload behavior, and adjustable seated eye height.

Canonical checkout: `D:\code\ttwvr-seated-controls`.

## Status

**1.1 development checkpoint; runtime acceptance pending.** The earlier 1.0 addon
was simulator-tested and tried by the user. Revised touch selection, world-fixed
placement, held consumables, height adjustment, and support for the newer TTWVR
binary compile but still need combined runtime verification. See [STATUS](docs/STATUS.md).

## Build

Requires Visual Studio 2022 Build Tools, the Desktop development with C++ workload,
and a Windows SDK. Run from this checkout in a Windows command prompt:

```bat
build.cmd
xrsim\build.cmd
```

The scripts discover Visual Studio using `vswhere`. Alternatively set `SC_VCVARS32`
to the full path of `vcvars32.bat`. Both builds target x86 to match FalloutNV.exe.
OpenXR headers and license texts are included in `third_party/openxr`.

Outputs: `build/SeatedControls.dll`, `build/SeatedInput.dll`, and the optional
development runtime `xrsim/build/bvr_xrsim32.dll`. This runtime is a locally modified
bvr-xrsim32, not the Meta XR Simulator. No game or TTWVR binaries are stored in Git.

## Source map

| File | Purpose |
| --- | --- |
| `plugin.cpp` | Inventory, native game operations, touch selectors, held aid, input ownership |
| `build_adapter.hpp` | Hash-guarded integration with the supported TTWVR build |
| `scene_adapter.hpp` | Native scene nodes and fixed world placement |
| `input_layer.cpp` | OpenXR API layer and controller filtering |
| `height_layer.hpp` | Reference-space remapping for seated height |
| `text_overlay.hpp` | D3D11/OpenXR text panel |
| `nvse_api.hpp` | Minimal xNVSE interface declarations |
| `xrsim/` | Development-only simulator and control/capture scripts |

## Intended 1.1 controls

- Press right stick for weapons; left stick for consumables. Release the button:
  the wheel stays open in place.
- Touch a weapon to equip it in that hand; touch the drawn weapon to holster it.
- Touch aid to hold it without consuming it. Release then press that hand's trigger
  to consume it. B puts it away unused.
- A/X change pages. B closes the selector. Moving away dismisses it.
- Hold both stick buttons for height settings. A calibrates, right stick up/down
  adjusts by 5 cm, X resets, and B saves and closes.

These interactions require the acceptance checks listed in STATUS.

## Local installation

Game: `D:\SteamLibrary\steamapps\common\Fallout New Vegas`.
MO2: `D:\TTWVR\MO2`. Addon: `mods/TTWVR - Seated Controls` inside MO2.
The base mod lives separately in `mods/TTWVR`.

`launch-simulator.cmd` selects the isolated `TTWVR - Addon QA` profile;
`launch-test.cmd` selects the headset profile `TTWVR - Seated Custom`. Launchers
contain this machine's installation paths. Never generate fixtures in real saves.
Keep generated output in ignored build, sim-session, evidence, work, and outputs
folders. Do not commit game assets, downloaded mod archives, saves, or raw captures.

This is a local Git repository; no remote or public release is configured.
Third-party code retains its own license; see [THIRD_PARTY](THIRD_PARTY.md).
