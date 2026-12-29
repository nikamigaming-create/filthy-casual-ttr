# Flat driver’s license portrait

The original photo is a small JPEG in the character’s JIP co-save. Signing
never depends on a later visit to the appearance menu. The plugin neither
writes a portrait file nor changes the DDS on disk.

## Build and dependencies

Run `license-photo\build.cmd` from this checkout on the project’s isolated
x86 compiler lane. It runs `tests/license-photo.cpp` and builds
`build/license-photo/mod/NVSE/Plugins/FCLicensePhoto.dll`.
The Windows SDK supplies Direct3D 9, WIC and GDI. The optional live test
also needs the project’s private test launcher, NumPy and OpenCV.

The plugin targets flat New Vegas 1.4.0.525 with xNVSE 6.4.9 and JIP LN.
It opts out when the headset mod is loaded. No command IDs, new keyboard
shortcuts or script polling quests are reserved. The game’s main thread
services player auxiliary variables and the main loop samples and paints.
The game exclusively owns UI tiles and scene nodes. Their addresses are
resolved anew on every access.

When the game cursor overlaps the crop, the plugin temporarily sets its
shader opacity to zero for one render. The xNVSE frame-present message
supplies the completed image before the swap. The next game tick or an
early exit restores the original opacity. The pointer never moves and the
desktop is untouched. A cursor over the face can blink for one frame.
The crop was calibrated on the stock appearance camera at 1280 × 720.
An existing signed photo is preserved exactly, including any old cursor mark.

## Script interface

Submit one request with `player.AuxVarSetFlt "*FCLPhoto" N`. Wait for that
variable to return to zero before reading `player.AuxVarGetFlt "*FCLPhotoState"`.
State zero also means a request is still waiting for the menu or the tile.

| Request | Action | Expected state |
| --- | --- | --- |
| 1 | Arm just before ShowRaceMenu. Keep sampling while the appearance menu is active and no message overlaps it. | 1 once a draft exists |
| 2 | Sign the draft after the menu closes. If the player corrected only text, keep the previous signed photo. | 2 |
| 3 | Display the signed portrait on the open license. | 3 |
| 4 | Discard the draft and release the visible image. | 2 if signed, 0 otherwise |
| 5 | Display the unsigned draft on the open license. | 5 |

The script should create a single image at
`HUDMainMenu/FCVaultLicense/Portrait` or `MessageMenu/FCVaultLicense/Portrait`
with filename `FCVault\license_photo.dds`. Keep alpha at zero until the matching
display state arrives. Remove the tile when closing the card. The game
resolves this filename from the Textures folder.

Persistent storage uses `_FCLPhotoData`, indexed strings of at most 896 characters.
The record begins with `J1:` and is verified by reading the complete photo
back after writing. A read error never substitutes another character’s
portrait. Returning to the main menu and loading clear all draft data.

Negative states signal invalid requests (−1), no usable appearance frame
(−2), a failed encode or write (−3), no requested photo (−4), failed upload
(−5) or an unreadable saved photo (−6). States −11 through −18 identify
the rejected binding stage in `photo_adapter.hpp`. On failure the script
should leave the placeholder visible.

## Card in the world

The reference `OpenNV.esp:000A52` owns two independent NiTriShape surfaces.
Each source DDS uses uncompressed A8R8G8B8 with one mip level.
The renderer may expand to 128 × 256 and 2048 × 1024 in memory.
The plugin rescales the face and ink, paints each mip, and restores the
original surface contents before releasing them.

| Consumer | DDS under textures | Dimensions |
| --- | --- | --- |
| UI tile | FCVault/license_photo.dds | 128 × 160 |
| FCIDPhoto | FCVault/IDPhoto.dds | 128 × 160 |
| FCIDPrint | FCVault/IDPrint.dds | 1536 × 1024 |

When `_FCLIssued` is 1, the world card reads the recorded portrait,
`_FCLName` and seven `_FCLScores` entries at indices 0 through 6.
The print layer draws the recorded name, issuer and seven numbers from
1 to 10 over the original stock. A memory bitmap rasterizes the ink.
No texture for the reverse is modified. `*FCLPrintState` is a bit mask.
Bit 1 means the photo has been uploaded and bit 2 means print has been
uploaded. Both ready gives 3. An unloaded card reports 0.

## Private simulator portrait

The separate `license-photo\build-studio.cmd` runs synthetic Win32
tests and builds `build/license-studio/mod/NVSE/Plugins/FCLicensePhoto.dll`.
Use this variant only in the private child process. It requires the three
existing flags `FC_PRIVATE_WIRE=1`, `FC_PRIVATE_RENDERER=1` and
`FC_STUDIO_PORTRAIT=1`, plus the verified simulator and TTWVR builds.

Request 1 enables the mirror fix only in the appearance menu. It restores
the player's hidden third-person head and neck scales when each is between
0 and 0.002. On the initial general or face page it checks the Age label,
row mapping, range and value before asking FaceGen to apply the current
age once. The log reports a mask of attempted fixes (1 neck, 2 head), and
the refresh result (1 applied, 0 failed, -1 skipped).

Without a rectangle, capture uses the game's Direct3D image. To sample
the composited right eye instead, start the simulator's 1920 by 1080 mono
feed before opening the mirror. Supply `FC_STUDIO_FACE_RECT=left,top,width,height`
as four unsigned pixel counts in the child environment. Measure an exact
4 by 5 aspect rectangle from the image's upper left and keep the in-game
pointer out of it. Malformed bounds disable the studio plugin. The reader
only accepts a fresh, stable frame from the game's own process after the
sequence, frame number and clock have all advanced. Let it prime and wait
for draft state 1 before closing the mirror. A missing or frozen feed
does not fall back to a different camera. The frame number in the log
identifies the first accepted crop. Verify framing in the running game.

## Private live check

Use the project’s disposable desktop runner through the game lane after
its normal readiness checks. Set the two arguments to the paths of this
checkout’s `tests/license-photo` and the private `map-world/hall` baseline.

```text
python -B -u private_run.py license_wire --trials <tests-directory> --hall <baseline-hall> --target new-vegas
```

The driver refuses an ordinary profile. It uses three throwaway saves,
a real ShowRaceMenu, an actual appearance change and local image matching.
It removes private diagnostic frames after measuring them. The temporary
paper and profile are retired with the harness. This is a controlled test
of the native feature. The machine’s story and pickup sequence need a
separate playthrough.
