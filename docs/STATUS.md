# Development checkpoint — 2026-11-08

Canonical checkout: `D:\code\ttwvr-seated-controls`.

## Supported build

TTWVR.dll SHA-256:
`C9D047D4199C0458281D341AC9DC438A7C928999E19CDAD6F327F8A439A7F9EB`.
PE32 timestamp `6AF014A8`. Unknown hashes are refused. Current adapter addresses
and their validation boundary are recorded in `adapter-evidence.txt`.

Current selection-only SeatedControls.dll SHA-256:
`128723EFB7F2B8019E0B492DF5CE80D1BF13511D10748ED2B01C3841AB5A90B3`.
The build output matches the coordinator-verified installed/package binary.

## Current behavior

- Left stick opens aid; right stick opens weapons. Release leaves the wheel open.
  Either hand can touch; selection goes to the native right hand and closes it.
- World-fixed, compact previews use mesh touch tests. A/X page, B closes, and
  moving away dismisses the selector.
- Weapons use staged native holster/equip/draw, retained grip, and the verified
  automatic-reload default. Retouching the drawn weapon holsters it.
- Ordinary aid transfers one actual inventory instance through the engine drop
  path into TTWVR's native grab. Instance extra data is passed through; the held
  object retains authored scale. There is no custom consume action.
- Stimpaks use native live-Stim selection and native trigger/body-stab use.
- Explicit item replacement uses native full two-slot grab cleanup and returns
  grabbed items to inventory. This can also stow a left-hand grabbed object.
- Height calibration uses OpenXR reference-space offsets. Opening its panel does
  not stow held aid. The shipped offset is zero.
- The input layer is discovered/enabled for the game process by the addon;
  no global OpenXR runtime or registry change is required.

## Save/lifecycle boundary

The addon has no SaveGame handler, AuxVar marker, custom co-save data, item
recovery, or AddItem fallback. TTWVR and the game own native held-item saving.
Pre-load/exit discard addon pointers and previews without activating/stowing
native objects. Menu/focus loss does not automatically stow native held aid.
An interrupted pre-handoff transfer relinquishes addon tracking of its world
reference. Selection replacement and failed-handoff rollback remain supported.

A held ordinary item is already outside inventory as an actual world reference.
Inventory count alone after loading does not establish item loss. This addon
does not promise automatic inventory restoration across native save/load.

## Verification at this checkpoint

The prior native-handoff revision passed all 27 checks in `tests/acceptance.ps1`
in the isolated QA profile: touch equip/holster, native pistol fire/reload,
right-hand aid and authored scale, one-instance transfer, replacement/backpack
return, native Stimpak consumption, physical walk-away dismissal, and height
calibration/reset/input isolation. The two-slot release fix was included.

After removing custom save handling and automatic menu/focus/height stow,
`build.cmd` completed successfully. Source audit found no remaining save marker
or recovery path. Those 27 earlier checks are not a rerun of this final binary;
the final demonstration below covers the narrowed selection-only binary.
Experimental recovery tests do not establish native save behavior and are not
release acceptance evidence. The abandoned combined save/pose test was removed.

## Final local deliverables and recorded checks

The installed binary and the MO2 ZIP match the SHA-256 above. Actual MO2 archive
installation succeeded in the normal `TTWVR - Seated Custom` profile with the QA
helper disabled. The ZIP has `NVSE` at its root and does not contain that helper,
the private runtime, launchers, game assets, or save files.

`tests/capture-guide.ps1` passed 13 assertions on the final binary, covering
touch closure, intended/right-hand pistol selection, automatic reload, native
right-hand aid at scale 1, backpack stowing, native Stimpak handoff, height
calibration/reset, and recording completion. A targeted natural-pose weapon
take passed two additional weapon/reload checks. No save/load commands were
used in the recordings after loading the isolated fixture.

Source captures: 2,100 frames / 70.052 wall seconds and 510 frames / 17.076 wall
seconds at 30 fps, 2064x1104 final composited stereo, zero repeated source frames.
The guide retains the complete right eye and uses a reviewed upright wrist
pose. It is a captioned/silent guide; simulated controllers are labelled. This
demonstrates natural demonstration poses, not a change to TTWVR's hand rig.
Final source and visual reviews used two independent reviewers. No publication
has occurred; the user retains final approval.

Local deliverables are in `outputs/`: the ZIP, MP4, and `guide/mo2-installed.png`.
Capture metadata/timelines remain beside the source clips. Every test session
closed the game; the runner also has a PID/creation-time/path watchdog.

The earlier selector interaction was accepted in a headset; the final native
handoff revision still needs physical-headset comfort and reach confirmation.
Simulator results and builds alone do not establish that acceptance. Preserve
user saves and the original mod rollback archive.
