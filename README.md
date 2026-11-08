<p align="center"><img src="docs/assets/terminal-banner.svg" alt="TTWVR Seated Controls — reach your inventory, settle into the wasteland" width="100%"></p>

# TTWVR Seated Controls

Reach out to choose a weapon or aid item, let TTWVR put it in your right hand,
and set a comfortable seated eye height. An independent addon for an existing
**Tale of Two Wastelands VR** installation.

<p align="center"><img src="docs/assets/controls-strip.svg" alt="Right stick: weapons. Left stick: aid. Hold both sticks: seated height." width="100%"></p>

**Revision 1.2.1 · Final headset test candidate.** Includes the center cap,
quiet selector messages, and selected-weapon resume after native menu holstering.
Focused simulator checks passed; actual NPC dialogue still needs a headset check.
Graphics tuning (DLSS, anti-aliasing, resolution, or reprojection) is separate
from this addon and is not included in its package.

## Install through Mod Organizer 2

Start with **TTWVR already working in VR**, including its xNVSE and JIP LN NVSE
requirements. This addon supports one exact TTWVR build; check the
[supported DLL and detailed installation guide](docs/INSTALL.md).

1. In MO2, choose **Install a new mod from an archive** and select
   `TTWVR-Seated-Controls-1.2.1.zip`.
2. Install it as **TTWVR - Seated Controls** and tick its checkbox in the left pane.
3. Place it **below the base TTWVR mod in the left pane**, so the addon has higher
   file priority. Keep the base TTWVR mod enabled.
4. Start your headset/runtime as usual, then run your **existing TTWVR executable
   entry through MO2**.

The plugin discovers its companion OpenXR layer inside the running game process.
No separate addon launcher, global layer registration, or runtime change is
required. The archive contains the addon, documentation, and license notices.

## Reach, touch, equip

Press a stick button, then release it. The selector stays where you opened it,
with compact previews arranged within reach. Touch an item with **either hand**;
the selected item goes to the **right hand at its native game size**, and the
selector closes.

| Action | Control |
| --- | --- |
| Open weapons | Click the right stick |
| Open aid | Click the left stick |
| Choose an item | Touch its preview with either hand |
| Select nothing / clear your hand | Touch the large center bottle cap |
| Holster the drawn weapon | Touch that weapon in the selector again |
| Reload the right-hand gun | A, with the selector and height panel closed |
| Change page | A / X |
| Close the selector | B, or move away |
| Open seated-height settings | Hold both stick buttons for 0.6 seconds, then release |

An item already touching your resting hand when the selector opens is ignored
until you move away and touch it again. Weapon changes use TTWVR's own
holster/equip/draw handoff. The selected item stays held without a grip press.

If a native menu holsters your selected gun, the addon requests its normal draw
again when gameplay and combat controls return, provided the same gun is still
equipped. The center cap and touching the drawn gun again cancel that selection.
This selection memory lasts only for the current session; it adds no save data.

The center cap appears on every page, including empty inventory categories.
Touch it to holster a drawn weapon or return held aid through the native stow
path, without consuming it. It is a preview of the game's own bottle-cap model;
it does not spend or require any currency. Its default diameter is 12 cm,
adjustable with `CenterCapSizeCm` in `SeatedControls.ini`.

### Aid stays native

**Stimpaks:** select one, then use TTWVR's live-Stimpak action: hold the right
trigger and stab into the body. Selecting a Stimpak alone does not consume it.

**Other aid:** selection puts an ordinary native grabbed item in your right hand.
Squeeze and release the right grip to drop it, or release over a shoulder to stow
it in the backpack. Selecting another item also returns the held item to inventory.
Use ordinary aid through the normal inventory controls; the addon adds no custom
eat or trigger-to-consume action. Quest aid is excluded from the selector.

## Set your seated height

Sit comfortably and look forward. Hold **both stick buttons for 0.6 seconds**,
release them, press **A** to calibrate, then **B** to save and close.

| While the height panel is open | Result |
| --- | --- |
| A | Calibrate to the target eye height; default **165 cm** |
| Right stick up / down | Adjust by **5 cm** |
| X | Reset the height offset |
| Y | Toggle selector popups on / off; remembered immediately |
| B | Save and close |

Selector hints and selection/dismissal notices default to **off**. To see them,
hold both sticks to open this panel and press **Y**. **All height messages stay
on**, including calibration, adjustment, reset, and saving. The equivalent INI
setting is `[UI] ShowSelectorPopups=0` (quiet) or `1` (show). This controls the
addon's messages, not notifications from the game or other mods.

A fresh installation starts at zero offset. If you previously added a seated
height offset in SteamVR or another runtime tool, reset that offset first if you
want this addon to handle the entire adjustment. See the
[installation guide](docs/INSTALL.md) for updates, troubleshooting, and removal.

## Guide video

The companion **TTWVR-Seated-Controls-Guide.mp4** covers MO2 ZIP installation,
weapon and aid touch selection, native right-hand holding/stowing, and seated
height. The existing video shows revision 1.1, before the center cap and popup
toggle were added. It is a silent, captioned guide with actual game rendering and explicitly
labelled simulated controllers. The installation shots use the normal play
profile; the development helper is not included in the addon.

The selector adds no save hooks, custom co-save data, or inventory recovery.
Saving and native held-item behavior remain with the game and TTWVR.

## For contributors

Build from the source checkout with Visual Studio 2022 Build Tools, the Desktop
development with C++ workload, and a Windows SDK:

```bat
build.cmd
```

The build discovers Visual Studio using `vswhere`; `SC_VCVARS32` can point to a
specific `vcvars32.bat`. Both addon DLLs target x86 to match `FalloutNV.exe`.
Run `package.ps1` after building to produce the MO2 ZIP. Packaging uses an explicit
file list and records hashes in `manifest.json`; it does not publish anything.

The source checkout also includes an optional development simulator under
`xrsim/`. It is a modified bvr-xrsim32 runtime, not the Meta XR Simulator, and is
not part of the addon ZIP. Development acceptance records live in `docs/STATUS.md`
in the source checkout.

This is an independent community project, not an official Fallout release.
Game assets and dependency binaries are not included. Third-party notices and
licenses are retained; see [THIRD_PARTY.md](THIRD_PARTY.md).
