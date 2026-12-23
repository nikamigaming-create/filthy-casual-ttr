# Empty-bottle impacts (local candidate, 2026-11-13)

Scope: the four matching original-game empty bottle bases produced by sticky
consumption, plus those same empties subsequently held by the player. No scan
or conversion of all clutter, no consumable duplication, and no save handler.

## TTWVR 1.2 private headset build

Use the matching glass plugin and all three texture sets. Timing uses a monotonic high-resolution clock while tracking an empty. Two samples taken inside one Windows clock tick can still qualify. The impact thresholds below are unchanged.

After a qualifying impact, the game can decline another projection where several marks overlap. Submit the mark once. The particle or sound request can still complete the break. The native audio call now uses the bottle's location before removal. Five spaced and five overlapping impacts were exercised separately in the private simulator. Confirm sound, placement and fading in the headset.

## Decision

`bottle_impact.hpp` requires a live native Havok contact, two samples from the
same body at most 100 ms apart, no held/caught state at any point, at least
1.25 m/s velocity change and at least 2.5 m/s relative closing velocity along that
change. Contact constraint type is checked; grab joints do not qualify. The
other body's velocity is subtracted, including either constraint ordering.
These are observed velocity-change estimates, not direct solver impulse values.
A collision occurring entirely between samples may be missed.

The solver can change the velocity before the live constraint appears. In
one 1.2 drop the bottle was falling at 7.404 m/s and changed direction.
Contact arrived two updates later, 35.841 ms after the change. The detector
now remembers one abrupt change in flight for up to 50 ms. It still needs
contact within the original 100 ms window. Before that contact, a speed
or direction change of 0.75 m/s from the rebound, an invalid sample, a
grab, a body change or a clock discontinuity discards the pending event.
The current surface velocity and actual impact direction determine the break.

`bottle_impact_adapter.hpp` reads retail FNV 1.4.0.525 layouts documented in
JIP LN's `internal/havok.h` and `internal/class_vtbls.h`: native hkpRigidBody
contacts AC/B0, constraints B4/B8, linear velocity 1B0 and simple-contact-data
vtable 10CC934. Velocities use 0.1 metres/second per native unit. Only the game
thread reads these structures; no new code patch or Havok callback is installed.

## Native impact presentation

The earlier world-mesh experiment is superseded. The current adapter submits
our original transparent glass artwork through Fallout's geometry decal manager,
with a small owned-game glass particle effect and a positional smash sound.
The engine owns projection, decal caps and fading. No custom glass-mesh timer,
save handler, copied game assets or texture-pack replacement is used.

Original artwork: assets/bottles/glass-impact-v1.png (generated for this project).
Build tools/build-glass-assets.py with --texconv pointing to DirectXTex. Output
is a texture-only Filthy Casual Glass.esp and original DDS files. The plugin has
no overrides and depends only on FalloutNV.esm.

Compatibility: retail FNV 1.4.0.525; native constructors/calls are byte-guarded.
Floor and three sign impacts were recorded through native hand releases.
The decal uses outward surface normals from the native ray, exact Havok unit
conversion and excludes the bottle's own geometry. The verified TTR sound hook
is preserved; the positional sound is not attached to the deleted bottle.
Only our decals set forceFade=1; native 10-second lifetime/fade and caps apply.
No global decal settings are modified. Pending counters are not visual proof.
Installed hashes and rollback paths: evidence/bottle-impact-installed.json.

## Checks

- `tests/build-bottle-impact.cmd` replays immediate and delayed hard contacts
  and checks flight, gentle drops, glancing slides, co-moving surfaces,
  held/caught items, stale samples and changed body identity.
- `tests/bottle-impact-runtime.ps1` loads each test bottle away from the target
  and starts tracking at release. It checks observed unheld contact for each
  drop, fast airborne descent for each hard drop, break counts and native
  feedback requests. Projected glass visibility, fading and audible sound
  need separate checks.
- `tests/bottle-handoff.ps1`: whiskey, Scotch, Nuka-Cola and Sunset consumption,
  matching native right-hand empties, preserved grip pose and released hand ownership.
  This older assertion alone did not prove continued world motion.
- `tests/bottle-release-diagnostic.ps1`: the actual consume-to-empty release path,
  comparing the visible node against native Havok motion; reproduced the reported
  freeze while the physics body continued falling. Ordinary ground pickup was
  the matched control and continued rendering its trajectory.
- `tests/bottle-combined.ps1` runs both runtime paths in the disposable save.

Evidence and candidate installation status are recorded in STATUS.md and
VALIDATION.md. Simulator acceptance does not certify physical headset feel.

## Consumed-bottle release correction

The native world body could fall while the rendered replacement stayed suspended.
The selector now positions same-cell refs with one native SetPosEx, avoiding its
prior MoveTo and three SetPos operations. The full-to-empty relative grip is
preserved, and TTR still owns pickup, grip, release and throw velocity. Four-family
regression now checks actual rendered flight after release. Installed locally;
physical-headset acceptance is pending. See the latest STATUS/VALIDATION entries.
