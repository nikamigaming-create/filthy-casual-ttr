# Vehicle control candidate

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
