# Current candidate: 1.8.0-beta.4-rc.5 / TTR 1.1.6

RC4 failed the user's lighting test and is superseded. RC5 removes double
cascade fading and matches physical filter/depth ranges. Volumes integrate
only inside lights and use depth-aware additive upsampling, avoiding double fog.
Normal VR retains the hidden head; the shadow snapshot uses a full-size head.
Kill/death-camera head handling is enabled only with Shadows.
Prepared for final headset review, not published. The exact host hash is in INSTALL.md.

Verified in isolated game checks on 15 November 2026:
- Twelve book pages, six spreads, forward/back turns and held-trigger suppression.
- Native world handoff, settling on an existing table, Grip pickup, X Take,
  inventory re-equip and reopening. Book opt-out closes reading without removing
  the owned item; loading with the option off does not grant a new book (latest run recorded in CONTROLS-BOOK-CURRENT.md).
- Fresh setup starts unchecked; Pool, Workshop and Command remain locked.
  Independent choices persist across loading. Remapping stays off unless selected (PID19204).
- Normal native consumption awards one matching empty for whiskey, beer,
  Nuka-Cola and Sunset Sarsaparilla. Disabling empties suppresses that addition.
- Book, features, controller/profile, menu and food unit checks passed.

Current book footage is a 80.8-second simulator final-eye capture, not a human
headset recording. Both-eye stills and sampled motion were reviewed. The matching
PDF has twelve guide pages plus the illustrated back cover credited By astr0h. The latest sprint notification and glove band
are covered separately in STATUS.md. The book grant was also corrected to follow
the loaded character save instead of a temporary session marker.

Limits:
- Physical headset fit/readability and your chosen feature combination need the
  final check in FINAL-TEST.md. Simulator evidence does not certify comfort.
- Vehicle road-fit remains disabled after prior flicker reports. Optional fleet
  seats/clearance and Van stopping are not certified by this core/book test.
- Non-Quest controller profiles remain community-test options.
- Custom gloves/Pip-Boy meshes are not comprehensively covered.
- Pool, Workshop and Command are unavailable in this release candidate.
- The support logger remains a separate optional MO2 install.

Install the complete archive and retain personal INIs, feature choices and
controller profiles. No original-game or other mod assets are redistributed.
