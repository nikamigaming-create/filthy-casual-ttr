# Empty bottles that break

Scope: the four matching original-game empty bottle bases produced by sticky
consumption, plus those same empties subsequently held by the player. No scan
or conversion of all clutter, no consumable duplication, and no save handler.

## Decision

`bottle_impact.hpp` requires a live native Havok contact, two samples from the
same body at most 100 ms apart, no held/caught state at any point, at least
1.25 m/s velocity change and at least 3 m/s relative closing velocity along that
change, which is a fall of about half a metre. Contact constraint type is checked; grab joints do not qualify. The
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

## What a break looks like

The bottle goes and 27 pieces of it stay: the neck, the base, 13 bits of the wall and 12 crumbs.
`tools/build_bottle_shards.py` draws them from each bottle's outline into one model a bottle. The glass and the labels are the
game's own textures, named by path, so no game file is copied and no plugin has to be ticked.

* `bottle_shards.hpp` moves the pieces: along the way the bottle was going, off the surface, and to rest on their flat side.
  It makes no game calls, and `tests/bottle-shards.cpp` plays it at three frame rates.
* `bottle_shard_visual.hpp` shows them. The game's impact effect (`6890B0`) loads the model into the cell and removes it after
  26 seconds. Six broken bottles can lie about at once. Pieces hit the world and people, not each other.
* The sound is the game's glass blow (`0AFA74`) with its falling glass (`018933`), then up to five clinks (`01F0C2`) as pieces
  land. In the headset the sound hook of TTWVR stays in place.

The marks that `glass_decal_adapter.hpp` can put on a wall are for vehicle windows now. Bottles leave none.

## Checks

- `tests/build-bottle-impact.cmd` replays immediate and delayed hard contacts
  and checks flight, gentle drops, glancing slides, co-moving surfaces,
  held/caught items, stale samples and changed body identity.
- `tests/build-bottle-impact.cmd` also runs the flight of the pieces.
- `tests/check-flat-bottles.py ttw` lifts and drops all four bottles in the flat game, takes pictures, and sets one down.
- `tests/core_playtest.py custom` drinks in the simulator with the real Core ZIP, then drops, throws and sets down the empty.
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
