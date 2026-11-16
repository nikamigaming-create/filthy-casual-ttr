# 1.8.0-beta.4-rc.8

Adds findable Kupo's Controls manuals at Goodsprings General Store, Doc Mitchell's interview room, the player's Vault101 bedroom and Moira's Craterside Supply. These are persistent ESP references, enabled once with the book feature, owned by the player and not restocked after pickup. The book ESP now requires the TTW Fallout3.esm master as well as FalloutNV.esm. Existing book item IDs and inventory copies remain unchanged.

Includes RC7's book first-open and flashlight shader-cache fixes. World shadows and volumetrics remain withdrawn. Optional car road-contact verification remains unresolved.

# 1.8.0-beta.4-rc.7

Local final-test candidate for TTR 1.1.7. Publication follows the user's test.

- Fixed the measured first-draw book freeze by warming its native asset cache during save loading. No forced equip or inventory change during warmup.
- Removed a redundant holster/equip transition when routing the reader into the left hand.
- Kept flashlight programs cached across temporary inactivity, wheel and menu transitions. Device reset still releases them.
- Retained independent feature opt-in, the physical illustrated controls book, native set-down/pickup and optional bundled Vehicles module.
- World shadows and volumetrics are withdrawn and hidden after visual failures. The wrist light remains available. Pool, Workshop and Command remain locked.
- Optional car road-contact verification remains unresolved. Final vehicle headset testing is required; this is not an all-vehicles certification.

Older notes below describe historical candidates and do not override these release restrictions.

# 1.8.0-beta.4-rc.4

Local headset-test candidate. Not yet published.

- Sun shadows now use multisampled coverage and filtered depth moments to reduce
  flashing on thin geometry. Both eyes share the same geometry maps.
- The two sun cascades reuse one multisample allocation, saving 192 MiB compared
  with the first coverage-fix candidate. This does not change game/eye MSAA.
- Shadows and Volumetric lighting remain independent, off by default. Turning
  both off stops their render passes and releases their resources.
- Indoor shadows and volumetrics use two nearby native point lights, with
  shared six-face visibility maps and bounded volume resolution.
- Captions / HUD placement remains opt-in. Turning it off restores native layout
  and clears the separate speaker-name anchor.

The fence, native animated people and full-turn fixtures were checked; this is
not a promise of zero shimmer on every surface or a certified headset frame
rate. Unsupported SpeedTree/instanced grass casters remain excluded. Final
headset acceptance is pending. Other unfinished features stay locked as before.

Latest RC2 book finish: matching illustrated back cover credited By astr0h,
readable outward-facing cover UVs, and native pickup after save/load.

## Additional RC2 changes

- Book grant follows the loaded character save. Saving with the book placed in
  the world preserves that book without creating another inventory copy.

- Optional VR Sprinting notification with the installed Travel Light icon.
  Toggle it with Y in Sprint settings or [Sprint] ShowNotification=0.
- Glove-mounted lamp band; the coiled lead remains connected to the Pip-Boy.
  Wrist aim and the projected beam are unchanged. [WristLight] GloveMount=0
  retains the previous wired placement for custom fit comparisons.

# 1.8.0-beta.4-rc.2

Current local candidate for the final headset check. Not published yet.

Includes independent feature opt-in, the twelve-page physical controls book
and PDF, native set-down/pickup, normal-consumption empty bottles, glass effect
variation, both-grip Wait, and the latest projected wrist-light candidate.
Remapping is independently optional. Pool, Workshop and Command are locked.
The diagnostic support logger is a separate MO2 download, never bundled here.

Existing settings and saves must be preserved on upgrade. TTR 1.1.6 exact-build
compatibility remains required. See docs/FINAL-TEST.md for the headset check.

# Filthy Casual TTR 1.8.0-beta.4-rc.1 - TTR 1.1.6

Core release candidate for final headset approval. Not yet published.

- Adds default-on forward-rim sprint, 2x speed and configurable AP drain (0 is free).
- Adds a wrist-guided Pip-Boy lamp with brightness, RGB, beam width, range and position controls.
- Compact original lamp housing, fixed Pip-Boy power socket and coiled cord; no flat plate. Checks clearance at extreme wrist angles.
- Restores active lighting after loading and prevents sprint restarting from a held stick after death/load or AP exhaustion.
- Includes the lamp NIF/textures and glass plugin in the MO2 archive.
- Corrects installation instructions to use left-stick shortcuts: tap reload mode, double-click tutorial, hold settings; grip + click retains native Wait.

Requires an existing working TTR 1.1.6 install with TTWVR.dll SHA-256:
`503266C4F4C2350B357C8C15021D8BDE28973254745D9302B8E3CFDE66489A27`.
Unknown hosts refuse integration. Keep your personal INI on upgrade.

Core/input binaries and assets ship together. Vehicles, flight, settlements and Enclave integration remain optional separate addons; their dependencies must be downloaded separately. No game/TTR assets, private Meta helper, simulator, saves or Pool are bundled.

Validation and remaining limits: [current candidate](docs/CURRENT-BETA.md).
The experimental vehicle road-fit remains disabled following reported flicker; unfinished fleet seating is not certified by this core update.
