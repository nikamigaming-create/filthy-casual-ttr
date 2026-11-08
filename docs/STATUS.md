# Development checkpoint — 2026-11-08

## Source migration

Canonical checkout: `D:\code\ttwvr-seated-controls`. All 99 files from the original
chat workspace were SHA-256 compared before replacing that folder with a location
pointer. Ignored local test state, build output, evidence, and the previous source
snapshot were preserved. The initial commit records existing development work;
it does not imply that the revision has passed runtime acceptance.

Both `build.cmd` and `xrsim/build.cmd` successfully rebuilt from this location
using the vendored OpenXR 1.1.60 headers on 2026-11-08. This verifies the source
relocation and build dependencies, not the pending in-game interaction checks.

## Base mod

Downloaded archive: `C:\Users\nbrys\Downloads\TTWVR (1).zip`.
Supported TTWVR.dll SHA-256:
`C9D047D4199C0458281D341AC9DC438A7C928999E19CDAD6F327F8A439A7F9EB`.
PE32 timestamp `6AF014A8`. The base DLL and two updated helpers were installed in
MO2, preserving the existing TTWVR.ini preferences. Other hashes are refused.

`adapter-evidence.txt` describes the previous `6AEEFDD8` build. It is historical
evidence, **not runtime proof for 1.1**; its replacement is still pending.

## Implemented, awaiting live acceptance

- Touch equip/holster in either hand; selection closes the wheel.
- Fixed world scene attachment for floating previews.
- Latched opening, B cancel, distance dismissal, input draining.
- Held consumables with a separate fresh trigger to consume.
- Height panel and saved offset through OpenXR reference spaces.
- Reload and retained-grip adapter for the newer downloaded base mod.

## Remaining checks and known concerns

1. Diagnose the existing idle MO2 instance before launching another. The QA launch
   did not reach the game; optional custom INIs were missing. Observe the prompt.
2. Verify hash acceptance, native equip/fire/reload, either-hand selection, and
   toggle-to-holster in the isolated QA profile.
3. Capture both eyes: preview visibility and world stability during head/hand
   motion, absence of first-person duplicates, and cleanup on close/save/load.
4. Verify held aid follows the correct hand, does not consume on touch, consumes
   once on a fresh trigger, and B cancels unused.
5. Check control conflicts and joystick walk-away dismissal; current modal
   filtering may suppress locomotion while the wheel is open.
6. Keep text anchored across page changes. Its epoch currently changes when
   building pages; it is stage-relative rather than game-world-relative.
7. Verify height, hand/world alignment, persistence, and reset. Do not leave a
   simulator-derived calibration in the user's play configuration.
8. Update configuration comments, adapter evidence, and release package after
   verification. Prior captures and packages only demonstrate revision 1.0.

Physical headset comfort/reach still needs user acceptance. Preserve all user
saves and the original mod rollback archive.
