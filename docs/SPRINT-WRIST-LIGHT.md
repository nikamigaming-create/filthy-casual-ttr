# Sprint and wrist-guided light

Included in the Filthy Casual TTR core for the exact TTR 1.1.6 host listed in INSTALL.md. No extra flashlight or sprint mod is required.

## Sprint

Push the left stick to its forward rim, including forward diagonals. Default speed is 2x ordinary movement; default cost is 15 AP/second. Ease below 90% to stop. After AP exhaustion, ease below 65% briefly before restarting. After death/loading, return the stick to neutral first.

Sprint is on foot only and is gated off in menus, vehicles, sneak, swimming and over-encumbrance. It changes movement output without editing the actor's saved SpeedMult.

Open Settings and select Sprint. Use either stick up/down to choose a row and left/right to change its value. A/X selects or toggles the highlighted row. You can also point with either controller and pull that hand's trigger: click a toggle or the visible -/+ buttons. B or the visible Back button returns. Changes save automatically. No grip combinations, Y shortcut or stick-click page cycling is used.

`[Sprint]`: `Enabled=1`, `StartThreshold=0.97`, `StopThreshold=0.90`, `SpeedMultiplier=2.00`, `APPerSecond=15`. A cost of 0 means free sprint. `ShowNotification=1` shows one VR message with the existing Travel Light icon when sprint starts; set 0 to disable. It does not repeat during a continuous sprint. Breathing audio is not included: no suitable native human breathing loop has been verified.

## Wrist light

Use TTR's normal light toggle: hold Left Trigger near the Wrist-Boy. The lamp follows left-wrist aim and rests on top of the knuckles (`GloveMount=1`), with its power socket attached to the actual Pip-Boy. A flexible coiled cable connects them. No flat mounting plate is used. The lamp housing uses the completed hand transform. The retaining ring has been removed. Cable clearance remains independent; the housing no longer slides away from the glove. `GloveMount=0` retains the previous wired placement.

Select Wrist flashlight from Settings. Brightness, beam width, reach, colour and lamp position use the same pointer and stick controls as Sprint. Lamp position has separate forward/upward rows.

`[WristLight]`: `Enabled=1`, `Brightness=1.3`, `BeamDegrees=32`, `RangeMetres=35`, `ForwardCm=-4.29`, `AboveCm=6.00`, `Red=1.0`, `Green=0.93`, `Blue=0.78`. `Enabled=0` returns to TTR's original lighting. The current local candidate uses depth-projected scene relighting and an authored soft haze. It is not ray-traced or shadow-mapped lighting. The published release still uses the older native-light approach.


The projected path lights visible opaque surfaces within the wrist-directed beam, without selecting a small number of point-light contacts. Default maximum range is 35 metres. `[WristLight] Projected=0` restores the older contact-light path; unsupported depth formats also fall back to it. Existing brightness, colour, width and position controls are unchanged.

The visible haze has soft texture edges and a gradual fade, ending within 12 metres. Surface illumination continues to the configured maximum range. The projected path adds one custom scene-colour/depth pass; cached resources avoid per-frame allocation.

## Final headset check

1. Start the usual MO2 TTR entry through your normal runtime, seated.
2. In darkness, switch on the light. Turn the wrist slowly above and below the cuff, including both extreme rolls. Check the plug, coil and whole barrel from both sides.
3. Sprint straight and diagonally at the rim, ease off, exhaust AP and rearm. Test save/reload with the lamp on and movement stick released.

The simulator can check attachment, lifecycle and input behavior. Your headset test is still required for fit and comfort; custom glove/Pip-Boy models are not comprehensively certified.

## Projected shader candidate (not in the published release)

The locally installed candidate includes guarded projected lighting controlled by
`[WristLight] Projected`. It uses the current stereo camera and a soft beam mask
over scene depth. It does not replace the lamp, cable or native light toggle.
`Projected=0` selects the existing contact-light path. Unsupported depth formats
also fall back. It is not certified for transparent materials or shadow occlusion.
User-reported edge outlining is a visual acceptance gate, not a passed release
claim. See `outputs/projected-light/` and current status before enabling/shipping.

Hand-shadow puppets are requested but not implemented; this version does not cast finger silhouettes.
