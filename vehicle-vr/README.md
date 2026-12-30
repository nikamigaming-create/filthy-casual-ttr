# Filthy Casual Vehicles

Optional development integration for TTR. The core Filthy Casuals mod and Pool
are independent; neither is required to drive using the default controls.

Target TTWVR.dll SHA-256:
`119A085A5B0101F0618B8E076A421B4B89E30D72D9B6EAE874F4E5AF7BD3FB27`.
Unknown builds refuse hooks. Build x86 with `vehicle-vr\build.cmd`.

## Native dependencies

Download separately: [Uhmatt Drivable Cars 8b](https://www.nexusmods.com/newvegas/mods/63890),
[Vertibird Player Home 4.18 and TTW patch 4.18c](https://www.nexusmods.com/newvegas/mods/60923),
and [Pilot Inside](https://www.nexusmods.com/newvegas/mods/100171).
The current development catalog covers 25 car/utility families. Roadster has the most complete physical-control coverage; the remaining cockpit fits are still being reviewed. This repository contains no original dependency
or game models/textures. It is not a turnkey vehicle installer.

Basic car driving now uses the original driver-seat node when the private mesh
override is absent. Physical wheel grips still require the local import.
The fitted flight cockpit still requires its local assets. Native handling is
the default with either mesh set. Set `[Driving] ExperimentalArcadeHandling=1`
in `FilthyCasualVehicles.ini` and restart to try arcade handling with measured
wheel meshes. The legacy default-on key does not enable it. Suspension
presentation remains disabled.

## Controls

Car: right trigger accelerates; left trigger brakes then reverses. Left-stick
left/right steers. Releasing both triggers coasts with rolling resistance and
air drag. Easing the accelerator reduces engine effort without braking. Either or both
hands can grip the physical rim independently by squeezing at it. A squeeze
that started elsewhere stays native, so carrying a magazine past a control
cannot steal the hand or drop the magazine. Drawing a weapon frees both triggers
for native gun use while the car coasts; release the triggers before accelerating
again after holstering. B exits. The addon restores only the combat control
that the Roadster boarding script disables, retaining its seat and other locks.
With no hands on the wheel while moving, a visual knee-steering pose blends in;
regripping or stopping blends it out. This is an animation, not knee tracking.

Vertibird: right stick moves with visual pitch/bank; left-stick X changes heading and left-stick Y climbs/descends. A climbs and X descends when hands are free;
B lands, Y toggles the original HUD. Grip the right cyclic for pitch/bank and
the left collective for climb/descent. Each handle has a separate pivot and
floor mounting. A short palm adjustment seats an off-centre grab on the handle;
release frees that hand. Thumbstick input takes priority while gripping. With a gun drawn, both
triggers and A/X stay native for firing, slides/bolts and reloading; aircraft
climb/descent on A/X resumes when the gun is holstered. Aircraft weapon triggers
require a fresh press after holstering. Item triggers also stay native. The flight
script's repeated combat lock is narrowly adapted so it no longer holsters your
gun every frame; other scripts retain their normal control locks. The local cockpit
places the pilot in the right seat, with separate cyclic and collective controls
made using owned Fallout handle materials and newly authored mounts.
Physical head movement stays free look. Both expression and condition input queries reach the original aircraft script,
which owns flight and landing. The duplicated center-console pedestal is removed
from the local fitted cockpit; the original panel and control handles remain.

`FC_ControlsProviderV1` advertises Driving and Flight to the optional Filthy
Casuals editor. Both modes are configurable while on foot and offline. Boarding
and exit select their saved profiles automatically. [Provider contract](../docs/CONTROLS-PROVIDERS.md).

## Locally owned classic cockpit

`classic-vertibird/prepare_local.py` extracts the user's New Vegas hull, Enclave
chair and original textures. `fit_cockpit.py` fits dependency cabin/console parts
to the native rig. Derived models/textures remain private and are never packaged.
The selected classic path needs no Fallout 4. The old `owned-vertibird` scripts
are historical import experiments, not the current selected path.

The native seated idle supplies pelvis/legs; arms and head stay on the tracked
path. The player is not hidden or shrunk. Roadster and aircraft have separate
seat/eye fits. kNVSE is required for the native seated-animation path.

## Validation and remaining limits

Current isolated simulator checks passed two-hand rim contact, physical steering,
throttle movement, braking/exit, aircraft forward motion, climb, completed landing,
pilot survival, and on-foot control restoration. Provider modes switch with those
states. Both-eye captures exist; physical headset comfort is not yet certified.

Full home/cockpit unification, hover walkout, visible companion seating, multiplayer
seats, radio controls and interactive cockpit instruments remain development work.
This module is bundled with the current core candidate and enabled separately
through its feature choices. Its third-party dependencies are separate downloads.

The weapon tutorial's reading card stays in the cabin while travelling; part
highlights update with the completed native weapon pose. On foot the card
remains fixed in its reading zone. With Filthy Casuals enabled, weapon and
consumable selectors stay fixed in the cabin during travel. Driving sticks do
not dismiss them. Touching a preview selects it into the native right hand;
B closes a selector without also exiting the car. Default shortcut: keep the
opposite thumb rest touched and double-tap the right rest for weapons or the
left rest for consumables. Both actions also appear in each vehicle's control
mapping options. On foot, selectors retain their original world anchor.

Without prepared tyre markers, cars retain the dependency's native handling.
The arcade handling override requires the measured local wheel import.
