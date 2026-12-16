## Giddyup Buttercup | optional private overlay

Outdoors on foot, choose FILTHY > WORLD > Giddyup Buttercup > CALL. The row appears with the local Buttercup plugin and vehicle module installed. Close the menu, stand beside the yellow body and grip with both hands. Left stick controls speed, right stick steers and B dismounts. Buttercup walks with light forward input, trots at medium input and gallops near full forward input once moving. Center both sticks to let the horse settle. Call again to bring the same horse back. The toy items in Zeta stay unchanged. See BUTTERCUP.md for limits and installation.

## Private bungalow | optional QA add-on

With FC Private House.esp and the city plans installed, use FILTHY / WORLD > Settlement builder. Place Shelters > Generic / NVBungalow 01 (item 190 in this catalog) at full size. Close placement and stand by the house. Open Private bungalow, choose Connect front door, check the cost and confirm. Cancel is selected first. B backs out. Only the nearest eligible shell within 1,000 game units is linked. Keep the linked shell in place.

Activate the front door. Inside, reopen Private bungalow to install a bed, locker and card table in fixed positions. Move away from the chosen spot before confirming. Activate the interior door to return. One home per save. Connecting costs 24 scrap and the furnishings cost 8, 6 and 15 respectively, separate from the shell. Free building waives those charges.

## Preview before placing

On the wrist, open FILTHY / WORLD, Settlement builder, Browse pieces. Use the right stick to highlight Previous category or Next category, then A to change lists. Select a range to narrow the list. Highlight an individual piece to see a rotating depth-shaded preview of its mesh when available. A selects the full-size world preview. B backs out one level. In free placement, hold left grip with X or Y to jump 25 pieces in a long list. Use right grip and the right stick for rotation and reach. Review before committing. The first Shelters page was verified in the simulator. Missing or unsupported models can leave a text-only row.

## December 13 candidate controls

On TTWVR 1.2, squeeze the opposite trigger to brake. Hold to stay stopped. Release and squeeze again to change direction. Both native and arcade driving use this input rule. Bring companions is optional. Boarding checks repeat during the first four seconds. Nearby active followers on the close-follow package are eligible out to 1,500 game units during that time. Other teammates must be within 750 units. Waiting at a base, available seats and compatible rigs still matter.

The private construction candidate adds 16 free-build palettes. X and Y step through items. Hold LT and press X or Y to change palette. The local Building-Index.html gives one-based item numbers. A reviews, right trigger commits, B cancels. Static replicas omit the original scripts, travel links and services. The optional private vault uses its own hatch. The normal catalog cannot create a working door by copying a mesh.

### Motorcycle reach and Jeep rear seat

During a full look behind you, a grip releases when the rendered hand can no longer reach the handlebar. Face forward, open your hand and squeeze again near that handle. The game does not force a stretched arm to stay attached. On the Jeep the dog rides between the original rear bench markers.


## TTWVR 1.2 travel candidate | December 13 follow-up

* On the regular Motorcycle, Classic Motorcycle and Chopper, reach to the matching handle with an empty hand and squeeze. Let go or pull away to release. Each side works independently. The bars are part of the fixed bike mesh. Use the left stick to steer and the existing driving triggers for acceleration and braking. The regular Motorcycle requires the local compatibility rig described in vehicle-vr/INSTALL.md.
* With FILTHY > WORLD > Bring companions enabled before entering a ground vehicle, one nearby active Eyebot teammate can hover alongside. This is a separate position outside the cabin and leaves the human and dog capacity unchanged. The setting defaults off. The older robot exclusion below still applies to other robot rigs and to aircraft. No automatic companion animal, sidecar, or networked convoy.
* On a controlled animal the free-arm pose corrects excess reach as the torso turns. Keep the existing challenge and grip controls. This correction does not drive the animal or move your head.


## December 13, 2026 | Optional travel and construction (QA builds)

Open FILTHY > WORLD > Bring companions to enable supported passenger seats. The default is OFF. Set this before boarding. Nearby active human and dog teammates can ride up to the listed limits. Robots and other skeletons are excluded.

Open Settlement builder in WORLD. Free building switches between scrap metal recipes and free placement. The expanded City Plans catalog requires the matching generated plugin. Large pieces require plenty of clearance.

* Companions > Send to base > Confirm moves eligible teammates to a founded base. Recall from base brings them back. They keep their home and party slots. Avoid combat and dismount first. Other AI packages can move them again.
* Private vault > Place entrance > Confirm builds one hatch on a level outdoor site. Stand near the hatch and choose Enter vault. Inside, select an empty bay and cycle Room and review the selection before confirming. Each bay is permanent. Return outside uses the same wrist page. Keep the modules installed while inside.
* Paid prices are 40 scrap metal for the entrance, 12 for a workbench, 6 for a locker and 15 for a decorative card table. Free building waives these prices. This prototype has one room with three furnishing positions. There is no floor editor, physical door activation, automatic terrain check or gambling logic.

The optional scripts and vault plugin are test components. Use the isolated profile. Menu navigation, interrupted travel, saving and AI navigation inside the vault need further checks.

## December 13, 2026 | Local 1.2 vehicle candidate

In the Vertibird squeeze the left grip near the collective and raise or lower your hand. Lift engages beyond 22% of lever input. Grip the right stick and push or pull for forward or backward travel, or move sideways to bank. The levers use hand position relative to the aircraft. Release to let go. Center the thumbsticks when testing by hand. Right stick input beyond 15% takes over both cyclic axes. Left vertical input beyond 15% overrides the collective. Use left horizontal beyond 18% for yaw.

In a ground vehicle use the left stick to steer and the triggers to drive and brake. Release the brake and squeeze again to reverse. Hand steering definitions exist for Roadster, Jeep, Pickup, Sport Coupe, Van, Firetruck and Truck. A matching wheel mesh is required. The stock Jeep rim shares its dashboard mesh and can stay visually fixed.

With Bring companions enabled, nearby eligible teammates board automatically when supported. These are configured passenger limits, excluding the driver. See [vehicle QA](VEHICLE-QA.md) for test boundaries.

| Passenger capacity | Models |
| --- | --- |
| Driver only | Roadster, Floor Buffer, Frontloader, Tractor, Street Cleaner, Fusion Flea, Rocket Cart |
| One passenger, no dog | Motorcycle, Classic Motorcycle, Chopper |
| One passenger and a dog | Beetle, Elderville, Deathcar, Corvega Coupe, Golf Cart, Jeep, Sport Coupe |
| Three passengers and a dog | Bradley, BTR-80, Carriage, Corvega Sedan, Firetruck, Humvee, LAV-25, Pickup, Sherman, Truck, Van, Vertibird |

## December 12, 2026 | Heavy throws and wrist navigation

The 1.2 candidate adds Heavy throws under FILTHY > WORLD. It starts OFF. STOCK uses the game effect for each supported heavy round. PRIME substitutes the Prime effect for the mini nuke family. Other families keep their usual effect. Impact required appears when Heavy throws is on. Choose FIRM or HARD. The settings persist in the active SeatedControls INI under [HeavyThrows], with Mode 0, 1 or 2 and HardImpact 0 or 1.

For a throw, use a single loose game item. Use the normal VR grip and release it in motion. Letting go gently leaves it on the ground. An eligible impact consumes that one item. Menu entry, losing tracking or changing modes cancels a pending throw. The supported families are mini nukes, missiles, rockets and both 25 mm and 40 mm rounds. The timed variants use impact here. These are individual game effects, without launcher behavior such as split projectiles. Inventory stacks, unrelated props and robot-only ammunition are excluded.

Use Prev and Next to reach later wrist rows. Back returns to the row you opened. In the Eyebot library you can play saved clips with the Eyebot stowed. Play again restarts the selected clip. Delete opens on Cancel.

## December 12 candidate, pool and wrist controls

In WORLD, open Pool match, choose nine-ball and Sunny, then start the rack. Give Sunny room to line up and strike. On your turn use the bridge hand and stroke through the cue ball. VATS previews the path. Tap A for ball in hand after a scratch. The legal nine wins the rack even on an early combination. The board tallies balls, not games. A Regular win gives a Regular cue and 150 caps.

Park the Eyebot for Snap Photo. To make a movie, record, recall, then save. Open Clips to play the selected saved movie once. Changing clips starts the selected movie. Leaving the library stops playback.

For a building preview hold right grip and move the right stick to change angle and distance. Release grip to keep the adjustment. WORLD > Troop command opens the command page directly. Choose Command radio > Squad commands > Halt for the active squad.

## December 12 candidate controls

Grip the Jeep rim to steer. Release one hand to keep steering with the other. Release both to steer with the stick. The hands follow your controllers as you lower them. The simulator driver rests them on the thighs. The seat adjustment stays active through the handoff.

With ball in hand after a scratch, place the white by hand or tap A on your turn to request an open spot near the head spot. Plant the bridge first. Aim with the rear hand, check the line in VATS, then stroke through the white. The guide cannot shoot for you.

The Vertibird forward feed appears on the stock center terminal between the front slits. Its direction follows the aircraft. In the car, release both grips for stick steering. Empty hands remain tracked in cabin space during the change.

## QUICK and LIGHT in TTR 1.2

Weapon tutorials switch reload to Manual. Turning the guide off leaves Manual selected. Choose Automatic to turn off the tutorial and let the game handle reloads. On LIGHT, choose Warm White, White, Green or Amber. Set brightness, width and reach, then move the lamp forward or upward in centimeters. Head shadow affects ray-traced lighting.

## TTR 1.2 private playtest, 12 December 2026

- In MO2 choose FC Private Playtest, run Tale of Two Wastelands and load FC_Stocked. This is a separate local save. Earn the prize cues in play. The simulator adds samples for one session only.
- Hold the left thumbrest and double-tap the right for weapons. Swap hands for aid. In Automatic, press A for the next page or X for the previous page. Both wrap. The center cap stays on each page. Saved layouts have six item slots each. Touch the item to select it. In FILTHY > GEAR > Edit wheel slots, choose a wheel and profile, fill up to six slots, choose Save profile and Use profile, then save the game. Automatic browses carried items. Holster layouts have their own three slots.
- In a car or the Vertibird, press X at the first seat prompt. Driving or waiting 10 seconds keeps the default. Later select FILTHY > QUICK > Adjust seat for the active vehicle and close Pip-Boy. Center the sticks before adjusting. Slide with the left stick (5 cm either side, 7 cm forward, 4 cm back). Use the right stick for height (12 cm either way). Tap for one centimeter or hold to repeat. A saves, X centers the preview and B cancels. Save the game to keep the adjustment on that specific vehicle. Adjust while parked or landed. The controls do not pause momentum.
- On foot, QUICK > Seated height toggles the offset. Left and right adjust by 1 cm. Turn the offset off for standing. Park the Eyebot before recording.
- In WORLD > Settlement builder choose Free building before Build and place for repeated copies. Aim without squeezing. Tap A or right trigger to review and tap again to place. Aim again to repeat. Grip allows fine adjustment with the stick. Release to park and grip again to move. B backs out. Turn with the bare right stick. X/Y select the previous/next piece. Hold left trigger and tap X/Y to change categories. In guard placement, X/Y select a recruit and A or right trigger posts them. Successful posting selects the next unposted recruit. The fort must have room and 10 food per recruit. Multiple recruits from one faction are allowed. Rival restrictions still follow the fort policy.
- TTR 1.2 steering follows the rim while gripped. Release both grips to steer with the left stick. In flight the left stick controls lift and yaw. The right stick controls forward travel and banking. The dash shows the aircraft heading independently of head turns.
- In TTR 1.2 cars the right stick click requests the next radio station. Hold for at least 0.7 seconds and release to toggle power. This does not change flight bindings. The simulator Jeep test recorded engine sound and three stations. Grip the wheel to steer by hand or release it for left-stick steering and the knee pose. Use right trigger to accelerate and left to brake or reverse. The Jeep dashboard wheel graphic stays fixed.
- Start at the saloon table. WORLD > Pool match changes rules and opponent. Choose Sunny skill before racking. Six-red uses the same physical table. With Pool VATS enabled, stand behind the white ball, support the shaft with your left hand and hold the left trigger. Move the cue to aim. The lines show a centered, medium-speed shot and the first object ball path. Red warns of a scratch. In physical mode, lock with the right trigger and stroke through the ball. Release the bridge to clear the guide. Rookie, Regular and Shark have equal pool physics and different inventory damage values.
- See installer/gameplay-controls.txt for dependencies and the packaged manual.

# Controller profiles — community test candidate

Filthy Flashlight uses TTR's native wrist control on 1.2. The full Filthy Casuals
controller profiles and shortcuts below apply to TTR 1.1.7.
[Current native and Filthy control sets](TTR-CONTROLS-CURRENT.md) | [Flashlight installation](TTR118-WRIST.md).

The local 1.2 field preview includes configurable ground height, grip pressure and walking-stick response. The current manual lists the default values and INI paths. Kupo retains wrist tap/hold and stick-click ownership. [Field controls](../installer/TTR-1.2-controls.txt)

The core remapper now accepts 70 stable source identifiers. Open the in-game
editor, select a channel and press a physical input; combinations and gestures
are supported. Profile 1–8 saves and mode banks still apply. Extra controls are
input sources, not extra destination actions. TTR contexts sharing one channel
remain grouped. Steam/system buttons are intentionally excluded.

| Runtime profile | Model | Validation |
|---|---|---|
| Touch / Quest | Licensed Touch model | Quest regression |
| Touch Plus | Licensed ringless model | Simulator; physical final check pending |
| Touch Pro | Licensed Pro model | Community test |
| Valve Index | Licensed Index model | Community test |
| HTC Vive | Licensed wand model | Community test |
| Windows Mixed Reality | Licensed WMR model | Community test |
| Pico 4 | Licensed Pico 4 model | Community test |
| Steam Frame | Original labelled 3D layout diagram | Community test |
| Khronos Simple | Generic model | Limited fallback inputs |

Controller identity comes from the active OpenXR interaction profile per hand,
not the headset. A runtime presenting Touch compatibility is reported as Touch;
that does not establish its actual hardware model. Unknown profiles keep native
game input and display no misleading Quest model. No promise covers every
controller, vendor extension or physical device.

## Finding button names

After a connected run, open `%LOCALAPPDATA%\FilthyCasualTTR\Controls\inputs.json`.
It lists stable INI tokens, runtime-readable names, paths, supported inputs, and
the two reported controllers. `catalog.json` lists destination actions/modes.
The desktop **Configure Controls.cmd** can load both files, or select a known
controller offline. Its **Button names for your INI** list is copyable.

Example Steam Frame input names: `LeftShoulder`, `RightShoulder`, `LeftDpadUp`,
`LeftDpadDown`, `LeftDpadLeft`, `LeftDpadRight`, `RightX`, `RightY`, `RightMenu`.
`LeftMenu` uses Frame's View button. Touch X/Y retain stable compatibility IDs;
runtime-readable names explain their physical equivalents. D-pad aliases refer
to the same physical buttons, not separate buttons.

## Starter INIs

`profiles/controllers/` provides opt-in snippets. Merge their keys into the
regular `NVSE/Plugins/SeatedControls.ini`; do not replace your full settings file.
They open the editor at startup and provide accessible wheel/editor shortcuts.
They are suggestions, not a guarantee of conflict-free native bindings. Native
actions using a combo's component buttons may still run before the chord fires.
Review the editor's conflicts and change the destinations you want to replace.
Only simple-controller devices lack enough distinct inputs for full TTR play.

No personal profiles, saves or Link configuration are replaced. Optional vendor
extensions are requested only when the current runtime advertises them. Existing
native controller-specific binding suggestions take priority; the adapter fills
missing native profiles by translating TTR's own Touch actions.

## Assets and evidence

Models come from the MIT WebXR Input Profiles assets v1.0.20, with source URLs,
hashes and license in controller-models-provenance.json. Steam Frame is an original
layout diagram based on Valve's published button arrangement, not a Valve mesh.
Controller profiles are checked against Khronos definitions and Valve's current
Frame integration (shoulder paths, rather than obsolete bumper names).

- https://github.com/immersive-web/webxr-input-profiles
- https://github.com/KhronosGroup/OpenXR-Docs/blob/main/specification/registry/xr.xml
- https://github.com/ValveSoftware/Unity/blob/main/com.valvesoftware.openxr.utils/Documentation~/index.md

The montage demonstrates the profile UI and simulator-driven inputs. It does
not certify physical tracking, controller ergonomics or every TTR interaction.

## Optional hand comfort controls

Settings > Hands and walking exposes Index fingers, custom grip sensitivity,
position smoothing and walking independently. Disabling custom grip passes
through native grip values. Existing holds survive enabling it; new thresholds
apply after release. Deliberate-squeeze sticky handoff uses original grip.
Smoothing keeps native wrist rotation and relative contact poses unchanged.
Physical Index validation is pending; simulator grip and wheel checks passed.
