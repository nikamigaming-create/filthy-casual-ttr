# TTWVR 1.2 private candidate

## Optional window impacts

The private vehicle build now runs the window handler on the TTR 1.2 path. The Glass section of FilthyCasualVehicles.ini uses Experimental=1 to opt in. It also requires the enabled GlassImpacts feature, the glass effect records and a locally prepared model with separate panes. Keep the original mesh as the fallback. With an empty hand and grip held, slow contact should leave a pane intact. Fast contact is checked against pane triangles. The private pair test binds a single Corvega Sedan per game. No public vehicle matching or shared repairs are enabled by that switch.

For the standard Motorcycle, use the optional fitted motorcycle override after the original mod. Generate it from your own files with vehicle-vr/fit-motorcycle-local.py into build/vehicle-vr/bike and run vehicle-vr/package-motorcycle-local.py. Keep FC-Motorcycle-LOCAL.zip private. Disable just this override to restore the original bike. The original mesh stalled in the private test.

The left trigger cancels cruise while braking the army truck under native handling. Keep the brake held until stopped. Release before requesting reverse. The existing passenger setting also controls the short exit check for separated teammates.

Seated tracking engages automatically. Look around, lean or reach with the existing controls. The rider's pelvis stays at the seat and the torso pivots with the tracked lean. Buttercup also carries the view and hands through the saddle's vertical motion. The passenger pose is held relative to the vehicle between animation updates.

While moving, hold the opposite trigger to brake. Release and press again to change direction. The arcade setting applies to ground vehicles only. The stock Motorcycle requires the local Classic rig fit for the two support nodes. Without the expected skeleton or sufficient ground contact the original handling remains available.

The optional passenger system uses the mounted seat frame after animation. A human passenger gets an automatic leg and arm pose. No new button is required. Single-seat vehicles have no human or dog seat. Motorcycles have a pillion only. One hovering robot can escort on the ground. Oversized actors, including super mutants and Securitrons, cannot occupy a human seat. The staged trail party does not grant automatic riding to every follower.

The private Jean aircraft test uses the existing flight controls. The right stick commands throttle and bank. Left stick controls climb and yaw. The six needles indicate flap position, throttle command after smoothing, turn, bank, climb and commanded forward speed. They are not calibrated aviation instruments. The Strip skyline is scenery in the Mojave. A flight toward it does not load the Strip streets.

## Selector pages in the current build

With the wheel open, press A to move forward one page or X to move back. Pages wrap at both ends. B closes the wheel. Both selectors were checked against the models displayed on the first and second pages.

# Historical vehicle control candidate

Local development build for TTR 1.1.7, 16 November 2026. The module is an optional
part of Filthy Casual TTR. Original car and aircraft mods remain required.

## Cars

| Input | Action |
| --- | --- |
| Right trigger | Accelerate |
| Left trigger | Brake, then reverse once stopped |
| Left stick left/right | Steer |
| Grip at either side of the rim | Hold and steer the wheel with that hand |
| Release both triggers | Coast with drag and rolling resistance |
| Draw a personal weapon | Free both triggers for the weapon; car keeps coasting |
| B | Exit |

Holstering does not turn a held gun trigger into acceleration. Release and press
again. A grip started away from the wheel stays with the native interaction.
Tracking loss or a game menu stops driving input. Native collision remains active.

## Vertibird

The pilot occupies the right seat. The right cyclic pivots at its base; the
left collective rotates on a separate hinge. Both controls have floor mounts.
Grip near a handle to hold it. A 100 ms palm adjustment closes an off-centre
grab, while input continues to read the real tracked controller. Releasing one
handle does not release the other. A 20-degree circular stop and centre dead
zone limit cyclic travel. A thumbstick works only while that hand grips its
flight handle. When deflected, it overrides that handle's physical input.

| Input | Action |
| --- | --- |
| Right cyclic or right stick | Forward/back and left/right flight with pitch/bank |
| Left collective or left stick up/down | Climb/descend |
| Left stick left/right | Aircraft heading |
| Right trigger, empty hand | Original primary aircraft weapon |
| Left trigger, empty hand | Original secondary aircraft weapon |
| Draw a personal weapon | Native triggers and A/X for shooting and gun mechanics |
| A / X, empty hands | Climb / descend |
| B | Original landing procedure |
| Y | Original aircraft HUD |

Release aircraft triggers before firing again after holstering a personal gun.
Aircraft weapons still require ammunition in the dependency's ammo storage.
Head movement remains free look. Neutral flight input uses the original idle
flight behavior; it is not a new helicopter aerodynamic simulation.

The original exterior aircraft menu already offers Pilot, which skips walking
through the home. The fitted flight cockpit currently uses the home geometry
and original materials, including source vertex shading. The home facilities
remain in their original interior cell.

## Remapping and dependencies

Driving and Flight advertise their current input labels to the in-game and
offline editors. Existing custom profiles are preserved. If a saved profile
remaps these channels, the default inputs above may differ.

Required downloads and local asset preparation are in
[vehicle installation](../vehicle-vr/INSTALL.md). Generated game/dependency
meshes are private local imports and are never included in the distributable ZIP.

## Verification and limits

Current 1.1.7 check: gripped flight and native weapon actions passed. Car road-contact checks failed; fixture placement versus vehicle behavior remains unresolved. The older checks below are historical evidence, not a passing 1.1.7 car certification.

The car runtime check passed acceleration, real world travel, neutral coasting,
brake-before-reverse, reverse coasting and exit. Math checks passed coasting at
60/90/120 Hz and native attachment/frame invariants.

The flight runtime check passed separate control pivots, right cyclic input,
left collective climb, stick override, independent release, head-level reaches
without accidental menus, native rifle cocking/firing, landing, pilot survival
and restored movement. The off-centre palm correction has an additional bounded
runtime check. These simulator checks do not certify physical-headset comfort.

The physical radio passed station-state checks for Radio New Vegas, power,
next station and hold-to-random; sound still needs a listening check.
Full walkable home/cockpit unification, leaving the seat while hovering,
interactive instruments, companion seating and multiplayer seats are
not completed by this candidate. Experimental breakable vehicle glass is off.
The private sedan test now covers a native baseball-bat swing, gentle-contact
rejection, surface-bound fading glass marks and native smash-sound dispatch.
This is not fleet-wide window, projectile-penetration or multiplayer support.

## Design references

- [Unity XRJoystick source](https://github.com/Unity-Technologies/XR-Interaction-Toolkit-Examples/blob/main/Assets/XRI_Examples/UI_3D/Scripts/XRJoystick.cs): pivot-relative input and bounded joystick travel.
- [X-Plane helicopter manual](https://www.x-plane.com/files/manuals/X-Plane_Helicopter_manual.pdf): distinct cyclic, collective and heading controls.

The control mathematics here is newly authored; neither implementation was copied.
