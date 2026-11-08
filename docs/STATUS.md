# Development checkpoint — 2026-11-08

Canonical checkout: `D:\code\ttwvr-seated-controls`.

## Folder-launch failure — 2026-11-08 09:22 PST

The user's folder launcher produced a native Steam Error dialog containing
`Application load error 5:0000065434`. Game PID 13292 was blocked before addon
initialization; the addon log still belonged to the previous QA run. Steam,
Explorer, MO2, and the game all had non-elevated tokens. After dismissing the
failed launch, closing MO2, and gracefully restarting Steam, the exact unchanged
`D:\TTWVR\Play TTWVR - Seated.cmd` launched successfully as PID 14212. Steam tracked
app 22380, addon 1.2.1 reached script initialization READY, and its OpenXR input
bridge connected to SteamVR. Renderer isolation was not requested. The agent
issued no load command. Gameplay subsequently loaded during verification; a
graceful close request did not exit the game. The watchdog was canceled before
its deadline to preserve the active session, which was left running for the user.
This supports a transient Steam-client launch failure;
it does not establish the internal cause of the stale client state. No addon,
graphics, game executable, or MO2 executable-entry changes were needed.

## Revision 1.2.1 — final headset test candidate

Built and installed SeatedControls.dll SHA-256:
`747ED7E1B8B1FD84DB37FFD2C7D951F236EB463CE4804D539973CE27033CE880`.
SeatedInput.dll SHA-256:
`6676DEBACABAF42091A08BD15AEEB287F6BAA14E312EEEF96F22C17A4B18D68D`.

The selected weapon is remembered in memory and native draw is requested again
after native holstering, only while the same weapon is equipped and gameplay,
dialogue, death, and combat-control guards permit it. Cap selection and retouch
holstering cancel this intent. No save hooks, inventory recovery, or native
adapter addresses were added. A reloads the right-hand weapon with panels closed.

The final installed build passed all 10 assertions in tests/weapon-resume.ps1:
draw, A reload from 5 to 12 rounds, actual pause-menu open/close, same-weapon
return, combat-disable inhibition/resume, and persistent explicit cap clearing.
Actual NPC dialogue was not reproduced by the fixture; that physical test remains
pending. The bounded runner closed the game. No full legacy suite was rerun.

A direct MO2 launch without a launcher runtime environment was also verified:
the configured process-local SteamVR runtime applied, input bridge connected,
and SteamVR created the swapchain. That check reached the menu, not a performance
benchmark. It supersedes the pending startup verification in the historical entry.

Graphics are local and separate. The installed TTWVR.ini override was moved from
the addon into `TTWVR - Local Graphics`, enabled above the addon in both local
profiles. Package inputs exclude it, FalloutPrefs, and SteamVR settings. Native
rendering remains UNVERIFIED: even Upscaler=Off and DLSS/bEnabled=0 still started
the helper. The normal launcher does not enable SC_TEST_NO_UPSCALER. The simulator
uses that explicit test-only override. Local MSAA is 2, per-game SteamVR scale is
67 with global 1.5 (about 100% effective), Meta ASW reports off, and SteamVR reports
motion smoothing unsupported/off. No native-frame-rate or headset clarity claim.

Production height remains 37.2 cm and popups remain off. Package defaults remain
height zero and no runtime path. Version 1.2.1 is the current package candidate;
earlier ZIPs and guide footage are historical. No Git remote or public repository
has been configured. Publication awaits the user's final headset test and approval.

## Direct-MO2 launch repair — 2026-11-08 07:56 PST

User reported MO2 crashing and no VR from the ordinary Run button. Windows
recorded MO2 2.5.2 failing in Qt6Core+3061F5 at 07:49; it did not recur during
the subsequent normal-window launch. The Qt crash's root cause is not proven.
That normal Run launch started the game but did not connect to SteamVR. Both
registered OpenXR runtimes pointed to Virtual Desktop, while the working CMD
launcher explicitly selected SteamVR. No global runtime registration changed.

At the user's request, SteamVR/game were restarted through the existing working
launcher. Game PID 23148 connected the addon input bridge, SteamVR created a
2944x2208 swapchain, and the game subsequently loaded gameplay and logged real
center-cap interaction. The game was left running for the user, intentionally.

An optional `[OpenXR] RuntimeJson` was added to addon configuration. It sets the
game-process XR_RUNTIME_JSON before XR initialization only when no explicit
environment override exists. Blank remains the portable default. The user's
installed INI specifies SteamVR's steamxr_win32.json, preserving their 37.2 cm
height and quiet popups. Build passed; installed hotfix DLL SHA-256 is
`97B8F9F6CBF4FBD64E08E00F56876063C3FE575CBD79AC29ECAAF3764B9C81BA`.
The mapped prior DLL was preserved outside plugin discovery in work/ and the
new file installed for the next launch, without interrupting the user's session.
The next direct-MO2 launch still needs runtime verification. The existing 1.2
ZIP below remains the previously tested build; this launch hotfix is local only.
No MO2 executable entries were rewritten, and no saves were changed.

## Supported build

TTWVR.dll SHA-256:
`C9D047D4199C0458281D341AC9DC438A7C928999E19CDAD6F327F8A439A7F9EB`.
PE32 timestamp `6AF014A8`. Unknown hashes are refused. Current adapter addresses
and their validation boundary are recorded in `adapter-evidence.txt`.

Revision 1.1 selection-only SeatedControls.dll SHA-256:
`128723EFB7F2B8019E0B492DF5CE80D1BF13511D10748ED2B01C3841AB5A90B3`.
This was the previously installed/package binary.

Revision 1.2 SeatedControls.dll SHA-256:
`294DD126BD2CE934430DD0DD9852A4F7876663C83C0C00FF39C90784E8B54475`.

## Revision 1.2 — center cap, quiet messages, local graphics setting

The user tested 1.1 in the physical headset and reported that interaction seemed
okay. Their supplied 222-second recording was reviewed with a coarse contact
sheet spanning the recording; the original file was preserved. This is not a
claim of complete frame-by-frame acceptance or acceptance of the new 1.2 cap.

- Both selectors now have a 12 cm center cap on every page, including empty
  inventory. It uses the owned game's Caps001 model, turned face-forward and
  scaled from rendered mesh bounds. No game asset or currency is copied/spent.
- Touching the cap closes the selector, holsters weapons, clears live-Stim, and
  returns grabbed aid via the existing native full-stow path. No save changes.
- `[UI] ShowSelectorPopups=0` suppresses addon hints and selection/dismissal
  notices in both MessageExAlt and the XR panel. Y in the height panel toggles
  and immediately persists this preference. All height messages remain enabled.
- The user's active MO2-generated TTWVR.ini was set to DLSS Performance. Only
  its `Upscaler Level` changed to Quality, backed up in ignored work/. Resolution
  remains 100%, sharpening 75%, SteamVR scale 150%. This local graphics change
  is not shipped in the addon. Headset clarity/frame timing still need checking;
  the isolated simulator deliberately disables upscaling.
- The user's 37.2 cm height offset is preserved; package defaults stay zero.

Focused validation: build.cmd succeeded. The first center-cap run passed 25
checks covering weapon/aid/Stimpak clearing, counts, both touch hands, paging,
quiet messages, the Y toggle, and height messages. It exposed a null-array
empty-inventory bug, then closed the game. After fixing that path, empty-cap.ps1
passed 10 checks for populated and empty wheels, paging, and cap dismissal.
Final popup-panel.ps1 passed five checks after shortening a clipped label.
No broad legacy acceptance suite was rerun. Every bounded QA session exited.

Stereo final-eye captures in evidence/cap-* show face-forward caps with spacing
from the outer previews and quiet selectors. The final height-panel captures
show the full Y toggle/status text in three readable lines, ON and OFF. The
existing guide video remains a labelled revision-1.1 demonstration; it does not
show the new controls. New cap reach and DLSS Quality need physical confirmation.
The 1.2 ZIP and installed DLLs match the current build. Nothing is published.

## Current behavior

- Left stick opens aid; right stick opens weapons. Release leaves the wheel open.
  Either hand can touch; selection goes to the native right hand and closes it.
- World-fixed, compact previews use mesh touch tests. A/X page, B closes, and
  moving away dismisses the selector.
- Center bottle cap selects nothing through native holster/stow. Selector
  notifications default off; Y in the height panel toggles them. Height messages
  always remain visible.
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

## Revision 1.1 local deliverables and recorded checks (historical)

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

At this earlier checkpoint physical confirmation was pending. The user has
since tested the native-handoff revision and reported it seemed okay, as noted
in the 1.2 section above. Simulator results alone do not establish physical
acceptance. Preserve user saves and the original mod rollback archive.
